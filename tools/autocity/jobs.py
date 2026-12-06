"""Background jobs of the autocity website: Claude Code agents for the toolkit and the improvement loop, the Python
harness for everything that can be computed. Status lives in runs/autocity/jobs/<id>/status.json (git-ignored).

Agents run headless (`claude -p`) in the repo with the PangeAI toolkit of `.mcp.json`. They get only the tools their
stage needs, a dollar cap and a turn cap. Every toolkit call is logged by `calllog.py hook`, switched on for these
sessions only through `--settings`; the harness finds the calls by the session id the hook writes as `writer`.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
import uuid
from pathlib import Path

from . import cli, prompts

ROOT = cli.ROOT
JOBS = ROOT / "runs" / "autocity" / "jobs"
CLAUDE = os.environ.get("AUTOCITY_CLAUDE", "claude")
MODEL = os.environ.get("AUTOCITY_MODEL", "")  # empty: the CLI's default model
BUDGET_USD = {"locate": float(os.environ.get("AUTOCITY_BUDGET_LOCATE", "1")),
              "fetch": float(os.environ.get("AUTOCITY_BUDGET_FETCH", "4")),
              "improve": float(os.environ.get("AUTOCITY_BUDGET_IMPROVE", "6"))}
MAX_TRIALS = int(os.environ.get("AUTOCITY_MAX_TRIALS", "6"))
HOOK_SETTINGS = json.dumps({"hooks": {"PostToolUse": [{"matcher": "mcp__pangeai__.*", "hooks": [
    {"type": "command", "command": 'uv run python "$CLAUDE_PROJECT_DIR/tools/calllog.py" hook'}]}]}})
PANGEAI = "mcp__pangeai__"

_jobs: dict[str, "Job"] = {}
_design_lock = threading.Lock()  # one design chain at a time: they write the same log and twin files


class JobError(Exception):
    pass


class Job:
    def __init__(self, kind: str, params: dict):
        self.id = time.strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]
        self.kind, self.params = kind, params
        self.state, self.stage, self.error, self.result = "queued", None, None, None
        self.stages: list[dict] = []
        self.events: list[dict] = []
        self.cost_usd = 0.0
        self.activity: dict | None = None  # what the job does right now, in plain words (#i172)
        self.dir = JOBS / self.id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.save()

    def view(self) -> dict:
        with self.lock:
            return {"id": self.id, "kind": self.kind, "params": self.params, "state": self.state, "stage": self.stage,
                    "stages": self.stages, "events": self.events[-200:], "error": self.error, "result": self.result,
                    "cost_usd": round(self.cost_usd, 4),
                    "activity": self.activity, "now": time.time()}

    def save(self):
        (self.dir / "status.json").write_text(json.dumps(self.view(), indent=1, default=str))

    def log(self, text: str, kind: str = "info"):
        with self.lock:
            self.events.append({"t": time.strftime("%H:%M:%S"), "stage": self.stage, "kind": kind, "text": text})
        self.save()

    def begin(self, name: str, title: str):
        with self.lock:
            self.stage = name
            self.stages.append({"name": name, "title": title, "state": "running", "started": time.time(), "calls": 0})
            self.activity = {"text": title, "since": time.time()}
        self.log(title, "stage")

    def doing(self, text: str, call: bool = False):
        """Set the activity line the page shows under the running stage; `call` counts one agent tool call."""
        with self.lock:
            self.activity = {"text": text, "since": time.time()}
            if call and self.stages:
                self.stages[-1]["calls"] = self.stages[-1].get("calls", 0) + 1

    def end(self, state: str = "done"):
        with self.lock:
            self.stages[-1].update(state=state, seconds=round(time.time() - self.stages[-1]["started"], 1))
            self.activity = None
        self.save()


# --- agent -----------------------------------------------------------------------------


def short(value, limit: int = 160) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + "…"


def describe(name: str, args: dict) -> str:
    """One plain line for an agent's tool call, for the activity line of the page (#i172)."""
    tool = name.removeprefix(PANGEAI)
    args = args if isinstance(args, dict) else {}
    if tool == "find_place":
        return f"Looking up the boundary of {args.get('query') or args.get('name') or 'the place'}"
    if tool == "check_city":
        return "Checking which hazards the toolkit covers for this city"
    if tool == "export_grid":
        layers = args.get("layers") or []
        what = ", ".join(map(str, layers[:3])) + (f" and {len(layers) - 3} more" if len(layers) > 3 else "")
        return f"Exporting the {what or 'hazard'} grid at {args.get('cell_m', '?')} m"
    if tool == "export_features":
        return f"Exporting {args.get('kind') or 'map'} features"
    if tool == "list_layers":
        return "Listing the toolkit's layers"
    if tool == "ToolSearch":
        return "Loading the toolkit's tools"
    if tool == "Read":
        return f"Reading {Path(str(args.get('file_path', ''))).name or 'a file'}"
    if tool == "Bash":
        command = str(args.get("command", ""))
        if command.startswith("sleep"):
            return "Waiting for the toolkit to finish an export"
        if " evaluate " in command:
            rules = command.split("--rules", 1)[1].strip().strip("'\"") if "--rules" in command else "the default rules"
            return f"Trying solver settings {short(rules, 90)}"
        if " accept " in command:
            return "Accepting the best settings with its reason"
        return f"Running {short(command, 80)}"
    return f"Calling {tool}"


