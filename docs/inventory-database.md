# Inventory database design

## Table relationships

```mermaid
erDiagram
    locations ||--o{ stock : has
    products ||--o{ stock : has
    locations ||--o{ stock_batches : holds
    products ||--o{ stock_batches : delivered_as
    stock_batches ||--o{ waste_records : has
    locations ||--o{ purchases : records
    products ||--o{ purchases : appears_in
    customers |o--o{ purchases : linked_to

    locations {
        int id PK
        string name
        string town
    }

    products {
        int id PK
        string name
        string category
        float price
    }

    stock {
        int id PK
        int product_id FK
        int location_id FK
        int on_hand
        int min_level
        date expiry_date
    }

    stock_batches {
        int id PK
        int product_id FK
        int location_id FK
        int remaining_quantity
        date expiry_date
        datetime received_at
    }

    waste_records {
        int id PK
        int batch_id FK
        int quantity
        string reason
        datetime recorded_at
    }

    purchases {
        int id PK
        int product_id FK
        int location_id FK
        int customer_id FK
        int quantity
        datetime purchased_at
    }

    customers {
        int id PK
    }
```

This diagram focuses on inventory. The locations, products and customers
tables also contain fields used by other parts of the project.
Customer details belong to the customer-service part.

Each product and location combination has one stock row.
Batches connect to products and locations directly, rather than
having a foreign key to the stock table.

## Why separate batches

Two deliveries of the same product can have different expiry dates.
A batch keeps each delivery's remaining quantity and expiry date separate.

Deliveries add a batch and increase total stock. Sales use the earliest
non-expired batches first, with undated batches last. Waste removes items
from a selected batch and records the quantity and reason.

## Why keep the stock summary

Stock.on_hand repeats the total remaining quantity in the batches.
Stock.expiry_date repeats the nearest date among non-empty dated batches.

These fields are retained to keep the existing stock API compatible
with the frontend. This makes reading the summary straightforward,
but creates a responsibility to keep both representations consistent.

Sales and waste check that stock equals the batch total before making
changes. Their updates are saved together in a transaction.
The seed script creates matching stock and batch records from the start.

The summary expiry date can include an already-expired batch.
Expiry alerts therefore use individual batches, with separate
expiring_soon and expired lists.

## Current limitations

Purchases record the product and store, but not which batches supplied
each sale. Staff identification and order reservations are not yet
connected. Those features are not represented as implemented tables here.