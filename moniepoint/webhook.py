import hmac
import hashlib
import base64
import os
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            event = json.loads(body.decode("utf-8"))

            print("\nWebhook received!")
            print(json.dumps(event, indent=4))

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            self.wfile.write(
                json.dumps({"received": True}).encode("utf-8")
            )

        except json.JSONDecodeError:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid JSON")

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