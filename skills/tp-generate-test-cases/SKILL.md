---
name: tp-generate-test-cases
description: Design TestPilot cases, checklists and exploratory scenarios from requirements, screen states and API evidence, including «طلعلي تست كيسز» and «اختبر السيناريو ده». Distinguish design requests from requests to actually execute tests.
---

# Design traceable tests

Read the tester's project map and instructions. Identify the requested feature, apps, roles and build. Follow its relevant business rules, screens, known deviations and endpoint references. Check existing cases for overlap. Respect a requested format and language.

1. Establish the expected outcome from a scoped requirement. Label observations and current code separately. For a disputed or missing rule, write an exploratory check with an open question instead of inventing pass criteria.
2. Select representative combinations by risk. Include valid and invalid paths, role and ownership differences, state transitions, boundaries, error recovery, retries and cross-app effects **when relevant**. Use synthetic fixtures and a safe test environment. Include reset instructions for stateful cases.
3. Give each case a descriptive name, priority with a reason, actor, environment, setup, input, numbered actions, verifiable expected result at each relevant checkpoint, and links to the rule, screen and API when known. Reuse project IDs. For new saved cases use unique headings like `### TC-ORD-007`.
4. Mark new designs **Not run**. If the tester requested execution, execute only available, authorized checks with safe fixtures. Report actual evidence per case and identify blocked steps. Keep run-specific data separate from expected results.
5. Return in chat by default. For saved suites, use `testing/test-cases/<module>-<behavior>-test-cases.md` or the existing suite. Link evidence rather than copying it. Keep execution records under `testing/test-runs/` when requested. End edits with the workspace change summary.

Example — Given a confirmed cap of three active orders, design a case starting with two and another starting with three. Verify the resulting active count in each applicable app. Do not invent a status code or message if the requirement only specifies the cap.
