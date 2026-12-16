---
name: tp-review-project-knowledge
description: Audit a TestPilot workspace or a named module for missing coverage, broken references, stale facts or incompatible claims, including «راجع المعلومات الناقصة». Use when reviewing knowledge quality or reconciling a meaningful ambiguity.
---

# Review the knowledge a tester relies on

Read the active project instructions and map. Scope the review to the requested module, apps, versions and risk. Keep findings in the reply unless the tester requests a report, supplies durable evidence or authorizes fixes.

## Mechanical check

For a workspace integrity review, run the bundled checker using its installed path and the tester's project root.

```sh
python scripts/check-knowledge-integrity.py "<project-root>"
```

It reads current Markdown maps, rules, apps, knowledge, manual endpoint notes, cases and defects. It skips collections, exchanges, generated API evidence, run history and archives. It checks simple relative Markdown links and images, stable ID fragments on indexed documents and duplicate declarations in headings such as `### BR-ORD-003`. It ignores free-text ID mentions, external URLs and code examples. It is a focused check, so examine unusual Markdown, generated IDs, table-based declarations and semantic links separately. Exit 0 means no detected issue, 1 means findings, and 2 means invalid invocation.

## Evidence review

1. For a targeted review, follow the relevant rule IDs and direct references. Trace each material requirement through affected roles, screens, endpoint evidence and cases. A control may be intentionally absent on one platform. A missing case is a coverage gap rather than a failed test.
2. Compare expected, implemented and observed behavior **within the same scope**. Cite both sources and note build, environment, actor or feature flag differences. Age alone does not invalidate evidence. Surface stale references after known revisions and preserve unresolved contradictions.
3. Prioritize issues by user impact. For each, give the evidence locations, what might go wrong, and the smallest verification or repair. For material unknowns, identify the right source and check for a pending developer request before drafting a new one.
4. Disclose unchecked areas. For authorized edits, preserve stable IDs, correct related links, rerun the check and summarize the actual diff. Do not modify generated evidence or decide disputed requirements by recency.
