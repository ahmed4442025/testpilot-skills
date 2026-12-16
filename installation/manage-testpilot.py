"""Install a reviewed local TestPilot release, preserving unrelated and edited skills."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
SKILLS = (
    "tp-init",
    "tp-workspace-helper",
    "tp-document-screens-and-business",
    "tp-manage-project-knowledge",
    "tp-sync-postman-collection",
    "tp-developer-knowledge-exchange",
    "tp-sync-git",
    "tp-review-project-knowledge",
    "tp-generate-test-cases",
    "tp-create-bug-report",
    "tp-analyze-change-impact",
)


def check_path(path):
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked path requires review: {item}")


def fingerprint(directory):
    check_path(directory)
    if not directory.is_dir():
        raise ValueError(f"Expected a skill directory at {directory}")
    files = {}
    for folder, dirs, names in os.walk(directory, onerror=raise_walk_error):
        parent = Path(folder)
        for name in dirs + names:
            check_path(parent / name)
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            path = parent / name
            if path.suffix != ".pyc":
                if not path.is_file():
                    raise ValueError(f"Unsupported file {path}")
                files[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def raise_walk_error(error):
    raise error


def plan(home, action):
    state = home / "testpilot-installation.json"
    check_path(state)
    installed = {}
    if state.exists():
        data = json.loads(state.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("product") != "TestPilot" or not isinstance(data.get("skills"), dict):
            raise ValueError("Unrecognized installation record")
        installed = data["skills"]
        if set(installed) - set(SKILLS):
            raise ValueError("Use the matching TestPilot release to manage all installed skills")
    elif action == "update":
        raise ValueError("No installation record. Run install first.")
    version = (SOURCE / "VERSION").read_text().strip()
    target = home / "skills"
    check_path(target)
    if target.resolve() == (SOURCE / "skills").resolve():
        raise ValueError("Keep the installation separate from the source")
    desired, changes = {}, []
    for name in SKILLS:
        dest, src = target / name, SOURCE / "skills" / name
        check_path(dest)
        if action == "uninstall" and name not in installed:
            continue
        actual = fingerprint(dest) if dest.exists() else None
        if actual is not None and actual != installed.get(name):
            raise ValueError(f"Preserving unowned or edited skill {dest}. Review local changes first.")
        if action != "uninstall":
            desired[name] = fingerprint(src)
            if "SKILL.md" not in desired[name] or f"name: {name}" not in (src / "SKILL.md").read_text(encoding="utf-8").splitlines():
                raise ValueError(f"Invalid skill package {name}")
        if actual != desired.get(name):
            if actual is not None and action == "install":
                raise ValueError("An older installation exists. Use update.")
            changes.append((name, actual))
    record = {"product": "TestPilot", "version": version, "skills": desired} if desired else None
    return state, record, changes


def manage(home, action, dry_run):
    state, record, changes = plan(home, action)
    content = json.dumps(record, sort_keys=True, indent=2) + "\n" if record else None
    before = state.read_text(encoding="utf-8") if state.exists() else None
    if not changes and before == content:
        print("Already up to date.")
        return
    for name, _ in changes:
        print(action, name)
    if dry_run:
        print("Preview only.")
        return
    skills = home / "skills"
    skills.mkdir(parents=True, exist_ok=True)
    lock = home / ".testpilot-install.lock"
    lock.touch(exist_ok=False)
    try:
        if plan(home, action) != (state, record, changes):
            raise ValueError("Installation changed during review. Retry.")
        with tempfile.TemporaryDirectory(prefix=".testpilot-stage-", dir=home) as temp:
            stage = Path(temp)
            for name, _ in changes:
                if record:
                    shutil.copytree(SOURCE / "skills" / name, stage / name,
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                    if fingerprint(stage / name) != record["skills"][name]:
                        raise ValueError(f"Copy failed verification for {name}")
            if content:
                (stage / "installation.json").write_text(content, encoding="utf-8")
            backup = None
            if state.exists() or any(old is not None for _, old in changes):
                backup = Path(tempfile.mkdtemp(prefix="testpilot-backup-", dir=home))
                print("Prior files retained at", backup)
            moves = []

            def move(src, dest):
                if dest.exists():
                    raise ValueError(f"Destination already exists: {dest}")
                src.rename(dest)
                moves.append((dest, src))

            try:
                for name, old in changes:
                    dest = skills / name
                    if old is not None:
                        if fingerprint(dest) != old:
                            raise ValueError(f"Concurrent edits in {name}")
                        move(dest, backup / name)
                    if record:
                        move(stage / name, dest)
                if state.exists():
                    move(state, backup / state.name)
                if content:
                    move(stage / "installation.json", state)
            except Exception:
                for src, dest in reversed(moves):
                    src.rename(dest)
                raise
    finally:
        lock.unlink(missing_ok=True)
    print("Completed. Restart Codex to refresh skill discovery.")


def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "update", "uninstall"))
    parser.add_argument("--codex-home", type=Path, default=os.getenv("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Python 3.10+ is required")
    try:
        manage(Path(os.path.abspath(args.codex_home.expanduser())), args.action, args.dry_run)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
