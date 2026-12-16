"""Create an additive TestPilot workspace using the standard library."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from string import Template

ASSETS = Path(__file__).resolve().parents[1] / "assets"
CONFIG = Path(".testpilot/workspace-config.yaml")
START = "<!-- testpilot:begin -->"
END = "<!-- testpilot:end -->"
DIRECTORIES = ["applications", "business", "knowledge", "testing", "exchange", "api", ".testpilot"]


def asset(name):
    return (ASSETS / name).read_text(encoding="utf-8").strip()


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1 or any(
        part in value for part in ("\r", "\n", "<", ">")
    ):
        raise ValueError("Expected a nonempty single line without markup")
    return value.strip()


def app_slug(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) or re.fullmatch(
        r"con|prn|nul|aux|com\d|lpt\d", value
    ):
        raise ValueError(f"Invalid application slug: {value!r}")
    return value


def set_fact(record, key, value):
    if value is None:
        return
    if record.get(key) and record[key] != value:
        raise ValueError(f"Conflicting {key} in {CONFIG}. Review the existing value first.")
    record[key] = text(value)


def version(value):
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(value)):
        raise ValueError(f"Invalid TestPilot version: {value}")
    return tuple(map(int, value.split(".")))


def configuration(args, previous, project_folder):
    defaults = json.loads(asset("workspace-config.yaml"))
    if previous is None:
        config = defaults
    else:
        config = json.loads(previous)
        if not isinstance(config, dict) or not isinstance(config.get("testpilot"), dict):
            raise ValueError(f"Unexpected {CONFIG}, refusing to overwrite.")
        for key, target in defaults["testpilot"].items():
            current = config["testpilot"].get(key, "0.0.0")
            if version(current) > version(target):
                raise ValueError("Workspace is newer. Update the installed TestPilot skills first.")
            if current != target and not args.upgrade:
                raise ValueError("Earlier workspace version. Review changes and pass --upgrade.")
        for section, values in defaults.items():
            dest = config.setdefault(section, values.copy())
            if not isinstance(dest, type(values)):
                raise ValueError(f"Invalid {section} in {CONFIG}")
            if isinstance(values, dict):
                for key, value in values.items():
                    dest.setdefault(key, value)
        config["testpilot"].update(defaults["testpilot"])

    project = config["project"]
    set_fact(project, "name", args.name or project.get("name") or project_folder)
    set_fact(config["backend"], "technology", args.backend)
    apps = config["applications"]
    if not all(isinstance(app, dict) for app in apps):
        raise ValueError("Expected application records")
    index = {app_slug(app.get("name")): app for app in apps}
    if len(apps) != len(index):
        raise ValueError(f"Duplicate application in {CONFIG}")
    for spec in args.app:
        parts = spec.split(":")
        if len(parts) > 3:
            raise ValueError("Expected slug[:type[:technology]]")
        slug = app_slug(parts[0])
        if slug not in index:
            index[slug] = {"name": slug}
            apps.append(index[slug])
        for key, value in zip(("type", "technology"), parts[1:]):
            if value:
                set_fact(index[slug], key, value)
    return config


def digest(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def managed(old, body, label, replace=True):
    """Only replace intact generated blocks. Team text outside the block stays byte-identical."""
    newline = "\r\n" if "\r\n" in old else "\n"
    block = f"{START}\n<!-- sha256:{digest(body)} -->\n{body}\n{END}".replace("\n", newline)
    if START not in old and END not in old:
        return old + (newline * 2 if old else "") + block + newline
    prefix, _, tail = old.partition(START)
    section, _, suffix = tail.partition(END)
    lines = section.replace("\r\n", "\n").split("\n")
    if old.count(START) != 1 or old.count(END) != 1 or len(lines) < 4 or lines[0] or lines[-1]:
        raise ValueError(f"Malformed TestPilot markers in {label}")
    current = "\n".join(lines[2:-1])
    if lines[1] != f"<!-- sha256:{digest(current)} -->":
        raise ValueError(f"Edited managed section in {label}. Review custom edits before updating.")
    if current != body and not replace:
        raise ValueError(f"Review managed changes in {label} and pass --upgrade.")
    return prefix + block + suffix


def safe_path(root, relative):
    """Reject link traversal, including Windows directory junctions and hardlinked files."""
    path = root / relative
    for item in (*reversed(path.parents), path):
        try:
            details = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked path refused: {item}")
        if stat.S_ISDIR(details.st_mode):
            continue
        if item != path or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
            raise ValueError(f"Unsafe target: {item}")
    return path


def plan(args, root):
    changes = {}

    def read(relative):
        path = safe_path(root, relative)
        return path.read_bytes().decode("utf-8") if path.exists() else None

    def write(relative, content):
        previous = read(relative)
        if previous != content:
            changes[Path(relative)] = (previous, content)

    previous = read(CONFIG)
    config = configuration(args, previous, root.name)
    if previous is None or json.loads(previous) != config:
        write(CONFIG, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    dirs = [Path(name) for name in DIRECTORIES]
    links = []
    for app in config["applications"]:
        slug = app["name"]
        folder = Path("applications") / slug
        dirs.append(folder)
        info = [text(app[k]) for k in ("type", "technology") if app.get(k)]
        path = folder / "APP.md"
        if read(path) is None:
            write(path, f"# {slug.replace('-', ' ').title()}\n")
        extra = " — " + ", ".join(info) if info else ""
        links.append(f"- [{slug}]({path.as_posix()}){extra}")

    project = config["project"]["name"]
    overview = Template(asset("PROJECT.md")).substitute(
        name=project,
        backend=text(config["backend"].get("technology") or "Unspecified"),
        applications="\n".join(links) or "No applications registered yet.",
    )
    write("PROJECT.md", managed(read("PROJECT.md") or "# Project overview", overview, "PROJECT.md"))
    write("AGENTS.md", managed(read("AGENTS.md") or "", asset("AGENTS.md"), "AGENTS.md", args.upgrade))
    ignored = read(".gitignore") or ""
    missing = [pattern for pattern in asset("workspace.gitignore").splitlines() if pattern not in ignored.splitlines()]
    if missing:
        write(".gitignore", ignored + ("\n" if ignored else "") + "\n".join(missing) + "\n")
    for folder in dirs:
        path = safe_path(root, folder)
        if path.exists() and not path.is_dir():
            raise ValueError(f"Expected a directory at {path}")
    return dirs, changes


def apply(root, dirs, changes):
    for folder in dirs:
        target = safe_path(root, folder)
        if not target.exists():
            target.mkdir(parents=True, exist_ok=True)
            print(f"Created {folder}/")
    for relative, (previous, content) in changes.items():
        target = safe_path(root, relative)
        if previous is None:
            with target.open("x", encoding="utf-8", newline="") as stream:
                stream.write(content)
            print(f"Created {relative}")
        else:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                tmp = Path(stream.name)
            try:
                tmp.write_bytes(content.encode("utf-8"))
                tmp.chmod(stat.S_IMODE(target.stat().st_mode))
                if target.read_bytes() != previous.encode("utf-8"):
                    raise ValueError(f"Concurrent edit at {relative}. Recheck changes.")
                os.replace(tmp, target)
                print(f"Updated {relative}")
            finally:
                tmp.unlink(missing_ok=True)


def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--name")
    parser.add_argument("--app", action="append", default=[], help="slug[:type[:technology]]")
    parser.add_argument("--backend")
    parser.add_argument("--upgrade", action="store_true", help="Refresh intact managed instructions")
    args = parser.parse_args()
    root = Path(os.path.abspath(args.workspace))
    try:
        if root == Path(root.anchor):
            raise ValueError("Select a project folder instead of a drive root")
        if (root / "skills/tp-init/scripts/initialize-workspace.py").exists():
            raise ValueError("Select the tester workspace instead of the TestPilot source repository")
        apply(root, *plan(args, root))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
