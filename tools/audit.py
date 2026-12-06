"""Self-audit: the judges' re-run of five random numbers, done by us first (#i85).

The brief: judges re-run five random numbers from our tool-call log, and one
made-up number zeroes that category. `calllog check` proves every shown number
has a receipt; this tool repeats the calls behind a random draw.

Two steps, because toolkit calls are made over MCP in an agent session:

  draw     pick N shown numbers at random (seed recorded), trace each one, and
           list the toolkit calls to repeat
  report   after the calls were repeated and logged with `calllog.py add`
           (without --number), compare each repeated answer with the logged one

A toolkit number is repeated and compared. An own number (our computation) is
traced: the step is stated, its source files are unchanged, and every source
under data/toolkit/ belongs to a finished toolkit call. Its step is not re-run.
Standard library only. See tools/README.md.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import calllog  # noqa: E402

AUDIT_DIR = Path("data/audit")
DEFAULT_USED = ["twin/public/data/cities.json", "data/design/*/*.json"]
REL_TOLERANCE = 1e-6


def used_files(root: Path, patterns: list[str]) -> list[Path]:
    files: list[Path] = []
    for pattern in patterns:
        files += sorted(p.relative_to(root) for p in root.glob(pattern) if p.is_file())
    return files


def shown_numbers(root: Path, files: list[Path]) -> dict[str, dict]:
    """Receipt key to where it is shown and the value shown there (first place wins)."""
    shown: dict[str, dict] = {}
    for path in files:
        for where, obj in calllog.used_numbers(json.loads((root / path).read_text())):
            shown.setdefault(obj["receipt"], {"file": path.as_posix(), "where": where, "value": obj.get("value")})
    return shown


def canonical(arguments) -> str:
    return json.dumps(arguments, sort_keys=True, ensure_ascii=False, default=str)


def trace(root: Path, key: str, shown: dict, index: dict, records: dict) -> dict:
    """What backs one shown number, and the call to repeat if it comes from the toolkit."""
    item = {"key": key, "shown": shown}
    entry = index.get(key)
    if entry is None:
        item["kind"] = "missing"
        return item
    record = records[entry["record"]]
    item.update(kind=entry["kind"], logged_value=entry["value"], unit=entry.get("unit"), record=record["id"])
    if entry["kind"] == "toolkit":
        item.update(
            tool=record["tool"],
            arguments=record["arguments"],
            pointer=entry["pointer"],
            call_id=record.get("call_id"),
            data_version=record.get("data_version"),
        )
        return item
    sources = []
    for source in record.get("sources", []):
        path = root / source["path"]
        row = {"path": source["path"], "unchanged": path.is_file() and calllog.sha256_of(path) == source["sha256"]}
        parts = Path(source["path"]).parts
        if parts[:2] == ("data", "toolkit") and len(parts) > 2:
            upstream = records.get(parts[2])
            row["toolkit_record"] = parts[2]
            row["toolkit_call_id"] = (upstream or {}).get("call_id")
            row["toolkit_tool"] = (upstream or {}).get("tool")
        sources.append(row)
    item.update(step=record.get("step", ""), sources=sources)
    return item


def own_verdict(item: dict) -> tuple[str, str]:
    if not item.get("step", "").strip():
        return "broken", "no step stated"
    if not item["sources"]:
        return "broken", "no source file"
    changed = [s["path"] for s in item["sources"] if not s["unchanged"]]
    if changed:
        return "broken", "source changed or gone: " + ", ".join(changed)
    orphan = [s["path"] for s in item["sources"] if "toolkit_record" in s and not s["toolkit_call_id"]]
    if orphan:
        return "broken", "toolkit file without a finished call: " + ", ".join(orphan)
    calls = sorted({s["toolkit_call_id"] for s in item["sources"] if s.get("toolkit_call_id")})
    return "traced", f"step stated, {len(item['sources'])} sources unchanged, toolkit calls behind them: {', '.join(calls) or 'none'}"


def draw(root: Path, n: int, seed: int, pool: str, city: str | None, patterns: list[str], stamp: str) -> dict:
    files = used_files(root, patterns)
    if not files:
        raise calllog.LogError("no file with shown numbers found: run `make twin-data` first")
    shown = shown_numbers(root, files)
    all_records = calllog.load_records(root)
    records = {r["id"]: r for r in all_records}
    index = calllog.number_index(all_records)

    def kind(key):
        return index[key]["kind"] if key in index else "missing"

    keys = sorted(k for k in shown if (pool == "all" or kind(k) == pool) and (not city or k.startswith(city + ".")))
    if len(keys) < n:
        raise calllog.LogError(f"only {len(keys)} numbers in the pool, {n} asked")
    picked = random.Random(seed).sample(keys, n)
    items = [trace(root, k, shown[k], index, records) for k in picked]
    return {
        "stamp": stamp,
        "seed": seed,
        "n": n,
        "pool": pool,
        "city": city,
        "files": [f.as_posix() for f in files],
        "pool_size": len(keys),
        "shown_total": len(shown),
        "items": items,
    }


def repeats_after(records: list[dict], stamp: str) -> dict[tuple[str, str], dict]:
    """(tool, arguments) to the newest finished toolkit record logged at or after the draw."""
    found: dict[tuple[str, str], dict] = {}
    for record in records:
        if record.get("kind") == "toolkit" and record.get("status") == "finished" and record.get("time_utc", "") >= stamp:
            found[(record["tool"], canonical(record["arguments"]))] = record
    return found


def close(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= REL_TOLERANCE * max(1.0, abs(a), abs(b))
    return a == b


def judge(item: dict, repeats: dict) -> dict:
    """Add verdict and reason to one drawn item."""
    out = dict(item)
    if item["kind"] == "missing":
        out.update(verdict="no receipt", reason="the shown number's key is not in the log")
        return out
    if item["shown"].get("value") is not None and not close(item["shown"]["value"], item["logged_value"]):
        out.update(verdict="differs", reason=f"shown {item['shown']['value']} but logged {item['logged_value']}")
        return out
    if item["kind"] == "own":
        verdict, reason = own_verdict(item)
        out.update(verdict=verdict, reason=reason)
        return out
    repeat = repeats.get((item["tool"], canonical(item["arguments"])))
    if repeat is None:
        out.update(verdict="not repeated", reason="no finished call with the same tool and arguments logged after the draw")
        return out
    try:
        value = calllog.resolve_pointer(repeat["response"], item["pointer"])
    except Exception as error:  # the answer's shape changed
        value = None
        out["pointer_error"] = f"{type(error).__name__}: {error}"
    out.update(repeat_record=repeat["id"], repeat_call_id=repeat.get("call_id"), repeat_data_version=repeat.get("data_version"), repeat_value=value)
    if value is not None and close(value, item["logged_value"]):
        cached = " (same call_id as logged: the server answered from its cache)" if repeat.get("call_id") == item.get("call_id") else ""
        out.update(verdict="matches", reason=f"repeat {value} = logged {item['logged_value']}{cached}")
    else:
        versions = f" (data_version {item.get('data_version')} then {repeat.get('data_version')})"
        out.update(verdict="differs", reason=f"repeat {value} against logged {item['logged_value']}{versions}")
    return out


def report(root: Path, drawn: dict) -> dict:
    repeats = repeats_after(calllog.load_records(root), drawn["stamp"])
    items = [judge(item, repeats) for item in drawn["items"]]
    counts: dict[str, int] = {}
    for item in items:
        counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
    return {**drawn, "items": items, "counts": counts}


def fmt(value) -> str:
    if isinstance(value, float):
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def markdown(result: dict) -> str:
    counts = ", ".join(f"{v} {k}" for k, v in sorted(result["counts"].items()))
    lines = [
        f"# Self-audit {result['stamp']}",
        "",
        f"`tools/audit.py` (#i85): {result['n']} numbers drawn at random (seed {result['seed']}, pool `{result['pool']}`"
        + (f", city `{result['city']}`" if result["city"] else "")
        + f") from {result['pool_size']} of the {result['shown_total']} receipt-backed numbers in {', '.join(result['files'])}.",
        "",
        f"Result: {counts}.",
        "",
        "| # | Number | Kind | Shown | Verdict | Why |",
        "|---|---|---|---|---|---|",
    ]
    for position, item in enumerate(result["items"], 1):
        shown = fmt(item["shown"].get("value")) + (f" {item['unit']}" if item.get("unit") else "")
        reason = item["reason"].replace("|", "/")
        lines.append(f"| {position} | `{item['key']}` | {item['kind']} | {shown} | **{item['verdict']}** | {reason} |")
    lines += ["", "## Calls", ""]
    for position, item in enumerate(result["items"], 1):
        if item["kind"] == "toolkit":
            lines.append(
                f"{position}. `{item['tool']}` {canonical(item['arguments'])}, pointer `{item['pointer']}`: logged call_id "
                f"`{item['call_id']}` ({item.get('data_version')}), repeat call_id `{item.get('repeat_call_id')}` ({item.get('repeat_data_version')})"
            )
        elif item["kind"] == "own":
            lines.append(f"{position}. Own step: {item['step']}")
            for source in item["sources"]:
                extra = f", from `{source['toolkit_tool']}` call_id `{source['toolkit_call_id']}`" if source.get("toolkit_record") else ""
                lines.append(f"   - `{source['path']}`: {'unchanged' if source['unchanged'] else 'CHANGED'}{extra}")
    lines += [
        "",
        "Not covered: an own number's step is not re-run, only traced; a toolkit number is compared at a relative tolerance of 1e-6.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("draw", help="draw numbers and list the calls to repeat")
    d.add_argument("--n", type=int, default=5)
    d.add_argument("--seed", type=int, help="default: from the clock, recorded in the draw")
    d.add_argument("--pool", choices=["all", "toolkit", "own"], default="all")
    d.add_argument("--city", help="only keys of this city, e.g. seattle")
    d.add_argument("--used", action="append", help=f"glob of JSON files with shown numbers (default {DEFAULT_USED})")
    r = sub.add_parser("report", help="compare repeated calls and write the report")
    r.add_argument("draw", help="data/audit/<stamp>-draw.json")
    args = parser.parse_args(argv)

    try:
        root = calllog.repo_root(Path.cwd())
        folder = root / AUDIT_DIR
        if args.command == "draw":
            stamp = calllog.now_utc()
            seed = args.seed if args.seed is not None else int(time.time())
            drawn = draw(root, args.n, seed, args.pool, args.city, args.used or DEFAULT_USED, stamp)
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{stamp}-draw.json"
            path.write_text(json.dumps(drawn, indent=2, ensure_ascii=False, default=str) + "\n")
            print(f"audit draw: {drawn['n']} of {drawn['pool_size']} numbers, seed {seed}, written to {path.relative_to(root)}")
            todo = [i for i in drawn["items"] if i["kind"] == "toolkit"]
            for item in drawn["items"]:
                print(f"  {item['key']}: {item['kind']}")
            print(f"Repeat these {len(todo)} toolkit calls over MCP and log each with `calllog.py add` (no --number):")
            for item in todo:
                print(json.dumps({"tool": item["tool"], "arguments": item["arguments"]}, ensure_ascii=False))
            print(f"Then: uv run python tools/audit.py report {path.relative_to(root)}")
            return 0
        if args.command == "report":
            drawn = json.loads((root / args.draw).read_text())
            result = report(root, drawn)
            base = folder / drawn["stamp"]
            base.with_suffix(".json").write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n")
            base.with_suffix(".md").write_text(markdown(result))
            for item in result["items"]:
                print(f"  {item['key']}: {item['verdict']} ({item['reason']})")
            print(f"audit report: {', '.join(f'{v} {k}' for k, v in sorted(result['counts'].items()))}; {base.relative_to(root)}.md")
            bad = sum(result["counts"].get(v, 0) for v in ("differs", "no receipt", "broken", "not repeated"))
            return 1 if bad else 0
    except calllog.LogError as error:
        print(f"audit: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
