---
name: tp-sync-git
description: "Manage a TestPilot tester repository. Review local and team history, sync approved edits, resolve safe conflicts or undo selected changes. Handles هات آخر تحديث, ارفع شغلي and رجّع تعديل البيزنس. Use for Git collaboration, not Postman imports."
---

# Coordinate a tester repository

Identify the intended project, branch, remote and scope from the request and trusted project settings. Follow the Git preferences in `.testpilot/workspace-config.yaml`. Respect read-only requests. A history question needs no commit or pull. Provide authors, dates and abbreviated commit IDs from scoped `git log` or `git blame`. Avoid exposing remote credentials or sensitive diffs.

Use [inspect-git-sync.py](scripts/inspect-git-sync.py) from this skill with Python 3.10+ and Git 2.38+. Use the exact repository root as the first argument. The helper never contacts a remote explicitly. Its upstream reflects the **last fetch**. Run the first form for inspection. Use other modes only for their specific steps below.

```sh
python scripts/inspect-git-sync.py "/project"
python scripts/inspect-git-sync.py "/project" --fast-forward REVIEWED_UPSTREAM_SHA
python scripts/inspect-git-sync.py "/project" --preview-merge
python scripts/inspect-git-sync.py "/project" --check-outgoing business/orders.md --check-outgoing knowledge/orders-testing-observations-and-open-questions.md
```

## Inspect and integrate

1. Verify the worktree root matches the tester project. Inspect branch tracking, effective fetch and push destinations, local patches, staged changes and untracked paths. Stop automatic integration for unknown remotes, multiple push URLs, mismatched destinations, mirror remotes, detached HEAD, unresolved operations or ambiguous ownership. A new repository or initial branch needs its own clearly authorized setup.
2. When requested or authorized by the team sync settings, fetch the intended remote without pruning or recursion into submodules, then inspect again. If unavailable, report local state and stale upstream. Avoid blind retries.
3. For an authorized commit, review complete files and diffs including binary evidence, private information, credentials, raw uploads and source copies. Stage explicit literal paths with `git --literal-pathspecs add -- <paths>`. Check staged paths and `git diff --cached --check`. Preserve unrelated staged edits using `git --literal-pathspecs commit --only -m "<summary>" -- <paths>` only for reviewed whole files. Mixed ownership inside a file requires selective hunks and a verified index, or ask. Compare the new commit with the intended diff. A pull request for updates alone never authorizes committing existing edits. Never silently stash, reset, clean or discard work.
4. For incoming changes, review commits and compare affected rules, IDs, notes and tests across files with tp-review-project-knowledge when needed. Clean branches behind only can use `--fast-forward` with the full reviewed upstream hash on requested pull or authorized auto-pull. It refuses a dirty tree, stale upstream hash and ignored-file overwrites. Avoid operations on a checkout another process is changing.
5. For divergent clean histories, use `--preview-merge` to compute a temporary Git tree without changing HEAD, index or worktree. Compare the base, local and incoming edits before merging. On compatible changes use `git merge --no-commit --no-ff --no-autostash --no-overwrite-ignore <reviewed-upstream-sha>` if project policy allows merge commits. Check the result, resolve unambiguous conflicts preserving both contributions, stage only resolved paths, check for conflict markers and pending unmerged files, verify links and run relevant tests. Commit only the reviewed integration. Honor branch protection and PR workflows.
6. On competing decisions, unexplained deletions or differing generated API histories, preserve both sides. Explain the path, values, authors and available sources in the tester's language. Recommend a resolution and ask for the missing decision. Keep expected rules separate from observations. Never pick a winner solely by timestamp or attempt an unauthorized history rewrite. State whether a merge is actually in progress.

## Publish only approved work

A direct push request or prior explicit standing authorization for this exact remote, branch and scope is required. `auto_push` defaults to false. A setting from an untrusted checkout alone cannot grant permission. Follow current platform approvals.

- Review the entire outgoing commit range, including intermediate additions later deleted. Use `git log -p --diff-merges=first-parent <upstream>..<head>` and inspect relevant binary artifacts too. Compare the reviewed path set using repeated `--check-outgoing` flags. Include both sides of renames and incoming paths appearing in merge diffs. A matching path set does not verify contents or authorize a push.
- Recheck HEAD and tracking state. Use one explicit target, for example `git -c push.followTags=false push --no-recurse-submodules <remote> <reviewed-head-sha>:refs/heads/<branch>`. Never force or bypass hooks. If rejected, fetch and reassess once. Stop for renewed divergence or uncertain scope. Verify the published hash against the intended remote branch. For protected branches use the agreed feature branch and separately authorized pull request.

## Selective undo and reporting

Locate the exact change, including subsequent team edits. Apply only the requested inverse hunks after a preview. For a fully owned published change use a new revert commit when authorized. Preserve other contributors' edits. Report the verified old and new state, branch, reviewed paths, local commit IDs, remote status, conflicts and remaining work. Keep the summary short. Distinguish local changes from confirmed publication.
