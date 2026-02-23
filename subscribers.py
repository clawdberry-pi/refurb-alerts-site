"""
Subscriber management — backed by Supabase.
Handles add/remove/list operations for RefurbAlerts subscribers.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

from secrets import get_secret
import httpx
import json

SUPABASE_URL = "https://tronhttwvrfhnjopwkwi.supabase.co"


def _headers():
    token = get_secret("op://openclaw_read/supabase db/add more/access_token")
    return {
        "apikey": token,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


def add_subscriber(email: str, stripe_customer_id: str, stripe_subscription_id: str, products: list[str] = None) -> dict:
    """Add a new subscriber after successful Stripe payment."""
    if products is None:
        products = ["macbook-pro", "macbook-air", "ipad-pro"]
    
    payload = {
        "email": email,
        "stripe_customer_id": stripe_customer_id,
        "stripe_subscription_id": stripe_subscription_id,
        "products": products,
        "active": True,
    }
    resp = httpx.post(
        f"{SUPABASE_URL}/rest/v1/refurb_subscribers",
        headers=_headers(),
        json=payload,
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def deactivate_subscriber(stripe_subscription_id: str) -> None:
    """Mark subscriber inactive on cancellation/payment failure."""
    resp = httpx.patch(
        f"{SUPABASE_URL}/rest/v1/refurb_subscribers?stripe_subscription_id=eq.{stripe_subscription_id}",
        headers=_headers(),
        json={"active": False},
        timeout=10,
    )
    resp.raise_for_status()


def get_active_subscribers() -> list[dict]:
    """Return all active subscribers."""
    resp = httpx.get(
        f"{SUPABASE_URL}/rest/v1/refurb_subscribers?active=eq.true&select=email,products",
        headers=_headers(),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def get_subscribers_for_product(product: str) -> list[str]:
    """Return emails of active subscribers watching a specific product category."""
    subscribers = get_active_subscribers()
    return [
        s["email"] for s in subscribers
        if product in (s.get("products") or [])
    ]


if __name__ == "__main__":
    subs = get_active_subscribers()
    print(f"Active subscribers: {len(subs)}")
    for s in subs:
        print(f"  {s['email']} — {s['products']}")
