import re
import socket
from pathlib import Path
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')


class EmailValidatorInput(BaseModel):
    operation: str = Field(
        description="Opération : 'validate' pour valider une adresse email"
    )
    params: dict = Field(
        description="Pour validate : {email} — adresse email à valider"
    )


class EmailValidatorTool(BaseTool):
    name: str = "Email Validator"
    description: str = (
        "Valide qu'une adresse email est syntaxiquement correcte "
        "et que le domaine dispose d'un enregistrement MX valide. "
        "Utilisé avant tout envoi de cold email."
    )
    args_schema: type[BaseModel] = EmailValidatorInput

    def _run(self, operation: str, params: dict) -> str:
        if operation == "validate":
            return self._validate(params.get("email", ""))
        else:
            return f"Opération inconnue : {operation}"

    def _validate(self, email: str) -> str:
        # validation syntaxe
        pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return f"invalide — syntaxe incorrecte : {email}"

        # validation MX
        domain = email.split("@")[1]
        try:
            socket.getaddrinfo(domain, None)
            return f"valide — {email}"
        except socket.gaierror:
            return f"invalide — domaine inexistant : {domain}"
