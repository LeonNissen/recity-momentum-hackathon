"""Tool-call log with receipts for the PangeAI toolkit (#i7).

One JSON file per call under data/calls/. Every number we show must point to a
logged call by its key. Standard library only. See tools/README.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CALLS_DIR = Path("data/calls")
FILES_DIR = Path("data/toolkit")
GIT_FILE_LIMIT = 95 * 1024 * 1024  # GitHub rejects files over 100 MB
EXPORT_TOOLS = {"export_grid", "export_features"}
URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")
CALL_ID_RE = re.compile(r"call_id\W{1,4}([A-Za-z0-9][A-Za-z0-9_.:-]{3,})")


class LogError(Exception):
    pass


def repo_root(start: Path) -> Path:
    # A Docker image carries the code without .git (docs/deploy.md); it names its root instead.
    if os.environ.get("CALLLOG_ROOT"):
        return Path(os.environ["CALLLOG_ROOT"])
    for folder in [start.resolve(), *start.resolve().parents]:
        if (folder / ".git").exists():
            return folder
    raise LogError(f"no git checkout found above {start}")


# --- reading a tool response -------------------------------------------------


def parse_response(raw):
    """Turn whatever the MCP client hands us into plain JSON data.

    MCP answers arrive as text blocks; the text is usually JSON itself.
    """
    if isinstance(raw, str):
        try:
            return parse_response(json.loads(raw))
        except ValueError:
            return raw
    if isinstance(raw, list):
        items = [parse_response(item) for item in raw]
        only_text_block = len(raw) == 1 and isinstance(raw[0], dict) and raw[0].get("type") == "text"
        return items[0] if only_text_block else items
    if isinstance(raw, dict):
        if raw.get("type") == "text" and isinstance(raw.get("text"), str):
            return parse_response(raw["text"])
        return {key: parse_response(value) for key, value in raw.items()}
    return raw


def walk(data):
    yield data
    if isinstance(data, dict):
        for value in data.values():
            yield from walk(value)
    elif isinstance(data, list):
        for value in data:
            yield from walk(value)


def find_envelope(parsed) -> dict | None:
    """The toolkit's answer envelope: ok, call_id, data_version, payload, files, pending, ..."""
    for node in walk(parsed):
        if isinstance(node, dict) and "call_id" in node:
            return node
    return None


def find_call_id(parsed) -> str | None:
    envelope = find_envelope(parsed)
    if envelope is not None:
        call_id = envelope.get("call_id")
        return call_id if isinstance(call_id, str) and call_id else None
    for node in walk(parsed):
        if isinstance(node, str):
            match = CALL_ID_RE.search(node)
            if match:
                return match.group(1)
    return None


def is_finished(parsed) -> bool:
    """A receipt only counts when the call is done: "call again" answers are pending."""
    envelope = find_envelope(parsed) or {}
    return bool(find_call_id(parsed)) and not envelope.get("pending") and envelope.get("ok") is not False


def find_urls(parsed) -> list[str]:
    found: list[str] = []
    for node in walk(parsed):
        if isinstance(node, str):
            for url in URL_RE.findall(node):
                url = url.rstrip(".,;")
                if url not in found:
                    found.append(url)
    return found


def resolve_pointer(data, pointer: str):
    """RFC 6901 JSON pointer, for example /hazards/0/residents_in_zone."""
    if pointer in ("", "/"):
        return data
    if not pointer.startswith("/"):
        raise LogError(f"pointer must start with '/': {pointer}")
    node = data
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        try:
            node = node[int(part)] if isinstance(node, list) else node[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise LogError(f"pointer {pointer} does not exist in the response") from None
    return node


# --- writing records ---------------------------------------------------------


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, dest: Path, timeout: int = 120) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    # The toolkit's file host answers 403 to urllib's default User-Agent.
    request = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    with urllib.request.urlopen(request, timeout=timeout) as reply, dest.open("wb") as out:
        for block in iter(lambda: reply.read(1 << 20), b""):
            out.write(block)
    size = dest.stat().st_size
    entry = {"sha256": sha256_of(dest), "bytes": size, "source_url": url}
    if size > GIT_FILE_LIMIT:
        entry["too_big_for_git"] = True
    return entry


def short_tool(tool: str) -> str:
    return tool.split("__")[-1]


def record_id(time_utc: str, tool: str, body: dict) -> str:
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
    safe_tool = re.sub(r"[^A-Za-z0-9_]+", "-", short_tool(tool))
    return f"{time_utc}-{safe_tool}-{digest[:6]}"


