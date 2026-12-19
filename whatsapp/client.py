
import os
import requests
from dotenv import load_dotenv

load_dotenv()

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
API_VERSION = os.getenv("WHATSAPP_API_VERSION")

# {'messaging_product': 'whatsapp', 'contacts': [{'input': '2348129584035', 'wa_id': '2348129584035'}], 'messages': [{'id': 'wamid.HBgNMjM0ODEyOTU4NDAzNRUCABEYEkI5MjBBMEZBQjVEMzhFOEY0MgA='}]}

def send_text_message(recipient, message):
    if not ACCESS_TOKEN or not PHONE_NUMBER_ID or not API_VERSION:
        raise ValueError("Missing WhatsApp API configuration")

    url = (
        f"https://graph.facebook.com/"
        f"{API_VERSION}/{PHONE_NUMBER_ID}/messages"
    )

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "text",
        "text": {
            "body": message
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=30
    )

    response.raise_for_status()

    return response.json()
