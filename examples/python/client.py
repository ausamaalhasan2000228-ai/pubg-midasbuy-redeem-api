"""Python 3.10+ example. No external dependencies."""
import http.client
import json
import os
import re
import sys


def required(name):
    value = os.getenv(name, "")
    if not value.strip() or "\r" in value or "\n" in value:
        raise SystemExit(f"Set {name} to a nonempty single-line value")
    return value


def main(action):
    if action not in ("health", "status", "redeem"):
        raise SystemExit("Choose health, status or redeem")
    headers = {"Accept": "application/json"}
    path, body = "/v2/health", None
    if action != "health":
        order = required("ORDER_ID")
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._:-]{0,127}", order):
            raise SystemExit("Invalid ORDER_ID")
        headers["Authorization"] = "Bearer " + required("WORLDAPI_TOKEN")
        path = "/v2/orders/" + order
    if action == "redeem":
        code, amount = os.getenv("CODE_OVERRIDE"), os.getenv("DENOMINATION")
        if bool(code) == bool(amount):
            raise SystemExit("Set exactly one of CODE_OVERRIDE and DENOMINATION")
        data = {"orderId": order, "playerId": required("PLAYER_ID"),
                "webhookUrl": required("WEBHOOK_URL"), "gameId": "pubg_mobile"}
        if code:
            data["codeOverride"] = required("CODE_OVERRIDE")
        elif re.fullmatch(r"[1-9][0-9]*", amount):
            data["denomination"] = int(amount)
        else:
            raise SystemExit("DENOMINATION must be a positive integer")
        path, body = "/v2/redeem", json.dumps(data)
        headers["Content-Type"] = "application/json"
    conn = http.client.HTTPSConnection("worldapi.site", timeout=20)
    try:
        conn.request("POST" if body else "GET", path, body, headers)
        response = conn.getresponse()
        expected = 202 if action == "redeem" else 200
        if response.status != expected:
            raise SystemExit(f"HTTP {response.status}. Check the error guide.")
        result = json.load(response)
        fields = ("orderId", "status", "statusUrl", "httpStatus", "webhookStatus", "webhookAttempts")
        print(json.dumps({key: result[key] for key in fields if key in result}))
    except (OSError, ValueError, http.client.HTTPException):
        raise SystemExit("No confirmed response. Check the same order ID.") from None
    finally:
        conn.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "health")
