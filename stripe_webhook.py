"""
Stripe webhook handler — runs as a simple HTTP server on the Pi.
Listens for checkout.session.completed and customer.subscription.deleted events.

Run with: python3 stripe_webhook.py
Expose via: ngrok http 4242  (or nginx reverse proxy)
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

from secrets import get_secret
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import hashlib
import hmac
import time

import subscribers as sub_db
import email_alerts


PORT = 4242


def _get_webhook_secret() -> str:
    return get_secret("op://openclaw_write/Stripe Webhook Secret/password")


def verify_stripe_signature(payload: bytes, sig_header: str, secret: str) -> bool:
    """Verify Stripe webhook signature."""
    try:
        parts = dict(item.split("=", 1) for item in sig_header.split(","))
        timestamp = int(parts.get("t", 0))
        signatures = [v for k, v in parts.items() if k == "v1"]
    except Exception:
        return False

    # Reject stale webhooks (>5 min)
    if abs(time.time() - timestamp) > 300:
        return False

    signed_payload = f"{timestamp}.{payload.decode('utf-8')}"
    expected = hmac.new(secret.encode(), signed_payload.encode(), hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, sig) for sig in signatures)


class WebhookHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[webhook] {format % args}")

    def do_POST(self):
        if self.path != "/stripe-webhook":
            self.send_response(404)
            self.end_headers()
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        sig = self.headers.get("Stripe-Signature", "")

        try:
            secret = _get_webhook_secret()
        except Exception as e:
            print(f"[webhook] Failed to get secret: {e}")
            self.send_response(500)
            self.end_headers()
            return

        if not verify_stripe_signature(body, sig, secret):
            print("[webhook] Signature verification failed")
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid signature")
            return

        try:
            event = json.loads(body)
        except json.JSONDecodeError:
            self.send_response(400)
            self.end_headers()
            return

        event_type = event.get("type")
        print(f"[webhook] Event: {event_type}")

        try:
            if event_type == "checkout.session.completed":
                _handle_checkout_completed(event["data"]["object"])
            elif event_type in ("customer.subscription.deleted", "customer.subscription.paused"):
                _handle_subscription_cancelled(event["data"]["object"])
            elif event_type == "invoice.payment_failed":
                _handle_payment_failed(event["data"]["object"])
        except Exception as e:
            print(f"[webhook] Handler error: {e}")
            self.send_response(500)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"received": true}')


def _handle_checkout_completed(session: dict):
    """New subscriber — add to DB and send welcome email."""
    email = session.get("customer_details", {}).get("email") or session.get("customer_email")
    customer_id = session.get("customer")
    subscription_id = session.get("subscription")

    if not email:
        print("[webhook] No email in checkout session")
        return

    print(f"[webhook] New subscriber: {email}")
    sub_db.add_subscriber(
        email=email,
        stripe_customer_id=customer_id,
        stripe_subscription_id=subscription_id,
    )
    email_alerts.send_welcome_email(email)
    print(f"[webhook] Welcome email sent to {email}")


def _handle_subscription_cancelled(subscription: dict):
    """Subscriber cancelled — deactivate in DB."""
    subscription_id = subscription.get("id")
    if subscription_id:
        print(f"[webhook] Cancellation: {subscription_id}")
        sub_db.deactivate_subscriber(subscription_id)


def _handle_payment_failed(invoice: dict):
    """Payment failed — deactivate after grace period (Stripe handles retries)."""
    subscription_id = invoice.get("subscription")
    if subscription_id:
        print(f"[webhook] Payment failed for subscription: {subscription_id}")
        sub_db.deactivate_subscriber(subscription_id)


if __name__ == "__main__":
    print(f"[webhook] Starting on port {PORT}")
    server = HTTPServer(("0.0.0.0", PORT), WebhookHandler)
    server.serve_forever()
