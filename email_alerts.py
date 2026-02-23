"""
Email alert sender via Resend API.
Sends restock notifications to subscribers.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

from secrets import get_secret
import httpx
from datetime import datetime

RESEND_API_URL = "https://api.resend.com/emails"
FROM_EMAIL = "alerts@refurbalerts.com"  # Update once domain is verified
FROM_NAME = "RefurbAlerts"


def _get_api_key() -> str:
    return get_secret("op://openclaw_write/Resend API Key/password")


def send_restock_alert(recipient_email: str, new_items: list[dict], category: str) -> bool:
    """
    Send a restock alert email to a single subscriber.
    
    new_items: list of dicts with keys: title, price, url
    category: e.g. "MacBook Pro"
    """
    if not new_items:
        return False

    count = len(new_items)
    subject = f"🆕 {count} new {category} restock{'s' if count > 1 else ''} on Apple Refurb"

    items_html = ""
    for item in new_items[:10]:  # Cap at 10 per email
        price = item.get("price", "")
        title = item.get("title", "Unknown")
        url = item.get("url", "https://www.apple.com/shop/refurbished")
        items_html += f"""
        <tr>
          <td style="padding: 12px 16px; border-bottom: 1px solid #222;">
            <a href="{url}" style="color: #f0f0f0; text-decoration: none; font-size: 14px;">{title}</a>
          </td>
          <td style="padding: 12px 16px; border-bottom: 1px solid #222; text-align: right; white-space: nowrap;">
            <span style="color: #30d158; font-weight: 600; font-size: 14px;">{price}</span>
          </td>
        </tr>"""

    overflow = f'<p style="color:#888;font-size:12px;margin-top:8px">+ {count - 10} more items</p>' if count > 10 else ""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#0a0a0a;font-family:-apple-system,Inter,sans-serif;color:#f0f0f0;">
  <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;">
    <tr><td style="padding:32px 24px 0;">
      <p style="color:#888;font-size:12px;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:24px;">
        RefurbAlerts
      </p>
      <h1 style="font-size:24px;font-weight:700;letter-spacing:-0.02em;margin:0 0 8px;">
        {count} new {category} restock{'s' if count > 1 else ''}
      </h1>
      <p style="color:#888;font-size:14px;margin:0 0 24px;">
        Just appeared on Apple's refurbished store — act fast, these go quick.
      </p>
    </td></tr>

    <tr><td style="padding:0 24px;">
      <table width="100%" cellpadding="0" cellspacing="0"
             style="background:#141414;border:1px solid #222;border-radius:12px;overflow:hidden;">
        {items_html}
      </table>
      {overflow}
    </td></tr>

    <tr><td style="padding:24px;">
      <a href="https://www.apple.com/shop/refurbished"
         style="display:block;background:#0071e3;color:#fff;text-align:center;padding:14px;
                border-radius:10px;font-weight:600;font-size:15px;text-decoration:none;">
        Shop on Apple Refurb →
      </a>
    </td></tr>

    <tr><td style="padding:0 24px 32px;border-top:1px solid #222;padding-top:24px;">
      <p style="color:#555;font-size:12px;margin:0;">
        You're receiving this because you subscribed to RefurbAlerts.<br/>
        <a href="https://refurbalerts.com/unsubscribe?email={recipient_email}"
           style="color:#555;">Unsubscribe</a> · 
        <a href="https://refurbalerts.com" style="color:#555;">RefurbAlerts.com</a>
      </p>
    </td></tr>
  </table>
</body>
</html>"""

    payload = {
        "from": f"{FROM_NAME} <{FROM_EMAIL}>",
        "to": [recipient_email],
        "subject": subject,
        "html": html,
    }

    try:
        resp = httpx.post(
            RESEND_API_URL,
            headers={
                "Authorization": f"Bearer {_get_api_key()}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[email] Failed to send to {recipient_email}: {e}")
        return False


def send_welcome_email(recipient_email: str) -> bool:
    """Send welcome email after successful subscription."""
    html = """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#0a0a0a;font-family:-apple-system,Inter,sans-serif;color:#f0f0f0;">
  <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;">
    <tr><td style="padding:48px 24px;text-align:center;">
      <p style="color:#888;font-size:12px;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:32px;">
        RefurbAlerts
      </p>
      <h1 style="font-size:28px;font-weight:700;letter-spacing:-0.02em;margin:0 0 12px;">
        You're in. 🔔
      </h1>
      <p style="color:#888;font-size:15px;margin:0 0 32px;max-width:400px;margin-left:auto;margin-right:auto;">
        We're now watching Apple's refurb store for MacBook Pro, MacBook Air, and iPad Pro restocks — every 5 minutes, around the clock.
      </p>
      <p style="color:#888;font-size:15px;margin:0 0 32px;">
        The moment something new appears, you'll be the first to know.
      </p>
      <a href="https://www.apple.com/shop/refurbished"
         style="display:inline-block;background:#0071e3;color:#fff;padding:14px 28px;
                border-radius:10px;font-weight:600;font-size:15px;text-decoration:none;">
        Browse current stock →
      </a>
    </td></tr>
    <tr><td style="padding:24px;border-top:1px solid #222;">
      <p style="color:#555;font-size:12px;text-align:center;margin:0;">
        Questions? Reply to this email.<br/>
        <a href="https://refurbalerts.com/unsubscribe?email=RECIPIENT" style="color:#555;">Unsubscribe</a>
      </p>
    </td></tr>
  </table>
</body>
</html>"""

    html = html.replace("RECIPIENT", recipient_email)

    payload = {
        "from": f"{FROM_NAME} <{FROM_EMAIL}>",
        "to": [recipient_email],
        "subject": "Welcome to RefurbAlerts 🔔",
        "html": html,
    }

    try:
        resp = httpx.post(
            RESEND_API_URL,
            headers={
                "Authorization": f"Bearer {_get_api_key()}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[email] Failed to send welcome to {recipient_email}: {e}")
        return False
