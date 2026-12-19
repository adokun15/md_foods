import sqlite3
import uuid
from datetime import datetime, timezone
from moniepoint.event_store import initialize_database
from products.menu import get_menu
DATABASE = "webhook_events.db"


def create_order(customer_name, customer_phone, items):
    initialize_database()

    if not customer_name or not customer_name.strip():
        raise ValueError("Customer name is required")

    if not customer_phone or not customer_phone.strip():
        raise ValueError("Customer phone number is required")

    if not isinstance(items, list) or not items:
        raise ValueError("Order must contain at least one item")

    menu = get_menu()

    menu_lookup = {
        item["name"].lower(): item
        for item in menu
    }

    order_items = []
    total_amount = 0
    has_meal = False

    for requested_item in items:
        if not isinstance(requested_item, dict):
            raise ValueError("Invalid order item")

        name = requested_item.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Item name is required")

        item_name = name.strip().lower()
        quantity = requested_item.get("quantity")

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            raise ValueError("Quantity must be a positive whole number")

        menu_item = menu_lookup.get(item_name)

        if not menu_item:
            raise ValueError(f"{name} is not on the menu")

        if not menu_item["available"]:
            raise ValueError(f"{name} is currently unavailable")

        unit_price = menu_item["price"]

        if not isinstance(unit_price, int) or unit_price <= 0:
            raise ValueError(f"{name} does not have a valid price")

        category = menu_item["category"]
        protein_name = None

        if category == "meal":
            has_meal = True

            protein = requested_item.get("protein")

            if protein is not None:
                if not isinstance(protein, str) or not protein.strip():
                    raise ValueError("Invalid protein selection")

                protein_item = menu_lookup.get(protein.strip().lower())

                if not protein_item or protein_item["category"] != "protein":
                    raise ValueError(f"{protein} is not a valid protein")

                if not protein_item["available"]:
                    raise ValueError(f"{protein} is currently unavailable")

                protein_price = protein_item["price"]

                if not isinstance(protein_price, int) or protein_price <= 0:
                    raise ValueError(f"{protein} does not have a valid price")

                protein_name = protein_item["name"]

                protein_total = protein_price * quantity
                total_amount += protein_total

                order_items.append({
                    "name": protein_name,
                    "category": "protein",
                    "quantity": quantity,
                    "unit": protein_item["unit"],
                    "unit_price": protein_price,
                    "line_total": protein_total,
                    "protein_name": None
                })

        elif category == "protein":
            raise ValueError(
                "Protein must be attached to a meal, not ordered separately"
            )

        line_total = unit_price * quantity
        total_amount += line_total

        order_items.append({
            "name": menu_item["name"],
            "category": category,
            "quantity": quantity,
            "unit": menu_item["unit"],
            "unit_price": unit_price,
            "line_total": line_total,
            "protein_name": protein_name
        })

    if not has_meal:
        raise ValueError("Every order must contain at least one meal")

    order_reference = f"ORD-{uuid.uuid4().hex[:12].upper()}"
    merchant_reference = f"PAY-{uuid.uuid4().hex[:12].upper()}"

    with sqlite3.connect(DATABASE) as connection:
        cursor = connection.execute("""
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
            customer_name.strip(),
            customer_phone.strip(),
            total_amount,
            merchant_reference,
            datetime.now(timezone.utc).isoformat()
        ))

        order_id = cursor.lastrowid

        connection.executemany("""
            INSERT INTO order_items (
                order_id,
                item_name,
                protein_name,
                quantity,
                unit,
                unit_price,
                line_total
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                order_id,
                item["name"],
                item["protein_name"],
                item["quantity"],
                item["unit"],
                item["unit_price"],
                item["line_total"]
            )
            for item in order_items
        ])

    return {
        "order_reference": order_reference,
        "merchant_reference": merchant_reference,
        "items": order_items,
        "total_amount": total_amount,
        "payment_status": "PENDING"
    }


#Old create order code
"""
def create_order(customer_name, customer_phone, total_amount):
    initialize_database()
    if total_amount < 100:
        raise ValueError("Order amount must be at least NGN 100")

    order_reference = f"ORD-{uuid.uuid4().hex[:12].upper()}"

    merchant_reference = f"PAY-{uuid.uuid4().hex[:12].upper()}"

    with sqlite3.connect(DATABASE) as connection:
        connection.execute(
#            INSERT INTO orders (
 #               order_reference,
  #              customer_name,
   #             customer_phone,
    #            total_amount,
     #           merchant_reference,
      #          created_at
       #     )
        #    VALUES (?, ?, ?, ?, ?, ?)
          (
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
"""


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
