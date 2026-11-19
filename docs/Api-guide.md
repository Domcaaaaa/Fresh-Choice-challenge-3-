# FreshChoice API: how to use it

This guide explains what the API already does, what still has to be built,
and how each team member uses it to build their part.

The exact request and response format of every endpoint is in
[`API.md`](API.md). This guide explains how to *work* with them.

---

## 1. What is done, and what isn't

**Done**
- A Flask server that runs on your laptop.
- **Every endpoint** the project needs exists and can be called.
- A database with all tables (`backend/models.py`) and demo data (`backend/seed.py`):
  3 stores, 10 products, stock per store, 2 users, purchase history and FAQ entries.
- Shared rules: the JSON format, the error format and the folder per person.

**Not done (this is your work)**
- The endpoints are **stubs**: they don't use the database yet and always return
  the same **example data**. `/api/products`, for example, always returns one
  example product, and `/api/chat` always returns "This is an example reply".
- Each back-end developer replaces the example data with real logic.
- The web app (`/staff/`) is an empty starter.

Because the stubs already return data in the final format, **everyone can start
at the same time**. The front end builds screens on the example data, and as each
endpoint gets finished, real data appears without any changes to the front end.

---

## 2. Start the server

First time only:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py                   # creates the database with demo data
```

Every time:

```bash
cd backend
source .venv/bin/activate
python app.py
```

Keep this Terminal window open. The server restarts by itself when you save a
Python file. Errors in Python code appear **in this Terminal**, not in the browser.

Check that it runs: http://127.0.0.1:5001/api/health should show `{"status": "ok"}`.

> **Mac users:** use `127.0.0.1`, not `localhost`, and port **5001**.
> Port 5000 is taken by macOS AirPlay and gives blank pages.

---

## 3. The basics

- Every URL starts with `http://127.0.0.1:5001/api`
- Data goes in and comes out as **JSON**.
- **GET** reads data. **POST**, **PUT** and **PATCH** send data.
- Errors always look like `{"error": "message"}`, with a status code:

| Code | Meaning |
|---|---|
| 200 / 201 | OK / created |
| 400 | Wrong or missing input |
| 404 | Not found |
| 409 | Not possible right now (e.g. not enough stock) |

---

## 4. What the API lets you do

### Inventory (`backend/inventory/routes.py`)

