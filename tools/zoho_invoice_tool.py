import os
import json
import requests
from pathlib import Path
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')

ZOHO_CLIENT_ID     = os.getenv("ZOHO_CLIENT_ID")
ZOHO_CLIENT_SECRET = os.getenv("ZOHO_CLIENT_SECRET")
ZOHO_REFRESH_TOKEN = os.getenv("ZOHO_REFRESH_TOKEN")
ZOHO_ORG_ID        = os.getenv("ZOHO_ORG_ID")
ZOHO_API           = "https://www.zohoapis.eu/invoice/v3"


class ZohoInvoiceInput(BaseModel):
    operation: str = Field(
        description=(
            "Opération : "
            "'create_estimate' pour créer un devis, "
            "'create_invoice' pour créer une facture, "
            "'get_invoice' pour récupérer une facture"
        )
    )
    params: dict = Field(
        description=(
            "Pour create_estimate : "
            "{customer_name, customer_email, item_name, amount_ht, notes}. "
            "Pour create_invoice : "
            "{customer_name, customer_email, item_name, amount_ht, notes}. "
            "Pour get_invoice : {invoice_id}."
        )
    )


class ZohoInvoiceTool(BaseTool):
    name: str = "Zoho Invoice"
    description: str = (
        "Crée et gère les devis et factures via Zoho Invoice. "
        "Utilisé pour la facturation automatique des prestations COD Studio."
    )
    args_schema: type[BaseModel] = ZohoInvoiceInput

    def _get_access_token(self) -> str:
        response = requests.post(
            "https://accounts.zoho.eu/oauth/v2/token",
            params={
                "refresh_token": ZOHO_REFRESH_TOKEN,
                "client_id":     ZOHO_CLIENT_ID,
                "client_secret": ZOHO_CLIENT_SECRET,
                "grant_type":    "refresh_token"
            }
        )
        return response.json().get("access_token")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Zoho-oauthtoken {self._get_access_token()}",
            "X-com-zoho-invoice-organizationid": ZOHO_ORG_ID
        }

    def _post(self, endpoint: str, payload: dict) -> requests.Response:
        return requests.post(
            f"{ZOHO_API}/{endpoint}",
            headers=self._headers(),
            data={"JSONString": json.dumps(payload)}
        )

    def _get_or_create_contact(self, customer_name: str, customer_email: str) -> str:
        response = requests.get(
            f"{ZOHO_API}/contacts",
            headers=self._headers(),
            params={"email": customer_email}
        )
        contacts = response.json().get("contacts", [])
        if contacts:
            return contacts[0]["contact_id"]

        response = requests.post(
            f"{ZOHO_API}/contacts",
            headers=self._headers(),
            data={"JSONString": json.dumps({"contact_name": customer_name})}
        )
        if response.status_code == 201:
            return response.json().get("contact", {}).get("contact_id")
        return None

    def _build_line_items(self, params: dict) -> list:
        return [{
            "name":        params.get("item_name", "Prestation COD Studio Digital"),
            "description": params.get("description", ""),
            "rate":        float(params.get("amount_ht", 0)),
            "quantity":    1
        }]

    def _run(self, operation: str, params: dict) -> str:
        if operation == "create_estimate":
            return self._create_estimate(params)
        elif operation == "create_invoice":
            return self._create_invoice(params)
        elif operation == "get_invoice":
            return self._get_invoice(params)
        else:
            return f"Opération inconnue : {operation}"

    def _create_estimate(self, params: dict) -> str:
        try:
            contact_id = self._get_or_create_contact(
                params.get("customer_name"),
                params.get("customer_email")
            )
            if not contact_id:
                return "Impossible de créer ou trouver le contact Zoho"

            response = self._post("estimates", {
                "customer_id": contact_id,
                "line_items":  self._build_line_items(params),
                "notes":       params.get("notes", ""),
                "terms":       "Paiement en ligne par carte bancaire via le lien Stripe joint."
            })

            if response.status_code != 201:
                return f"Erreur Zoho {response.status_code} : {response.text}"

            estimate = response.json().get("estimate", {})
            return (
                f"Devis créé — N° : {estimate.get('estimate_number')} — "
                f"ID : {estimate.get('estimate_id')} — "
                f"Montant HT : {estimate.get('sub_total')}€"
            )

        except Exception as e:
            return f"Erreur Zoho : {str(e)}"

    def _create_invoice(self, params: dict) -> str:
        try:
            contact_id = self._get_or_create_contact(
                params.get("customer_name"),
                params.get("customer_email")
            )
            if not contact_id:
                return "Impossible de créer ou trouver le contact Zoho"

            response = self._post("invoices", {
                "customer_id": contact_id,
                "line_items":  self._build_line_items(params),
                "notes":       params.get("notes", ""),
                "terms":       "Paiement reçu via Stripe. Merci de votre confiance."
            })

            if response.status_code != 201:
                return f"Erreur Zoho {response.status_code} : {response.text}"

            invoice = response.json().get("invoice", {})
            return (
                f"Facture créée — N° : {invoice.get('invoice_number')} — "
                f"ID : {invoice.get('invoice_id')} — "
                f"Montant TTC : {invoice.get('total')}€"
            )

        except Exception as e:
            return f"Erreur Zoho : {str(e)}"

    def _get_invoice(self, params: dict) -> str:
        try:
            invoice_id = params.get("invoice_id")
            response   = requests.get(
                f"{ZOHO_API}/invoices/{invoice_id}",
                headers=self._headers()
            )

            if response.status_code != 200:
                return f"Erreur Zoho {response.status_code} : {response.text}"

            invoice = response.json().get("invoice", {})
            return (
                f"Facture {invoice.get('invoice_number')} — "
                f"Statut : {invoice.get('status')} — "
                f"Total : {invoice.get('total')}€"
            )

        except Exception as e:
            return f"Erreur Zoho : {str(e)}"
