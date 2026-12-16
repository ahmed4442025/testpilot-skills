# Build a request for the current gap

Write fresh questions in the recipient's language. Give only the context needed to answer them. Specify the project, application, module, request ID, observed symptom or decision and any known release. Use the actual technology if known. Avoid speculative domain checklists.

For each owner choose the smallest useful scope.

- Backend can trace a route through authorization, validation, transaction logic, state transitions and side effects. Ask about limits, error paths or idempotency only where the gap needs them.
- Mobile can trace navigation, conditional controls, local versus server validation, state, cache and fields consumed. Separate platform variants.
- CRM can trace roles, record visibility, filters, export scope and actions from control to request.
- A change investigation should specify base and target revisions when known. Request explicit unknowns when unavailable.

Ask the developer's agent to inspect relevant code read-only and produce a single separate Markdown report named <project>-<module>-<target>-<request-id>-response.md. Require the request ID, version or revision if available, analysis date, concise answers in question order, file and symbol evidence for each important claim, contradictions and unknowns. Separate implemented behavior, documented intent and inference. No production changes, raw user data, secrets or unrelated source dumps.

For example, given a paid order with a missing Cancel control, a mobile agent could trace which returned field controls visibility. A backend agent could explain where that field is set for the relevant role and status. If the mobile trace already answers the question, do not ask for it again.