def agent(job: Job, stage: str, prompt: str, tools: list[str], max_turns: int, builtin: str = "ToolSearch") -> str:
    """Run one headless Claude Code session, stream its tool calls into the job, return its session id.

    The session is boxed in: no user or project settings (so none of their allow rules), only the built-in tools of
    `builtin`, only the toolkit server of .mcp.json, and `dontAsk`, which denies every call `tools` does not allow."""
    session = str(uuid.uuid4())
    args = [CLAUDE, "-p", prompt, "--session-id", session, "--output-format", "stream-json", "--verbose",
            "--max-turns", str(max_turns), "--max-budget-usd", str(BUDGET_USD[stage]),
            "--setting-sources", "", "--permission-mode", "dontAsk", "--tools", builtin,
            "--mcp-config", str(ROOT / ".mcp.json"), "--strict-mcp-config",
            "--allowedTools", "ToolSearch", *tools, "--settings", HOOK_SETTINGS,
            "--append-system-prompt", prompts.SYSTEM]
    if MODEL:
        args += ["--model", MODEL]
    job.log(f"agent session {session}, budget ${BUDGET_USD[stage]:.2f}, at most {max_turns} turns", "agent")
    transcript = (job.dir / f"{stage}.jsonl").open("w")
    proc = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env={**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)})
    final = None
    for line in proc.stdout:
        transcript.write(line)
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    name = block["name"].replace(PANGEAI, "pangeai.")
                    job.doing(describe(block["name"], block.get("input", {})), call=True)
                    job.log(f"{name} {short(block.get('input', {}))}", "tool")
                elif block.get("type") == "text" and block.get("text", "").strip():
                    job.log(short(block["text"].strip(), 400), "say")
        elif event.get("type") == "result":
            final = event
    proc.wait()
    transcript.close()
    if final:
        job.cost_usd += final.get("total_cost_usd") or 0.0
    if proc.returncode != 0 or not final or final.get("is_error"):
        detail = (final or {}).get("subtype") or proc.stderr.read()[-800:]
        raise JobError(f"agent stage {stage} ended without success: {detail}")
    return session


HARNESS_DOING = {"candidates": "Reading the boundaries the agent found", "context": "Checking which 3D context is missing",
                 "register": "Checking the receipts of every toolkit call", "evaluate": "Solving the four city styles",
                 "accept": "Accepting the best trial", "finalize": "Writing the plan with receipts and building the 3D model"}


def harness(job: Job, args: list[str]) -> dict:
    """One cli.py command in a fresh process, so a solver crash ends the step and not the server."""
    if args[0] in HARNESS_DOING:
        job.doing(HARNESS_DOING[args[0]])
    done = subprocess.run(["uv", "run", "python", "tools/autocity/cli.py", *args], cwd=ROOT, capture_output=True, text=True)
    try:
        result = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise JobError(f"cli {args[0]} printed no JSON: {(done.stderr or done.stdout)[-800:]}")
    if done.returncode != 0 or "error" in result:
        raise JobError(result.get("error") or f"cli {args[0]} failed")
    return result


# --- the two jobs ----------------------------------------------------------------------


def locate(job: Job):
    p = job.params
    job.begin("locate", f"Asking the toolkit where {p['name']} is")
    session = agent(job, "locate", prompts.locate(p["name"], p.get("country"), p.get("admin_level")),
                    [PANGEAI + "find_place"], max_turns=6)
    job.end()
    found = harness(job, ["candidates", "--session", session])["candidates"]
    if not found:
        raise JobError("find_place returned no boundary; try another spelling, or add the country")
    job.result = {"candidates": found}
    job.log(f"{len(found)} boundary found" if len(found) == 1 else f"{len(found)} boundaries found")


