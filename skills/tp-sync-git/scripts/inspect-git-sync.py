"""Inspect a tester clone against its last fetched upstream. Never fetch, commit or push."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

OPERATIONS = {
    "MERGE_HEAD": "merge",
    "REBASE_HEAD": "rebase",
    "rebase-apply": "rebase or am",
    "rebase-merge": "rebase",
    "CHERRY_PICK_HEAD": "cherry-pick",
    "REVERT_HEAD": "revert",
    "BISECT_START": "bisect",
    "sequencer": "sequencer",
}


class Repository:
    def __init__(self, root):
        self.root = root.resolve(strict=True)
        if any(os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")):
            raise ValueError("Refusing to inspect an overridden Git checkout")
        top = self.git("rev-parse", "--show-toplevel")
        if Path(top).resolve() != self.root:
            raise ValueError("Select the repository root explicitly")

    def run(self, *args, valid=(0,)):
        result = subprocess.run(
            ["git", "--no-optional-locks", *args], cwd=self.root, capture_output=True,
            env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1"),
        )
        if result.returncode not in valid:
            # Git's stderr may include credential-bearing remote URLs.
            raise ValueError(f"git {args[0]} failed ({result.returncode}). Inspect locally before retrying.")
        return result.stdout.decode("utf-8"), result.returncode

    def git(self, *args, **kwargs):
        return self.run(*args, **kwargs)[0].rstrip("\r\n")

    def oid(self, ref):
        return self.git("rev-parse", "-q", "--verify", ref, valid=(0, 1)) or None

    def status(self):
        branch = self.git("symbolic-ref", "--quiet", "--short", "HEAD", valid=(0, 1))
        head, upstream = self.oid("HEAD"), None
        upstream_ref = ""
        if branch and head:
            upstream_ref = self.git("for-each-ref", "--format=%(upstream)", "refs/heads/" + branch)
            if upstream_ref:
                upstream = self.oid(upstream_ref)
        # NUL termination preserves spaces, newlines and Unicode in every filename.
        files = self.git("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all")
        git_dir = Path(self.git("rev-parse", "--absolute-git-dir"))
        operations = sorted({name for key, name in OPERATIONS.items() if (git_dir / key).exists()})
        ahead = behind = None
        state = "detached" if not branch else "unborn" if not head else "no-upstream"
        if upstream:
            counts = self.git("rev-list", "--left-right", "--count", head + "..." + upstream)
            ahead, behind = map(int, counts.split())
            if ahead and behind:
                state = "diverged"
            elif ahead:
                state = "ahead"
            elif behind:
                state = "behind"
            else:
                state = "current"
        return {
            "branch": branch or None, "head": head, "upstream_ref": upstream_ref or None,
            "upstream": upstream, "state": state, "ahead": ahead, "behind": behind,
            "operations": operations, "changes": [s for s in files.split("\0") if s],
        }

    def inspect(self, args):
        info = self.status()
        if not any((args.preview_merge, args.fast_forward, args.check_outgoing)):
            return info
        if info["changes"] or info["operations"]:
            raise ValueError("Stop for a dirty tree or an in-progress Git operation")
        head, upstream = info["head"], info["upstream"]
        if not head or not upstream:
            raise ValueError("A current branch and known tracked upstream are required")
        if args.fast_forward:
            if info["state"] != "behind" or upstream != args.fast_forward:
                raise ValueError("Expected a clean behind-only branch and exact reviewed upstream hash")
            self.git("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", upstream)
            after = self.status()
            if after["head"] != upstream or after["changes"]:
                raise ValueError("Unexpected post-merge state. Inspect the working tree before continuing.")
            after["previous_head"] = head
            return after
        if args.preview_merge:
            if info["state"] != "diverged":
                raise ValueError("Preview requires diverged histories")
            output, code = self.run(
                "merge-tree", "--write-tree", "-z", "--name-only", "--no-messages", head, upstream,
                valid=(0, 1),
            )
            parts = output.split("\0")
            info.update(merge_clean=code == 0, conflict_paths=[path for path in parts[1:] if path])
            return info
        if info["state"] != "ahead":
            raise ValueError("Expected an ahead-only branch. Sync first.")
        # Inspect every reachable outgoing commit, including transient files and both paths of renames.
        names = self.git(
            "log", "-z", "--format=", "--name-only", "--no-renames", "--diff-merges=first-parent",
            upstream + ".." + head,
        )
        paths = {path for path in names.split("\0") if path}
        if not paths or paths != set(args.check_outgoing):
            raise ValueError("Outgoing paths differ from the exact reviewed set. Inspect the full commit range.")
        info["scope_matches"] = True
        info["outgoing_paths"] = sorted(paths)
        return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--preview-merge", action="store_true", help="Compute an unreferenced tree in Git 2.38+")
    actions.add_argument("--fast-forward", metavar="REVIEWED_UPSTREAM_SHA")
    actions.add_argument("--check-outgoing", action="append", metavar="REVIEWED_PATH")
    args = parser.parse_args()
    try:
        print(json.dumps(Repository(args.workspace).inspect(args), indent=2))
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
