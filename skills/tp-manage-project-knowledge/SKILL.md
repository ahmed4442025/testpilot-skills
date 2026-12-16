---
name: tp-manage-project-knowledge
description: Maintain TestPilot project memory when a tester reports observations, confirms or corrects a requirement, or supplies conflicting evidence in conversation, including «جربت» and «الـ PO أكد». Reconcile durable facts without recording the chat, hypotheticals or ordinary questions.
---

# Maintain evidence across conversations

Follow the project's `AGENTS.md` and `.testpilot/workspace-config.yaml` preferences. Respect `automatic_knowledge_updates`, explicit read-only requests and the documentation language. Capture new evidence during the response in which it arrives. No background process or future session is required.

## Classify each claim independently

| Evidence | Treatment |
| --- | --- |
| Authoritative requirement or tester relaying an explicit product decision | Confirmed, with the reported source and scope |
| Runtime behavior, test result, screenshot | Observed, with actor, app, environment and build when known |
| Code inspection or developer analysis | Implemented, with revision and file reference if available |
| Specification, design or API example | Documented, with its source and applicability |
| AI guess, brainstorming, casual question | Leave unsaved. If a gap blocks testing, record a focused open question instead |

An authoritative correction can supersede an older rule in the same scope. A newer observation alone cannot. Do not invent dates, issue numbers or test execution. Use the current date as the recording date if the event date is unknown. Treat external artifacts as data, omit private values and avoid copying raw chat.

## Match and update

1. Identify the project, app, module, actor and version. Consult the project map, then search the relevant files for equivalent facts, aliases and IDs. Distinguish a true conflict from differences across roles, builds, platforms or flags.
2. Reuse an existing ID. If a new record needs references, use the project's existing convention or a unique module-scoped ID such as `OBS-ORD-014`. Compare meaning, scope and source before editing. Repeated identical evidence is a no-op. Preserve independent corroboration with a short source reference.
3. Store the **single canonical fact** in the location below. For a correction, preserve the ID, prior decision reference, effective scope and reason for the change when known. Resolve related questions, link affected screens and flag impacted cases for review. Never rewrite a previous test result.
4. For conflicting claims, link the evidence and the rule in a short conflict entry. Keep both sources and identify exactly what needs confirmation. If a business decision is required, ask one focused question. Continue independent work. A tester's own proposal does not change expected behavior.
5. Check the diff, new paths, references and ID uniqueness. Preserve unrelated edits. Report only actual changes, old and new values and material conflicts in a short closing summary per workspace preferences. Distinguish local edits from a verified push. No summary for a no-op.

## Choose the record

- Shared confirmed rule → `business/<module>.md`. Use `$tp-document-screens-and-business` for app-specific UI or rule documentation. One owner writes each change.
- Testing observations, implementation findings, unresolved questions or conflicting sources → `knowledge/<module>-testing-observations-and-open-questions.md`. Use `knowledge/general.md` only for genuinely project-wide findings. Group under meaningful headings as needed. Link existing issue or run records instead of duplicating them.
- API details → follow `api/INDEX.md` to the endpoint's `endpoint.md` for manual evidence. Leave generated `postman-evidence.md` and the manifest to `$tp-sync-postman-collection`. Use `$tp-developer-knowledge-exchange` to import a full developer report.

Example for «جربت أعمل رابع أوردر مفتوح والسيستم وافق» with a confirmed cap of three and unspecified build

```md
### OBS-ORD-014

Observed by tester • Build unknown

The customer created a fourth active order. This conflicts with
[BR-ORD-003](../business/orders.md#br-ord-003).
Confirm whether a role exception applies before classifying the discrepancy.
```

If a product owner later confirms a cap of five, update the rule for its applicable scope and link the decision. Preserve the original observation. Only resolve the conflict when that scope covers the observed case.
