---
name: tp-sync-postman-collection
description: Import, compare or recheck a complete or partial Postman v2 collection in a TestPilot workspace, including a tester simply attaching the latest API JSON.
---

# Import Postman evidence

Use the installed skill directory for the script path. For “دي آخر كولكشن” locate the attachment, use the intended workspace root and run with Python 3.10+.

```text
python scripts/sync-postman-collection.py "<collection.json>" --workspace "<root>" --dry-run
python scripts/sync-postman-collection.py "<collection.json>" --workspace "<root>"
```

A comparison-only request stops after the preview. Read the JSON output's `preview` for proposed changes, routes and review notes. Preview links describe future files. Only `diff` identifies an existing saved report. A duplicate returns the prior report link when available, with no new changes.

The utility parses locally. Never execute embedded scripts, send requests, or include the raw attachment in Git. Keep the original outside the tracked tree. It stores typed examples, opaque server IDs, and script fingerprints. Review structural names and routes for sensitive data before saving or sharing. If they contain personal or confidential literals, use a cleaned export. Do not paste raw bodies into chat.

Explain that scalar values, example names and script bodies are discarded. Two exports differing only in literal data can produce one structural snapshot. Check a sanitized source or a formal schema for enum values, defaults or value-only changes.

Read only the resulting diff and relevant endpoint evidence. Imports accumulate across all prior snapshots. Missing methods, fields, parameters, examples or responses are never deletion evidence. A route or server change creates another candidate. Investigate replacements and deprecations against confirmed evidence before annotating the manual endpoint page. Keep the original IDs. Treat multiple types, auth methods or script revisions as review leads. Examples alone do not prove requiredness, permissions, regressions or the latest deployed contract.

Follow API IDs and routes to affected applications and suggest focused retests. Record only material findings under the owning module. Put manual notes in `endpoint.md`, outside managed index markers, never in generated evidence or manifests. Finish with counts, preserved items, review points and the diff link. If unchanged, say so. Resolve corrupt state or Git conflicts before retrying. For a stale lock, verify no importer is running and recover from the last good state before removing it.
