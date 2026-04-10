# tools/mailgun_tool.py
import os
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY")
MAILGUN_DOMAIN  = os.getenv("MAILGUN_DOMAIN")
FROM_EMAIL      = os.getenv("FROM_EMAIL", f"agent@{MAILGUN_DOMAIN}")


class MailgunInput(BaseModel):
	operation: str = Field(
		description=(
			"Opération à effectuer : "
			"'send_email' pour envoyer un email, "
			"'send_email_with_attachment' pour envoyer avec pièce jointe"
		)
	)
	params: dict = Field(
		description=(
			"Paramètres selon l'opération. "
			"Pour send_email : {to, subject, text, html (optionnel)}. "
			"Pour send_email_with_attachment : {to, subject, text, filepath}."
		)
	)


class MailgunTool(BaseTool):
	name: str = "Mailgun Email"
	description: str = (
		"Outil d'envoi d'emails via Mailgun. "
		"Permet d'envoyer des emails simples ou avec pièces jointes "
		"depuis l'adresse agent COD Studio."
	)
	args_schema: type[BaseModel] = MailgunInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "send_email":
			return self._send_email(params)
		elif operation == "send_email_with_attachment":
			return self._send_with_attachment(params)
		else:
			return f"Opération inconnue : {operation}"

	def _send_email(self, params: dict) -> str:
		data = {
			"from":    FROM_EMAIL,
			"to":      params["to"],
			"subject": params["subject"],
			"text":    params["text"],
		}
		if "html" in params:
			data["html"] = params["html"]

		# lien de désinscription obligatoire cold email B2B
		data["text"] += "\n\n---\nPour ne plus recevoir nos emails : répondez STOP"

		response = requests.post(
			f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages",
			auth=("api", MAILGUN_API_KEY),
			data=data
		)

		if response.status_code == 200:
			return f"Email envoyé à {params['to']} — ID : {response.json().get('id')}"
		else:
			return f"Erreur Mailgun {response.status_code} : {response.text}"

	def _send_with_attachment(self, params: dict) -> str:
		filepath = params.get("filepath")
		if not filepath or not os.path.exists(filepath):
			return f"Fichier introuvable : {filepath}"

		filename = os.path.basename(filepath)

		with open(filepath, "rb") as f:
			response = requests.post(
				f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages",
				auth=("api", MAILGUN_API_KEY),
				data={
					"from":    FROM_EMAIL,
					"to":      params["to"],
					"subject": params["subject"],
					"text":    params["text"],
				},
				files=[("attachment", (filename, f))]
			)

		if response.status_code == 200:
			return f"Email avec pièce jointe envoyé à {params['to']}"
		else:
			return f"Erreur Mailgun {response.status_code} : {response.text}"