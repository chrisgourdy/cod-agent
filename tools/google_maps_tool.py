import os
import requests
from pathlib import Path
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


class GoogleMapsInput(BaseModel):
    operation: str = Field(
        description=(
            "Opération : "
            "'search_businesses' pour chercher des entreprises locales"
        )
    )
    params: dict = Field(
        description=(
            "Pour search_businesses : "
            "{query, location, max_results (défaut 10)}. "
            "Exemple : {query: 'plombier', location: 'Versailles'}"
        )
    )


class GoogleMapsTool(BaseTool):
    name: str = "Google Maps"
    description: str = (
        "Recherche des entreprises locales via Google Places API. "
        "Retourne nom, adresse, site web, téléphone et note. "
        "Utilisé pour sourcer des leads solopreneurs et micro-PME."
    )
    args_schema: type[BaseModel] = GoogleMapsInput

    def _run(self, operation: str, params: dict) -> str:
        if operation == "search_businesses":
            return self._search_businesses(params)
        else:
            return f"Opération inconnue : {operation}"

    def _search_businesses(self, params: dict) -> str:
        query       = params.get("query", "")
        location    = params.get("location", "France")
        max_results = params.get("max_results", 10)

        if not query:
            return "query manquant"
        if not GOOGLE_MAPS_API_KEY:
            return "GOOGLE_MAPS_API_KEY manquant dans .env"

        try:
            # geocode la location
            geo = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": location, "key": GOOGLE_MAPS_API_KEY}
            ).json()

            if not geo.get("results"):
                return f"Localisation introuvable : {location}"

            loc = geo["results"][0]["geometry"]["location"]

            # recherche places
            places_response = requests.get(
                "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                params={
                    "location":  f"{loc['lat']},{loc['lng']}",
                    "radius":    5000,
                    "keyword":   query,
                    "key":       GOOGLE_MAPS_API_KEY,
                    "language":  "fr"
                }
            ).json()

            results = []
            places  = places_response.get("results", [])[:max_results]

            for place in places:
                place_id = place.get("place_id")

                # détails complets
                detail = requests.get(
                    "https://maps.googleapis.com/maps/api/place/details/json",
                    params={
                        "place_id": place_id,
                        "fields":   "name,formatted_address,website,formatted_phone_number,rating",
                        "key":      GOOGLE_MAPS_API_KEY,
                        "language": "fr"
                    }
                ).json().get("result", {})

                results.append({
                    "nom":     detail.get("name", ""),
                    "adresse": detail.get("formatted_address", ""),
                    "site":    detail.get("website", ""),
                    "tel":     detail.get("formatted_phone_number", ""),
                    "note":    detail.get("rating", "")
                })

            return str(results) if results else "Aucun résultat"

        except Exception as e:
            return f"Erreur Google Maps : {str(e)}"
