# SHL Conversational Assessment Recommender

FastAPI service for the SHL AI Intern take-home assignment.

## Live Deployment

- Base URL: https://shl-ai-owqs.onrender.com
- Health check: https://shl-ai-owqs.onrender.com/health
- API docs: https://shl-ai-owqs.onrender.com/docs


## API

- `GET /health` returns `{"status": "ok"}`.
- `POST /chat` accepts stateless conversation history:

```json
{
  "messages": [
    {"role": "user", "content": "Hiring a senior Java engineer"}
  ]
}
```

and returns:

```json
{
  "reply": "...",
  "recommendations": [
    {"name": "...", "url": "https://www.shl.com/...", "test_type": "K"}
  ],
  "end_of_conversation": false
}
```

## Run Locally

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/docs`.

## Design

The service is deterministic and stateless. It loads the SHL Individual Test Solutions catalog from `data/shl_product_catalog.json`, normalizes names, infers SHL test-type codes from catalog keys, and only returns catalog URLs.

The recommender combines:

- scenario rules derived from the public conversation traces,
- conversation-wide constraint extraction for refinements like "drop REST" or "add AWS",
- refusal rules for off-topic, legal, and prompt-injection requests,
- a lexical catalog fallback for unseen role descriptions.

This keeps latency low for the evaluator's 30-second limit and avoids hallucinated products.
