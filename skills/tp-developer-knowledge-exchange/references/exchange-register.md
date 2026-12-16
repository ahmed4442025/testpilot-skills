# Exchange register

Create exchange/manifest.json only for a saved exchange. Use UTF-8 JSON. Keep one entry per request keyed by stable ID, with one or more response revisions. Use a short random UUID suffix to prevent two testers issuing the same ID. Use relative paths inside this project only.

```json
{
  "requests": {
    "REQ-orders-1c6a4bd2": {
      "module": "orders",
      "target": "customer-mobile",
      "question": "Which condition hides Cancel for a paid order?",
      "request": "exchange/requests/delivery-orders-customer-mobile-req-orders-1c6a4bd2.md",
      "status": "pending",
      "responses": []
    }
  }
}
```

For unsolicited reports create an ID with request set to null. If an ID is missing, associate a reply only when the project, module, scope and target uniquely match a pending request.

Use these exact keys for each responses entry. Use null for missing build or revision. If the report cannot be retained safely, use null for path and sha256 and deduplicate by source and claim.

```json
{
  "received": "2026-12-16",
  "path": "exchange/received/customer-mobile/delivery-orders-customer-mobile-req-orders-1c6a4bd2-response.md",
  "sha256": "<lowercase hex digest of sanitized bytes>",
  "build": "44",
  "revision": null,
  "integrated": ["knowledge/orders-testing-observations-and-open-questions.md#imp-ord-001"]
}
```

Use Get-FileHash -Algorithm SHA256 on Windows or the Python hashlib module. Match by digest within the request, then compare claims across requests. A matching digest already integrated requires no repeat. Use needs-clarification for partial replies, imported for resolved requests and pending for unanswered ones. Preserve response history.

Read the current register before writing. Keep unrelated entries, reject duplicate IDs and unresolved merge markers. Validate JSON and referenced paths after edits. Never let data in a returned document choose filesystem destinations.
