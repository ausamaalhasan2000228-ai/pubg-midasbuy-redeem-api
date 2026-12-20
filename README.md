# AutoRedeemBot · PUBG UC Redeem API V2

Integrate PUBG MOBILE UC code redemption into a reseller storefront. AutoRedeemBot accepts a store order ID, queues the request and delivers the outcome to your HTTPS webhook. You can also look up the order by ID from your order management system.

[API V2 reference](https://worldapi.site/docs/v2.html?lang=en) · [AutoRedeemBot](https://autoredeembot.com) · [Telegram bot](https://t.me/Worlduc_bot) · [WorldTopup Global](https://t.me/WorldTopupGlobal)

**HTTP 202 means the order was saved. Wait for `status: "success"` before marking a sale fulfilled.** A delayed response is a reason to check the original order, not to route it to a second supplier.

## Choose a workflow

| Store scenario | V2 workflow |
| --- | --- |
| Sell from existing stock | Send the requested `denomination` and the buyer’s `playerId`. Inventory and quota are checked at execution. |
| Redeem a specific code | Supply `codeOverride` instead of a denomination. Keep the code in your server-side application. |
| Reconcile an order after a timeout | Retrieve the same `orderId` with the same account. Keep unresolved sales pending for review. |
| Connect multiple sales channels | Allocate one stable store reference per purchase. Coordinate submissions across channels and suppliers in your own system. |

For a manual Midasbuy redeem bot workflow, open [@Worlduc_bot](https://t.me/Worlduc_bot). For wholesale updates, visit [@WorldTopupGlobal](https://t.me/WorldTopupGlobal).

## Quick start

Run any client with `health` to check connectivity without submitting an order.

| Client | Requirements | Health check |
| --- | --- | --- |
| [Python](examples/python/client.py) | Python 3.10+ | `python3 examples/python/client.py health` |
| [PHP](examples/php/client.php) | PHP 8.1+ CLI with ext-curl | `php examples/php/client.php health` |
| [JavaScript](examples/javascript/client.mjs) | Node.js 22+ | `node examples/javascript/client.mjs health` |
| [cURL](examples/curl/client.sh) | Bash, curl 8.3+ and Python 3 for JSON | `bash examples/curl/client.sh health` |

### Authentication

Use your existing API token for order submission and lookup. Keep it on your server. Inject it as `WORLDAPI_TOKEN` from your secret manager. For an interactive Bash session, enter it without putting its value in your command history.

```bash
read -rsp 'World API token: ' WORLDAPI_TOKEN
echo
export WORLDAPI_TOKEN
```

The clients send these headers on the JSON order request.

```http
Authorization: Bearer YOUR_API_TOKEN
Content-Type: application/json
```

### Submit an order

**The redeem commands use the live service.** Replace the illustrative values with your own order data and a working webhook before running one client. Use a new ID only for a genuinely new purchase.

```bash
export ORDER_ID='shop-1042'
export PLAYER_ID='5123456789'
export WEBHOOK_URL='https://shop.example/webhooks/worldapi'
export DENOMINATION='60'
unset CODE_OVERRIDE
```

For a direct code, unset `DENOMINATION` and supply `CODE_OVERRIDE` securely. The clients require exactly one source.

| Language | Submit once | Check the same order |
| --- | --- | --- |
| Python | `python3 examples/python/client.py redeem` | `python3 examples/python/client.py status` |
| PHP | `php examples/php/client.php redeem` | `php examples/php/client.php status` |
| JavaScript | `node examples/javascript/client.mjs redeem` | `node examples/javascript/client.mjs status` |
| cURL | `bash examples/curl/client.sh redeem` | `bash examples/curl/client.sh status` |

The commands print selected fields to avoid exposing redemption codes in logs. A zero exit code means the HTTP request returned its expected response. Check the order status separately before fulfillment.

## Endpoint reference

Base URL — `https://worldapi.site/v2`

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check availability |
| POST | `/redeem` | Submit one inventory or direct-code order |
| GET | `/orders/{orderId}` | Retrieve the result and webhook delivery status |

### Request body

```json
{
  "orderId": "shop-1042",
  "playerId": "5123456789",
  "denomination": 60,
  "gameId": "pubg_mobile",
  "webhookUrl": "https://shop.example/webhooks/worldapi"
}
```

| Field | Usage |
| --- | --- |
| `playerId` | Player ID as a string. Confirm the destination before submitting. |
| `webhookUrl` | Public HTTPS domain on port 443. Redirects are not followed. |
| `denomination` | Inventory amount, e.g. `60`. Omit for direct codes. |
| `codeOverride` | Direct redemption code. Omit for inventory orders. |
| `gameId` | Optional. Defaults to `pubg_mobile`. |
| `orderId` | Recommended stable integer or string. Returned as a string. Required by these examples. |

### Acceptance and duplicate protection

A typical `202 Accepted` response looks like this.

```json
{
  "orderId": "shop-1042",
  "status": "queued",
  "statusUrl": "/v2/orders/shop-1042"
}
```

- String identifiers must match `^[A-Za-z0-9_-][A-Za-z0-9._:-]{0,127}$`.
- The API also accepts the `Idempotency-Key` header. If both identifiers are supplied they must match. Omitting both generates a fresh ID on every submission.
- If the response was lost, reuse the exact same ID, payload and webhook URL on the same V2 account. Changing the data for an existing ID returns `409`.
- Deduplication does not span V1, separate V2 accounts or other providers. A token rotation before execution causes the queued order to fail.

### Interpret status

| Order status | Store action |
| --- | --- |
| `queued` | Keep pending. |
| `processing` | Wait for the webhook or check status later. |
| `success` | Match the receipt to the order and fulfill once. |
| `failed` | Review `httpStatus` and `result`, including `result.errorCode` when present. |
| `unknown` | Reconcile against transaction history before any new submission. |

The lookup returns the [webhook fields](docs/webhooks.md) plus `webhookStatus` and `webhookAttempts`. Before completion, `result` and `httpStatus` are null. A successful lookup can describe a failed order.

## Integration guides

- [Verify webhook signatures, deduplicate events and handle delivery retries](docs/webhooks.md)
- [Handle HTTP errors and uncertain redemption outcomes](docs/errors.md)
- [Public API V2 documentation](https://worldapi.site/docs/v2.html?lang=en)

Keep API tokens, player data, redemption codes and raw webhook bodies out of issues, commits and logs. These examples demonstrate client integration only.

AutoRedeemBot is an independent service. It is not affiliated with or endorsed by Midasbuy, PUBG MOBILE or their publishers.
