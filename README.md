# Site Search Chatbot

A website assistant that answers visitor questions by **querying your existing
database/API through OpenAI function calling** — no vector database, no
embeddings, no re-indexing. The model turns natural language into structured
queries; your backend runs them; only the matching rows enter the context
window. This is why it scales cleanly to 10k+ items and stays correct when your
data changes.

```
React (Vite)  ──POST /chat──►  FastAPI  ──function calling──►  OpenAI
   chat UI      SSE stream      agent loop   tool results       gpt-4o-mini
                                    │
                                    └── database.py  ◄── your real DB / API
```

## Run it

**1. Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then put your OPENAI_API_KEY in .env
uvicorn main:app --reload --port 8000
```

**2. Frontend** (new terminal)
```bash
cd frontend
npm install
npm run dev                 # opens http://localhost:5173
```

The Vite dev server proxies `/chat` and `/health` to the backend, so the
browser only ever talks to one origin. It works out of the box against a seeded
demo catalog.

## Connect your own data — the only file you edit

Open **`backend/database.py`**. Three functions are everything the bot can see:

| Function | Purpose |
|---|---|
| `search_items(query, category, max_price, in_stock_only)` | filtered, paginated search |
| `get_item(item_id)` | full detail for one record |
| `list_categories()` | distinct categories for guidance |

Swap their bodies to hit your real database (Postgres/Mongo/etc.) or call your
existing REST API with `httpx`. Keep the **argument names and return shapes**
the same — that's the contract the model relies on.

To expose more capabilities (e.g. order lookup, availability by location), add
an entry to `TOOLS` in **`backend/tools.py`** and a matching branch in
`dispatch()`. Write clear tool descriptions; the model picks tools based on
them.

## Efficiency knobs (`backend/.env`)

- `MAX_RESULTS_PER_QUERY` — caps rows per tool call. The main lever for keeping
  the context window (and cost) small regardless of table size. Default `8`.
- `MAX_TOOL_ROUNDS` — caps tool-calling rounds per turn so latency/cost are
  bounded. Default `5`.
- `OPENAI_MODEL` — `gpt-4o-mini` by default (fast, cheap, strong at tool
  calling). Bump to a larger model only if you need richer phrasing.

## Files

```
backend/
  main.py        FastAPI app + streaming /chat endpoint
  agent.py       OpenAI function-calling loop (SSE streaming)
  tools.py       tool schemas + dispatcher
  database.py    DATA ACCESS — replace with your DB/API
  config.py      env-driven settings
frontend/
  src/api.js              SSE streaming client
  src/components/Chat.jsx main chat state + UI
  src/components/Message.jsx  message bubble
  src/styles.css          styling
```

## Production notes

- Set `ALLOWED_ORIGINS` in `.env` to your real site origin(s).
- Put the OpenAI key only on the backend (it already lives server-side here —
  never ship it to the browser).
- Add auth/rate-limiting on `/chat` before exposing it publicly.
