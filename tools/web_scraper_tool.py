import requests
from bs4 import BeautifulSoup
from pathlib import Path
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


class WebScraperInput(BaseModel):
    operation: str = Field(
        description=(
            "Opération : "
            "'scrape_pages_jaunes' pour scraper des leads sur PagesJaunes, "
            "'check_website' pour vérifier si un site existe et est responsive"
        )
    )
    params: dict = Field(
        description=(
            "Pour scrape_pages_jaunes : {query, location, max_results (défaut 10)}. "
            "Pour check_website : {url}."
        )
    )


class WebScraperTool(BaseTool):
    name: str = "Web Scraper"
    description: str = (
        "Scrape des leads professionnels sur PagesJaunes "
        "et vérifie l'existence et la qualité des sites web. "
        "Utilisé pour la prospection de solopreneurs et micro-PME."
    )
    args_schema: type[BaseModel] = WebScraperInput

    def _run(self, operation: str, params: dict) -> str:
        if operation == "scrape_pages_jaunes":
            return self._scrape_pages_jaunes(params)
        elif operation == "check_website":
            return self._check_website(params)
        else:
            return f"Opération inconnue : {operation}"

    def _scrape_pages_jaunes(self, params: dict) -> str:
        query       = params.get("query", "")
        location    = params.get("location", "France")
        max_results = params.get("max_results", 10)

        if not query:
            return "query manquant"

        try:
            url = (
                f"https://www.pagesjaunes.fr/annuaire/cherche"
                f"?quoi={query.replace(' ', '+')}"
                f"&ou={location.replace(' ', '+')}"
            )
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code != 200:
                return f"Erreur PagesJaunes {response.status_code}"

            soup    = BeautifulSoup(response.text, "html.parser")
            results = []

            cards = soup.select(".bi-pro")[:max_results]
            for card in cards:
                nom     = card.select_one(".bi-denomination")
                adresse = card.select_one(".bi-address")
                tel     = card.select_one(".bi-phone")
                site    = card.select_one("a[href*='http'][class*='site']")

                results.append({
                    "nom":     nom.get_text(strip=True) if nom else "",
                    "adresse": adresse.get_text(strip=True) if adresse else "",
                    "tel":     tel.get_text(strip=True) if tel else "",
                    "site":    site["href"] if site else ""
                })

            if not results:
                return f"Aucun résultat trouvé pour '{query}' à '{location}'"

            return str(results)

        except Exception as e:
            return f"Erreur scraping : {str(e)}"

    def _check_website(self, params: dict) -> str:
        url = params.get("url", "")
        if not url:
            return "url manquante"

        if not url.startswith("http"):
            url = f"https://{url}"

        try:
            response = requests.get(url, headers=HEADERS, timeout=10)

            # détecte si le site est responsive via la meta viewport
            soup     = BeautifulSoup(response.text, "html.parser")
            viewport = soup.find("meta", attrs={"name": "viewport"})

            return str({
                "url":        url,
                "status":     response.status_code,
                "accessible": response.status_code == 200,
                "responsive": viewport is not None,
                "titre":      soup.title.string.strip() if soup.title else ""
            })

        except Exception as e:
            return f"Site inaccessible : {str(e)}"
