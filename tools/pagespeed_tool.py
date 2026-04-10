# tools/pagespeed_tool.py
import os
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

PAGESPEED_API_KEY = os.getenv("PAGESPEED_API_KEY", "")
PAGESPEED_URL     = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


class PageSpeedInput(BaseModel):
	operation: str = Field(
		description="Opération : 'analyze' pour analyser une URL"
	)
	params: dict = Field(
		description="Pour analyze : {url} — URL complète du site à auditer"
	)


class PageSpeedTool(BaseTool):
	name: str = "PageSpeed Insights"
	description: str = (
		"Analyse les performances et Core Web Vitals d'un site web "
		"via l'API Google PageSpeed Insights. "
		"Retourne les scores mobile et desktop, LCP, CLS, FID."
	)
	args_schema: type[BaseModel] = PageSpeedInput

	def _run(self, operation: str, params: dict) -> str:
		if operation == "analyze":
			return self._analyze(params)
		else:
			return f"Opération inconnue : {operation}"

	def _analyze(self, params: dict) -> str:
		url = params.get("url")
		if not url:
			return "URL manquante"

		results = {}
		for strategy in ["mobile", "desktop"]:
			try:
				query = {
					"url":      url,
					"strategy": strategy,
					"category": ["performance", "seo", "accessibility"]
				}
				if PAGESPEED_API_KEY:
					query["key"] = PAGESPEED_API_KEY

				response = requests.get(PAGESPEED_URL, params=query, timeout=30)
				if response.status_code != 200:
					results[strategy] = {"error": response.text}
					continue

				data       = response.json()
				categories = data.get("lighthouseResult", {}).get("categories", {})
				audits     = data.get("lighthouseResult", {}).get("audits", {})

				results[strategy] = {
					"score_performance":   round(categories.get("performance", {}).get("score", 0) * 100),
					"score_seo":           round(categories.get("seo", {}).get("score", 0) * 100),
					"score_accessibilite": round(categories.get("accessibility", {}).get("score", 0) * 100),
					"lcp": audits.get("largest-contentful-paint", {}).get("displayValue", "N/A"),
					"cls": audits.get("cumulative-layout-shift", {}).get("displayValue", "N/A"),
					"fid": audits.get("total-blocking-time", {}).get("displayValue", "N/A"),
					"problemes": self._extract_issues(audits)
				}

			except Exception as e:
				results[strategy] = {"error": str(e)}

		return str(results)

	def _extract_issues(self, audits: dict) -> list:
		issues = []
		for key, audit in audits.items():
			if audit.get("score") is not None and audit["score"] < 0.9:
				if audit.get("title") and audit.get("description"):
					issues.append({
						"id":          key,
						"titre":       audit["title"],
						"score":       audit["score"],
						"impact":      audit.get("displayValue", ""),
					})
		return sorted(issues, key=lambda x: x["score"])[:10]