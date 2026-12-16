---
name: tp-create-bug-report
description: Draft or update a TestPilot defect record when the tester asks to log or report a problem, including «اعمل تقرير للمشكلة». A casual observation alone belongs in project knowledge.
---

# Record a reproducible defect

Use the project instructions and requested tracker format. Locate the relevant requirement and the tester's evidence. Check existing issues or local records for the same actor, state and symptom before creating another ID.

- Name the app, action and symptom in the title. Include affected role, environment, build, device or browser and frequency when available.
- State setup and minimal ordered steps. Separate steps the tester actually performed from suggested reproduction steps. Label missing facts as unknown. Preserve exact errors after removing identifying details.
- Give **Expected** with a link to its applicable requirement and **Actual** with the source, observed result and safe evidence links. If expected behavior is disputed, mark it for clarification. Do not claim reproduction, a root cause, a fix or a failed test without evidence.
- Describe impact, affected users and any verified workaround. Distinguish suggested severity from scheduling priority. Include a focused retest and adjacent regression check.

For a draft, respond in chat. For a request to save or log locally, follow the project's convention or create `testing/bugs/<module>-<symptom>.md` with a unique heading like `### BUG-ORD-014`. Link the relevant observation and case. Preserve historical results and the team's official tracker ID. Do not send or file externally without authorization. End actual edits with the workspace summary.

Example — «بعد ما المطعم قبل الطلب زرار الإلغاء لسه ظاهر» establishes a visible control. It does not establish that the server accepted a cancellation. Record the narrower symptom and ask for the action result only if needed.