| Endpoint | What it allows | Used by |
|---|---|---|
| `GET /locations` | List the 3 stores, with opening hours | Web app (both parts), chatbot |
| `GET /products` | List all products (filter: `?category=Fruit`) | Web app (both parts) |
| `GET /products/{id}` | Details of one product | Web app (both parts) |
| `GET /stock?location=1` | Stock levels for one store | Web app (staff) |
| `POST /stock/delivery` | Register a delivery (stock goes up) | Web app (staff) |
| `POST /stock/sale` | Register a sale (stock goes down; with a loyalty card it's saved as purchase history) | Web app (staff) / checkout |
| `GET /stock/alerts?location=1` | Low stock and products expiring within 2 days | Web app (staff) (dashboard) |

### Customer service chatbot (`backend/chatbot/routes.py`)

| Endpoint | What it allows | Used by |
|---|---|---|
| `POST /chat` | Send a customer's message, get the bot's reply | Web app (customer) |
| `GET /chat/history?customer=2` | Show a customer's earlier conversation | Web app (customer) |
| `GET /faq` | List the questions and answers the bot knows | Web app (both parts) |
| `GET /tickets?status=open` | Questions the bot handed over to staff | Web app (staff) |
| `PATCH /tickets/{id}` | Set a ticket to `in_progress` or `closed` | Web app (staff) |

### Shopping assistant (`backend/assistant/routes.py`)

| Endpoint | What it allows | Used by |
|---|---|---|
| `GET /recommendations?customer=2&location=1` | Personal product suggestions | Web app (customer) |
| `GET /products/{id}/location?location=1` | Where a product is (aisle, shelf) and whether it's in stock | Web app (customer) |
| `GET /customers/{id}/preferences` | A customer's diet and allergies | Web app (customer) |
| `PUT /customers/{id}/preferences` | Save diet and allergies | Web app (customer) |

The request bodies and example responses for all of these are in `docs/API.md`.

---

## 5. How to call the API

**In the browser (GET only).** Paste a URL, for example
http://127.0.0.1:5001/api/products. This is the quickest check.

**Thunder Client** (VS Code extension) **or Postman** (needed for POST, PUT, PATCH):
choose the method, enter the URL, put the JSON from `docs/API.md` in the body, click Send.

**curl in Terminal:**

```bash
curl -X POST http://127.0.0.1:5001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Is oat drink in stock?", "customer_id": 2, "location_id": 1}'
```

**From the front end:** see section 6.

---

## 6. Front-end developer: building the web app

Everything is **one web app** in `frontend/staff-web/`, opened at
http://127.0.0.1:5001/staff/. It has two parts, each with its **own login page**:

| Part | Login | Screens |
|---|---|---|
| Customer | Customer login page (customer accounts only) | Assistant and chatbot |
| Staff | Staff login page (staff accounts only) | Inventory dashboard, support tickets |

Both login pages use `POST /api/login`. It returns the account's `role`
(`customer` or `staff`); each login page only lets in its own role and refuses the
other one. Use the logged-in customer's `id` as `customer_id` in the other calls.

`app.js` already contains an `api()` helper. Use it for every call:

```js
// GET: show all products
const products = await api("/products");
document.body.innerHTML = products.map(p => `<div>${p.name} – € ${p.price}</div>`).join("");

// POST: send a chat message
const res = await api("/chat", {
  method: "POST",
  body: JSON.stringify({ message: "When do you open?", customer_id: 2, location_id: 1 }),
});
console.log(res.reply);
```

Tips:
- **Never talk to the database directly.** Only use the API.
- You'll see example data until the back end is finished. That's expected:
  build the screens now, and real data appears automatically later.
- Use customer `2` (Anna) for testing until login exists.
- Customers may use a phone: check the customer part at phone size with Chrome DevTools (F12, then the phone icon).
- If something doesn't load, check the browser console (right-click, then Inspect, then the Console tab).

---

## 7. Back-end developers: building your endpoints

Each of you owns **one file** and only works in that file:

| Part | File | Your tables (in `backend/models.py`) |
|---|---|---|
| Inventory | `backend/inventory/routes.py` | Location, Product, Stock, Purchase |
| Chatbot | `backend/chatbot/routes.py` | Customer, Faq, ChatMessage, SupportTicket |
| Assistant | `backend/assistant/routes.py` | Preference (you read Product, Stock, Purchase) |

Every endpoint has a `# TODO` comment saying what it should do. Your job is to
replace the example data with real data from the database.

**Example.** The stub:

```python
@bp.get("/products")
def list_products():
    # TODO: return all products, filtered by ?category= if given
    return jsonify([EXAMPLE_PRODUCT])
```

The finished version:

```python
from models import Product

@bp.get("/products")
def list_products():
    query = Product.query
    category = request.args.get("category")
    if category:
        query = query.filter_by(category=category)
    return jsonify([p.to_dict() for p in query.all()])
```

Useful patterns:

```python
from extensions import db
from errors import error
from models import Product, Stock

product = db.session.get(Product, product_id)          # one row by id
if product is None:
    return error("Product not found", 404)              # standard error response

rows = Stock.query.filter_by(location_id=1).all()       # several rows

db.session.add(new_row)                                 # save a new row
db.session.commit()
```

Every model has a `to_dict()` method that turns a row into the JSON format from `docs/API.md`.

**Rules**
1. **Keep the JSON exactly as in `docs/API.md`.** The front end depends on it.
   If you need to change it, update `docs/API.md` first and tell the group.
2. **Test each endpoint yourself** (browser or Thunder Client) before telling the
   front-end developer it's ready.
3. **Don't change other people's files or tables.** Need something from another
   part? Ask its owner.
4. **Use the demo data.** Run `python seed.py` to reset the database whenever
   it gets messy. This deletes everything you added and restores the demo data.

**Where to start**
- Inventory: `GET /products`, `GET /stock`, `GET /locations`
- Chatbot: `POST /chat`
- Assistant: `GET /recommendations`

---

## 8. Git routine

```bash
git pull                          # get everyone's latest work
git checkout -b <your-part>       # first time only, e.g. inventory / chatbot / assistant / frontend
git checkout <your-part>          # after that
# ... work ...
git add -A
git commit -m "Short description of what you did"
git push
```

Merge into `main` only code that runs. Run `git pull` before every push.

---

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| Blank page in the browser | Use `http://127.0.0.1:5001`, not port 5000 |
| `/staff/` is blank | Expected: the front end isn't built yet |
| `ModuleNotFoundError: flask` | Activate the virtual environment: `source .venv/bin/activate` |
| `no such table` or old data | Run `python seed.py` |
| Error 500 | Look at the Terminal running `app.py` for the Python error |
| `git push` rejected | Run `git pull --no-rebase --no-edit`, then push again |
