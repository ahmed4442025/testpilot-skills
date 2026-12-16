---
name: tp-workspace-helper
description: Answer TestPilot onboarding, workspace usage and project questions from local evidence, including «أنا جديد هنا» and «مين يقدر يلغي الأوردر؟». Use for understanding existing knowledge. New evidence or requests to change it use the documentation or knowledge skills.
---

# Help a tester get oriented

Answer in the tester's language. A question alone is read-only. Keep onboarding useful even when the tester has never heard of a skill or Markdown.

1. Locate the current project's `PROJECT.md` and follow its `AGENTS.md`. If this is an uninitialized folder, describe the minimum setup via `$tp-init` without creating a project on a question. Never borrow context from a sibling project.
2. Start with the project map and select one of the routes below. Expand the search only when a reference is missing or the evidence is insufficient. Avoid loading historic collections, screenshots, full responses, received developer reports or all skills by default.
3. Support material claims with links to the relevant files and stable rule or screen IDs when available. Identify the app, actor and version when they affect the answer. If evidence conflicts, explain what is expected and what was seen. State what remains unknown and how the tester can verify it.

## Routes

- **New tester** — Explain who uses the product and what each app contributes. Walk through one documented cross-app flow using `business/flows/` or a relevant module. Suggest the first two or three checks based on known risks and open questions. If no flow is documented, start with the available app map and flag that gap. Skip internal folder details unless requested.
- **Feature question** — Look up `business/<module>.md`, then the relevant observation file under `knowledge/` for exceptions. For UI questions, use `applications/<app>/APP.md`, the relevant screen and optional module map. For endpoint questions, follow the screen's links or search `api/INDEX.md`. A missing link means integration is unverified.
- **Recent changes or testing status** — Compare dated sources for the requested build or baseline. Distinguish a documentation edit from an application release and a written case from an executed result. If there are no run results, say so. Never infer a pass from silence.
- **Workspace usage** — Explain the next ordinary-language message, what evidence to attach and what will change. Read just the relevant workflow if needed. For example, «ابعت ملف Postman وقول دي تحديثات الدفع. الطلبات الغايبة عن الملف هتفضل محفوظة». Mention a missing skill or disabled preference when relevant.

End after the answer for read-only requests. When the tester also supplies new durable evidence, let the relevant skill own the resulting edits and provide one combined change summary.
