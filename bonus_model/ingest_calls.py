"""Log PangeAI toolkit calls of a Claude Code session into the call log.

The toolkit is reached through Claude Code's MCP connection, so a script cannot
call it. Claude Code writes every tool call and its full answer to the session
transcript (a JSONL file). This script reads that transcript, takes every
`mcp__pangeai__*` call whose `call_id` is not in `data/calls/` yet, and logs it
with `tools/calllog.py add`, which also downloads the files in the answer.
Download links die after about 5 minutes, so run it right after the calls.

    uv run python bonus_model/ingest_calls.py <transcript.jsonl> --writer <name>
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PREFIX = "mcp__pangeai__"


def logged_call_ids() -> set[str]:
    ids = set()
    for path in (REPO / "data" / "calls").glob("*.json"):
        call_id = json.loads(path.read_text()).get("call_id")
        if call_id:
            ids.add(call_id)
    return ids


def result_text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict))


def calls_in(transcript: Path):
    uses, results = {}, {}
    for line in transcript.read_text().splitlines():
        try:
            content = json.loads(line).get("message", {}).get("content")
        except json.JSONDecodeError:
            continue
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and part.get("name", "").startswith(PREFIX):
                uses[part["id"]] = (part["name"][len(PREFIX):], part.get("input", {}))
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in uses:
                results[part["tool_use_id"]] = result_text(part.get("content"))
    for use_id, (tool, arguments) in uses.items():
        if use_id not in results:
            continue
        try:
            response = json.loads(results[use_id])
        except json.JSONDecodeError:
            print(f"skip {tool}: answer is not JSON", file=sys.stderr)
            continue
        yield tool, arguments, response


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--writer", required=True)
    parser.add_argument("--note", default="")
    args = parser.parse_args()

    seen = logged_call_ids()
    added = skipped = failed = 0
    for tool, arguments, response in calls_in(args.transcript):
        call_id = response.get("call_id")
        if not call_id or call_id in seen:
            skipped += 1
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(response, handle)
        command = [
            "uv", "run", "python", str(REPO / "tools" / "calllog.py"), "add",
            "--tool", tool, "--args", json.dumps(arguments),
            "--response", f"@{handle.name}", "--writer", args.writer, "--note", args.note,
        ]
        for item in response.get("files") or []:
            if item.get("download_url"):
                command += ["--save", item["download_url"]]
        done = subprocess.run(command, cwd=REPO, capture_output=True, text=True)
        print(f"{tool} {call_id}: exit {done.returncode} {done.stdout.strip()[-200:]} {done.stderr.strip()[-300:]}")
        if done.returncode == 0:
            added += 1
            seen.add(call_id)
        else:
            failed += 1
    print(f"added {added}, already logged or without call_id {skipped}, failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
