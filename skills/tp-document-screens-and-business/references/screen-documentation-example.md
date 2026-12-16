# Example for a customer order screen

Illustrative values only. Here the tester supplied a runtime capture, a network trace and a confirmed rule. Omit claims and links lacking corresponding artifacts in the real project.

File `applications/customer/orders/order-details-screen.md`

```md
# Order details

### SCR-ORD-003

Customer · Android build 112 · Arabic

## Pending order

[Runtime capture](screenshots/order-details-pending-build-112.png) supplied by the tester on 2026-12-16.

| Element | Visible text | Evidence |
| --- | --- | --- |
| Status | قيد الانتظار | Runtime capture |
| Button | إلغاء الطلب | Visible in the pending state |

## Related behavior

- [Cancellation eligibility BR-ORD-001](../../../business/orders.md#br-ord-001)
- [API-ORD-005](../../../api/INDEX.md) fetched order details on screen entry in the tester's build 112 trace. The cancellation action was outside the trace.
```

For a second screenshot showing a validation error, append that state and its source to the existing screen. Do not infer a universal validation limit from one rejected example.
