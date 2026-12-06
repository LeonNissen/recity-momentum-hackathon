"""Generate the judge's single call log without changing any original receipt (#i216).

uv run python tools/receipt_index.py --write
uv run python tools/receipt_index.py --check

City labels are derived from explicit keys, place names and linked references only.
Unassigned calls stay unassigned; a Seattle label is not proof of current-plan use.
Standard library only; the JSONL retains every field of every original record.
"""

from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

import calllog

OUT = Path("data/receipt-log")


def slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", value).strip("_")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def refs(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "ref" and isinstance(child, str):
                yield child
            else:
                yield from refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from refs(child)


def city_labels(records: list[dict], root: Path | None = None) -> dict[str, dict]:
    root = root or Path(__file__).resolve().parents[1]
    labels = {r["id"]: {} for r in records}
    known = set()
    declared = []
    for node in ast.walk(ast.parse((Path(__file__).parent / "citybench.py").read_text())):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CITIES" for t in node.targets):
            declared.extend(ast.literal_eval(node.value))
    declared.extend(json.loads(path.read_text()) for path in sorted((root / "data/autocity").glob("*.json")))
    known.update(city["key"] for city in declared)
    seeds = defaultdict(dict)
    for city in declared:
        for value in [city.get("check_city"), city.get("protected"), city.get("ref"), *city.get("grids", []), *city.get("pieces", [])]:
            if value:
                seeds[value][city["key"]] = "declared citybench/autocity source reference"
    numbers = root / "results/numbers.json"
    if numbers.is_file():
        results = json.loads(numbers.read_text())
        for value in (results.get("boundary", {}).get("ref"), results.get("shapes", {}).get("ref")):
            if value:
                seeds[value][results["city"]] = "results/numbers.json city reference"
    for path in sorted((root / "data/variants").glob("*/manifest.json")):
        manifest = json.loads(path.read_text())
        city = next((key for key in sorted(known, key=lambda k: (-len(k), k)) if path.parent.name.startswith(key + "-")), None)
        if city and manifest.get("saved_shapes_ref"):
            seeds[manifest["saved_shapes_ref"]][city] = f"historical saved ref in {path.relative_to(root)}"
    known.update(slug(r.get("arguments", {}).get("name", "")) for r in records if r["tool"] == "find_place")
    # Number keys have the documented <city>.<topic>.<quantity> namespace.
    for record in records:
        for number in record.get("numbers", []):
            city = number["key"].split(".")[0]
            if city in known:
                labels[record["id"]][city] = "number-key prefix"
        if record["tool"] == "find_place":
            name = record.get("arguments", {}).get("name")
            if name:
                labels[record["id"]][slug(name)] = "find_place arguments.name"
        for value in [record.get("call_id"), *refs(record.get("response", {}))]:
            for city, evidence in seeds.get(value, {}).items():
                labels[record["id"]][city] = evidence

    # Propagate only explicit output refs, call ids and source-record identities.
    links = defaultdict(set)
    for record in records:
        for link in [record["id"], record.get("call_id"), *refs(record.get("response", {}))]:
            if link:
                links[link].add(record["id"])
    for _ in range(len(records)):
        changed = False
        for record in records:
            rid = record["id"]
            dependencies = set(strings(record.get("arguments", {}))) & links.keys()
            dependencies.update(
                p for source in record.get("sources", [])
                for p in Path(source["path"]).parts if p in labels
            )
            for link in sorted(dependencies):
                parents = links.get(link, {link})
                for parent in sorted(parents):
                    for city in sorted(labels[parent]):
                        if city not in labels[rid]:
                            labels[rid][city] = f"linked reference/source {link}"
                            changed = True
            # A saved plan's append_to chain is explicit provenance in both directions.
            if record["tool"] == "save_shapes":
                previous = record.get("arguments", {}).get("append_to")
                for parent in sorted(links.get(previous, set())):
                    for city in sorted(labels[rid]):
                        if city not in labels[parent]:
                            labels[parent][city] = f"save_shapes append chain to {rid}"
                            changed = True
        if not changed:
            break
    return {rid: {"city": sorted(value) or ["unassigned"], "city_evidence": value} for rid, value in labels.items()}


def usage(root: Path) -> dict[str, list[str]]:
    used = defaultdict(list)
    paths = [root / "results/numbers.json"]
    # Tracked analytical JSONs only; exclude toolkit blobs, receipts and this generated log.
    for folder in ("design", "energy", "siting", "landcarbon", "relocation-proof", "plan-explanations"):
        paths.extend((root / "data" / folder).rglob("*.json"))
    for path in sorted(set(paths)):
        if not path.is_file():
            continue
        for _, item in calllog.used_numbers(json.loads(path.read_text())):
            rel = path.relative_to(root).as_posix()
            if rel not in used[item["receipt"]]:
                used[item["receipt"]].append(rel)
    return dict(used)


