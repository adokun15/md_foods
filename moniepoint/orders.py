
import sqlite3
import uuid
from datetime import datetime, timezone
from moniepoint.event_store import initialize_database

DATABASE = "webhook_events.db"

def create_order(customer_name, customer_phone, total_amount):
    initialize_database()
    if total_amount < 100:
        raise ValueError("Order amount must be at least NGN 100")

    order_reference = f"ORD-{uuid.uuid4().hex[:12].upper()}"

    merchant_reference = f"PAY-{uuid.uuid4().hex[:12].upper()}"

    with sqlite3.connect(DATABASE) as connection:
        connection.execute("""
            INSERT INTO orders (
                order_reference,
                customer_name,
                customer_phone,
                total_amount,
                merchant_reference,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            order_reference,
            customer_name,
            customer_phone,
            total_amount,
            merchant_reference,
            datetime.now(timezone.utc).isoformat()
        ))

    return {
        "order_reference": order_reference,
        "merchant_reference": merchant_reference,
        "total_amount": total_amount,
        "payment_status": "PENDING"
    }


def get_order_by_merchant_reference(merchant_reference):
    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        order = connection.execute("""
            SELECT *
            FROM orders
            WHERE merchant_reference = ?
        """, (merchant_reference,)).fetchone()

        return dict(order) if order else None

def confirm_order_payment(
    merchant_reference,
    transaction_reference,
    amount,
    transaction_status
):
    
    if transaction_status != "COMPLETED":
        return {"success": False, "message": "Payment not completed"}

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        order = connection.execute("""
            SELECT *
            FROM orders
            WHERE merchant_reference = ?
        """, (merchant_reference,)).fetchone()

       #Prevent Duplicate Order
        used_transaction = connection.execute("""
            SELECT order_reference
            FROM orders
            WHERE payment_transaction_reference = ?
        """, (transaction_reference,)).fetchone()

        if not order:
            return {"success": False, "message": "Order not found"}

        if amount != order["total_amount"]:
            return {"success": False, "message": "Payment amount mismatch"}
        
        if order["payment_status"] == "PAID":
            return {"success": False, "message": "Order already paid"}


        if used_transaction:
                return {
                    "success": False,
                    "message": "Transaction already used"
                }
        connection.execute("""
            UPDATE orders
            SET payment_status = 'PAID',
                payment_transaction_reference = ?
            WHERE merchant_reference = ?
        """, (transaction_reference, merchant_reference))

        return {
            "success": True,
            "message": "Order payment confirmed",
            "order_reference": order["order_reference"]
        }
