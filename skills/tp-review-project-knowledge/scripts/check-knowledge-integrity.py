"""Read-only checks for live TestPilot Markdown documents, using Python 3.10+."""

import argparse
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote


LIVE = {"business", "applications", "knowledge", "testing/test-cases", "testing/bugs"}
SKIP = {"archive", "archives", "history", "historical", "screenshots", "evidence"}
ID = r"(?:BR|SCR|OBS|IMP|TC|BUG|FLOW|API|MOD|CON|CONFLICT|REQ|Q)-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+"
DECLARATION = re.compile(rf"^ {{0,3}}#{{1,6}}\s+({ID})(?=\s|$|:)")
LINK = re.compile(r'\[[^]]*\]\(\s*(?:<([^<>]+)>|([^\s()<>]+))(?:\s+["\'][^"\']*["\'])?\s*\)')
FENCE = re.compile(r"^ {0,3}(```+|~~~+)")


def local_target(root, path):
    """Reject escapes and links, including Windows junctions, before reading."""
    path = Path(os.path.abspath(path))
    if not path.is_relative_to(root):
        return None
    part = root
    for name in path.relative_to(root).parts:
        part = part / name
        try:
            info = part.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return None
    return path


def documents(root):
    for name in ("PROJECT.md", "api/INDEX.md"):
        path = local_target(root, root / name)
        if path and path.is_file():
            yield path
    for name in sorted(LIVE | {"api/endpoints"}):
        folder = local_target(root, root / name)
        if not folder or not folder.is_dir():
            continue
        for parent, dirs, files in os.walk(folder, onerror=raise_error):
            dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP
                             and not d.startswith(".") and local_target(root, Path(parent) / d))
            for file in sorted(files):
                if not file.endswith(".md") or (name == "api/endpoints" and file != "endpoint.md"):
                    continue
                path = local_target(root, Path(parent) / file)
                if path and path.is_file():
                    yield path


def raise_error(error):
    raise error


def prose(path):
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
        elif match := FENCE.match(line):
            fence = match[1]
        elif not line.startswith(("    ", "\t")):
            yield number, re.sub(r"(`+).*?\1", "", line)


def check(root):
    declarations = {}
    links = []
    anchors = {}
    for path in documents(root):
        anchors[path] = set()
        for number, line in prose(path):
            where = f"{path.relative_to(root).as_posix()}:{number}"
            if match := DECLARATION.match(line):
                key = match[1]
                if key in declarations:
                    yield f"{where} duplicate {key}, first at {declarations[key]}"
                else:
                    declarations[key] = where
                if line[match.end():].strip(" #") == "":
                    anchors[path].add(key.lower())
            for match in LINK.finditer(line):
                dest = match[1] or match[2]
                if re.match(r"[a-zA-Z][\w+.-]*:|[/\\]", dest):
                    continue
                address, _, anchor = dest.partition("#")
                name = unquote(address.split("?")[0])
                if ":" in name or name.startswith(("/", "\\")) or "\x00" in name:
                    yield f"{where} invalid local target"
                    continue
                target = local_target(root, path.parent / name if name else path)
                if not target:
                    yield f"{where} unsafe local target"
                elif not target.exists():
                    yield f"{where} missing {name}"
                elif re.fullmatch(ID, anchor, re.I):
                    links.append((where, target, anchor.lower()))
    for where, target, anchor in links:
        if target in anchors and anchor not in anchors[target]:
            yield f"{where} missing ID anchor #{anchor} in {target.relative_to(root)}"


def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    root = parser.parse_args().workspace.resolve()
    try:
        project = local_target(root, root / "PROJECT.md")
        if not project or not project.is_file():
            parser.error("Expected a TestPilot workspace containing PROJECT.md")
        findings = list(check(root))
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(f"Review incomplete: {error}")
    for issue in findings:
        print(issue)
    print(f"Knowledge integrity findings: {len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
