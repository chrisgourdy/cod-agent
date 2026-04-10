# tools/netlify_tool.py
import os
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

NETLIFY_TOKEN = os.getenv("NETLIFY_ACCESS_TOKEN")
NETLIFY_API   = "https://api.netlify.com/api/v1"


class NetlifyInput(BaseModel):
	operation: str = Field(
		description=(
			"Opération à effectuer : "
			"'deploy_site' pour déployer un fichier HTML et obtenir une URL preview"
		)
	)
	params: dict = Field(
		description=(
			"Pour deploy_site : {html_path} — chemin absolu vers le fichier index.html"
		)
	)


class NetlifyTool(BaseTool):
	name: str = "Netlify Deploy"
	description: str = (
		"Déploie un fichier index.html sur Netlify et retourne "
		"l'URL de preview publique. Utilisé pour livrer les Sprint Page."
	)
	args_schema: type[BaseModel] = NetlifyInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "deploy_site":
			return self._deploy_site(params)
		else:
			return f"Opération inconnue : {operation}"

	def _deploy_site(self, params: dict) -> str:
		html_path = params.get("html_path")
		if not html_path or not os.path.exists(html_path):
			return f"Fichier introuvable : {html_path}"

		try:
			# 1. créer un nouveau site anonyme
			site_response = requests.post(
				f"{NETLIFY_API}/sites",
				headers={"Authorization": f"Bearer {NETLIFY_TOKEN}"},
				json={}
			)
			if site_response.status_code != 201:
				return f"Erreur création site Netlify : {site_response.text}"

			site_id  = site_response.json()["id"]
			site_url = site_response.json()["ssl_url"]

			# 2. déployer le fichier HTML
			with open(html_path, "rb") as f:
				html_content = f.read()

			deploy_response = requests.post(
				f"{NETLIFY_API}/sites/{site_id}/deploys",
				headers={
					"Authorization":  f"Bearer {NETLIFY_TOKEN}",
					"Content-Type":   "application/zip",
				},
				data=self._wrap_in_zip(html_content)
			)

			if deploy_response.status_code not in (200, 201):
				return f"Erreur déploiement Netlify : {deploy_response.text}"

			deploy_url = deploy_response.json().get("ssl_url") or site_url

			return (
				f"Déploiement réussi — URL preview : {deploy_url} — "
				f"Site ID : {site_id}"
			)

		except Exception as e:
			return f"Erreur Netlify : {str(e)}"

	def _wrap_in_zip(self, html_content: bytes) -> bytes:
		import io
		import zipfile
		buffer = io.BytesIO()
		with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
			zf.writestr("index.html", html_content)
		return buffer.getvalue()