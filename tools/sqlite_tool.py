# tools/sqlite_tool.py
import sqlite3
import json
import os
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Any
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "db/pipeline.db")


def get_connection():
	conn = sqlite3.connect(DB_PATH)
	conn.row_factory = sqlite3.Row
	return conn


def init_db():
	conn = get_connection()
	cursor = conn.cursor()

	cursor.executescript("""
		CREATE TABLE IF NOT EXISTS leads (
			id          INTEGER PRIMARY KEY AUTOINCREMENT,
			nom         TEXT,
			email       TEXT UNIQUE,
			secteur     TEXT,
			url_site    TEXT,
			score_pagespeed INTEGER,
			source      TEXT,
			statut      TEXT DEFAULT 'nouveau',
			created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
			updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
		);

		CREATE TABLE IF NOT EXISTS commandes (
			id              INTEGER PRIMARY KEY AUTOINCREMENT,
			lead_id         INTEGER REFERENCES leads(id),
			offre           TEXT,
			montant_ht      REAL,
			statut          TEXT DEFAULT 'devis_envoye',
			brief_json      TEXT,
			url_preview     TEXT,
			zip_path        TEXT,
			pdf_path        TEXT,
			stripe_link     TEXT,
			zoho_invoice_id TEXT,
			suivi_envoye    INTEGER DEFAULT 0,
			created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
			updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
		);

		CREATE TABLE IF NOT EXISTS pl_historique (
			id          INTEGER PRIMARY KEY AUTOINCREMENT,
			date        TEXT,
			ca_jour     REAL,
			ca_mois     REAL,
			marge_nette REAL,
			nb_ventes   INTEGER,
			rapport_txt TEXT,
			created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
		);

		CREATE TABLE IF NOT EXISTS suivis (
			id          INTEGER PRIMARY KEY AUTOINCREMENT,
			commande_id INTEGER REFERENCES commandes(id),
			type        TEXT,
			statut      TEXT DEFAULT 'planifie',
			date_prevue TEXT,
			created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
		);
	""")

	conn.commit()
	conn.close()


class SQLiteInput(BaseModel):
	operation: str = Field(
		description=(
			"Opération à effectuer : "
			"'insert_lead', 'update_lead_statut', 'get_leads_by_statut', "
			"'insert_commande', 'update_commande', 'get_commande', "
			"'insert_pl', 'get_pl_historique', "
			"'insert_suivi', 'get_suivis_dus', 'raw_select'"
		)
	)
	params: dict = Field(
		default={},
		description="Paramètres de l'opération sous forme de dictionnaire"
	)


class SQLiteTool(BaseTool):
	name: str = "SQLite Pipeline"
	description: str = (
		"Outil de gestion de la base de données pipeline. "
		"Permet de lire et écrire les leads, commandes, "
		"historique P&L et suivis."
	)
	args_schema: type[BaseModel] = SQLiteInput

	def _run(self, operation: str, params: dict = {}) -> str:
		init_db()
		conn = get_connection()
		cursor = conn.cursor()

		try:
			result = self._execute(cursor, operation, params)
			conn.commit()
			return json.dumps(result, ensure_ascii=False, default=str)
		except Exception as e:
			conn.rollback()
			return json.dumps({"error": str(e)})
		finally:
			conn.close()

	def _execute(self, cursor, operation: str, params: dict) -> Any:

		if operation == "insert_lead":
			cursor.execute("""
				INSERT OR IGNORE INTO leads
				(nom, email, secteur, url_site, score_pagespeed, source, statut)
				VALUES (:nom, :email, :secteur, :url_site, :score_pagespeed, :source, 'nouveau')
			""", params)
			return {"inserted": cursor.rowcount, "id": cursor.lastrowid}

		elif operation == "update_lead_statut":
			cursor.execute("""
				UPDATE leads SET statut = :statut, updated_at = CURRENT_TIMESTAMP
				WHERE email = :email
			""", params)
			return {"updated": cursor.rowcount}

		elif operation == "get_leads_by_statut":
			cursor.execute(
				"SELECT * FROM leads WHERE statut = :statut ORDER BY created_at DESC",
				params
			)
			return [dict(row) for row in cursor.fetchall()]

		elif operation == "insert_commande":
			cursor.execute("""
				INSERT INTO commandes
				(lead_id, offre, montant_ht, statut, brief_json, stripe_link, zoho_invoice_id)
				VALUES (:lead_id, :offre, :montant_ht, :statut, :brief_json, :stripe_link, :zoho_invoice_id)
			""", params)
			return {"inserted": cursor.rowcount, "id": cursor.lastrowid}

		elif operation == "update_commande":
			fields = ", ".join(
				f"{k} = :{k}" for k in params if k != "id"
			)
			cursor.execute(
				f"UPDATE commandes SET {fields}, updated_at = CURRENT_TIMESTAMP WHERE id = :id",
				params
			)
			return {"updated": cursor.rowcount}

		elif operation == "get_commande":
			cursor.execute(
				"SELECT * FROM commandes WHERE id = :id",
				params
			)
			row = cursor.fetchone()
			return dict(row) if row else {}

		elif operation == "insert_pl":
			cursor.execute("""
				INSERT INTO pl_historique
				(date, ca_jour, ca_mois, marge_nette, nb_ventes, rapport_txt)
				VALUES (:date, :ca_jour, :ca_mois, :marge_nette, :nb_ventes, :rapport_txt)
			""", params)
			return {"inserted": cursor.rowcount}

		elif operation == "get_pl_historique":
			cursor.execute(
				"SELECT * FROM pl_historique ORDER BY date DESC LIMIT :limit",
				{"limit": params.get("limit", 30)}
			)
			return [dict(row) for row in cursor.fetchall()]

		elif operation == "insert_suivi":
			cursor.execute("""
				INSERT INTO suivis (commande_id, type, statut, date_prevue)
				VALUES (:commande_id, :type, 'planifie', :date_prevue)
			""", params)
			return {"inserted": cursor.rowcount}

		elif operation == "get_suivis_dus":
			cursor.execute("""
				SELECT s.*, c.lead_id, c.offre FROM suivis s
				JOIN commandes c ON s.commande_id = c.id
				WHERE s.statut = 'planifie'
				AND s.date_prevue <= date('now')
				AND s.type = :type
			""", params)
			return [dict(row) for row in cursor.fetchall()]

		elif operation == "raw_select":
			cursor.execute(params.get("query", "SELECT 1"))
			return [dict(row) for row in cursor.fetchall()]

		else:
			return {"error": f"Opération inconnue : {operation}"}