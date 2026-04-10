# tools/zip_tool.py
import os
import zipfile
import io
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class ZipInput(BaseModel):
	operation: str = Field(
		description="Opération : 'create_zip' pour créer une archive ZIP"
	)
	params: dict = Field(
		description=(
			"Pour create_zip : "
			"{html_path, output_path, readme_text (optionnel)}"
		)
	)


class ZipTool(BaseTool):
	name: str = "ZIP Generator"
	description: str = (
		"Génère une archive ZIP contenant le code source "
		"d'une Sprint Page (index.html + README.txt). "
		"Utilisé pour la livraison client."
	)
	args_schema: type[BaseModel] = ZipInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "create_zip":
			return self._create_zip(params)
		else:
			return f"Opération inconnue : {operation}"

	def _create_zip(self, params: dict) -> str:
		html_path   = params.get("html_path")
		output_path = params.get("output_path")
		readme_text = params.get("readme_text", self._default_readme())

		if not html_path or not os.path.exists(html_path):
			return f"Fichier HTML introuvable : {html_path}"

		if not output_path:
			return "output_path manquant"

		try:
			os.makedirs(os.path.dirname(output_path), exist_ok=True)

			with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
				zf.write(html_path, "index.html")
				zf.writestr("README.txt", readme_text)

			size_kb = os.path.getsize(output_path) // 1024
			return (
				f"Archive ZIP créée : {output_path} — "
				f"Taille : {size_kb} Ko"
			)

		except Exception as e:
			return f"Erreur ZIP : {str(e)}"

	def _default_readme(self) -> str:
		return """SPRINT PAGE — COD Studio Digital
=================================

DÉPLOIEMENT DE VOTRE LANDING PAGE
-----------------------------------

Votre landing page est contenue dans le fichier index.html.
Pour la mettre en ligne, trois options :

1. HÉBERGEUR cPanel (OVH, LWS, Infomaniak...)
   - Connectez-vous à votre espace FTP ou cPanel
   - Déposez index.html à la racine de votre domaine (public_html)
   - Votre page est immédiatement accessible

2. NETLIFY (gratuit, recommandé)
   - Créez un compte sur netlify.com
   - Glissez-déposez le dossier contenant index.html
   - Netlify génère une URL publique en 30 secondes

3. VOTRE PRESTATAIRE HABITUEL
   - Transmettez simplement ce fichier index.html
   - Il saura quoi en faire

BESOIN D'AIDE ?
Répondez à cet email, nous vous guiderons.

— L'équipe COD Studio Digital
"""