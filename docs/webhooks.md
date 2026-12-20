# Receive V2 redemption results

Set `webhookUrl` to a public HTTPS endpoint on port 443 that accepts POST directly. Redirects are not followed. Store your order before submitting it so a fast notification can be matched even if your checkout is still waiting for HTTP 202.

## Verify the original bytes

Use [verify_event](../examples/python/webhook.py) in a server-side handler. Pass the untouched body as bytes, a header mapping with string values and the original API token used to submit the order. Catch `ValueError` and reject invalid notifications without updating the sale. The helper verifies signatures and parses events. Your application handles HTTP and persistence.

1. Check `X-Worldapi-Timestamp` as Unix seconds. Reject timestamps more than 300 seconds from your server clock.
2. Compute HMAC-SHA256 with the API token as key and the literal text `worldapi-v2-webhook` as message. Use the raw 32-byte digest as the signing key.
3. Join the timestamp header in ASCII, a single period and the exact request bytes. Compute HMAC-SHA256 over that message using the signing key.
4. Compare `sha256=` followed by the lowercase hex digest with `X-Worldapi-Signature` in constant time. Parsing and reformatting JSON before verification can change the bytes.
5. Parse the verified JSON and check that `X-Worldapi-Event` matches `eventId`.

Run the offline tests from the repository root with `python3 examples/python/test_webhook.py`. They generate a temporary key and make no network requests.

## Process a verified event

An illustrative success notification with selected receipt fields follows.

```json
{
  "orderId": "shop-1042",
  "eventId": "example-event-42",
  "status": "success",
  "httpStatus": 200,
  "result": {
    "type": "ActivationReceipt",
    "id": 123,
    "playerId": "5123456789",
    "amount": 60
  }
}
```

- Match the account and order ID to the stored sale. Check the player and expected amount before fulfilling a successful order. Hold mismatches for review.
- In one database transaction, record the unique event ID and update the order. Queue fulfillment once per account and order ID. Apply the same guard to status lookups that race with webhooks.
- For `failed` or `unknown`, follow the [reconciliation guide](errors.md). Keep receipt contents private. Results may contain a redemption code.
- Return HTTP 2xx after durable storage, including for a verified duplicate already saved. If storage is unavailable, return a failure so delivery can be retried.

## Recover a missing callback

The [V2 reference](https://worldapi.site/docs/v2.html?lang=en) lists notification retries after 10 seconds, 1 minute, 5 minutes, 30 minutes, 2 hours, 6 hours and 12 hours. The event ID stays the same. A delivery retry does not execute another redemption.

Use `GET /v2/orders/{orderId}` to check `webhookAttempts` and `webhookStatus` (`pending`, `sent` or `exhausted`). If delivery is exhausted, reconcile using the order's own `status` and `result`. Check the receiver before submitting more orders.

[Back to the API examples](../README.md)
