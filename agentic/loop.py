"""The design loop (#i115): specialists propose, the checker measures, the integrator merges, the best passes.

One round:
  1. Every specialist gets the same briefing (the plan's numbers, today's, the history of earlier rounds) plus
     candidate cells for its own project kinds, and answers with a proposal. They run in parallel.
  2. Each proposal is applied alone to the current plan, re-scored and checked (checker.py). Its change of the
     score proxy is measured, so the integrator sees facts, not claims.
  3. The integrator merges them into one change. That merge is applied, re-scored and checked too.
  4. The round's winner is the merge if it passes and scores at least as well as the best single proposal that
     passed, else that single proposal, else nothing. Only a winner that raises the proxy is kept.

The loop works with any harness that has initial_state / evaluate / candidates / allowed (harness.CityHarness,
or a fake in the tests), and any agents with propose / integrate (agents.ClaudeAgent or agents.MockAgent).
"""

from __future__ import annotations

import copy
import time
from concurrent.futures import ThreadPoolExecutor

import checker
from roles import ROLES

ALL_KINDS = sorted({k for spec in ROLES.values() for k in spec["projects"]})
MIN_GAIN = 0.01  # proxy points; below this a change is noise and the plan stays as it is


def public(metrics: dict) -> dict:
    """The numbers an agent sees: everything but the raw grids, rounded."""
    def tidy(v):
        if isinstance(v, dict):
            return {k: tidy(x) for k, x in v.items() if not k.startswith("_")}
        if isinstance(v, float):
            return round(v, 4) if abs(v) < 10 else round(v, 1)
        return v
    return tidy(metrics)


def apply(state: dict, proposal: dict, by: str, offered: dict[str, dict], tag: str) -> tuple[dict, list[str]]:
    """The state with the proposal applied, and the problems found while applying it."""
    new, problems = copy.deepcopy(state), []
    new["style"].update(proposal.get("style") or {})
    new["rules"].update(proposal.get("rules") or {})
    for i, p in enumerate(proposal.get("add_projects") or []):
        cand = offered.get(p.get("candidate", ""))
        if cand is None:
            problems.append(f"candidate {p.get('candidate')!r} was not offered in the briefing")
            continue
        new["projects"].append({"id": f"{tag}-{i + 1}", "kind": cand["kind"], "cell": cand["cell"], "by": by,
                                "why": p["why"], "principles": p["principles"]})
    gone = set(proposal.get("remove_projects") or [])
    new["projects"] = [p for p in new["projects"] if p["id"] not in gone]
    return new, problems


def domain_of(roles: list[str]) -> dict:
    return {"may_change": sorted({k for r in roles for k in ROLES[r]["may_change"]}),
            "projects": sorted({k for r in roles for k in ROLES[r]["projects"]})}


def measure(harness, state: dict, proposal: dict, by: str, offered: dict, tag: str, current_metrics: dict,
            current_proxy: float, domain: dict) -> dict:
    form = checker.check_form(proposal, domain)
    new, problems = apply(state, proposal, by, offered, tag)
    for p in problems:
        form.refuse(p)
    entry = {"proposal": proposal, "state": new, "metrics": None, "proxy": None, "delta_proxy": 0.0}
    if form.ok:
        try:
            m = harness.evaluate(new)
        except Exception as exc:  # an infeasible plan (no room for everyone) is a refusal, not a crash
            form.refuse(f"the solver found no plan: {type(exc).__name__}: {str(exc)[:200]}")
        else:
            plan = checker.check_plan(m, current_metrics, new, harness.allowed)
            for r in plan.reasons:
                form.refuse(r)
            score = checker.proxy(m)
            entry.update(metrics=m, proxy=score, delta_proxy=score["total"] - current_proxy)
    entry["verdict"] = {"ok": form.ok, "reasons": form.reasons}
    return entry


def briefing(harness, state: dict, metrics: dict, today: dict, history: list[dict], kinds: list[str],
             offered: dict) -> dict:
    cands = {}
    for kind in kinds:
        cands[kind] = harness.candidates(state, metrics, kind)
        offered.update({c["candidate"]: c for c in cands[kind]})
    return {
        "city": getattr(harness, "key", "city"),
        "state": {"style": state["style"], "rules": state["rules"],
                  "projects": {k: sum(p["kind"] == k for p in state["projects"]) for k in ALL_KINDS}},
        "plan": public(metrics),
        "score_proxy": public(checker.proxy(metrics)),
        "today_hazard_rows": {h: {k: round(v) for k, v in row.items() if k.endswith("today")}
                              for h, row in metrics["hazards"].items()},
        "today_power": public(today.get("power", {})),
        "history": history[-6:],
        "candidates": cands,
    }


