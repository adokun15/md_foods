
import json

from products.menu import get_menu
from moniepoint.orders import create_order


# Fetch the current available menu.
def get_menu_tool():
    return get_menu()


# Create an order using the backend.

# Create an order using the backend.
def create_order_tool(
    customer_name: str,
    customer_phone: str,
    items_json: str
):
    if not customer_name.strip():
        raise ValueError("Customer name is required")

    if not customer_phone.strip():
        raise ValueError("Customer phone number is required")

    try:
        items = json.loads(items_json)
    except json.JSONDecodeError:
        raise ValueError("Invalid order items format")

    if not isinstance(items, list) or not items:
        raise ValueError("At least one order item is required")

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid order item")

        name = item.get("name")
        quantity = item.get("quantity")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each item must have a valid name")

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            raise ValueError("Each item must have a positive whole-number quantity")

        if "protein" in item:
            protein = item["protein"]

            if protein is not None and (
                not isinstance(protein, str) or not protein.strip()
            ):
                raise ValueError("Invalid protein selection")

    return create_order(
        customer_name=customer_name.strip(),
        customer_phone=customer_phone.strip(),
        items=items
    )
