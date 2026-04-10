# tools/gotenberg_tool.py
import os
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

GOTENBERG_URL = os.getenv("GOTENBERG_URL", "http://localhost:3001")


class GotenbergInput(BaseModel):
	operation: str = Field(
		description="Opération : 'html_to_pdf' pour convertir un fichier HTML en PDF"
	)
	params: dict = Field(
		description=(
			"Pour html_to_pdf : "
			"{html_path, output_path} — "
			"chemins absolus vers le HTML source et le PDF de sortie"
		)
	)


class GotenbergTool(BaseTool):
	name: str = "Gotenberg PDF"
	description: str = (
		"Convertit un fichier HTML en PDF via Gotenberg. "
		"Utilisé pour générer les rapports Scan SEO."
	)
	args_schema: type[BaseModel] = GotenbergInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "html_to_pdf":
			return self._html_to_pdf(params)
		else:
			return f"Opération inconnue : {operation}"

	def _html_to_pdf(self, params: dict) -> str:
		html_path   = params.get("html_path")
		output_path = params.get("output_path")

		if not html_path or not os.path.exists(html_path):
			return f"Fichier HTML introuvable : {html_path}"
		if not output_path:
			return "output_path manquant"

		try:
			os.makedirs(os.path.dirname(output_path), exist_ok=True)

			with open(html_path, "rb") as f:
				response = requests.post(
					f"{GOTENBERG_URL}/forms/chromium/convert/html",
					files={"files": ("index.html", f, "text/html")},
					data={
						"marginTop":    "1",
						"marginBottom": "1",
						"marginLeft":   "1",
						"marginRight":  "1",
						"paperWidth":   "8.27",
						"paperHeight":  "11.69",
					},
					timeout=30
				)

			if response.status_code != 200:
				return f"Erreur Gotenberg {response.status_code} : {response.text}"

			with open(output_path, "wb") as f:
				f.write(response.content)

			size_kb = os.path.getsize(output_path) // 1024
			return (
				f"PDF généré : {output_path} — "
				f"Taille : {size_kb} Ko"
			)

		except Exception as e:
			return f"Erreur Gotenberg : {str(e)}"