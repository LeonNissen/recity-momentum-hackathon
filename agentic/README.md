# Agentic design (#i115)

A team of agents improves the city plan together. Each specialist owns one scoring criterion of the challenge, proposes changes grounded in the best-practice catalogue ([docs/research/city-design-principles.md](../docs/research/city-design-principles.md)), and a code checker re-scores every proposal with the existing solver and scorecard before anything enters the plan. A prototype: it reads `tools/designer.py`, `tools/scorecard.py` and `tools/siting.py` and changes none of them, and its result is not the plan the twin shows.

## How it works

```
             briefing: plan numbers, today, history, candidate cells
                  │
   ┌──────────┬───┴──────┬────────────┬────────────┐
 hazard    housing     smart     sustainable     flair        specialists, in parallel (claude -p)
   └──────────┴───┬──────┴────────────┴────────────┘
                  │  proposals
            checker (code) ── each proposal applied alone, re-scored (~5 s), verdict + measured Δ
                  │
             integrator (claude -p) ── merges what passed, resolves conflicts
                  │
            checker (code) ── the merge re-scored
                  │
        keep the merge, else the best single passing proposal, else nothing
```

| Agent | Criterion | May change | May place |
|---|---|---|---|
| hazard | Hazard-proof (30) | `receive_outside`, `margin_cells`, `cap` | shelter |
| housing | Everyone stays (lock) | `cap`, `max_floors`, `site_coverage`, `edge_m` | — |
| smart | Smart (15) | — | shelter, transit stop, park |
| sustainable | Sustainable (15) | `green_reserve`, what emptied land becomes | solar field, park |
| flair | Flair (40) | `max_floors`, `site_coverage`, what emptied land becomes | park |
| integrator | all | union of the roles it merges | union |

Each specialist's system prompt carries its criterion, its domain and the matching section of the principles document; it must cite principle IDs (H1, R5, S3, F7, or a named Smart rule). Projects are picked from candidate cells the harness offers (ranked by what each adds, spaced apart), never invented coordinates. Domains, prompts and schema: [roles.py](roles.py), [agents.py](agents.py).

**The checker** ([checker.py](checker.py)) is code, not a model. It refuses a proposal that leaves its domain or bounds, names no reason or principle, places a project on a cell its kind may not use (shelters, stops and solar outside all five zones; parks and solar only on cells without residents), breaks the "everyone stays" lock, or lets any hazard row rise in residents **or** built m², against today or against the current plan (organisers, 18:21, in [challenge-brief.md](../docs/challenge-brief.md)).

**The score proxy** ranks proposals: hazard 30 × mean cut of residents and built m² per zone, smart 15 × mean of shelter, stop, green and clean-power coverage, sustainable 15 × mean of solar against cooling and tree cover and biomass against today, minus a penalty for long moves. It is our own weighting, not the judges' score, and it leaves Flair out because no code measures it.

## Run

```bash
make agentic CITY=seattle ROUNDS=2          # headless Claude Code agents (Sonnet specialists, Opus integrator)
make agentic MOCK=1                         # deterministic offline agents, no cost
make test-agentic                           # fake city, part of make check
uv run python agentic/run.py --rounds 3 --roles hazard,smart --model haiku   # any subset, any model
```

The agents use the local Claude Code login (`claude -p`, no tools, JSON schema), so no API key is needed. Each run writes `agentic/runs/<city>-<time>/`: `trace.json` (every proposal, its measured numbers, the verdict), `state.json` (final rules and projects), `report.md`.

## First Seattle run, 5 December

[runs/seattle-20261205-230256/report.md](runs/seattle-20261205-230256/report.md): 2 rounds, 68 s, $1.90 as reported by Claude Code. Start is the compact sponge plan on `main` with the 96 shelters and 24 stops of #i17.

| | Start | After 2 rounds |
|---|---|---|
| Residents housed | 709,946 | 709,946 |
| Residents in landslide / liquefaction zones | 6,052 / 654 | 6,052 / 654 |
| Residents within 800 m of a shelter | 93.6% | 95.7% |
| Residents within 500 m of a stop | 20.0% | 23.7% |
| Residents within 300 m of green | 96.8% | 97.8% |
| Score proxy (of 60) | 49.72 | 49.98 |

What happened:

- **The checker caught a trade-off the agent did not see.** The hazard agent proposed widening the zone margin from 1 to 2 cells to empty the landslide zone. Re-scored, the landslide row *rose* (6,052 to 6,069 residents) and built m² in the river flood zone rose (our hypothesis: a wider margin leaves the solver less safe room); refused. In round 2 the same agent read the refusal from the history and switched to shelters for the residents who stay.
- **The integrator merged across roles:** Smart's stops and shelters with Flair's parks in round 1, all three specialists in round 2, and dropped the refused change. Both merges passed and beat every single proposal.
- **Rule-level agents had nothing to gain.** Housing and sustainable returned "no change" in both rounds. The plan rules on `main` already sit where no small step lowers a hazard row, and Seattle's rooftop solar (2,864 GWh a year outside the floods) covers the cooling demand (490 GWh) almost six times, so the sustainable proxy is at its ceiling and tree cover and biomass do not respond to the rules.

## Limits

- One-shot proposals: an agent cannot try a change and look at the result before answering; it learns only between rounds. Giving agents the harness as a tool would let them search.
- The project picks mostly follow the candidates' ranking, which a greedy cover (as in `tools/siting.py`) also does. What the agents add is the cross-criterion argument and the reasons per project, not better coverage.
- The proxy cannot see Flair, and its sustainable part saturates for Seattle (follow-up tickets on the board).
- Straight-line reach between 100 m cell centres, as in `tools/siting.py`; stops only on existing passenger rail cells.
- Every number here is our own model on toolkit data; none of it is logged as a receipt yet, so none may appear on a project card.

Related: #i93 (see/act/check roles), #i69 (search between styles), #i92 (a designer that learns from the score).
