"""Verify an AutoRedeemBot V2 notification before acting on it."""
import hashlib
import hmac
import json
import re
import time


def verify_event(raw_body: bytes, headers, token: str, *, now=None) -> dict:
    """Return a signed terminal event. Raise ValueError on invalid input."""
    if not token or not isinstance(raw_body, bytes):
        raise ValueError("Missing verification inputs")
    values = {k.lower(): v for k, v in headers.items()}
    stamp = values.get("x-worldapi-timestamp", "")
    supplied = values.get("x-worldapi-signature", "")
    if not re.fullmatch(r"[0-9]{1,12}", stamp):
        raise ValueError("Invalid timestamp")
    if abs((time.time() if now is None else now) - int(stamp)) > 300:
        raise ValueError("Timestamp outside tolerance")
    if not re.fullmatch(r"sha256=[0-9a-f]{64}", supplied):
        raise ValueError("Invalid signature format")

    signing_key = hmac.new(token.encode(), b"worldapi-v2-webhook", hashlib.sha256).digest()
    message = stamp.encode("ascii") + b"." + raw_body
    expected = hmac.new(signing_key, message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, "sha256=" + expected):
        raise ValueError("Signature mismatch")

    event = json.loads(raw_body)
    if not isinstance(event, dict) or event.get("status") not in ("success", "failed", "unknown"):
        raise ValueError("Invalid terminal event")
    for field in ("orderId", "eventId"):
        if not isinstance(event.get(field), str) or not event[field]:
            raise ValueError("Missing event identifiers")
    if values.get("x-worldapi-event") != event["eventId"]:
        raise ValueError("Event ID mismatch")
    return event
