import os
import json
import hmac
import hashlib
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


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

            print(
                "Verified webhook:",
                webhook_id,
                event.get("eventType", "Unknown event")
            )

            self.send_json(200, {"received": True})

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
    server.serve_forever()


if __name__ == "__main__":
    start_server()
