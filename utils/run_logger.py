import csv
import os
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / '.env')

LOG_PATH    = Path(__file__).parent.parent / "logs" / "runs.csv"
EUR_USD     = float(os.getenv("EUR_USD_RATE", "1.08"))

# tarifs Gemini Flash (input/output per 1M tokens en USD)
PRICING = {
    "gemini/gemini-2.5-flash":        {"input": 0.15,  "output": 0.60},
    "gemini/gemini-2.0-flash":        {"input": 0.10,  "output": 0.40},
    "anthropic/claude-sonnet-4-5":    {"input": 3.00,  "output": 15.00},
    "anthropic/claude-opus-4-5":      {"input": 15.00, "output": 75.00},
}

FIELDNAMES = [
    "date", "heure", "crew", "modele",
    "duree_run_sec", "tokens_input", "tokens_output", "tokens_total",
    "nb_appels_llm",
    "prix_input_per_1m_usd", "prix_output_per_1m_usd",
    "cout_input_usd", "cout_output_usd", "cout_total_usd", "cout_total_eur",
    "tache_la_plus_couteuse", "nb_taches", "statut"
]


class RunLogger:
    def __init__(self, crew_name: str, model: str):
        self.crew_name  = crew_name
        self.model      = model
        self.start_time = time.time()
        self.start_dt   = datetime.now()
        self.tokens_in  = 0
        self.tokens_out = 0
        self.nb_appels  = 0
        self.nb_taches  = 0
        self.task_costs = {}  # task_name -> cout_usd
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    def add_usage(self, task_name: str, tokens_in: int, tokens_out: int):
        self.tokens_in  += tokens_in
        self.tokens_out += tokens_out
        self.nb_appels  += 1
        pricing          = PRICING.get(self.model, {"input": 0, "output": 0})
        cost             = (tokens_in * pricing["input"] + tokens_out * pricing["output"]) / 1_000_000
        self.task_costs[task_name] = self.task_costs.get(task_name, 0) + cost

    def save(self, statut: str = "success"):
        duree    = round(time.time() - self.start_time, 1)
        pricing  = PRICING.get(self.model, {"input": 0, "output": 0})
        cout_in  = round(self.tokens_in  * pricing["input"]  / 1_000_000, 6)
        cout_out = round(self.tokens_out * pricing["output"] / 1_000_000, 6)
        cout_usd = round(cout_in + cout_out, 6)
        cout_eur = round(cout_usd / EUR_USD, 6)

        top_task = max(self.task_costs, key=self.task_costs.get) if self.task_costs else ""

        row = {
            "date":                  self.start_dt.strftime("%Y-%m-%d"),
            "heure":                 self.start_dt.strftime("%H:%M:%S"),
            "crew":                  self.crew_name,
            "modele":                self.model,
            "duree_run_sec":         duree,
            "tokens_input":          self.tokens_in,
            "tokens_output":         self.tokens_out,
            "tokens_total":          self.tokens_in + self.tokens_out,
            "nb_appels_llm":         self.nb_appels,
            "prix_input_per_1m_usd": pricing["input"],
            "prix_output_per_1m_usd":pricing["output"],
            "cout_input_usd":        cout_in,
            "cout_output_usd":       cout_out,
            "cout_total_usd":        cout_usd,
            "cout_total_eur":        cout_eur,
            "tache_la_plus_couteuse":top_task,
            "nb_taches":             self.nb_taches,
            "statut":                statut
        }

        write_header = not LOG_PATH.exists()
        with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            if write_header:
                writer.writeheader()
            writer.writerow(row)

        print(f"\n📊 Run logged — {cout_usd:.6f} USD ({cout_eur:.6f} EUR) — {duree}s")
        return row
