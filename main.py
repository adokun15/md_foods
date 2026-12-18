import http.client
import json
import ssl
import certifi
from config import MONIEPOINT_TOKEN
from moniepoint.transactions import push_transaction


def introspect():
    context = ssl.create_default_context(
        cafile=certifi.where()
    )

    conn = http.client.HTTPSConnection(
        "api.pos.moniepoint.com",
        timeout=30,
        context=context
    )

    headers = {
        "Authorization": f"Bearer {MONIEPOINT_TOKEN}",
        "Accept": "application/json"
    }

    try:
        conn.request(
            "GET",
            "/v1/introspect",
            headers=headers
        )

        response = conn.getresponse()

        response_data = response.read().decode("utf-8")

        print("Status:", response.status)

        if response.status == 200:
            result = json.loads(response_data)

            print(json.dumps(result, indent=4))

        else:
            print("API Error:", response_data)

    finally:
        conn.close()



result = push_transaction(
    terminal_serial="YOUR_TERMINAL_SERIAL",
    amount=1000
)

print(result)

#introspect()