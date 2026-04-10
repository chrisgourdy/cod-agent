# cod-agent

Multi-crew AI agent system for a web agency — built with CrewAI, deployed in production.

Four autonomous crews handle the full business pipeline: lead sourcing, inbound qualification, content production, and financial reporting. Each crew runs independently via CLI, logs its LLM usage and cost to CSV, and persists state to SQLite.

---

## Architecture

```
cod-agent/
├── main.py                  # CLI entrypoint — dispatches to crew by name
├── crews/                   # One file per crew
│   ├── prospection_crew.py  # Lead sourcing (Google Maps, Pages Jaunes)
│   ├── inbound_crew.py      # Inbound qualification and follow-up
│   ├── production_crew.py   # Content and deliverable generation
│   └── pilotage_crew.py     # Daily P&L digest and pipeline reporting
├── config/                  # YAML agent/task definitions per crew
│   ├── prospection/
│   ├── inbound/
│   ├── production/
│   └── pilotage/
├── tools/                   # 12 custom CrewAI tools
├── utils/
│   ├── llm_factory.py       # Multi-LLM routing (Gemini / Claude)
│   └── run_logger.py        # Per-run cost and token tracking
└── db/                      # SQLite state (gitignored)
```

## Crews

**Prospection** — Identifies 20 French SMBs per week with weak digital presence (no site or PageSpeed < 50). Sources: Google Maps, Pages Jaunes. Validates emails, deduplicates against SQLite pipeline, writes qualified leads with status `nouveau`.

**Inbound** — Handles inbound lead qualification and cold email sequences. Reads leads from SQLite, generates personalized emails via Mailgun, updates statuses.

**Production** — Content and deliverable generation for client projects. Runs on `claude-sonnet` by default (quality-sensitive tasks).

**Pilotage** — Daily financial digest: Stripe revenue, pipeline conversion rates, margin alerts. Reads prior recommendations from SQLite history, formulates delta-aware actions, sends email digest.

## Tools (12)

| Tool | Integration |
|------|-------------|
| `google_maps_tool` | Business discovery and data extraction |
| `pagespeed_tool` | Google PageSpeed API — site scoring |
| `web_scraper_tool` | Generic scraping |
| `email_validator_tool` | Email validation before outreach |
| `mailgun_tool` | Transactional email send |
| `stripe_tool` | Revenue and invoice data |
| `zoho_invoice_tool` | Invoice management |
| `sqlite_tool` | Pipeline state read/write |
| `gotenberg_tool` | PDF generation from HTML |
| `netlify_tool` | Deploy triggers |
| `zip_tool` | Deliverable packaging |
| `dataforseo_tool` | SEO data retrieval |

## LLM Routing

Two model slots, env-driven:

- `LLM_DEFAULT` — Gemini 2.5 Flash (cost-optimized, used by Prospection / Inbound / Pilotage)
- `LLM_PRODUCTION` — Claude Sonnet (quality-sensitive, used by Production crew)

`llm_factory.py` handles provider detection and API key injection automatically. Switching models requires only an env variable change.

## Cost Tracking

Every run logs to `logs/runs.csv`:

```
date, crew, model, duration_sec, tokens_input, tokens_output,
cost_usd, cost_eur, most_expensive_task, status
```

Pricing table covers Gemini 2.0/2.5 Flash and Claude Sonnet/Opus. Designed to track LLM spend across crew types and identify cost outliers by task.

## Usage

```bash
# Run a crew
python main.py prospection
python main.py inbound
python main.py production '{"brief": "Landing page for client X"}'
python main.py pilotage

# Optional JSON payload — injected as CrewAI inputs
# date_today and recommandations_precedentes are auto-injected
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env  # fill in API keys
python main.py pilotage
```

Required env variables:

```
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
MAILGUN_API_KEY=
MAILGUN_DOMAIN=
STRIPE_API_KEY=
ZOHO_CLIENT_ID=
ZOHO_CLIENT_SECRET=
DATAFORSEO_LOGIN=
DATAFORSEO_PASSWORD=
DB_PATH=db/pipeline.db
LLM_DEFAULT=gemini/gemini-2.5-flash
LLM_PRODUCTION=claude-sonnet-4-5
EUR_USD_RATE=1.08
```

## Status

Production — running weekly for lead sourcing and daily for financial reporting. SQLite pipeline tracks 20 leads across prospection → qualification → delivery stages.