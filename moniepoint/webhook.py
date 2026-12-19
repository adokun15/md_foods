import os
import json
import hmac
import hashlib
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from moniepoint.event_store import (
    initialize_database,
    save_event,
    save_transaction
)

from moniepoint.orders import confirm_order_payment
class WebhookHandler(BaseHTTPRequestHandler):
    def send_json(self, status_code, data):
        response = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def do_POST(self):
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

            #secret = os.environ.get("MONIEPOINT_WEBHOOK_SECRET")
            secret = "afb48b0acc854161bc2bb4c604e5e60b_178202"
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
