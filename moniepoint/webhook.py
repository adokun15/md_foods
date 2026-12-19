import os
import json
import hmac
import hashlib
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Meta sends these as query parameters.
from urllib.parse import urlparse, parse_qs

from moniepoint.event_store import (
    initialize_database,
    save_event,
    save_transaction
)

from moniepoint.orders import confirm_order_payment
from dotenv import load_dotenv

#whatsapp
from whatsapp.client import send_text_message
from ai.reply import get_whatsapp_reply

load_dotenv()

"""
NOTICE: ALWAYS RESTART SCRIPT AFTER EVERY CHANGES!
"""

class WebhookHandler(BaseHTTPRequestHandler):
    def send_json(self, status_code, data):
        response = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    #fOR moniepoint
    def do_POST(self):
        if self.path == "/whatsapp/webhook":
            self.handle_whatsapp_webhook()
            return

        if self.path != "/":
            self.send_json(404, {"error": "Not found"})
            return

        webhook_id = self.headers.get("moniepoint-webhook-id")
        timestamp = self.headers.get("moniepoint-webhook-timestamp")
        signature = self.headers.get("moniepoint-webhook-signature")

        if not webhook_id or not timestamp or not signature:
            self.send_json(401, {"error": "Missing webhook headers"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > 1_000_000:
                self.send_json(400, {"error": "Invalid request size"})
                return

            raw_body = self.rfile.read(content_length)

            secret = os.environ.get("MONIEPOINT_WEBHOOK_SECRET")
            if not secret:
                self.send_json(500, {"error": "Webhook secret not configured"})
                return

            signed_payload = (
                webhook_id.encode("utf-8")
                + b"__"
                + timestamp.encode("utf-8")
                + b"__"
                + raw_body
            )

            expected_signature = base64.b64encode(
                hmac.new(
                    secret.encode("utf-8"),
                    signed_payload,
                    hashlib.sha256
                ).digest()
            ).decode("utf-8")

            if not hmac.compare_digest(expected_signature, signature):
                self.send_json(401, {"error": "Invalid webhook signature"})
                return

            event = json.loads(raw_body.decode("utf-8"))
            #Db inserts
            event_type = event.get("eventType", "UNKNOWN")
            event_id = event.get("eventId")
            transaction = event.get("data", {})

            #Further de-structure
            merchant_reference = transaction.get("merchantReference")
            transaction_reference = transaction.get("transactionReference")
            amount = transaction.get("amount")
            status = transaction.get("transactionStatus")

            
            if not event_id or not event_type:
                self.send_json(400, {"error": "Invalid event"})
                return

            is_new_event = save_event(
                event_id=event_id,
                event_type=event_type,
                payload=event
            )

            #cCOMMENTED OUT TO REMOVE AND ALLOW DUPLICATE RETRIES FROM MONIEPOINT
           # if not is_new_event:
            #    self.send_json(200, {
             #       "received": True,
             #       "duplicate": True
              #  })
               # return

            #Process transaction
            if transaction_reference:
                metadata = transaction.get("metaData", {})

                if isinstance(metadata, str):
                    try:
                        metadata = json.loads(metadata)
                    except json.JSONDecodeError:
                        metadata = {}

                transaction["customerName"] = metadata.get("customerName")
                transaction["customerPhone"] = metadata.get("customerPhone")

                save_transaction(event_id, transaction)
            #Process transaction end

            # Confirm order
            if merchant_reference and transaction_reference:
                result = confirm_order_payment(
                    merchant_reference=merchant_reference,
                    transaction_reference=transaction_reference,
                    amount=amount,
                    transaction_status=status
                )

                print("Payment matching result:", result)

            print(
                "Verified webhook:",
                webhook_id,
                event.get("eventType", "Unknown event")
            )

            self.send_json(200, {
        "received": True,
        "duplicate": not is_new_event
    })
            #self.send_json(200, {"received": True})

        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid request body"})

    #Verify Meta webhook string: implement late
    def do_GET(self):
        parsed_url = urlparse(self.path)
        if parsed_url.path != "/whatsapp/webhook":
            self.send_json(404, {"error": "Not found"})
            return
        params = parse_qs(urlparse(self.path).query)
        mode = params.get("hub.mode", [None])[0]
        token = params.get("hub.verify_token", [None])[0]
        challenge = params.get("hub.challenge", [None])[0]

        verify_token = os.environ.get("WHATSAPP_VERIFY_TOKEN")
       
        if mode == "subscribe" and token == verify_token and challenge:
            response = challenge.encode("utf-8")

            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)
        else:
            self.send_json(403, {"error": "Verification failed"})

    #Send whatsapp Request!
    def handle_whatsapp_webhook(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > 1_000_000:
                self.send_json(400, {"error": "Invalid request size"})
                return

            raw_body = self.rfile.read(content_length)

               #Use Meta app secret here
            app_secret = os.environ.get("META_APP_SECRET")
           
            if not app_secret:
                self.send_json(500, {"error": "Meta app secret not configured"})
                return

            signature = self.headers.get("X-Hub-Signature-256", "")

            expected_signature = "sha256=" + hmac.new(
                app_secret.encode("utf-8"),
                raw_body,
                hashlib.sha256
            ).hexdigest()

            if not hmac.compare_digest(expected_signature, signature):
                self.send_json(401, {"error": "Invalid signature"})
                return

            payload = json.loads(raw_body.decode("utf-8"))
        
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})

                    for message in value.get("messages", []):
                        sender = message.get("from")
                        message_type = message.get("type")

                        if message_type == "text":
                            message_text = message.get("text", {}).get("body")

                            print("WhatsApp message received:")
                            print("From:", sender)
                            print("Message:", message_text)

                        #Send something back to the user

                            try:
                                reply = get_whatsapp_reply(sender, message_text)

                                send_text_message(sender, reply)

                                print("Reply sent:", reply)

                            except Exception as error:
                                print("AI response error:", error)
            self.send_json(200, {"received": True})
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid request body"})

    #Log Webhook
    def log_message(self, format, *args):
        print(f"[Webhook] {format % args}")


def start_server():
    port = int(os.environ.get("PORT", 8000))

    server = ThreadingHTTPServer(
        ("0.0.0.0", port),
        WebhookHandler
    )

    print(f"Webhook server running on port {port}...")
    initialize_database()
    server.serve_forever()


if __name__ == "__main__":
    start_server()
