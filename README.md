# FreshChoice: Challenge 3

Prototype IT solution for supermarket FreshChoice covering three challenges:
**inventory management**, **customer service (click & collect)** and a
**virtual shopping assistant**. All parts share one Flask back end and one database.

```
Staff web app (inventory)   ──┐
                              ├──►  Flask API  ──►  SQLite database
Customer app (PWA)          ──┘
```

## Getting started

```bash
cd backend
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python seed.py      # creates freshchoice.db with demo data
python app.py       # starts the server
```

Then open:
- Staff web app: http://localhost:5000/staff/
- Customer app: http://localhost:5000/app/ (in Chrome, press F12 and use the phone icon for mobile view)
- Health check: http://localhost:5000/api/health

Demo logins (once login is built): `staff@freshchoice.test` / `staff123`, `anna@example.test` / `anna123`.

## Structure and ownership

| Path | Owner |
|---|---|
| `backend/inventory/` | Inventory developer |
| `backend/orders/` | Customer service developer |
| `backend/assistant/` | Shopping assistant developer |
| `frontend/staff-web/`, `frontend/customer-app/` | Front-end developer |
| `backend/app.py`, `models.py`, `seed.py`, `docs/API.md` | Shared: discuss changes first |

## Team rules

1. **API first.** Every endpoint is described in [`docs/API.md`](docs/API.md). Update it before changing an endpoint.
2. **Front end only talks to the API**, never to the database.
3. **Only a table's owner changes its structure** (see comments in `models.py`).
4. **One branch per person** (e.g. `inventory`, `orders`, `assistant`, `frontend`). Merge into `main` only code that runs.
5. **Same demo data for everyone:** run `python seed.py` after pulling changes to `models.py` or `seed.py`.
6. **Naming:** English, snake_case in JSON and database, every endpoint starts with `/api/`.
7. **Errors:** `{"error": "message"}` with a proper status code.

## Planning

- **Week 1:** schema, API contract, skeleton running for everyone
- **Weeks 2–3:** build features; integration session at the end of each week
- **Week 4:** connect everything, fix bugs, prepare the demo

## Prototype vs production

This is a prototype that runs locally. A real rollout would host the back end,
switch to PostgreSQL (only `SQLALCHEMY_DATABASE_URI` in `config.py` changes),
add proper authentication, and publish the customer app.
