"""Agent back-ends (#i115): headless Claude Code (`claude -p`) or a deterministic mock with the same interface.

`ClaudeAgent` runs one `claude -p` call per turn with no tools, a role system prompt and a JSON schema, so the
answer is a proposal and nothing else. It uses the local Claude Code login; no API key. `MockAgent` proposes
fixed, simple moves from the same briefing so the loop, the checker and the log run offline and in tests.
"""

from __future__ import annotations

import json
import subprocess
import tempfile

from roles import INTEGRATOR, ROLES, principles_section

_STYLE_PROPS = {
    "cap": {"type": "number"}, "site_coverage": {"type": "number"}, "max_floors": {"type": "integer"},
    "green_reserve": {"type": "number"},
    "freed_land_becomes": {"type": "string", "enum": ["wetland", "park", "forest"]},
    "freed_dry_land_becomes": {"type": "string", "enum": ["wetland", "park", "forest"]},
}
_RULE_PROPS = {
    "receive_outside": {"type": "array", "items": {"type": "string"}},
    "margin_cells": {"type": "integer"}, "edge_m": {"type": "number"},
}
PROPOSAL_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "One sentence: what changes and why"},
        "style": {"type": "object", "properties": _STYLE_PROPS, "additionalProperties": False},
        "rules": {"type": "object", "properties": _RULE_PROPS, "additionalProperties": False},
        "add_projects": {"type": "array", "items": {
            "type": "object",
            "properties": {"candidate": {"type": "string"}, "why": {"type": "string"},
                           "principles": {"type": "array", "items": {"type": "string"}}},
            "required": ["candidate", "why", "principles"], "additionalProperties": False}},
        "remove_projects": {"type": "array", "items": {"type": "string"}},
        "principles": {"type": "array", "items": {"type": "string"}},
        "expected_effect": {"type": "string", "description": "Which numbers should move, and which way"},
    },
    "required": ["summary", "principles", "expected_effect"],
    "additionalProperties": False,
}
INTEGRATOR_SCHEMA = {
    **PROPOSAL_SCHEMA,
    "properties": {**PROPOSAL_SCHEMA["properties"],
                   "merged_from": {"type": "array", "items": {"type": "string"}},
                   "conflicts": {"type": "string", "description": "Where proposals disagreed and which value won"}},
    "required": ["summary", "principles", "expected_effect", "merged_from"],
}

RULES_OF_THE_GAME = """\
How you work:
- You change the plan of a real city for the PangeAI challenge "Utopia vs the Earth". The city's numbers come
  from a solver and a scorecard; a code checker re-runs them on your proposal and refuses it if any lock breaks.
- Change only the settings listed under "You may change" and place only the project kinds listed. Anything else
  is refused. Small, targeted steps beat big jumps; one well-argued change is enough.
- A project must name a `candidate` exactly as given in the briefing's candidate list. Never invent a cell.
- Cite principle IDs (H1, R5, S3, F7, ...) or, for Smart, the named rule (e.g. "Smart: 3-30-300"). Every project
  needs its own reason.
- Do not state numbers that are not in the briefing. Say which numbers you expect to move, not by how much.
- Learn from the history: a change the checker refused for a reason will be refused again.
- If nothing in your domain would improve the plan, return an empty proposal with a summary saying so.
"""


def system_prompt(role: str) -> str:
    spec = ROLES[role]
    return "\n\n".join([
        f"You are the {spec['title']} in a team of agents that improves one city together.",
        f"Your criterion: {spec['criterion']}",
        f"Your focus: {spec['focus']}",
        f"You may change: {', '.join(spec['may_change']) or 'no plan settings'}. "
        f"You may place: {', '.join(spec['projects']) or 'no projects'}.",
        RULES_OF_THE_GAME,
        "Best practice you must ground your proposal in (from docs/research/city-design-principles.md):\n\n"
        + principles_section(spec["section"]),
    ])


def integrator_prompt() -> str:
    return "\n\n".join([
        f"You are the {INTEGRATOR['title']} of a team of specialist agents that improves one city together.",
        INTEGRATOR["focus"],
        RULES_OF_THE_GAME,
        "Your output uses the same fields as a proposal, plus `merged_from` (the roles whose changes you kept) and "
        "`conflicts`. Copy kept projects with their candidate, reason and principles unchanged.",
    ])


