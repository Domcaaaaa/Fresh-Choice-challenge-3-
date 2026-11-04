# FreshChoice API contract

All endpoints start with `/api`. Request and response bodies are JSON.
Errors always look like `{"error": "message"}` with a proper status code
(400 bad input, 404 not found, 409 conflict such as not enough stock).

**Rule:** change this file *before* changing an endpoint, and tell the group.

## Inventory (owner: inventory)

| Method | URL | Purpose |
|---|---|---|
| GET | `/products?category=Fruit` | All products (category optional) |
| GET | `/products/{id}` | One product |
| GET | `/stock?location=1` | Stock for one location |
| POST | `/stock/delivery` | Register a delivery |
| GET | `/stock/alerts?location=1` | Low stock and products expiring within 2 days |

Example product:
```json
{"id": 1, "name": "Sourdough bread", "category": "Bakery", "price": 3.49,
 "allergens": ["gluten"], "dietary_tags": ["vegan", "vegetarian"], "aisle": "1", "shelf": "A"}
```

Example stock row:
```json
{"product_id": 1, "product_name": "Sourdough bread", "location_id": 1,
 "on_hand": 40, "reserved": 2, "available": 38, "min_level": 5, "expiry_date": "2026-11-06"}
```

`POST /stock/delivery` body:
```json
{"location_id": 1, "product_id": 3, "quantity": 20, "expiry_date": "2026-11-20"}
```

## Orders / click & collect (owner: customer service)

| Method | URL | Purpose |
|---|---|---|
| GET | `/locations` | All stores |
| POST | `/orders` | Place an order (reserves stock) |
| GET | `/orders/{id}` | One order |
| GET | `/orders?location=1&status=placed` | Staff pick list |
| GET | `/orders?customer=2` | A customer's orders |
| PATCH | `/orders/{id}/status` | `placed → ready → collected`, or `cancelled` |

`POST /orders` body:
```json
{"customer_id": 2, "location_id": 1, "pickup_time": "2026-11-10T17:00",
 "lines": [{"product_id": 1, "quantity": 2}]}
```
Returns 409 if a product doesn't have enough available stock.

Stock reservation: placing an order increases `reserved`; collecting decreases
`on_hand` and `reserved`; cancelling decreases only `reserved`.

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

## Planned (not built yet)
- `POST /stock/waste` (inventory)
- `POST /login` (orders), returns the customer with `role` (`customer` or `staff`)
