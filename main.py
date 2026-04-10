import sys
import json
import os
import time
from datetime import date
from dotenv import load_dotenv

load_dotenv()

def get_last_recommendations() -> str:
    try:
        import sqlite3
        from pathlib import Path
        db_path = Path(os.getenv("DB_PATH", "db/pipeline.db"))
        if not db_path.exists():
            return ""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT rapport_txt FROM pl_historique ORDER BY created_at DESC LIMIT 1"
        )
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else ""
    except Exception:
        return ""

def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <crew_name> [json_payload]")
        sys.exit(1)

    crew_name = sys.argv[1]
    try:
        payload = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except json.JSONDecodeError:
        print("Payload JSON invalide")
        sys.exit(1)

    # injection automatique de la date réelle
    payload.setdefault("date_today", date.today().strftime("%d/%m/%Y"))

    # injection des recommandations précédentes (point 3)
    if crew_name == "pilotage":
        last_reco = get_last_recommendations()
        if last_reco:
            payload.setdefault("recommandations_precedentes", last_reco)
        else:
            payload.setdefault("recommandations_precedentes", "Aucun historique disponible.")

    # init logger
    from utils.run_logger import RunLogger
    model_map = {
        "pilotage":    os.getenv("LLM_DEFAULT", "gemini/gemini-2.5-flash"),
        "prospection": os.getenv("LLM_DEFAULT", "gemini/gemini-2.5-flash"),
        "inbound":     os.getenv("LLM_DEFAULT", "gemini/gemini-2.5-flash"),
        "production":  os.getenv("LLM_PRODUCTION", "claude-sonnet-4-5"),
    }
    logger = RunLogger(crew_name, model_map.get(crew_name, "gemini/gemini-2.5-flash"))

    statut = "success"
    try:
        if crew_name == "prospection":
            from crews.prospection_crew import ProspectionCrew
            result = ProspectionCrew().crew().kickoff(inputs=payload)

        elif crew_name == "inbound":
            from crews.inbound_crew import InboundCrew
            result = InboundCrew().crew().kickoff(inputs=payload)

        elif crew_name == "production":
            from crews.production_crew import ProductionCrew
            result = ProductionCrew().crew().kickoff(inputs=payload)

        elif crew_name == "pilotage":
            from crews.pilotage_crew import PilotageCrew
            result = PilotageCrew().crew().kickoff(inputs=payload)

        else:
            print(f"Crew inconnue : {crew_name}")
            sys.exit(1)

        # récupère les métriques d'usage CrewAI si disponibles
        if hasattr(result, 'token_usage') and result.token_usage:
            usage = result.token_usage
            logger.add_usage(
                task_name=crew_name,
                tokens_in=getattr(usage, 'prompt_tokens', 0),
                tokens_out=getattr(usage, 'completion_tokens', 0)
            )
        logger.nb_taches = 1

    except Exception as e:
        statut = f"error: {str(e)[:100]}"
        raise
    finally:
        logger.save(statut=statut)

if __name__ == "__main__":
    main()
