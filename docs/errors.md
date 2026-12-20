# Handle errors and reconcile orders

Track the HTTP response, the redemption outcome and webhook delivery separately. For example, a lookup can return HTTP 200 while the saved order contains these fields.

```json
{
  "orderId": "shop-1042",
  "status": "failed",
  "httpStatus": 503,
  "result": {
    "type": "ActivationError",
    "errorCode": "INVALID_CODE"
  }
}
```

Here the lookup succeeded and the redemption failed. Review the submitted code securely. Retrying the lookup only reads the order.

## HTTP responses

| Response | Recommended action |
| --- | --- |
| 202 on submission | Save the returned order ID. Keep the sale pending until the outcome is known. |
| 401 | Check the bearer token and its configuration without logging it. |
| 403 | Confirm that the account has API access. |
| 404 on lookup | Check the account and exact order ID. A lookup on the wrong account cannot establish whether the original request succeeded. |
| 409 | Compare the stored submission with the new request, including the callback URL. Investigate any order ID collision. |
| 422 | Check the request fields, inventory or direct-code selection and public HTTPS callback URL. |
| 429 | Slow submissions and back off. Check whether the account has reached 100 outstanding orders. |

## If a submission times out

1. Keep the original account, order ID and request details. Pause automatic routing to another supplier.
2. Call `GET /v2/orders/{orderId}` with the same account. If necessary, resubmit the identical request with the same ID. Avoid generating a new ID on retry.
3. For `queued` or `processing`, wait for the [webhook](webhooks.md) or check later. For `success`, match the receipt and fulfill once.
4. For `failed`, inspect the result and resolve the cause. For `unknown`, check transaction history and escalate unresolved cases before any new redemption.

Inventory and quota are checked when the order executes. Rotating the token before execution causes a queued order to fail. Plan token changes with outstanding orders in mind.

The [example clients](../README.md) deliberately omit raw result data from console output. Inspect sensitive fields only in your authorized application. See the [API V2 reference](https://worldapi.site/docs/v2.html?lang=en) for response details.
