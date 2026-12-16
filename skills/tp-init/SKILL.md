---
name: tp-init
description: "Initialize a TestPilot tester workspace in a new or existing folder, add applications, or upgrade its managed instructions. Use for project setup such as جهز مشروع التست or حدث قواعد TestPilot. Skill installation is separate."
---

# Set up the tester's workspace

Use the selected project folder. Inspect its existing instructions, project map and workspace configuration first. Keep unrelated files, team instructions and Git settings. Infer only evident project identity and applications. If details are unavailable, use the folder name provisionally and leave the application list open. Ask when the destination or project identity is ambiguous.

Resolve [the initializer](scripts/initialize-workspace.py) relative to this skill. Run Python 3.10+ with separate quoted arguments. For example, from the skill directory

```sh
python scripts/initialize-workspace.py "/path/to/project" --name "DeliveryX" --app customer-mobile:mobile:Flutter --app driver-mobile --app crm:web --backend Laravel
python scripts/initialize-workspace.py "/path/to/project" --upgrade
```

- Pass each known application separately as `--app english-kebab-slug[:type[:technology]]`. Keep existing slugs stable. Omit uncertain technology or type. Repeating setup adds missing entries without removing existing ones.
- For a workspace upgrade, compare the installed skill with the workspace version. Use `--upgrade` for managed instruction changes. Keep team-specific Markdown outside the generated markers. The config uses JSON-compatible YAML to avoid dependencies.
- On conflicts, inspect both versions, explain the specific mismatch and preserve custom content. Resolve confirmed metadata corrections in the config, rerun to refresh the map and check links. Never reset existing work to force a successful setup.
- Verify the actual changed paths, read the resulting root `AGENTS.md` for this session, and apply it to any remaining requests. Summarize created or updated files in the tester's language, mention any provisional name and suggest a first input such as a screenshot or collection. Do not initialize or publish a remote repository as a side effect.
