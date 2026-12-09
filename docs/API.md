# FreshChoice API contract

All endpoints start with `/api`. Request and response bodies are JSON.
Errors always look like `{"error": "message"}` with a proper status code
(400 bad input, 404 not found, 409 conflict such as not enough stock).

Some endpoints still return example data. Login, FAQ retrieval, ticket listing
and ticket updates use the database.

**Rule:** change this file *before* changing an endpoint, and tell the group.

## Inventory (owner: inventory)

| Method | URL | Purpose |
|---|---|---|
| GET | `/locations` | All stores, with opening hours |
| GET | `/products?category=Fruit` | All products (category optional) |
| GET | `/products/{id}` | One product |
| GET | `/stock?location=1` | Stock for one location |
| POST | `/stock/delivery` | Register a delivery (stock goes up) |
| POST | `/stock/sale` | Register a sale (stock goes down; with `customer_id` it becomes loyalty purchase history) |
| GET | `/stock/alerts?location=1` | Low stock and products expiring within 2 days |

Example product:
```json
{"id": 1, "name": "Sourdough bread", "category": "Bakery", "price": 3.49,
 "allergens": ["gluten"], "dietary_tags": ["vegan", "vegetarian"], "aisle": "1", "shelf": "A"}
```

Example stock row:
```json
{"product_id": 1, "product_name": "Sourdough bread", "location_id": 1,
 "on_hand": 40, "min_level": 5, "expiry_date": "2026-11-06"}
```

`POST /stock/delivery` body:
```json
{"location_id": 1, "product_id": 3, "quantity": 20, "expiry_date": "2026-11-20"}
```

`POST /stock/sale` body (`customer_id` optional):
```json4981
{"location_id": 1, "product_id": 3, "quantity": 2, "customer_id": 2}
```

### Stock availability

GET /api/stock?location=1

Each stock row also includes:
- reserved: total quantity held by active reservations.
- available: non-expired batch quantities minus active reservations
  on those batches.

Physical stock remains in on_hand. Expired stock is excluded from
available. Undated stock is treated as sellable in this prototype.

A reservation that later expires still holds its allocated quantities
until cancelled or collected. Its expired batch contributes nothing
to available.

### Stock alerts

GET /api/stock/alerts?location=1

The location parameter is optional. Without it, alerts cover all stores.

The response contains:
- low_stock: stock records at or below their minimum level.
- expiring_soon: non-empty batches expiring today through two days ahead.
- expired: non-empty batches with an expiry date before today.

Undated batches are excluded from expiry alerts.

Each item in expiring_soon and expired contains:
batch_id, product_id, product_name, location_id,
remaining_quantity and expiry_date.

An invalid location parameter returns 400.
A location that does not exist returns 404.

### Register waste

POST /api/stock/waste

Removes stock from a selected batch and records the waste reason.
Updates the batch quantity and stock total together.

Request body:

```json
{
  "batch_id": 1,
  "quantity": 1,
  "reason": "Damaged packaging"
}
```

Required fields:
- batch_id: positive integer identifying the batch.
- quantity: positive integer.
- reason: text containing 1 to 300 characters after trimming spaces.

Success: 201 Created, returning the updated stock row.

Errors:
- 400: body is not a JSON object, an integer field is missing or invalid,
  or the reason is missing, blank or too long.
- 404: batch or associated stock record does not exist.
- 409: quantity exceeds the batch quantity, or the stock total
  does not match the sum of its batches.

Error format:

```json
{"error": "message"}
```

## Customer service chatbot (owner: customer service)

| Method | URL | Purpose |
|---|---|---|
| POST | `/login` | Verify credentials and return the account's role |
| POST | `/chat` | Send a message, get the bot's reply |
| GET | `/chat/history?customer=2` | A customer's conversation |
| GET | `/faq` | All FAQ entries the bot uses |
| GET | `/tickets?status=open` | Staff: questions the bot handed over |
| PATCH | `/tickets/{id}` | Staff: set status `open`, `in_progress` or `closed` |

### Check login details

`POST /api/login` accepts a JSON object with two required strings, `email` and
`password`. Email matching ignores case. Send JSON request bodies with the header `Content-Type: application/json`.

Example request using the seeded demo customer

```json
{"email": "anna@example.test", "password": "anna123"}
```

On success, the route returns `200 OK` with the account details. The role is
either `customer` or `staff`.

```json
{"id": 2, "name": "Anna de Vries", "email": "anna@example.test", "role": "customer"}
```

Missing or invalid fields return `400 Bad Request`. An unknown email or an
incorrect password returns `401 Unauthorized` with `{"error": "Invalid email or password"}`.
Successful login sets a signed session cookie. Send that cookie with subsequent
requests. Both ticket routes require staff access (401 if signed out, 403 for a
customer). Set `FRESHCHOICE_SECRET_KEY` to keep sessions valid across server
restarts and workers. Local development uses a temporary random key by default.

### List FAQs

