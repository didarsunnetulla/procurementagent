# Procurement Agent — AI

**An AI platform to search, analyze and compare public procurement in the Republic of Kazakhstan.**

> Public procurement data is complex and large: it is hard to find the right tenders and understand contracts by hand. Procurement Agent lets businesses, researchers and citizens ask questions in natural language and get answers based on open data from the [goszakup.gov.kz](https://goszakup.gov.kz) portal.

---

## Features

| Feature | Description |
|---|---|
| 🔍 **Tender search** | By keywords, region, category (goods / works / services), procurement method, amount, dates, customer BIN |
| 📄 **Contracts** | Search for signed contracts, contract card, supplier and customer |
| ⚖️ **Comparison** | Compare several contracts: amounts, savings against the planned price, price spread |
| 📊 **Analytics** | Breakdown by region and category, top customers and suppliers, budget savings, market concentration index (HHI), share of single-source purchases |
| 🚩 **Risk flags** | Transparent indicators for review: single-source purchase, no savings, terminated contract. In the contract card, each flag has an explanation. The AI agent finds such contracts on request with the `find_risk_flags` tool. Flags are not proof of a violation. |
| 🤖 **AI agent** | Chat in Russian, Kazakh or English. The agent chooses the tools it needs (search, analytics, comparison) and explains the result |

## How it works

```
User ──► Web interface / REST API (FastAPI)
                        │
                        ▼
         AI agent (Groq / Gemini / Claude, tool use)
                        │  calls tools
     ┌──────────────────┼───────────────────┐
     ▼                  ▼                   ▼
 search_tenders   analytics_summary   find_risk_flags ...
     │                  │                   │
     └──────────► Data layer (DataSource) ◄─┘
                   │                    │
           MockSource (demo)    GoszakupSource
                                (ows.goszakup.gov.kz/v3/graphql)
```

More details: [docs/architecture.md](docs/architecture.md).

## Quick start

You need Python 3.11 or newer.

```bash
git clone https://github.com/didarsunnetulla/procurementagent.git
cd procurementagent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open http://localhost:8000. API documentation: http://localhost:8000/docs

By default the app works on **demo data** (`data/sample_data.json`): 120 tenders and 50 contracts. All organizations and BINs in it are fictional. No keys are needed to run it.

### Connecting AI

The agent works with one of three models. Add one of these keys to `.env`:

```
# Groq: free, no card needed. Key from https://console.groq.com (starts with "gsk_")
GROQ_API_KEY=gsk_...
OPENAI_MODEL=openai/gpt-oss-120b

# Google Gemini: key from https://aistudio.google.com (starts with "AQ." or "AIza")
GEMINI_API_KEY=AQ....
GEMINI_MODEL=gemini-flash-latest

# or Anthropic Claude: key from https://console.anthropic.com
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-5-5
```

If several keys are set, the order is: Groq, then Gemini, then Claude. You can choose one with `LLM_PROVIDER=openai|gemini|anthropic`. The `openai` mode works with any OpenAI-compatible API (Groq, OpenRouter, OpenAI): set the address in `OPENAI_BASE_URL`.

Without a key, the agent works in basic mode: it finds the region, category and amount with simple rules.

### Connecting real goszakup.gov.kz data

1. Get an access token for the Unified Services (OWS) of the procurement portal. The steps are described on goszakup.gov.kz.
2. In `.env`:
   ```
   DATA_SOURCE=goszakup
   GOSZAKUP_TOKEN=your_token
   ```
3. Check the field names in `app/goszakup/queries.py` against the current schema at https://ows.goszakup.gov.kz/help. If the API changes, only `queries.py` and `client.py` need edits.

### Docker

```bash
docker compose up --build
```

## REST API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/tenders?q=&region=&category=&min_amount=&date_from=` | Tender search |
| GET | `/api/tenders/{id}` | Tender card |
| GET | `/api/contracts?q=&supplier_bin=&customer_bin=` | Contract search |
| GET | `/api/contracts/{id}` | Contract card: savings, risk flags with explanations, tender, link to the source |
| GET | `/api/compare?ids=5004,5010` | Contract comparison |
| GET | `/api/analytics?region=&category=` | Summary analytics |
| POST | `/api/agent/chat` | Chat with the AI agent `{"message": "...", "history": []}` |

Example:

```bash
curl -X POST localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Which road repair contracts are over 100 million? Who are the main suppliers?"}'
```

## Project structure

```
procurementagent/
├── app/
│   ├── main.py              # FastAPI: REST API and the web interface
│   ├── config.py            # settings from .env
│   ├── models.py            # shared Tender / Contract models
│   ├── goszakup/
│   │   ├── base.py          # data source interface
│   │   ├── client.py        # goszakup.gov.kz OWS API client (GraphQL)
│   │   ├── queries.py       # GraphQL queries
│   │   └── mock.py          # demo source
│   ├── services/
│   │   ├── analytics.py     # summaries, HHI, savings, risk flags
│   │   └── compare.py       # contract comparison
│   └── agent/
│       ├── agent.py         # AI agent loop and basic mode
│       └── tools.py         # agent tools
├── web/index.html           # web interface
├── data/sample_data.json    # demo data (fictional)
├── scripts/generate_sample_data.py
├── eval/                    # AI evaluation: cases, script, results
├── agent-logs/              # sessions with the agent
├── tests/
└── docs/architecture.md
```

## AI evaluation

23 test questions (`eval/cases.json`): search, analytics, comparison and risk flags in Russian, English and Kazakh. The gold answers are computed by code from the demo data. For each question we check:

- **tool** — the agent called the right tool;
- **args** — it passed the right filters (region, category, amount, BIN);
- **answer** — the answer has the correct facts (record numbers, counts, savings);
- **faithful** — the answer has no made-up tender or contract numbers.

```bash
python eval/run_eval.py --mode fallback   # rule-based basic mode (baseline)
python eval/run_eval.py --mode llm        # AI agent, needs GROQ_API_KEY, GEMINI_API_KEY or ANTHROPIC_API_KEY
```

You can also run the evaluation on GitHub, without installing anything. Add the secret `GROQ_API_KEY` (or `GEMINI_API_KEY`) in Settings → Secrets and variables → Actions, then open Actions → "LLM evaluation" → Run workflow. The results are saved to `eval/results/`.

| Mode (23 questions) | Pass rate | Tool | Args | Answer | Faithful | ru | en | kk |
|---|---|---|---|---|---|---|---|---|
| Basic (rules) | 39.1% | 73.9% | 47.8% | 52.2% | 52.2% | 56.2% | 0% | 0% |
| **AI agent (Groq, gpt-oss-120b)** | **95.7%** | 95.7% | 95.7% | 100% | 100% | 100% | 75% | 100% |

The AI agent gave correct facts in all 23 answers and never made up a tender or contract number. It failed one case: in c02 (English, compare two contracts) it named both contracts but did not call the `compare_contracts` tool. The basic mode cannot handle English, Kazakh or contract comparison. The set is small (23 questions), and two fixes to the evaluation system itself were made after the first run; both are described in [DECISIONS.md](DECISIONS.md) (E9, E10). The original first-run results are kept in `eval/results/archive/`.

Detailed results and model answers are in `eval/results/`. To rescore saved answers without calling the model: `python eval/run_eval.py --rescore llm`.

## Tests

```bash
pytest -q
```

## Development process with the agent

| File | Content |
|---|---|
| [PLAN.md](PLAN.md) | Plan and task split |
| [AGENTS.md](AGENTS.md) | Instructions for the AI agent |
| [DECISIONS.md](DECISIONS.md) | Decisions and agent mistakes |
| [agent-logs/](agent-logs/) | Key sessions with the agent |
| [REFLECTION.md](REFLECTION.md) | Team reflection |

## Third-party components

- [FastAPI](https://fastapi.tiangolo.com), [Uvicorn](https://www.uvicorn.org), [Pydantic](https://docs.pydantic.dev), [httpx](https://www.python-httpx.org): web server and HTTP;
- [OpenAI Python SDK](https://github.com/openai/openai-python): client for OpenAI-compatible APIs (by default [Groq](https://groq.com), model gpt-oss-120b);
- [Google GenAI SDK](https://github.com/googleapis/python-genai): Gemini model;
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python): Claude model, another option;
- [pytest](https://pytest.org): tests;
- Unified Services (OWS API) of [goszakup.gov.kz](https://goszakup.gov.kz): source of real data.

## Roadmap

- [ ] Caching and a local database (PostgreSQL) for fast queries over history
- [ ] Semantic search over lot descriptions (embeddings)
- [ ] Procurement plans and the register of unreliable suppliers
- [ ] Notifications about new tenders by subscription (Telegram, email)
- [ ] Interface in Kazakh
- [ ] Integration with other platforms (zakup.sk.kz, fms.ecc.kz)

## Limitations

- Risk flags are a reason to check, not a conclusion about a violation.
- AI answers should be checked against the original source on goszakup.gov.kz.

## License

MIT. See [LICENSE](LICENSE).