def run(harness, agents: dict, integrator, rounds: int = 2, log=print) -> dict:
    state = harness.initial_state()
    metrics = harness.evaluate(state)
    score = checker.proxy(metrics)
    start = {"metrics": public(metrics), "proxy": score}
    today = getattr(harness, "today_card", {})
    history, trace = [], []
    for r in range(1, rounds + 1):
        t0 = time.time()
        offered: dict[str, dict] = {}
        briefs = {role: briefing(harness, state, metrics, today, history, ROLES[role]["projects"], offered) for role in agents}
        with ThreadPoolExecutor(max_workers=len(agents)) as pool:
            futures = {role: pool.submit(agent.propose, briefs[role]) for role, agent in agents.items()}
        entries = []
        for role, fut in futures.items():
            try:
                proposal = fut.result()
            except Exception as exc:
                entries.append({"role": role, "proposal": {}, "verdict": {"ok": False, "reasons": [f"agent failed: {exc}"[:300]]},
                                "delta_proxy": 0.0, "metrics": None, "proxy": None, "state": state})
                continue
            e = measure(harness, state, proposal, role, offered, f"r{r}-{role}", metrics, score["total"], domain_of([role]))
            e["role"] = role
            entries.append(e)
            log(f"round {r} {role:12s} {'ok ' if e['verdict']['ok'] else 'NO '} "
                f"{e['delta_proxy']:+.3f}  {proposal.get('summary', '')[:90]}")
            for reason in e["verdict"]["reasons"]:
                log(f"    refused: {reason}")

        merge_brief = {"state": briefs[next(iter(agents))]["state"], "score_proxy": public(score),
                       "proposals": [{"role": e["role"], "proposal": e["proposal"], "verdict": e["verdict"],
                                      "delta_proxy": round(e["delta_proxy"], 4),
                                      "proxy_after": public(e["proxy"]) if e["proxy"] else None} for e in entries]}
        merged = None
        try:
            merged_prop = integrator.integrate(merge_brief)
            kept = [x for x in merged_prop.get("merged_from") or [] if x in ROLES] or list(agents)
            merged = measure(harness, state, merged_prop, "integrator:" + "+".join(kept), offered, f"r{r}-merge",
                             metrics, score["total"], domain_of(kept))
            merged["role"] = "integrator"
            log(f"round {r} {'integrator':12s} {'ok ' if merged['verdict']['ok'] else 'NO '} "
                f"{merged['delta_proxy']:+.3f}  {merged_prop.get('summary', '')[:90]}")
            for reason in merged["verdict"]["reasons"]:
                log(f"    refused: {reason}")
        except Exception as exc:
            log(f"round {r} integrator failed: {exc}")

        passing = [e for e in entries if e["verdict"]["ok"]]
        best_single = max(passing, key=lambda e: e["delta_proxy"], default=None)
        winner = None
        if merged and merged["verdict"]["ok"] and (best_single is None or merged["delta_proxy"] >= best_single["delta_proxy"]):
            winner = merged
        elif best_single is not None:
            winner = best_single
        if winner is not None and winner["delta_proxy"] < MIN_GAIN:
            winner = None
        if winner is not None:
            state, metrics, score = winner["state"], winner["metrics"], winner["proxy"]
        took = winner["role"] if winner else None
        log(f"round {r} kept: {took or 'nothing'}; proxy {score['total']:.3f} ({time.time() - t0:.0f} s)")

        def short(e):
            return {"role": e["role"], "summary": e["proposal"].get("summary"), "ok": e["verdict"]["ok"],
                    "refused_because": e["verdict"]["reasons"], "delta_proxy": round(e["delta_proxy"], 4)}
        history.append({"round": r, "kept": took, "proposals": [short(e) for e in entries]
                        + ([short(merged)] if merged else [])})
        trace.append({"round": r, "kept": took, "proxy": score,
                      "entries": [{**short(e), "proposal": e["proposal"],
                                   "metrics": public(e["metrics"]) if e["metrics"] else None,
                                   "proxy": e["proxy"]} for e in entries + ([merged] if merged else [])]})
    return {"start": start, "end": {"metrics": public(metrics), "proxy": score}, "state": state, "rounds": trace,
            "cost_usd": sum(a.cost_usd for a in agents.values()) + integrator.cost_usd}
