# tools/stripe_tool.py
import os
import stripe
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


class StripeInput(BaseModel):
	operation: str = Field(
		description=(
			"Opération à effectuer : "
			"'create_payment_link' pour générer un lien de paiement, "
			"'get_recent_payments' pour lire les encaissements récents, "
			"'get_balance' pour lire le solde disponible"
		)
	)
	params: dict = Field(
		default={},
		description=(
			"Paramètres selon l'opération. "
			"Pour create_payment_link : {amount_ht, currency, description, customer_email}. "
			"Pour get_recent_payments : {limit (optionnel, défaut 10)}. "
			"Pour get_balance : {}."
		)
	)


class StripeTool(BaseTool):
	name: str = "Stripe Paiement"
	description: str = (
		"Outil de gestion des paiements via Stripe. "
		"Permet de créer des liens de paiement, lire les encaissements "
		"et consulter le solde. Ne peut pas déclencher de virements."
	)
	args_schema: type[BaseModel] = StripeInput

	def _run(self, operation: str, params: dict = {}) -> str:
		if operation == "create_payment_link":
			return self._create_payment_link(params)
		elif operation == "get_recent_payments":
			return self._get_recent_payments(params)
		elif operation == "get_balance":
			return self._get_balance()
		else:
			return f"Opération inconnue : {operation}"

	def _create_payment_link(self, params: dict) -> str:
		try:
			# montant en centimes, TVA 20%
			amount_ht  = params["amount_ht"]
			amount_ttc = int(amount_ht * 1.20 * 100)
			currency   = params.get("currency", "eur")

			# création du produit à la volée
			product = stripe.Product.create(
				name=params.get("description", "Prestation COD Studio Digital")
			)

			price = stripe.Price.create(
				product=product.id,
				unit_amount=amount_ttc,
				currency=currency,
			)

			payment_link = stripe.PaymentLink.create(
				line_items=[{"price": price.id, "quantity": 1}],
				after_completion={
					"type": "redirect",
					"redirect": {"url": "https://codstud.io/merci"}
				}
			)

			return (
				f"Lien de paiement créé : {payment_link.url} — "
				f"Montant TTC : {amount_ttc / 100:.2f}€ — "
				f"ID : {payment_link.id}"
			)

		except Exception as e:
			return f"Erreur Stripe : {str(e)}"

	def _get_recent_payments(self, params: dict) -> str:
		try:
			limit = params.get("limit", 10)
			charges = stripe.Charge.list(limit=limit)
			results = []
			for charge in charges.data:
				if charge.paid:
					results.append({
						"id":          charge.id,
						"montant":     charge.amount / 100,
						"devise":      charge.currency,
						"description": charge.description,
						"email":       charge.billing_details.email,
						"date":        charge.created
					})
			return str(results) if results else "Aucun paiement trouvé"

		except Exception as e:
			return f"Erreur Stripe : {str(e)}"

	def _get_balance(self) -> str:
		try:
			balance = stripe.Balance.retrieve()
			available = balance.available[0].amount / 100
			pending   = balance.pending[0].amount / 100
			currency  = balance.available[0].currency.upper()
			return (
				f"Solde disponible : {available:.2f} {currency} — "
				f"En attente : {pending:.2f} {currency}"
			)
		except Exception as e:
			return f"Erreur Stripe : {str(e)}"