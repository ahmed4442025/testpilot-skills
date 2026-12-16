# TestPilot 1.0.0

11 مهارة لـ Codex تساعد تيستر الموبايل والـ CRM والـ API يجمع معرفة كل مشروع في فولدر مستقل. [دليل التثبيت والاستخدام بالعربي](documentation/installation-guide.md)

## Quick start

Use Python 3.10+ with no extra packages. Git 2.38+ is needed for collaboration. From the extracted release, preview the installation and then install for the current tester.

```powershell
python -X utf8 installation/manage-testpilot.py install --dry-run
python -X utf8 installation/manage-testpilot.py install
```

Restart Codex, open a **separate product folder**, and start a chat.

> $tp-init جهز مشروع DeliveryX فيه تطبيق عميل وسائق ومطعم وCRM والباك Laravel.

Attach a safe screenshot with the app and screen name, an exported Postman v2 collection or a developer report. Ask “أنا جديد، إيه أهم رحلة للمستخدم؟” in another chat. The assistant uses the files saved in the product. Automatic selection depends on the client and active conversation. There is no background synchronization.

Use `update` or `uninstall` instead of `install` to manage the same profile. Previous files are backed up outside the skills directory. Review customizations if an operation stops. Upgrade project instructions separately via `$tp-init`.

## Engineering notes

Run `python -X utf8 -m unittest discover -s tests -v` in the source tree. Tests use disposable profiles and synthetic data. The optional wrapper check uses PowerShell Core. The Postman archive stores sanitized shapes, so literal-only edits can be deduplicated. Check routes and field names for identifying data before storing evidence. Git publication needs an authorized destination.

- [System architecture](documentation/system-architecture.md)
- [Requirements and phase checks](documentation/acceptance-criteria.md)
- [Delivery progress](documentation/development-progress.md)
- [Behavioral checks for fresh conversations](tests/scenarios/knowledge-management.md)
