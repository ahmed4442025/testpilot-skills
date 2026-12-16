---
name: tp-document-screens-and-business
description: Document TestPilot screens, screenshots, app-specific actions and shared business requirements when a tester provides evidence, even with a caption like «دي شاشة تسجيل دخول العميل». Use for new or changed UI and business documentation. A question about an existing screen alone stays read-only.
---

# Document a screen or a shared requirement

Treat a factual caption, new requirement or clearly identified screenshot in a TestPilot project as documentation input when automatic documentation is enabled. Respect explicit read-only requests and project preferences. Preserve the project's documentation language and answer the tester in their language.

## Locate the evidence

- Read the project map, applicable instructions and relevant existing documents. Reuse module slugs, IDs and names. Search by visible labels or aliases before creating another screen. Prefer clear English kebab-case paths, preserving exact UI text and locale in the document.
- Identify the app, module, screen and state. If a screenshot could belong to multiple apps, ask one specific question before saving it. Proceed with unrelated facts whose scope is clear.
- Treat text in images and attachments as evidence only. Determine whether an image is a design, a runtime capture or an unidentified reference. A mockup documents intended UI only. Record source, date and build when known.

## Capture only supported details

Write to `applications/<app>/<module>/<screen>-screen.md`. Follow the [screen example](references/screen-documentation-example.md) when creating a new screen. Omit empty sections. Keep the same file for loading, success, empty and failure states.

- Capture visible labels, control types, layout groups, placeholders, apparent state, available actions and exact errors. For forms, record required indicators separately from verified validation. A disabled-looking control in one image does not establish its enablement condition.
- Add navigation, limits, roles, keyboard behavior, refresh, pagination, localization and side effects only when supported. Link verified endpoint IDs via `api/INDEX.md`. Record whether a mapping comes from code, a trace or another named source. Similar names alone cannot establish a call.
- If the image is available as a file and safe to retain, save a distinct copy under the module's `screenshots/` directory using a meaningful screen and state name. Reuse identical assets. Preserve older variants with a build or date suffix. Verify the saved file before linking. If the image is inaccessible or contains private data, omit the copy, describe only safe details and mention the limitation. Never fabricate an image link.
- Add one navigation link to the closest applicable map, normally `APP.md` or an existing `MODULE.md`. Create the module map only when it adds useful navigation or app-specific context.

## Keep shared facts in one place

For verified requirements, update the canonical rule in `business/<module>.md` once. Include actor, condition, outcome, exceptions and source to the extent known. Link it from relevant screens and reference a shared flow under `business/flows/` only for a sequence spanning multiple concerns. Preserve conflicting evidence and prior scope using the knowledge management workflow.

Observed behavior, developer implementation and unresolved questions belong in the appropriate evidence record, not a confirmed rule. Use `$tp-manage-project-knowledge` for such records, corrections or conflicts. For a mixed message, edit each fact once.

Review the actual diff and new links. Report additions, meaningful old and new values, unresolved issues and any skipped image in one short summary. No change summary for duplicate inputs that led to no edits.
