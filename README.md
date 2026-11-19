# FreshChoice: Challenge 3

Prototype IT solution for supermarket FreshChoice covering three challenges:
**inventory management**, **customer service (AI chatbot)** and a
**virtual shopping assistant**. All parts share one Flask back end and one database.

**This is a skeleton.** Every API endpoint exists but returns example data
(see [`docs/API.md`](docs/API.md)). Each back-end developer replaces the examples
in their own `routes.py` with real logic; the front-end developer can build
screens against the endpoints right away.

```
Web app
  customer login ─► customer part (assistant + chatbot)     ──┐
  staff login    ─► staff part (inventory, support tickets) ──┴──►  Flask API  ──►  SQLite database
```

How the parts connect:
- **Inventory** owns products, stores and stock, and registers sales (loyalty purchase history).
- **Chatbot** answers customer questions using that live data (stock, allergens, opening hours) and an FAQ, and hands over to staff with a support ticket when it can't help.
- **Assistant** recommends products from purchase history and dietary preferences, and shows where they are in the store.

## Getting started

```bash
cd backend
python3 -m venv .venv
# macOS/Linux:  source .venv/bin/activate
# Windows:      .venv\Scripts\activate
pip install -r requirements.txt
python seed.py      # creates freshchoice.db with demo data
python app.py       # starts the server
```

Then open (use `127.0.0.1`, not `localhost`, on a Mac):
- Health check: http://127.0.0.1:5001/api/health
- Any endpoint, e.g. http://127.0.0.1:5001/api/products
- Web app (empty starter): http://127.0.0.1:5001/staff/

Everything (customer and staff) is one web app. Customers and staff each get
their **own login page**. Demo logins: customer `anna@example.test` / `anna123`,
staff `staff@freshchoice.test` / `staff123`.

## Structure and ownership

| Path | Owner |
|---|---|
| `backend/inventory/` | Inventory developer |
| `backend/chatbot/` | Customer service developer |
| `backend/assistant/` | Shopping assistant developer |
| `frontend/staff-web/` (the web app) | Front-end developer |
| `backend/app.py`, `models.py`, `seed.py`, `docs/API.md` | Shared: discuss changes first |

## Team rules

1. **API first.** Every endpoint is described in [`docs/API.md`](docs/API.md). Update it before changing an endpoint.
2. **Front end only talks to the API**, never to the database.
3. **Only a table's owner changes its structure** (see comments in `models.py`).
4. **One branch per person** (e.g. `inventory`, `chatbot`, `assistant`, `frontend`). Merge into `main` only code that runs.
5. **Same demo data for everyone:** run `python seed.py` after pulling changes to `models.py` or `seed.py`.
6. **Naming:** English, snake_case in JSON and database, every endpoint starts with `/api/`.
7. **Errors:** `{"error": "message"}` with a proper status code.
8. **No secrets in Git:** API keys (e.g. for the AI chatbot) go in a `.env` file, which is ignored.

## Planning (6 weeks)

| Week | Phase | Goal |
|---|---|---|
| 1 | Analysis | Understand FreshChoice's problems, requirements per part, skeleton running for everyone |
| 2 | Advice and design | Advice report, final database schema and API contract, wireframes |
| 3 | Implementation | Core features per part; integration session at the end of the week |
| 4 | Implementation | Remaining must-haves, AI upgrade of the chatbot; integration session |
| 5 | Integration and testing | Connect everything, test with demo scenarios, fix bugs |
| 6 | Finish | Polish, documentation, prepare and rehearse the demo |

## Prototype vs production

This is a prototype that runs locally. A real rollout would host the back end,
switch to PostgreSQL (only `SQLALCHEMY_DATABASE_URI` in `config.py` changes),
add proper authentication, and host the web app.