`GET /api/faq` takes no parameters and returns `200 OK` with all saved FAQs.
Here is an example for a database containing one FAQ. An empty table returns `[]`.

```json
[
  {"id": 1, "keywords": ["refund", "return", "money back", "receipt"],
   "question": "Can I return a product?",
   "answer": "Yes. Bring the product and your receipt to any FreshChoice store within 14 days."}
]
```

### List support tickets

`GET /api/tickets` returns all saved tickets, newest first. If two tickets have
the same creation timestamp, the ticket with the higher ID appears first.
Add the optional `status` filter
to get an exact match, for example `GET /api/tickets?status=open`.
The response is `200 OK` with a list, or `[]` if nothing matches.

```json
[
  {"id": 1, "customer_id": null, "message": "I need help with a refund",
   "status": "open", "created_at": "2026-11-11T16:45:00"}
]
```

### Update a support ticket

`PATCH /api/tickets/{id}` takes the ticket's numeric ID in the URL and the
new status in the JSON body. Allowed values are `open`, `in_progress` and `closed`.
For example, send this body to `PATCH /api/tickets/1` to close ticket 1.

```json
{"status": "closed"}
```

On success, the route saves the change and returns the updated ticket with `200 OK`.

```json
{"id": 1, "customer_id": null, "message": "I need help with a refund",
 "status": "closed", "created_at": "2026-11-11T16:45:00"}
```

A missing or unsupported status returns `400 Bad Request` with `{"error": "Invalid status"}`.
A valid update for an unknown ticket ID returns `404 Not Found` with `{"error": "Ticket not found"}`.

### Chat and staff handover

Send a JSON object with a non-empty `message` (up to 2,000 characters, 32 KiB
maximum request body). The model answers customer messages directly or asks one
clarifying question when it needs a detail. Send the session cookie on subsequent
requests to continue the conversation. Replies have intent `answer` or
`follow_up` and a null ticket ID. If the customer requests or accepts staff help,
the backend creates an open ticket and returns `handover` with its ID. If Gemini is unavailable, the bot checks saved opening hours, stock and FAQs.
An unmatched question returns `unavailable` and offers staff help. Both messages are saved.

`GET /api/chat/history?customer=2` returns the signed-in customer's messages
oldest first, or an empty list for a new conversation. Supply a positive integer
customer ID (400 if missing or invalid) and the login cookie (401 if signed out).
Requesting another customer's ID returns 403.

Without a Gemini key, the same offline replies are available.
Customers can still type `talk to staff` to open a support ticket.
To enable Gemini, copy `backend/.env.example` to `backend/.env` on a fresh checkout
and fill in `GEMINI_API_KEY`, or set it in the server environment. With a key, Flask sends the current message, up to eight recent
messages, and reference information (saved store policies and hours) to
`gemini-3.5-flash-lite`. Guest context uses message IDs in the signed session cookie.

Tickets and messages use the signed-in customer's ID. Guests can omit
`customer_id` for anonymous chat. Supplying an ID requires a matching login.
The development server allows five new tickets per minute per signed-in
account or guest IP address. Further handovers return 429 during that window.

### Planned stock reply

The planned stock lookup uses this
`POST /chat` body (`customer_id` and `location_id` optional):
```json
{"message": "Is oat drink in stock?", "customer_id": 2, "location_id": 1}
```
Response:
```json
{"reply": "Oat drink 1L (aisle 4, shelf C) — Veldhoven: in stock", "intent": "stock", "ticket_id": null}
```

If the bot cannot resolve a question, it offers to open a staff ticket.

## Assistant (owner: shopping assistant)

| Method | URL | Purpose |
|---|---|---|
| GET | `/recommendations?customer=2&location=1&limit=5` | Rule-based suggestions |
| GET | `/products/{id}/location?location=1` | Aisle, shelf and in-stock status |
| GET | `/customers/{id}/preferences` | Dietary tags and allergies |
| PUT | `/customers/{id}/preferences` | Save them |

`PUT /customers/{id}/preferences` body:
```json
{"dietary_tags": ["vegetarian"], "allergies": ["nuts"]}
```
Meal plan
GET /api/meal-plan?customer=2&location=1&days=3 generates based on the customer's preferences, purchase history and available stock at the selected store.

Parameters:
customer: required customer ID.
location: required store ID.
days: number of days (optional, default: 3, minimum: 1, maximum: 7).
The meal plan contains breakfast, lunch and dinner for each day.

Rules:
Only products in stock at the selected store are showed.
Products containing any of the customer allergens are automatically removed.
Products should match the customer dietary preferences.
Previously purchased product categories receive priority.
Each meal is built from roles, one product per role, and the products rotate per day:
- Breakfast: alternates between cereal + dairy, dairy alternative or yogurt + fruit, and bread + cheese or cold cuts + fruit.
- Lunch: a salad bowl (salad leaves + fish, cold cuts, tofu or cheese + tomatoes or cucumber). Only when no salad is in stock: bread + cheese or cold cuts + salad.
- Dinner: pasta or rice + meat, fish or meat substitute + vegetables. Pasta also gets a sauce when one is in stock.
Every product has a `portion` for one person in that meal (e.g. "75 g" of a 1 kg bag of rice, "1 apple"); `name` is the pack to buy.
A role with no suitable product is left out (for example no meat for vegetarians). If the first role (bread/cereal, bread, pasta/rice) has no product, that meal is skipped and listed in `notes`.

