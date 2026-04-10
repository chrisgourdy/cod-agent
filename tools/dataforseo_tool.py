# tools/dataforseo_tool.py
import os
import json
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

DATAFORSEO_LOGIN    = os.getenv("DATAFORSEO_LOGIN")
DATAFORSEO_PASSWORD = os.getenv("DATAFORSEO_PASSWORD")
DATAFORSEO_API      = "https://api.dataforseo.com/v3"


class DataForSEOInput(BaseModel):
	operation: str = Field(
		description=(
			"Opération : "
			"'get_keywords' pour identifier les mots-clés pertinents et leurs volumes, "
			"'get_serp_positions' pour récupérer les positions actuelles d'un site"
		)
	)
	params: dict = Field(
		description=(
			"Pour get_keywords : {domain, language_code (défaut: fr), location_code (défaut: 2250)}. "
			"Pour get_serp_positions : {domain, keywords: [], language_code, location_code}."
		)
	)


class DataForSEOTool(BaseTool):
	name: str = "DataForSEO"
	description: str = (
		"Récupère les données SEO via DataForSEO API : "
		"mots-clés pertinents, volumes de recherche, positions SERP. "
		"Utilisé pour le Scan SEO."
	)
	args_schema: type[BaseModel] = DataForSEOInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "get_keywords":
			return self._get_keywords(params)
		elif operation == "get_serp_positions":
			return self._get_serp_positions(params)
		else:
			return f"Opération inconnue : {operation}"

	def _auth(self):
		return (DATAFORSEO_LOGIN, DATAFORSEO_PASSWORD)

	def _get_keywords(self, params: dict) -> str:
		domain        = params.get("domain")
		language_code = params.get("language_code", "fr")
		location_code = params.get("location_code", 2250)  # France

		if not domain:
			return "domain manquant"

		try:
			payload = [{
				"target":        domain,
				"language_code": language_code,
				"location_code": location_code,
				"limit":         10
			}]

			response = requests.post(
				f"{DATAFORSEO_API}/dataforseo_labs/google/ranked_keywords/live",
				auth=self._auth(),
				json=payload,
				timeout=30
			)

			if response.status_code != 200:
				return f"Erreur DataForSEO {response.status_code} : {response.text}"

			data    = response.json()
			tasks   = data.get("tasks", [])
			results = []

			for task in tasks:
				items = task.get("result", [{}])[0].get("items", [])
				for item in items:
					kw = item.get("keyword_data", {}).get("keyword", "")
					sv = item.get("keyword_data", {}).get(
						"keyword_info", {}
					).get("search_volume", 0)
					pos = item.get("ranked_serp_element", {}).get(
						"serp_item", {}
					).get("rank_absolute", None)
					results.append({
						"keyword":        kw,
						"volume":         sv,
						"position_actuelle": pos
					})

			return json.dumps(results, ensure_ascii=False) if results else "Aucun mot-clé trouvé"

		except Exception as e:
			return f"Erreur DataForSEO : {str(e)}"

	def _get_serp_positions(self, params: dict) -> str:
		domain        = params.get("domain")
		keywords      = params.get("keywords", [])
		language_code = params.get("language_code", "fr")
		location_code = params.get("location_code", 2250)

		if not domain or not keywords:
			return "domain et keywords requis"

		try:
			payload = [{
				"keyword":       kw,
				"language_code": language_code,
				"location_code": location_code,
				"domain":        domain
			} for kw in keywords]

			response = requests.post(
				f"{DATAFORSEO_API}/serp/google/organic/live/advanced",
				auth=self._auth(),
				json=payload,
				timeout=60
			)

			if response.status_code != 200:
				return f"Erreur DataForSEO {response.status_code} : {response.text}"

			data    = response.json()
			results = []

			for task in data.get("tasks", []):
				kw    = task.get("data", {}).get("keyword", "")
				items = task.get("result", [{}])[0].get("items", []) if task.get("result") else []
				pos   = None
				for item in items:
					if item.get("type") == "organic" and domain in item.get("domain", ""):
						pos = item.get("rank_absolute")
						break
				results.append({"keyword": kw, "position": pos or "Non classé"})

			return json.dumps(results, ensure_ascii=False)

		except Exception as e:
			return f"Erreur DataForSEO : {str(e)}"