def run_city(job: Job):
    c = job.params
    key = c["key"]
    registered = ROOT / "data" / "autocity" / f"{key}.json"
    reuse = registered.is_file() and json.loads(registered.read_text())["ref"] == c["ref"]
    bbox = json.loads(registered.read_text())["bbox"] if reuse else c.get("bbox")
    context = harness(job, ["context", "--bbox", *map(str, bbox)])["missing"] if bbox else []
    if reuse and not context:
        job.begin("fetch", "Toolkit data already logged for this boundary, reusing it")
        job.end("skipped")
    else:
        job.begin("fetch", "Agent fetches the hazard grids and features from the toolkit" if not reuse
                  else f"Agent fetches the {len(context)} missing 3D context grids")
        agent(job, "fetch", prompts.fetch(c["ref"], cli.GRID_SETS, cli.FEATURE_KINDS, context, core=not reuse),
              [PANGEAI + t for t in ("check_city", "export_grid", "export_features", "list_layers")] + ["Bash(sleep:*)"],
              max_turns=80, builtin="ToolSearch,Bash")
        job.end()
    job.begin("register", "Harness checks the receipts and registers the city")
    reg = harness(job, ["register", "--ref", c["ref"], "--name", c["name"], "--country", c["country_iso2"],
                        "--country-name", c.get("country") or "", "--key", key])
    key = reg["city"]["key"]
    job.log(f"{reg['file']}: check_city {reg['city']['check_city']}, {len(reg['city']['grids'])} grids")
    for hazard, share in reg["unmodelled"].items():
        if share >= 0.25:
            job.log(f"{hazard} is not modelled on {share:.0%} of the city's cells; no new homes go there "
                    "(unknown is never safe)", "warn")
    job.end()
    with _design_lock:
        job.begin("baseline", "Harness solves the four styles with the team's default rules")
        base = harness(job, ["evaluate", "--city", key])
        for name, s in base["styles"].items():
            job.log(f"{name}: {s['total']:,} residents left in zones (today {base['today']['total']:,}), "
                    f"{s['moved']:,} moved, valid {s['valid']}")
        job.end()
        if all(s["moved"] == 0 for s in base["styles"].values()):
            blocked = [f"{h} ({share:.0%})" for h, share in reg["unmodelled"].items() if share >= 0.25]
            raise JobError("the solver finds no safe ground to move anyone to"
                           + (f": the toolkit does not model {', '.join(blocked)} of the city, and cells with an "
                              "unmodelled hazard take no new homes" if blocked else "")
                           + ". Stopped before the improvement agent; see tools/autocity/README.md, 'Coverage'")
        job.begin("improve", f"Agent improves the plan, up to {MAX_TRIALS} trials")
        rules = autocity_rules(key)
        before = rules.stat().st_mtime if rules.is_file() else None
        try:
            agent(job, "improve", prompts.improve(key, c["name"], base, MAX_TRIALS, reg["unmodelled"]),
                  [f"Bash(uv run python tools/autocity/cli.py evaluate --city {key}:*)",
                   f"Bash(uv run python tools/autocity/cli.py accept --city {key}:*)",
                   "Read(tools/styles.json)", "Read(docs/research/rehousing-solver.md)", "Read(tools/autocity/README.md)"],
                  max_turns=4 * MAX_TRIALS + 10, builtin="Bash,Read")
        except JobError as error:
            job.log(f"{error}; keeping the best trial so far", "warn")
        if not rules.is_file() or (rules.stat().st_mtime == before):
            job.log("the agent accepted no rules; the harness accepts the best trial itself", "warn")
            fallback_accept(job, key)
        job.end()
        job.begin("finalize", "Harness writes the styles with receipts and rebuilds the twin data")
        job.result = harness(job, ["finalize", "--city", key])
        job.log(f"best style: {job.result['style']}; 3D model {job.result['twin_url']}, map {job.result['map_url']}")
        job.end()


def autocity_rules(key: str) -> Path:
    return ROOT / "data" / "autocity" / "rules" / f"{key}.json"


def fallback_accept(job: Job, key: str):
    trials = ROOT / "runs" / "autocity" / key / "trials.jsonl"
    rows = [json.loads(line) for line in trials.read_text().splitlines()] if trials.is_file() else []
    scored = [(r["styles"][r["best"]]["total"], i, r) for i, r in enumerate(rows) if r.get("best")]
    if not scored:
        raise JobError("no valid trial to accept")
    _, _, row = min(scored)
    harness(job, ["accept", "--city", key, "--rules", json.dumps(row.get("rules") or {}),
                  "--why", "Fallback of the harness: the trial with the fewest residents left in the zones."])


RUNNERS = {"locate": locate, "run": run_city}


def start(kind: str, params: dict) -> Job:
    if kind == "run" and any(j.kind == "run" and j.state in ("queued", "running") for j in _jobs.values()):
        raise JobError("a city is already being improved; wait for it to finish")
    job = Job(kind, params)
    _jobs[job.id] = job

    def work():
        job.state = "running"
        job.save()
        try:
            RUNNERS[kind](job)
            job.state = "done"
        except Exception as error:  # a job reports every failure; the server keeps running
            job.state, job.error = "failed", f"{type(error).__name__}: {error}"
            if job.stages and job.stages[-1]["state"] == "running":
                job.end("failed")
            job.log(job.error, "error")
        job.save()

    threading.Thread(target=work, daemon=True).start()
    return job


def get(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def all_jobs() -> list[dict]:
    return [j.view() | {"events": []} for j in sorted(_jobs.values(), key=lambda j: j.id, reverse=True)]
