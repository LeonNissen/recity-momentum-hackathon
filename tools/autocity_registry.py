"""Cities added from the autocity website (tools/autocity/README.md), read by the design chain and the twin.

One file per city, `data/autocity/<key>.json`, written by `tools/autocity/cli.py register` from logged toolkit
calls only. The design tools append these entries to their own city lists, so a city from the website runs through
the same code as Seattle. The solver settings the improvement agent chose live apart, in
`data/autocity/rules/<key>.json`, written once per accepted run, so the city file never changes under a receipt.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "autocity"
RULES_DIR = DIR / "rules"

# The keys a rules file may set. Everything else in styles.json stays as the team wrote it.
SHARED_KEYS = {"margin_cells", "receive_outside", "edge_m"}
ZONES = ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")


def cities(root: Path = ROOT) -> list[dict]:
    folder = root / "data" / "autocity"
    if not folder.is_dir():
        return []
    return [json.loads(path.read_text()) for path in sorted(folder.glob("*.json"))]


def citybench_entries(root: Path = ROOT) -> list[dict]:
    return [{"key": c["key"], "name": c["name"], "check_city": c["check_city"], "grids": c["grids"],
             "protected": c.get("protected")} for c in cities(root)]


def twin_entries(root: Path = ROOT) -> list[dict]:
    return [{"id": c["key"], "name": c["name"], "country": c["country_name"], "centre": c["centre"],
             "ref": c["ref"], "scene_bbox": c["bbox"], "autocity": True} for c in cities(root)]


def countries(root: Path = ROOT) -> dict[str, str]:
    return {c["key"]: c["country"] for c in cities(root)}


def rules_path(key: str, root: Path = ROOT) -> Path:
    return root / "data" / "autocity" / "rules" / f"{key}.json"


def validate_rules(rules: dict, style_names) -> dict:
    """The settings an agent proposed, checked against what the solver accepts. Raises ValueError."""
    unknown = set(rules) - {"shared", "caps"}
    if unknown:
        raise ValueError(f"unknown top-level keys {sorted(unknown)}; use 'shared' and 'caps'")
    shared = rules.get("shared", {})
    bad = set(shared) - SHARED_KEYS
    if bad:
        raise ValueError(f"shared may set only {sorted(SHARED_KEYS)}, not {sorted(bad)}")
    if "margin_cells" in shared and shared["margin_cells"] not in (0, 1, 2):
        raise ValueError("margin_cells must be 0, 1 or 2")
    if "receive_outside" in shared:
        zones = shared["receive_outside"]
        if not isinstance(zones, list) or not set(zones) <= set(ZONES) or not {"flood_river", "flood_coast"} <= set(zones):
            raise ValueError(f"receive_outside must list zones of {ZONES} and include both floods")
    if "edge_m" in shared and not (100 <= shared["edge_m"] <= 1000):
        raise ValueError("edge_m must lie between 100 and 1000")
    caps = rules.get("caps", {})
    for name, cap in caps.items():
        if name not in style_names:
            raise ValueError(f"no style {name}; styles: {sorted(style_names)}")
        if not (20 <= float(cap) <= 600):
            raise ValueError(f"cap of {name} must lie between 20 and 600 residents per ha")
    return {"shared": dict(shared), "caps": {k: float(v) for k, v in caps.items()}}


def overlay(key: str, shared: dict, styles: dict, root: Path = ROOT, rules: dict | None = None) -> tuple[dict, dict, Path | None]:
    """Shared settings and styles with the city's accepted rules laid over them; `rules` instead of the file
    lets the improvement agent try settings without writing anything. Returns the source file, if one was read."""
    path = None
    if rules is None:
        path = rules_path(key, root)
        if not path.is_file():
            return shared, styles, None
        rules = json.loads(path.read_text())
    rules = validate_rules({k: v for k, v in rules.items() if k != "why"}, styles)
    shared = {**shared, **rules["shared"]}
    styles = {name: (dict(style, cap=rules["caps"][name]) if name in rules["caps"] else style) for name, style in styles.items()}
    return shared, styles, path