def make_record(
    root: Path,
    tool: str,
    arguments,
    response,
    numbers: list[tuple[str, str, str | None]] = (),
    saves: list[tuple[str, str | None]] = (),
    writer: str = "",
    note: str = "",
    time_utc: str | None = None,
    provenance: str | None = None,
) -> dict:
    """Log one toolkit call. numbers are (key, json pointer, unit)."""
    parsed = parse_response(response)
    finished = is_finished(parsed)
    call_id = find_call_id(parsed) if finished else None
    time_utc = time_utc or now_utc()
    record = {
        "kind": "toolkit",
        "time_utc": time_utc,
        "tool": short_tool(tool),
        "arguments": arguments,
        "status": "finished" if finished else "unfinished",
        "call_id": call_id,
        "data_version": (find_envelope(parsed) or {}).get("data_version"),
        "response": parsed,
        "numbers": [],
        "files": [],
        "writer": writer,
        "note": note,
    }
    if provenance:
        record["provenance"] = provenance
    record["id"] = record_id(time_utc, tool, {"a": arguments, "r": parsed})
    if numbers and not call_id:
        raise LogError("no finished receipt (call_id) in the response: an unfinished call cannot back a number")
    for key, pointer, unit in numbers:
        value = resolve_pointer(parsed, pointer)
        if isinstance(value, bool) or not isinstance(value, (int, float, str)):
            raise LogError(f"{key}: {pointer} is not a single value")
        record["numbers"].append({"key": key, "value": value, "unit": unit, "pointer": pointer})
    for url, dest in saves:
        name = Path(urllib.parse.urlparse(url).path).name or "download"
        rel = Path(dest) if dest else FILES_DIR / record["id"] / name
        try:
            entry = download(url, root / rel)
        except Exception as error:  # a dead link must not lose the receipt
            entry = {"source_url": url, "error": f"{type(error).__name__}: {error}"}
        record["files"].append({"path": rel.as_posix(), **entry})
    return write_record(root, record)


def make_own_record(
    root: Path,
    step: str,
    sources: list[str],
    numbers: list[tuple[str, str, str | None]],
    writer: str = "",
    time_utc: str | None = None,
) -> dict:
    """Log a number from our own data: the brief wants the source and the step."""
    if not step.strip() or not sources:
        raise LogError("an own-data number needs --step and at least one --source")
    time_utc = time_utc or now_utc()
    record = {
        "kind": "own",
        "time_utc": time_utc,
        "tool": "own",
        "step": step,
        "sources": [],
        "numbers": [],
        "writer": writer,
    }
    for source in sources:
        path = root / source
        if not path.is_file():
            raise LogError(f"source file not found: {source}")
        record["sources"].append({"path": source, "sha256": sha256_of(path)})
    for key, value, unit in numbers:
        try:
            parsed_value = json.loads(value)
        except ValueError:
            parsed_value = value
        record["numbers"].append({"key": key, "value": parsed_value, "unit": unit})
    record["id"] = record_id(time_utc, "own", {"s": step, "n": record["numbers"]})
    return write_record(root, record)


def write_record(root: Path, record: dict) -> dict:
    folder = root / CALLS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{record['id']}.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n")
    return record


# --- reading and checking ----------------------------------------------------


def load_records(root: Path) -> list[dict]:
    records = []
    for path in sorted((root / CALLS_DIR).glob("*.json")):
        try:
            records.append(json.loads(path.read_text()))
        except ValueError as error:
            raise LogError(f"{path.name}: not valid JSON ({error})") from None
    return sorted(records, key=lambda r: (r.get("time_utc", ""), r.get("id", "")))


def number_index(records: list[dict]) -> dict[str, dict]:
    """Key to its newest entry. A later call replaces an earlier one."""
    index: dict[str, dict] = {}
    for record in records:
        for number in record.get("numbers", []):
            index[number["key"]] = {
                **number,
                "record": record["id"],
                "call_id": record.get("call_id"),
                "kind": record.get("kind"),
            }
    return index


def superseded_own(root: Path) -> list[str]:
    """Own records that a rerun replaced: a source changed or is gone, and every key has a newer own record.

    A rerun of a script logs its numbers again from the new source files; the old record then fails
    `check` on its changed source although nothing uses it any more. A stale record with a key that
    no newer record carries stays, so `check` still reports it.
    """
    records = load_records(root)
    newest = {key: entry["record"] for key, entry in number_index([r for r in records if r.get("kind") == "own"]).items()}
    gone = []
    for record in records:
        if record.get("kind") != "own" or not record.get("numbers"):
            continue
        stale = any(not (root / s["path"]).is_file() or sha256_of(root / s["path"]) != s["sha256"] for s in record.get("sources", []))
        if stale and all(newest[n["key"]] != record["id"] for n in record["numbers"]):
            gone.append(record["id"])
    return gone


