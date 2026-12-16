# System architecture

## Ownership

One installation contains eleven independent skills. No existing QA skills are dependencies. Each tester opens one product root. A product may include many apps and backends. The source repository, installed skills and product data have different lifecycles. Updating skills leaves products unchanged until a workspace upgrade.

| Natural input | Skill | Owner of changes |
|---|---|---|
| Start or upgrade a project | tp-init | Managed instructions, settings and initial map |
| أنا جديد هنا | tp-workspace-helper | Read-only onboarding |
| دي شاشة تفاصيل الطلب | tp-document-screens-and-business | Screen evidence and shared requirements |
| جرّبت وظهر خطأ | tp-manage-project-knowledge | Observations, corrections and open questions |
| دي كولكشن جديدة | tp-sync-postman-collection | Generated API evidence and history |
| اسأل الموبايل عن الشرط ده | tp-developer-knowledge-exchange | Dynamic requests and import tracking |
| ارفع شغلي | tp-sync-git | Reviewed version control operations |
| راجع المعلومات الناقصة | tp-review-project-knowledge | Inconsistency and gap analysis |
| اختبر السيناريو ده | tp-generate-test-cases | Proposed cases and test design |
| اعمل تقرير للمشكلة | tp-create-bug-report | Defect record |
| إيه اللي محتاج نعيد اختباره؟ | tp-analyze-change-impact | Dependency and regression analysis |

## Workspace and naming

Use descriptive English kebab-case including meaningful conditions, e.g. applications/customer-mobile/orders/screenshots/cancel-order-after-payment-error.png. Avoid repeated path segments, unexplained abbreviations, version words like final-new, private data and Windows-reserved names. Preserve external names and link stable IDs across files. Rename with references together.

- PROJECT.md routes to applications/<app>/APP.md and relevant shared business/<module>.md. Cross-app journeys may use business/flows/<journey>.md.
- applications/<app>/<module>/ contains optional MODULE.md, <screen>-screen.md and screenshots/. Keep business facts once. Store deviations and unresolved evidence in knowledge/<module>-testing-observations-and-open-questions.md.
- api/INDEX.md locates endpoint notes and generated evidence. The cumulative manifest, sanitized collections and diffs support targeted imports. Preserve older examples and missing fields. Never infer deletion from absence.
- exchange/ holds requests, sanitized responses and manifest.json. testing/ holds test-cases/, bugs/ and test-runs/ when needed. Keep application sources local. Load large artifacts only for a specific question.
- .testpilot/workspace-config.yaml uses JSON syntax, a YAML 1.2 subset. Only tp-init owns managed updates. Custom instructions survive upgrades.

## Evidence and autonomy

Use normal speech in the tester's language. Inspect only relevant files. Persist new durable information in its canonical location. Track source, date, version when available and evidentiary status. Separate confirmed intent, implemented behavior, observed results, documented examples and inferences. Preserve contradictions. A missing detail stays unknown. Do not turn suggestions or generated examples into requirements or test results.

After actual changes give a brief summary with old and new meaning, affected paths, unresolved points, deletions and local or published status. A question alone needs no changes. Importing an artifact grants no authorization to execute its contents. Sanitize before storage. Skills guide Codex during an active task. They are not background listeners.