def generate(root: Path) -> dict[Path, str]:
    records = calllog.load_records(root)
    labels, uses = city_labels(records, root), usage(root)
    rows = []
    for record in records:
        path = Path("data/calls") / f"{record['id']}.json"
        keys = sorted(n["key"] for n in record.get("numbers", []))
        rows.append({
            **record,
            "index": {
                "file": path.as_posix(), "sha256": calllog.sha256_of(root / path),
                **labels[record["id"]], "feeds": keys,
                "used_in": sorted({p for key in keys for p in uses.get(key, [])}),
                "scope": record.get("variant_status", "Call history; current-plan use must be checked via receipt keys and input hashes"),
            },
        })
    encoded = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for row in rows)
    counts = Counter(r["tool"] for r in records)
    statuses = Counter(r.get("status", r["kind"]) for r in records)
    cities = Counter(city for row in rows for city in row["index"]["city"])
    lines = [
        "# Judge tool-call log", "",
        "Generated by `uv run python tools/receipt_index.py --write`; freshness is checked by `make check`.", "",
        "**One file to open:** [log.jsonl](log.jsonl), one complete original record per line, with added `index` metadata. "
        "Original receipts remain unchanged in [data/calls/](../calls/). The SHA-256 in each index entry hashes that original file.", "",
        f"**{len(records):,} records**; {statuses.get('finished', 0):,} finished toolkit calls, "
        f"{statuses.get('unfinished', 0):,} unfinished attempts, {statuses.get('own', 0):,} own calculations. "
        f"{len(calllog.number_index(records)):,} distinct named quantities (latest record wins).", "",
        "A toolkit record carries `time_utc`, `tool`, `arguments`, `status`, `call_id`, `data_version`, "
        "stored `response`, named-number pointers, and downloaded-file hashes. Some historical responses are explicitly abridged; "
        "consult their `note` and `provenance`. An unfinished attempt has no usable receipt. "
        "An own record has its local `id`, `step`, source paths and hashes, and numbers; it has no PangeAI `call_id`. "
        "That is the brief's own-data source-and-step route, not an invented server receipt.", "",
        "**Scope:** Seattle is the scored submission. Other-city records are screening, prototypes or separate demos. "
        "City labels below use explicit number namespaces, place arguments, declared citybench/Autocity and results references, "
        "historical saved refs in variant manifests, and linked refs/source records (including saved-plan append chains); "
        "`unassigned` means the record does not establish a city by those rules. No city was guessed from coordinates. "
        "A Seattle label alone does not mean a record belongs to the latest plan. Historical saves and model variants remain labelled "
        "by their original notes and `variant_status`; use the current README and input hashes.", "",
        "The `index.feeds` list contains named quantity keys; `index.used_in` lists receipt-aware analytical JSON consumers "
        "(results, design, energy, siting, land-carbon, relocation and cell explanations). Empty lists mean unregistered usage, "
        "not proof the response was unused. Raw prose and every dynamic panel value are not automatically covered.", "",
        "## Tools", "", "| Tool | Records |", "|---|---:|",
        *[f"| `{tool}` | {n} |" for tool, n in sorted(counts.items())], "",
        "## City labels", "", "Multi-city records count in each applicable label", "",
        "| Label | Records |", "|---|---:|", *[f"| `{city}` | {n} |" for city, n in sorted(cities.items())], "",
        "## Every call", "",
        "Read the original file for arguments, stored response, hashes, number pointers and source-and-step lineage", "",
        "| UTC | Tool | City labels | Receipt / own ID | Feeds | Original file |", "|---|---|---|---|---:|---|",
    ]
    for row in rows:
        entry = row["index"]
        receipt = row.get("call_id") or ("own " + row["id"] if row["kind"] == "own" else "unfinished — no receipt")
        lines.append(f"| {row['time_utc']} | {row['tool']} | {', '.join(entry['city'])} | `{receipt}` | "
                     f"{len(entry['feeds'])} | [{row['id']}](../../{entry['file']}) |")
    lines += ["", "For the requirement-by-requirement audit and independent random replay, see "
              "[receipts audit](../../docs/research/receipts-audit.md)", ""]
    manifest = {
        "records": len(records), "tools": dict(sorted(counts.items())), "statuses": dict(sorted(statuses.items())),
        "city_labels": dict(sorted(cities.items())), "log_sha256": hashlib.sha256(encoded.encode()).hexdigest(),
    }
    output = {OUT / "log.jsonl": encoded, OUT / "INDEX.md": "\n".join(lines),
              OUT / "manifest.json": json.dumps(manifest, indent=2, sort_keys=True) + "\n"}
    numbers = root / "results/numbers.json"
    if numbers.is_file():
        boundary = json.loads(numbers.read_text())["boundary"]
        record = json.loads((root / boundary["file"]).read_text())
        for position, candidate in enumerate(record["response"]["payload"]["candidates"]):
            if candidate["ref"] == boundary["ref"] and candidate.get("preview"):
                feature = {"type": "Feature", "geometry": candidate["preview"], "properties": {
                    "boundary_ref": boundary["ref"], "call_id": record["call_id"],
                    "source_file": boundary["file"], "source_pointer": f"/response/payload/candidates/{position}/preview",
                    "role": "Stored toolkit boundary preview; exact equality to server boundary not independently verified",
                }}
                output[OUT / "seattle-boundary-preview.geojson"] = json.dumps(feature, indent=2) + "\n"
                output[OUT / "INDEX.md"] += (
                    "\n## Seattle boundary\n\n"
                    "[Standalone boundary preview](seattle-boundary-preview.geojson), extracted byte-for-value from the "
                    f"`find_place` response, call_id `{record['call_id']}`, boundary ref `{boundary['ref']}`. "
                    "This is the stored toolkit **preview**, not an independently verified full-resolution boundary export. "
                    "The server reference remains authoritative; a toolkit-enabled session can export it if exact geometry is required\n"
                )
                break
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = calllog.repo_root(Path.cwd())
    stale = []
    output = generate(root)
    for relative, content in output.items():
        path = root / relative
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        elif not path.is_file() or path.read_text() != content:
            stale.append(relative.as_posix())
    if stale:
        print("receipt index stale: " + ", ".join(stale) + "; run uv run python tools/receipt_index.py --write", file=sys.stderr)
        return 1
    print(f"receipt index: {len(calllog.load_records(root))} records, {len(output)} generated files, {len(stale)} stale")
    return 0


if __name__ == "__main__":
    sys.exit(main())
