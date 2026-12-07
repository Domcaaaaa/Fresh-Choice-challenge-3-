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

## Reservation tables

```mermaid
erDiagram
    locations ||--o{ reservations : receives
    customers |o--o{ reservations : places
    reservations ||--o{ reservation_items : contains
    products ||--o{ reservation_items : requested_as
    reservation_items ||--o{ reservation_allocations : supplied_by
    stock_batches ||--o{ reservation_allocations : allocated_to

    reservations {
        int id PK
        int location_id FK
        int customer_id FK
        string status
        datetime created_at
        datetime completed_at
    }

    reservation_items {
        int id PK
        int reservation_id FK
        int product_id FK
        int quantity
    }

    reservation_allocations {
        int id PK
        int reservation_item_id FK
        int batch_id FK
        int quantity
    }
```

The reservation identifies the store, optional customer and status.
Each item identifies a product and its requested quantity.
Allocations connect each item to the batches supplying it.

One item can use several batches. One batch can supply several
reservations, provided enough unreserved stock remains.

## How reservations affect stock

Creation holds quantities from non-expired batches in expiry order,
using undated batches last. Physical stock remains unchanged.
Either every item can be reserved or the whole request is rolled back.

Only allocations belonging to active reservations count as held stock.
Direct sales and waste cannot remove these held quantities.

Cancellation releases the hold without changing physical stock.
Collection deducts the allocated quantities, records purchases and
changes the status to collected. Repeating cancellation or collection
does not repeat the stock changes.

Allocation records remain after cancellation and collection as history.

The stock API reports:
- on_hand: physical stock, including expired items.
- reserved: quantities held by active reservations.
- available: non-expired stock minus active holds on those batches.

A batch that expires after reservation contributes nothing to available
stock. Collection is rejected, and the reservation stays active until
it is resolved, for example by cancellation.

## Current limitations

Staff access and customer ownership checks are not connected.
A supplied customer ID does not prove who is making the request.
These routes are for local prototype development.

Reservations do not automatically time out or reallocate expired
or damaged stock. Staff must resolve those reservations before held
items can be recorded as waste.

Repeated collection and cancellation are protected, but repeating
a creation request can create another reservation if stock is available.

Purchases identify the product and store, but do not have a direct
foreign key to the reservation or its allocations.

The temporary-database tests cover the recorded scenarios.
Simultaneous requests still need a dedicated test.