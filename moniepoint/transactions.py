
import json
import uuid
import http.client
import ssl
import certifi

from config import MONIEPOINT_TOKEN

# Verify transaction;
def get_transaction(merchant_reference):
    conn = http.client.HTTPSConnection(
        "api.pos.moniepoint.com",
        context=ssl.create_default_context(cafile=certifi.where()),
        timeout=30
    )

    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {MONIEPOINT_TOKEN}"
    }

    try:
        conn.request(
            "GET",
            f"/v1/transactions/merchants/{merchant_reference}",
            headers=headers
        )

        response = conn.getresponse()
        response_body = response.read().decode("utf-8")

        return {
            "status_code": response.status,
            "data": json.loads(response_body) if response_body else None
        }

    except (OSError, json.JSONDecodeError) as error:
        return {"error": str(error)}

    finally:
        conn.close()

# Send Request to terminal instead
def push_transaction(terminal_serial, amount):
    if amount < 100:
        raise ValueError("Minimum transaction amount is NGN 100")

    conn = http.client.HTTPSConnection(
        "api.pos.moniepoint.com",
        context=ssl.create_default_context(cafile=certifi.where()),
        timeout=30
    )

    merchant_reference = str(uuid.uuid4())

    payload = {
        "terminalSerial": terminal_serial,
        "amount": amount,
        "merchantReference": merchant_reference,
        "transactionType": "PURCHASE",
        "paymentMethod": "CARD_PURCHASE"
    }

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {MONIEPOINT_TOKEN}"
    }

    try:
        conn.request(
            "POST",
            "/v1/transactions",
            body=json.dumps(payload).encode("utf-8"),
            headers=headers
        )

        response = conn.getresponse()
        response_body = response.read().decode("utf-8")

        return {
            "status_code": response.status,
            "merchant_reference": merchant_reference,
            "data": json.loads(response_body) if response_body else None
        }

    except (OSError, json.JSONDecodeError) as error:
        return {"error": str(error)}

    finally:
        conn.close()
