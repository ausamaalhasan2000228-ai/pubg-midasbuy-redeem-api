#!/usr/bin/env bash
# Bash and curl 8.3+. Python 3 handles JSON safely.
set -euo pipefail
action=${1:-health}
base=https://worldapi.site/v2
args=(-q --silent --show-error --max-time 20 --header 'Accept: application/json')
case "$action" in
  health) url="$base/health" ;;
  status|redeem)
    : "${WORLDAPI_TOKEN:?Set WORLDAPI_TOKEN}" "${ORDER_ID:?Set ORDER_ID}"
    [[ $WORLDAPI_TOKEN != *$'\r'* && $WORLDAPI_TOKEN != *$'\n'* ]] || exit 1
    [[ $ORDER_ID =~ ^[A-Za-z0-9_-][A-Za-z0-9._:-]{0,127}$ ]] || { echo 'Invalid ORDER_ID' >&2; exit 1; }
    args+=(--variable '%WORLDAPI_TOKEN' --expand-header 'Authorization: Bearer {{WORLDAPI_TOKEN}}')
    url="$base/orders/$ORDER_ID" ;;
  *) echo 'Choose health, status or redeem' >&2; exit 1 ;;
esac
if [[ $action == redeem ]]; then
  : "${PLAYER_ID:?Set PLAYER_ID}" "${WEBHOOK_URL:?Set WEBHOOK_URL}"
  body=$(python3 -c '
import json, os, re
e = os.environ
data = dict(orderId=e["ORDER_ID"], playerId=e["PLAYER_ID"],
            webhookUrl=e["WEBHOOK_URL"], gameId="pubg_mobile")
code, amount = e.get("CODE_OVERRIDE"), e.get("DENOMINATION")
if bool(code) == bool(amount):
    raise SystemExit("Set exactly one of CODE_OVERRIDE and DENOMINATION")
if code and code.strip():
    data["codeOverride"] = code
elif amount and re.fullmatch("[1-9][0-9]*", amount):
    data["denomination"] = int(amount)
else:
    raise SystemExit("Invalid code or denomination")
print(json.dumps(data))')
  url="$base/redeem"
  args+=(--header 'Content-Type: application/json' --data-binary @-)
fi
printf '%s' "${body:-}" | curl "${args[@]}" --write-out '\n%{http_code}' "$url" |
  python3 -c '
import json, sys
body, _, status = sys.stdin.read().rpartition("\n")
if not status or status == "000":
    raise SystemExit("No confirmed response. Check the same order ID.")
if status != ("202" if sys.argv[1] == "redeem" else "200"):
    raise SystemExit("HTTP " + status + ". Check the error guide.")
try:
    result = json.loads(body)
except ValueError:
    raise SystemExit("Invalid response. Check the same order ID.")
fields = ("orderId", "status", "statusUrl", "httpStatus", "webhookStatus", "webhookAttempts")
print(json.dumps({k:result[k] for k in fields if k in result}))' "$action"
