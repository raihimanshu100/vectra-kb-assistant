# Vectra IT KB Assistant

`answer(question) -> {answer, citations, abstained}`, answered only from the IT knowledge base.

Approach, guardrails, test results and limits: [docs/SUBMISSION.md](docs/SUBMISSION.md).

    kb/                articles (source of truth)
    backend/app/       config, clients, ingest, masking, answer
    backend/prompts/   system, user and fixed messages (JSON)
    backend/main.py    FastAPI: POST /api/answer
    frontend/          React chat UI
    api/index.py       Vercel entry point
    eval/              test cases and scoring script

## Run locally

Copy `.env.example` to `.env` and fill in the keys. Pinecone index: 1536 dimensions, cosine.

    python3 -m venv backend/venv && backend/venv/bin/pip install -r requirements.txt
    (cd backend && venv/bin/python -m app.ingest)      # load the KB
    (cd backend && venv/bin/python main.py)           # API on :8010
    (cd frontend && npm install && npm run dev)            # UI on :5180
    backend/venv/bin/python eval/run_eval.py                      # tests

## Deploy (Vercel)

`OPENAI_API_KEY`, `PINECONE_API_KEY` and `PINECONE_INDEX` in the Vercel project's Environment Variables.
Keys are never committed.
