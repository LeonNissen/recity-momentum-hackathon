"""Log every PangeAI toolkit call of a Claude Code session from its transcript.

The automatic hook of `calllog.py` is not switched on, and retyping an answer by
hand can change it. A Claude Code session keeps every tool answer unchanged in
its transcript (`~/.claude/projects/<project>/<session id>.jsonl`); this script
reads the toolkit calls from there, logs each one with `calllog.make_record`
and downloads the files in the answer. Download links die about 5 minutes after
the answer, so run it right after an export finishes.

    uv run python tools/log_session_calls.py <transcript.jsonl> [--writer <name>] [--have <folder>]

A call is logged once: its tool-use id is kept in the record's `note`.
Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402

TOOL_RE = re.compile(r"mcp__[^_]*pangeai", re.IGNORECASE)

# The file server answers Python's default client with 403; it accepts curl.
_opener = urllib.request.build_opener()
_opener.addheaders = [("User-Agent", "curl/8.7.1")]
urllib.request.install_opener(_opener)


def read_calls(transcript: Path) -> list[dict]:
    """Pair each toolkit tool call in the transcript with its answer, in order."""
    uses: dict[str, dict] = {}
    done: set[str] = set()  # a transcript can hold the same answer twice
    calls: list[dict] = []
    for line in transcript.read_text().splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        content = (entry.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and TOOL_RE.match(block.get("name", "")):
                if block["id"] not in done:
                    uses[block["id"]] = block
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in uses:
                use = uses.pop(block["tool_use_id"])
                done.add(use["id"])
                calls.append(
                    {
                        "tool_use_id": use["id"],
                        "tool": use["name"],
                        "arguments": use["input"],
                        "response": block.get("content"),
                        "timestamp": entry.get("timestamp", ""),
                    }
                )
    return calls


def to_time_utc(timestamp: str) -> str | None:
    """2026-12-05T23:28:50.969Z -> 20261205T232850Z, the form calllog uses."""
    match = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)", timestamp)
    return "{}{}{}T{}{}{}Z".format(*match.groups()) if match else None


def rescue(root: Path, record: dict, have: Path | None) -> None:
    """A link that died before the download: take the copy saved by hand, if there is one."""
    changed = False
    for item in record["files"]:
        local = have / Path(item["path"]).name if have else None
        if "error" in item and local and local.is_file():
            dest = root / item["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local, dest)
            del item["error"]
            item.update(sha256=calllog.sha256_of(dest), bytes=dest.stat().st_size)
            changed = True
    if changed:
        calllog.write_record(root, record)


def log_calls(
    root: Path,
    transcript: Path,
    writer: str,
    have: Path | None = None,
    provenance_session: str | None = None,
) -> list[dict]:
    known = {record.get("note", "") for record in calllog.load_records(root)}
    logged = []
    for call in read_calls(transcript):
        note = f"tool_use_id {call['tool_use_id']}"
        if note in known:
            continue
        parsed = calllog.parse_response(call["response"])
        envelope = calllog.find_envelope(parsed)
        links = calllog.find_urls(envelope["files"]) if envelope and envelope.get("files") else []
        provenance = (
            f"recovered from session transcript, {provenance_session}, {call['timestamp']}"
            if provenance_session
            else None
        )
        record = calllog.make_record(
            root,
            call["tool"],
            call["arguments"],
            call["response"],
            saves=[(url, None) for url in links],
            writer=writer,
            note=note,
            time_utc=to_time_utc(call["timestamp"]),
            provenance=provenance,
        )
        rescue(root, record, have)
        logged.append(record)
    return logged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--writer", default="")
    parser.add_argument("--have", type=Path, help="folder with files already downloaded by hand")
    parser.add_argument(
        "--provenance-session",
        default="",
        help="record provenance as 'recovered from session transcript, <id>, <timestamp>'",
    )
    args = parser.parse_args(argv)
    root = calllog.repo_root(Path.cwd())
    for record in log_calls(root, args.transcript, args.writer, args.have, args.provenance_session or None):
        files = ", ".join(
            f"{item['path']} ({item.get('bytes', item.get('error'))})" for item in record["files"]
        )
        print(f"{record['id']}  {record['status']}  {record['call_id'] or '-'}  {files}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