class ClaudeAgent:
    """One role, answered by headless Claude Code."""

    def __init__(self, role: str, model: str = "sonnet", timeout_s: int = 300):
        self.role, self.model, self.timeout_s = role, model, timeout_s
        self.cost_usd = 0.0

    def _call(self, system: str, briefing: dict, schema: dict) -> dict:
        prompt = "Briefing (JSON):\n" + json.dumps(briefing, indent=1, default=str) + "\n\nReturn your proposal."
        with tempfile.TemporaryDirectory() as cwd:  # no project files in reach, no CLAUDE.md picked up
            out = subprocess.run(
                ["claude", "-p", prompt, "--model", self.model, "--tools", "", "--no-session-persistence",
                 "--output-format", "json", "--json-schema", json.dumps(schema), "--system-prompt", system],
                capture_output=True, text=True, timeout=self.timeout_s, cwd=cwd)
        if out.returncode != 0:
            raise RuntimeError(f"claude -p failed ({out.returncode}): {out.stderr[-500:] or out.stdout[-500:]}")
        result = json.loads(out.stdout)
        self.cost_usd += float(result.get("total_cost_usd") or 0.0)
        if result.get("is_error") or not isinstance(result.get("structured_output"), dict):
            raise RuntimeError(f"no structured output: {str(result.get('result'))[:300]}")
        return result["structured_output"]

    def propose(self, briefing: dict) -> dict:
        return self._call(system_prompt(self.role), briefing, PROPOSAL_SCHEMA)

    def integrate(self, briefing: dict) -> dict:
        return self._call(integrator_prompt(), briefing, INTEGRATOR_SCHEMA)


class MockAgent:
    """Fixed, simple moves per role. For tests and for running the loop without spending anything."""

    def __init__(self, role: str):
        self.role, self.cost_usd = role, 0.0

    def propose(self, b: dict) -> dict:
        style, rules, cands = b["state"]["style"], b["state"]["rules"], b.get("candidates", {})

        def first(kind, why, principles):
            c = cands.get(kind) or []
            return [{"candidate": c[0]["candidate"], "why": why, "principles": principles}] if c else []

        if self.role == "hazard":
            return {"summary": "One more shelter where landslide and liquefaction residents lack one",
                    "add_projects": first("shelter", "covers residents not yet in reach of a shelter", ["H10"]),
                    "principles": ["H10"], "expected_effect": "zone residents with a shelter up"}
        if self.role == "housing":
            return {"summary": "Raise the density cap a little so fewer cells are needed and moves get shorter",
                    "style": {"cap": float(style["cap"]) + 25.0}, "principles": ["R1", "R5"],
                    "expected_effect": "mean move down, new homes ground down"}
        if self.role == "smart":
            return {"summary": "One stop and one park where most residents are out of reach",
                    "add_projects": first("transit_stop", "most residents not yet within 500 m of a stop", ["Smart: people near frequent transit"])
                    + first("park", "most residents not yet within 300 m of green", ["Smart: 3-30-300"]),
                    "principles": ["Smart: people near frequent transit", "Smart: 3-30-300"],
                    "expected_effect": "stop and green shares up"}
        if self.role == "sustainable":
            return {"summary": "A solar field on the sunniest open ground left, and more trees kept on new ground",
                    "style": {"green_reserve": round(min(0.5, float(style["green_reserve"]) + 0.05), 2)},
                    "add_projects": first("solar_field", "largest yield among open, unwooded cells outside every zone", ["S1"]),
                    "principles": ["S1", "S5"], "expected_effect": "solar and tree cover up"}
        if self.role == "flair":
            dry = "forest" if style["freed_dry_land_becomes"] == "park" else "park"
            return {"summary": f"Emptied dry land becomes {dry}", "style": {"freed_dry_land_becomes": dry},
                    "principles": ["F1"], "expected_effect": "character of the emptied land"}
        _ = rules
        return {"summary": "nothing", "principles": [], "expected_effect": "none"}

    def integrate(self, b: dict) -> dict:
        merged = {"style": {}, "rules": {}, "add_projects": [], "principles": [], "merged_from": []}
        for p in b["proposals"]:
            if not p["verdict"]["ok"] or p["delta_proxy"] <= 0:
                continue
            prop = p["proposal"]
            for section in ("style", "rules"):
                for k, v in (prop.get(section) or {}).items():
                    merged[section].setdefault(k, v)
            merged["add_projects"] += prop.get("add_projects") or []
            merged["principles"] += prop.get("principles") or []
            merged["merged_from"].append(p["role"])
        merged["summary"] = "every passing proposal that raised the proxy, first value wins"
        merged["expected_effect"] = "sum of the parts"
        return merged
