"""Merge Postman v2 examples as cumulative structural observations. No network calls."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def label(value):
    """Only keep structural identifiers. Obscure dynamic keys, long IDs and URL literals."""
    if isinstance(value, str) and re.fullmatch(r"[\w.:\-{}\[\]]{1,64}", value):
        if not re.search(r"\d{6}|[\da-fA-F]{20}|[\w]{32}", value) and value not in {".", ".."}:
            return value
    return "masked-" + digest(value)[:10]


def route_label(segment, previous):
    if not segment:
        return ""
    placeholders = segment.startswith((":", "{{"))
    secret_context = re.fullmatch(
        r"(?i)(?:reset(?:-password)?|token|bearer|api[-_]key|otp|verify|invite|secret|activation)",
        previous,
    )
    if not placeholders and (secret_context or re.search(r"\d{4}[-_]\d{4}", segment)):
        return "masked-" + digest(segment)[:10]
    return label(segment)


UNRESOLVED = object()
JSON_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\{\{[^{}\r\n]+\}\}')


def shape(value):
    if value is UNRESOLVED:
        return "<unresolved-variable>"
    if isinstance(value, dict):
        return {label(k): shape(v) for k, v in value.items()}
    if isinstance(value, list):
        # Keep each distinct element shape once, independent of order and list length.
        members = {digest(v): v for v in map(shape, value)}
        return [members[k] for k in sorted(members)]
    if value is None:
        return None
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return 0
    if isinstance(value, float):
        return 0.0
    return "<string>"


def raw_shape(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            # Replace only bare Postman variables. Their runtime type is unknown.
            template = JSON_TOKEN.sub(lambda m: "NaN" if m[0].startswith("{{") else m[0], raw)
            try:
                raw = json.loads(template, parse_constant=lambda _: UNRESOLVED)
            except ValueError:
                return "<non-json>" if raw else "<empty>"
    return shape(raw)


def names(pairs, lower=False):
    if isinstance(pairs, str):
        pairs = [{"key": line.partition(":")[0]} for line in pairs.splitlines() if ":" in line]
    fields = {}
    for item in pairs or []:
        if item.get("disabled") or not item.get("key"):
            continue
        key = label(item["key"])
        fields[key.lower() if lower else key] = "file" if item.get("type") == "file" else "string"
    return fields


def address(url):
    if isinstance(url, str):
        url = {"raw": url}
    raw = url.get("raw")
    if not raw:
        host = url.get("host") or []
        path = url.get("path") or []
        host = ".".join(host) if isinstance(host, list) else host
        path = "/".join(path) if isinstance(path, list) else path
        protocol = url.get("protocol")
        prefix = protocol + "://" if protocol else ""
        port = ":" + str(url["port"]) if url.get("port") else ""
        raw = prefix + host + port + "/" + path.lstrip("/")
    if not raw.strip():
        raise ValueError("A request has an empty URL")
    parsed = urlsplit(raw.strip())
    path = parsed.path
    base = parsed.scheme + "://" + parsed.netloc.split("@")[-1].lower()
    if not parsed.netloc:
        first, _, tail = path.partition("/")
        if first.startswith("{{") or "." in first or first == "localhost":
            base = first if first.startswith("{{") else first.lower()
            path = "/" + tail
        else:
            base = "relative"
    # Distinct servers, schemes and base variables keep separate API identities.
    parts = path.lstrip("/").split("/")
    route = "/" + "/".join(route_label(p, previous) for p, previous in zip(parts, [""] + parts))
    query = names(url["query"]) if "query" in url else {
        label(k): "string" for k, _ in parse_qsl(parsed.query, keep_blank_values=True)
    }
    return digest(base)[:12], route, query


def parameters(request):
    body = request.get("body") or {}
    mode = body.get("mode")
    data = {"headers": names(request.get("header"), lower=True)}
    if mode and not body.get("disabled"):
        value = body.get(mode)
        if mode == "raw":
            payload = raw_shape(value)
        elif mode in ("urlencoded", "formdata"):
            payload = names(value)
        elif mode == "graphql":
            payload = {"variables": raw_shape((value or {}).get("variables"))}
        else:
            payload = "<omitted>"
        data["body"] = {label(mode): payload}
    return data


def script_ids(item):
    return [label(e.get("listen", "other")) + "-" + digest(e.get("script"))[:16]
            for e in item.get("event") or [] if not e.get("disabled")]


def auth_type(item, inherited):
    kind = (item.get("auth") or {}).get("type")
    return label(kind) if kind else inherited


def request_id(sample):
    return "request-example-" + digest(sample)[:16]


def response_id(code, response):
    # HTTP reason phrases vary by Python version. Use stable labels across testers.
    return f"{code}-response-example-{digest(response)[:16]}"


def collect(node, records, auth="unknown", scripts=()):
    if not isinstance(node["item"], list):
        raise ValueError("Expected a list of Postman collection items")
    auth = auth_type(node, auth)
    inherited = [*scripts, *script_ids(node)]
    for item in node["item"]:
        if "item" in item:
            collect(item, records, auth, inherited)
            continue
        request = item["request"]
        if isinstance(request, str):
            request = {"url": request}
        method = request.get("method", "GET").upper()
        if not re.fullmatch(r"[A-Z-]{1,20}", method):
            raise ValueError("Invalid HTTP method")
        server, route, query = address(request["url"])
        identity = {"server": server, "method": method, "route": route}
        key = "api-" + digest(identity)[:16]
        record = records.setdefault(key, {**identity, "requests": {}, "responses": {},
                                          "auth": [], "scripts": []})
        record["auth"] = sorted(set(record["auth"] + [auth_type(request, auth)]))
        record["scripts"] = sorted(set(record["scripts"] + inherited + script_ids(item)))
        sample = {**parameters(request), "query": query}
        record["requests"][request_id(sample)] = sample
        for example in item.get("response") or []:
            code = str(example.get("code", "unknown"))
            if not re.fullmatch(r"[1-5]\d\d", code):
                code = "unknown"
            original = example.get("originalRequest")
            if isinstance(original, dict) and original:
                previous = parameters(original)
                previous["query"] = address(original["url"])[2] if original.get("url") else query
                record["requests"][request_id(previous)] = previous
            else:
                previous = sample
            response = {"status": code, "body": raw_shape(example.get("body")),
                        "headers": names(example.get("header"), lower=True),
                        "request": request_id(previous)}
            record["responses"][response_id(code, response)] = response


def fields(obj, prefix):
    if obj in ("<unresolved-variable>", "<non-json>", "<empty>", "<omitted>"):
        yield prefix, obj[1:-1]
    elif isinstance(obj, dict):
        yield prefix, "object"
        for key, value in obj.items():
            yield from fields(value, prefix + "." + key.replace(".", r"\."))
    elif isinstance(obj, list):
        yield prefix, "array"
        for value in obj:
            yield from fields(value, prefix + "[]")
    else:
        yield prefix, {type(None): "null", str: "string", int: "integer",
                       bool: "boolean", float: "number"}[type(obj)]


def title(entry):
    return entry["method"] + " " + entry["route"] + " (server " + entry["server"] + ")"


def evidence(key, entry):
    lines = ["# " + title(entry), "", key, "", "Generated from sanitized Postman examples.",
             "All types are historical observations. Omission never implies deletion.",
             "", "## Observations", ""]
    for name, types in sorted(entry["facts"].items()):
        lines.append(f"- {name} — {', '.join(types)}")
    for group in ("requests", "responses"):
        lines.extend(["", "## " + group.title(), ""])
        for sid, source in sorted(entry[group].items()):
            link = f"{group}/{sid}.json"
            lines.append(f"- [{sid}]({link}) · [first seen](../../collections/{source}.json)")
    return "\n".join(lines) + "\n"


def merge_one(key, record, state, source, plans, changes, conflicts):
    slug = re.sub("[^a-z0-9]+", "-", record["route"].lower()).strip("-")[:35] or "root"
    directory = f"endpoints/{record['method'].lower()}-{slug}-{key[4:]}"
    new = key not in state
    entry = state.setdefault(key, {k: record[k] for k in ("route", "method", "server")} |
                             {"directory": directory, "facts": {}, "requests": {}, "responses": {}})
    if entry["directory"] != directory:
        raise ValueError("Manifest route mismatch")
    old = digest(entry)
    details = []
    facts = entry["facts"]

    def observe(name, value):
        values = facts.setdefault(name, [])
        if value in values:
            return
        if values and not new:
            conflicts.add(f"{key} {name} previously {', '.join(values)} and now also {value}")
        values.append(value)
        values.sort()
        if not new:
            details.append(f"- {name} + {value}")

    for field in ("auth", "scripts"):
        for value in record[field]:
            observe(field, value)
    for group in ("requests", "responses"):
        for sid, example in record[group].items():
            if sid in entry[group]:
                continue
            entry[group][sid] = source
            plans[f"{directory}/{group}/{sid}.json"] = encode(example)
            prefix = "request" if group == "requests" else "response." + example["status"]
            for name, typ in fields(example, prefix):
                if name != prefix + ".request":
                    if name.startswith("request.body.formdata."):
                        key_name = name.removeprefix("request.body.formdata.").replace(r"\.", ".")
                        typ = example["body"]["formdata"][key_name]
                    observe(name, typ)
            details.append(f"- [{group} {sid}](../{directory}/{group}/{sid}.json)")
    if old == digest(entry) and not new:
        return "unchanged"
    status = "added" if new else "updated"
    changes.extend([f"## {status} · {title(entry)}", "", f"[{key}](../{directory}/postman-evidence.md)",
                    "", *details, ""])
    if new:
        plans[directory + "/endpoint.md"] = (
            f"# {title(entry)}\n\n{key} · [Postman evidence](postman-evidence.md)\n\n## Manual notes\n")
    page = evidence(key, entry)
    plans[directory + "/postman-evidence.md"] = page
    entry["page_hash"] = digest(page)
    return status



START = "<!-- testpilot-api-start -->"
END = "<!-- testpilot-api-end -->"


def index(entries, original):
    links = [START, "## Postman endpoint directory", ""]
    for key, entry in sorted(entries.items(), key=lambda pair: title(pair[1])):
        links.append(f"- [{key}]({entry['directory']}/endpoint.md) · {title(entry)}")
    block = "\n".join([*links, END])
    if START not in original and END not in original:
        return original.rstrip() + "\n\n" + block + "\n"
    if original.count(START) != 1 or original.count(END) != 1 or original.index(END) < original.index(START):
        raise ValueError("Damaged managed index markers")
    return original.partition(START)[0] + block + original.partition(END)[2]


def checked(root, relative):
    path = root / relative
    if path.absolute() != path.resolve() or not path.resolve().is_relative_to(root):
        raise ValueError("Refusing linked or unsafe output paths")
    return path


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        out.write(data)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def publish(root, plans, prior, dry_run):
    changes = {}
    for name, content in plans.items():
        path = checked(root, name)
        if path.exists():
            old = path.read_bytes()
            normalized = old.decode("utf-8-sig").replace("\r\n", "\n")
            if normalized == content:
                continue
            if name not in ("INDEX.md", "manifest.json") and prior.get(name) != digest(normalized):
                raise ValueError("Generated path contains existing edits. Reconcile before importing.")
        else:
            old = None
        changes[path] = old, content.encode("utf-8")
    if dry_run:
        return
    committed = {}
    try:
        for path, (old, data) in changes.items():
            replace(path, data)
            committed[path] = old
    except OSError:
        for path, old in reversed(committed.items()):
            if old is None:
                path.unlink(missing_ok=True)
            else:
                replace(path, old)
        raise


def update(root, records, dry_run):
    manifest_path = checked(root, "manifest.json")
    manifest = {"format": 1, "imports": {}, "endpoints": {}}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        if manifest["format"] != 1:
            raise ValueError("Unsupported manifest version")
    elif any(checked(root, "collections").glob("*Z-postman-*.json")):
        raise ValueError("Recover the missing manifest before importing")
    state = manifest["endpoints"]
    prior = {e["directory"] + "/postman-evidence.md": e["page_hash"] for e in state.values()}
    fingerprint = digest(records)
    duplicate = fingerprint in manifest["imports"]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%SZ")
    source = manifest["imports"].get(fingerprint, stamp + "-postman-" + fingerprint[:12])
    plans, changes, conflicts = {}, [], set()
    totals = {"added": 0, "updated": 0, "unchanged": 0, "deleted": 0}
    for key, record in sorted(records.items()):
        result = merge_one(key, record, state, source, plans, changes, conflicts)
        totals[result] += 1
    totals.update(preserved=len(state) - len(records), total=len(state), review=len(conflicts))
    if duplicate and changes:
        raise ValueError("Manifest history is incomplete. Restore it before importing.")
    report = dict(totals, duplicate=duplicate, dry_run=dry_run)
    if not duplicate:
        manifest["imports"][fingerprint] = source
        plans[f"collections/{source}.json"] = encode(records)
        summary = ", ".join(f"{k} {v}" for k, v in totals.items())
        review = ["## Values to review", ""] + ["- " + x for x in sorted(conflicts)] if conflicts else []
        plans[f"diffs/{source}.md"] = "\n".join(
            ["# " + source, "", summary, "", *changes, *review, ""])
        if changes:
            path = checked(root, "INDEX.md")
            original = path.read_text(encoding="utf-8-sig") if path.exists() else "# API\n"
            plans["INDEX.md"] = index(state, original)
        plans["manifest.json"] = encode(manifest)
        publish(root, plans, prior, dry_run)
        if dry_run:
            report["preview"] = plans[f"diffs/{source}.md"]
    relative = f"diffs/{source}.md"
    report["diff"] = "api/" + relative if checked(root, relative).is_file() else None
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection", type=Path)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        root = args.workspace.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Expected an existing workspace")
        collection = json.loads(args.collection.read_text(encoding="utf-8-sig"))
        schema = (collection.get("info") or {}).get("schema", "")
        if schema and not re.search(r"/v2\.[01](?:\.\d+)?/", schema):
            raise ValueError("Expected Postman v2.0 or v2.1 collection schema")
        records = {}
        collect(collection, records)
        api = checked(root, "api")
        if args.dry_run:
            report = update(api, records, True)
        else:
            api.mkdir(exist_ok=True)
            lock = api / ".postman-import.lock"
            try:
                lock.touch(exist_ok=False)
            except FileExistsError:
                raise ValueError("Another import holds the API lock")
            try:
                report = update(api, records, False)
            finally:
                lock.unlink(missing_ok=True)
        print(json.dumps(report))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        # Avoid echoing untrusted data in command output.
        message = str(error) if type(error) is ValueError else "Invalid input, state or output path"
        print("Postman import stopped. " + message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
