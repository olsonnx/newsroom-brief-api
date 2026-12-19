# Newsroom Brief API

Production-style **FastAPI** service that analyzes raw Polish press releases and official municipal/government announcements using **Google Gemini Structured Outputs (`google-genai` + Pydantic v2)**, stores results in **SQLite**, and verifies factual reliability with an automated **AI Evaluation Suite** (including anti-hallucination number grounding and prompt-injection defense).

## Architecture

```text
POST /analyze (X-API-Key)
  └── Pydantic Input Validation (AnalyzeRequest: min 50 chars)
        └── Gemini API (gemini-3.5-flash-lite, response_schema=BriefAnalysis, temp=0.2)
              ├── Upstream Error → HTTP 502 Bad Gateway
              └── Valid JSON     → SQLite (briefs.db) → HTTP 200 (AnalyzeResponse)

GET /briefs  → Filtered list of saved analyses (SQL)
GET /stats   → Aggregated metrics: count, avg latency, avg priority, breakdown by category (SQL)
GET /health  → Health check
```

## Highlights

- **Strict Structured Outputs:** Pydantic v2 enforces `headline`, `radio_lead`, closed `category` enum, `priority` (1–5), `key_facts`, `extracted_numbers`, and `missing_info_or_pr_flags`.
- **Anti-Hallucination & Security Evals (`evals/`):** Automated harness runs 10 Polish newsroom test cases (including PR fluff and a prompt-injection attack), checking category/priority accuracy and verifying via regex that every extracted number actually appears in the source text. See [`evals/report.md`](./evals/report.md).
- **SQLite Analytics + Unit Tests:** Parameterized SQL queries (`?` placeholders) + fast mocked `pytest` suite covering auth (`403`), validation (`422`), and end-to-end DB persistence (`200`).

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # add GEMINI_API_KEY and API_KEY

uvicorn app.main:app --reload
# Swagger UI: http://127.0.0.1:8000/docs
```

## Run Tests & AI Evals

```bash
pytest -v
python -m evals.run_evals
```

---

**Aleksander Ruszkowski** — [ruszkowski.dev](https://ruszkowski.dev) · [LinkedIn](https://www.linkedin.com/in/aleksander-ruszkowski/) · [GitHub](https://github.com/olsonnx)
