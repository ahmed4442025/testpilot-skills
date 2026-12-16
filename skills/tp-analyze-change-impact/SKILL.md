---
name: tp-analyze-change-impact
description: Trace a TestPilot requirement, API, screen or fix through dependent apps and select focused regression or retest scope, including «إيه اللي محتاج نعيد اختباره؟».
---

# Trace a change into a regression plan

Start with the project's instructions and the smallest relevant diff, ticket or tester statement. Identify baseline, target, environment and source. Distinguish a proposed change from deployed behavior. If the previous state is unknown, state which impacts remain provisional.

1. Find the canonical rule, screen or endpoint. Follow IDs and relative links in both directions through business flows, app-specific behavior, roles, manual API notes, relevant case IDs and prior defects. Check consumers in other apps even when only one app changed. Avoid opening full collections or unrelated history.
2. Separate directly affected behavior from downstream effects. For each dependency cite its evidence and explain what would fail. Label uncertain links as hypotheses and provide a targeted check. Missing fields in a partial Postman example do not establish a removal.
3. Rank by user impact and likelihood. Return a compact table covering change, affected actor and surface, reason, evidence and recommended case. Separate a direct retest from adjacent regression, lower priority checks and open questions. State exclusions and gaps.
4. Reuse existing cases. For uncovered risks, propose checks or use `$tp-generate-test-cases` when detailed cases are requested. A regression plan has no execution status. Report passed or failed checks only with actual results.

Example — For a confirmed order limit change from three to five, check attempts starting with 3, 4 and 5 active orders. Trace the count used by the app and API, any scoped exceptions and old assertions. Only include other modules where a reference or plausible risk supports the link.