def used_numbers(data, where: str = ""):
    """Every {"value": ..., "receipt": "<key>"} object inside a JSON document."""
    if isinstance(data, dict):
        if "receipt" in data:
            yield where or "/", data
        for key, value in data.items():
            yield from used_numbers(value, f"{where}/{key}")
    elif isinstance(data, list):
        for position, value in enumerate(data):
            yield from used_numbers(value, f"{where}/{position}")


def same_value(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return not isinstance(a, bool) and not isinstance(b, bool) and abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


def check(root: Path, used_files: list[Path] = ()) -> tuple[list[str], dict]:
    errors: list[str] = []
    records = load_records(root)
    for record in records:
        rid = record.get("id", "?")
        if record.get("kind") == "toolkit":
            if record.get("status") == "finished" and not record.get("call_id"):
                errors.append(f"{rid}: finished without call_id")
            if record.get("numbers") and not record.get("call_id"):
                errors.append(f"{rid}: numbers on a call without call_id")
            for number in record.get("numbers", []):
                try:
                    actual = resolve_pointer(record.get("response"), number.get("pointer", "?"))
                except LogError as error:
                    errors.append(f"{rid}: {number['key']}: {error}")
                    continue
                if not same_value(actual, number["value"]):
                    errors.append(f"{rid}: {number['key']} is {number['value']} but the response says {actual}")
        for entry in record.get("files", []) + record.get("sources", []):
            if "error" in entry:
                errors.append(f"{rid}: download failed for {entry['path']}: {entry['error']}")
                continue
            path = root / entry["path"]
            if not path.is_file():
                errors.append(f"{rid}: file missing: {entry['path']}")
            elif sha256_of(path) != entry["sha256"]:
                errors.append(f"{rid}: file changed since it was logged: {entry['path']}")
            if entry.get("too_big_for_git"):
                errors.append(f"{rid}: {entry['path']} is over 95 MB, GitHub will reject it")
    index = number_index(records)
    used_count = 0
    for used_file in used_files:
        try:
            document = json.loads(Path(used_file).read_text())
        except (OSError, ValueError) as error:
            errors.append(f"{used_file}: cannot read ({error})")
            continue
        for where, item in used_numbers(document):
            used_count += 1
            logged = index.get(item["receipt"])
            if logged is None:
                errors.append(f"{used_file}{where}: receipt '{item['receipt']}' is not in the log")
            elif "value" not in item:
                errors.append(f"{used_file}{where}: receipt without a value")
            elif not same_value(item["value"], logged["value"]):
                errors.append(
                    f"{used_file}{where}: shows {item['value']} but the log has {logged['value']} for '{item['receipt']}'"
                )
    stats = {
        "records": len(records),
        "finished": sum(1 for r in records if r.get("status") == "finished"),
        "unfinished": sum(1 for r in records if r.get("status") == "unfinished"),
        "own": sum(1 for r in records if r.get("kind") == "own"),
        "numbers": len(index),
        "files": sum(len(r.get("files", [])) for r in records),
        "used": used_count,
    }
    return errors, stats


# --- Claude Code hook --------------------------------------------------------


def run_hook(stdin_text: str) -> str | None:
    """PostToolUse hook: log every PangeAI toolkit call without the agent doing anything."""
    event = json.loads(stdin_text)
    tool = event.get("tool_name", "")
    if not re.match(r"mcp__[^_]*pangeai", tool, re.IGNORECASE):
        return None
    root = repo_root(Path(event.get("cwd") or "."))
    response = event.get("tool_response")
    parsed = parse_response(response)
    envelope = find_envelope(parsed)
    if envelope is not None and envelope.get("files"):
        links = find_urls(envelope["files"])  # download links die after about 5 minutes
    elif short_tool(tool) in EXPORT_TOOLS:
        links = find_urls(parsed)
    else:
        links = []
    saves = [(url, None) for url in links]
    record = make_record(
        root,
        tool,
        event.get("tool_input"),
        response,
        saves=saves,
        writer=event.get("session_id", ""),
    )
    return record["id"]


# --- command line ------------------------------------------------------------


def read_json_arg(text: str):
    if text.startswith("@"):
        text = Path(text[1:]).read_text()
    try:
        return json.loads(text)
    except ValueError:
        return text


def split_number(text: str) -> tuple[str, str, str | None]:
    key, _, rest = text.partition("=")
    if not key or not rest:
        raise LogError(f"expected key=value, got {text}")
    value, _, unit = rest.partition("::")
    return key, value, unit or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="calllog", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="log one toolkit call")
    add.add_argument("--tool", required=True)
    add.add_argument("--args", required=True, help="JSON or @file: the arguments exactly as sent")
    add.add_argument("--response", required=True, help="JSON or @file: the full answer")
    add.add_argument("--number", action="append", default=[], help="key=/json/pointer[::unit]")
    add.add_argument("--save", action="append", default=[], help="URL or URL=>repo/relative/path")
    add.add_argument("--writer", default="")
    add.add_argument("--note", default="")
    add.add_argument("--provenance", default="", help="where a recovered record came from")

    own = sub.add_parser("own", help="log a number from our own data")
    own.add_argument("--step", required=True, help="what was computed, and how")
    own.add_argument("--source", action="append", default=[], help="repo-relative input file")
    own.add_argument("--number", action="append", default=[], help="key=value[::unit]")
    own.add_argument("--writer", default="")

    name = sub.add_parser("name", help="give a key to a value in an already logged call")
    name.add_argument("record")
    name.add_argument("--number", action="append", required=True, help="key=/json/pointer[::unit]")

    chk = sub.add_parser("check", help="verify the log, and the numbers a file uses")
    chk.add_argument("--used", action="append", default=[], help="JSON file with {value, receipt} objects")

    get = sub.add_parser("get", help="show one number and its receipt")
    get.add_argument("key")

    sub.add_parser("export", help="print the whole log as JSON lines, oldest first")
    prune = sub.add_parser("prune", help="delete own records whose source changed and whose every number was logged again")
    prune.add_argument("--dry-run", action="store_true", help="list them, delete nothing")
    sub.add_parser("hook", help="Claude Code PostToolUse hook, reads the event on stdin")

    args = parser.parse_args(argv)

    if args.command == "hook":
        try:
            rid = run_hook(sys.stdin.read())
            if rid:
                print(f"calllog: logged {rid}", file=sys.stderr)
        except Exception as error:  # a hook must never break the tool call
            print(f"calllog: NOT LOGGED ({type(error).__name__}: {error})", file=sys.stderr)
        return 0

    try:
        root = repo_root(Path.cwd())
        if args.command == "add":
            saves = [(url, dest or None) for url, _, dest in (s.partition("=>") for s in args.save)]
            record = make_record(
                root,
                args.tool,
                read_json_arg(args.args),
                read_json_arg(args.response),
                numbers=[split_number(n) for n in args.number],
                saves=saves,
                writer=args.writer,
                note=args.note,
                provenance=args.provenance or None,
            )
            print(f"{record['id']} status={record['status']} call_id={record['call_id']}")
            return 0 if record["status"] == "finished" else 2
        if args.command == "own":
            record = make_own_record(root, args.step, args.source, [split_number(n) for n in args.number], args.writer)
            print(record["id"])
            return 0
        if args.command == "name":
            path = root / CALLS_DIR / f"{args.record}.json"
            if not path.is_file():
                raise LogError(f"no record {args.record}")
            record = json.loads(path.read_text())
            if not record.get("call_id"):
                raise LogError("no finished receipt (call_id) in the response: an unfinished call cannot back a number")
            for key, pointer, unit in (split_number(n) for n in args.number):
                value = resolve_pointer(record["response"], pointer)
                if isinstance(value, bool) or not isinstance(value, (int, float, str)):
                    raise LogError(f"{key}: {pointer} is not a single value")
                record["numbers"] = [n for n in record["numbers"] if n["key"] != key]
                record["numbers"].append({"key": key, "value": value, "unit": unit, "pointer": pointer})
                print(f"{key} = {value}")
            write_record(root, record)
            return 0
        if args.command == "prune":
            gone = superseded_own(root)
            for rid in gone:
                if not args.dry_run:
                    (root / CALLS_DIR / f"{rid}.json").unlink()
                print(f"{'would delete' if args.dry_run else 'deleted'} {rid}")
            print(f"calllog prune: {len(gone)} superseded own records")
            return 0
        if args.command == "check":
            errors, stats = check(root, [Path(f) for f in args.used])
            for error in errors:
                print(f"ERROR {error}")
            print(
                f"calllog check: {stats['records']} records ({stats['finished']} finished, "
                f"{stats['unfinished']} unfinished, {stats['own']} own), {stats['numbers']} numbers, "
                f"{stats['files']} files, {stats['used']} used numbers checked, {len(errors)} errors"
            )
            return 1 if errors else 0
        if args.command == "get":
            entry = number_index(load_records(root)).get(args.key)
            if entry is None:
                raise LogError(f"no number '{args.key}' in the log")
            print(json.dumps(entry, ensure_ascii=False))
            return 0
        if args.command == "export":
            for record in load_records(root):
                print(json.dumps(record, ensure_ascii=False, sort_keys=True))
            return 0
    except LogError as error:
        print(f"calllog: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