Example response:
{
  "customer_id": 2,
  "location_id": 1,
  "days": 1,
  "meals": [
    {
      "day": 1,
      "meal": "Breakfast",
      "products": [
        {"id": 14, "name": "Rolled oats 500g", "category": "Cereal", "portion": "40 g"},
        {"id": 12, "name": "Greek yogurt 500g", "category": "Yogurt", "portion": "150 g"},
        {"id": 5, "name": "Bananas (bunch)", "category": "Fruit", "portion": "1 banana"}
      ]
    }
  ],
  "notes": []
}

`notes` lists meals that could not be made, e.g. `["No suitable in-stock products for: Dinner"]`. It is empty when every meal was made.


## Planned (not built yet)
- AI upgrade of `/chat` (customer service): language model answers instead of only keyword rules

## Local urls
 - http://127.0.0.1:5001/api/products
 - http://127.0.0.1:5001/api/stock?location=1
 - http://127.0.0.1:5001/api/recommendations?customer=2&location=1

## List inventory batches

GET /api/stock/batches?location=1&product=1

Returns batches for one product at one store, ordered by expiry date.
Batches without an expiry date appear last. Empty batches are excluded.

### Required query parameters

- location: positive integer identifying the store.
- product: positive integer identifying the product.

### Success response — 200 OK

Example:

```json
[
  {
    "id": 1,
    "product_id": 1,
    "location_id": 1,
    "remaining_quantity": 36,
    "expiry_date": "2026-11-19"
  },
  {
    "id": 25,
    "product_id": 1,
    "location_id": 1,
    "remaining_quantity": 2,
    "expiry_date": "2026-11-25"
  }
]
```

Returns an empty list if the store and product exist but have no
batches with remaining stock.

### Error responses

- 400 Bad Request: a required parameter is missing or is not a positive integer.
- 404 Not Found: the store or product does not exist.

Errors use this format:

```json
{"error": "message"}
```

## Planned order reservations

A reservation can contain several products from one store.

- Creating a reservation holds stock without reducing physical stock.
- Direct sales cannot use reserved quantities.
- Cancellation releases the held quantities.
- Collection deducts the held items and records the purchases.
- Repeating collection or cancellation must not change stock twice.
- Expired batches cannot be reserved or collected.
- Waste registration cannot remove quantities held by an active reservation.

Proposed endpoints:
- POST /api/reservations — reserve products.
- GET /api/reservations/{id} — view a reservation.
- POST /api/reservations/{id}/cancel — release it.
- POST /api/reservations/{id}/collect — complete the sale.

Available stock means non-expired stock minus active reservations.

### Create a reservation

POST /api/reservations

Request body:

```json
{
  "location_id": 1,
  "customer_id": 2,
  "items": [
    {"product_id": 1, "quantity": 3},
    {"product_id": 2, "quantity": 1}
  ]
}
```

- location_id is required.
- customer_id is optional.
- items must contain at least one product.
- IDs and quantities must be positive integers.
- A product may appear only once per request.

The backend allocates available, non-expired batches in expiry order.
Undated batches are used last.
Quantities already held by active reservations are unavailable.

Either the whole reservation succeeds or nothing is reserved.
Physical stock quantities remain unchanged.

Success: 201 Created, returning the reservation ID, status and items.

Errors:
- 400: invalid request fields or duplicate products.
- 404: store, product or supplied customer does not exist.
- 409: insufficient available stock or inconsistent stock totals.

### Cancel a reservation

POST /api/reservations/{id}/cancel

No request body is required.

Returns 200 with the reservation ID and status "cancelled".
Cancelling an already-cancelled reservation also returns 200.
Returns 404 if the reservation does not exist.
Returns 409 if the reservation has already been collected.

Cancellation releases the reservation without changing physical stock.

### Collect a reservation

POST /api/reservations/{id}/collect

No request body is required.

Collection deducts the allocated quantities from their batches
and stock totals, records a purchase for each product, and changes
the reservation status to "collected". All changes are saved together.

Success: 200 with the reservation ID and status "collected".
Repeating collection returns 200 without deducting stock or
creating purchases again.

Errors:
- 404: reservation does not exist.
- 409: reservation was cancelled, an allocated batch has expired,
  or stock and allocation quantities are inconsistent.

A rejected collection changes nothing.

### View a reservation

GET /api/reservations/{id}

Returns 200 with:
- id, location_id and customer_id
- status, created_at and completed_at
- items containing product_id, product_name, quantity and allocations
- each allocation contains batch_id, quantity and expiry_date

Returns 404 if the reservation does not exist.

Allocations remain visible after cancellation or collection as history.
This endpoint does not change stock.