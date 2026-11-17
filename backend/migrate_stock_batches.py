from app import create_app
from extensions import db
from models import Stock, StockBatch


app = create_app()


with app.app_context():
    if StockBatch.query.first() is not None:
        raise SystemExit(
            "Stopped: batches already exist. No data was changed."
        )

    stock_rows = Stock.query.all()

    if any(stock.on_hand < 0 for stock in stock_rows):
        raise SystemExit(
            "Stopped: negative stock found. No data was changed."
        )

    batch_count = 0
    total_quantity = 0

    try:
        for stock in stock_rows:
            if stock.on_hand == 0:
                continue

            batch = StockBatch(
                product_id=stock.product_id,
                location_id=stock.location_id,
                remaining_quantity=stock.on_hand,
                expiry_date=stock.expiry_date
            )

            db.session.add(batch)
            batch_count += 1
            total_quantity += stock.on_hand

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    print(f"Created {batch_count} starting batches.")
    print(f"Total quantity copied: {total_quantity}")
    print("Existing stock totals were not changed.")