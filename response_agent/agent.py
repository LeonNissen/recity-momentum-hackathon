"""The agent layer: the cases the rules do not settle, and the words people read.

    uv run python agent.py san_francisco            rule defaults and templates, no model call, free
    uv run python agent.py san_francisco --llm      one Claude call (needs credentials, costs money)

The rules (rules.py) decide WHEN to act. They cannot decide what to do when the plan itself does
not fit: a shelter that is too small, residents no mapped road reaches, a forecast that was too
low an hour ago, two forecast models that disagree. run.py lists these as
`open_cases_for_the_agent`. Here every case gets a short list of allowed options, each with the
facts known at that moment. The language model picks one option per case and writes the public
message for every evacuation order.

The model gets no free hand, and the code checks what it returns:
  - an option that is not on the list is replaced by the rule default,
  - a text containing a number that is not in the facts it was given is replaced by the template.
Both replacements are counted in the output. Timing stays with the rules: the model cannot move,
add or cancel an order.

Writes results/<city>/agent.json.
"""

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "claude-opus-5-5"

SYSTEM = """You support the emergency management of a city during a storm-surge flood. A rule \
engine has already decided when each evacuation zone is ordered, when roads close and when \
substations are switched off; you cannot change that.

You do two things.
1. For every open case, pick exactly one of its listed options by its id and give the reason in \
one sentence. Weigh the facts of the case; the option marked as rule default is what happens \
without you, not a recommendation.
2. For every evacuation order, write the message residents of that zone receive: at most two \
short sentences, plain words, what to do and by when, where to go.
Then write a briefing of at most four sentences for the person in charge.

Use only numbers that appear in the facts you are given. Do not invent names, places or numbers."""


def number_tokens(text: str) -> set[str]:
    """Numbers in a text, normalised: '3,606' and '3606.0' and '3606' are one number."""
    out = set()
    for token in re.findall(r"\d[\d,]*\.?\d*", text):
        value = float(token.replace(",", "").rstrip("."))
        out.add(f"{value:g}")
    return out


def numbers_in(value) -> set[str]:
    """Every number of a JSON-like value, however deep, as normalised tokens."""
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {f"{float(value):g}", f"{round(float(value)):g}", f"{round(float(value), 1):g}"}
    if isinstance(value, str):
        return number_tokens(value)
    if isinstance(value, dict):
        return set().union(*[numbers_in(v) for v in value.values()]) if value else set()  # keys are labels, not facts
    if isinstance(value, (list, tuple)):
        return set().union(*[numbers_in(v) for v in value]) if value else set()
    return set()


def cases(timeline: dict) -> list[dict]:
    """The open cases of a timeline with their allowed options. Facts are those known during the event."""
    facts = timeline.get("facts_for_the_agent", {})
    zones = {a["target"]: a for a in timeline["actions"] if a["kind"] == "zone"}
    road_closures = sorted(a["hour"] for a in timeline["actions"] if a["kind"] == "roads")
    out = []
    for number, case in enumerate(timeline["open_cases_for_the_agent"], start=1):
        kind = case["case"]
        if kind == "shelter over capacity":
            shelter = case["facts"]
            overflow = shelter["residents_assigned_all_zones"] - shelter["capacity"]
            zone_name = case["target"].split(" of ", 1)[1]
            others = [s for s in zones.get(zone_name, {}).get("facts", {}).get("shelters", []) if s["name"] != shelter["name"]]
            spare = sum(max(0, s["capacity"] - s["residents_assigned_all_zones"]) for s in others)
            options = [
                {"id": "open_and_report", "what": "open the shelter, report the overflow to emergency management", "rule_default": True},
                {"id": "request_transport", "what": "open the shelter and request buses for the overflow to a shelter outside walking range"},
            ]
            if spare >= overflow:
                options.insert(1, {"id": "redirect_overflow", "what": "send the overflow on to the zone's other shelters, which have room"})
            case_facts = {"shelter": shelter["name"], "zone": zone_name, "capacity": shelter["capacity"],
                          "residents_assigned": shelter["residents_assigned_all_zones"], "overflow": overflow,
                          "spare_places_in_other_shelters_of_the_zone": spare}  # fmt: skip
        elif kind.startswith("residents without"):
            order = zones.get(case["target"])
            options = [
                {"id": "order_and_flag", "what": "order the zone with the others and flag these residents for transport", "rule_default": True},
                {"id": "pickup_before_closure", "what": "send a vehicle for these residents when the zone is ordered, before the first road closes"},
            ]
            case_facts = {"zone": case["target"], "residents_without_route": case["residents"],
                          "zone_ordered_at_hour": order["hour"] if order else None,
                          "first_road_closure_at_hour": road_closures[0] if road_closures else None}  # fmt: skip
        elif kind.startswith("observed level above"):
            options = [
                {"id": "keep_q90", "what": "keep the 90% error margin on the forecast", "rule_default": True},
                {"id": "widen_to_q99", "what": "use the 99% error margin for the rest of the event: orders come earlier, false alarms rise"},
            ]
            case_facts = {"hours_above_the_upper_forecast": len(case["hours"]), "hours_checked": facts.get("hours_checked"),
                          "share_expected_above_a_calibrated_margin_percent": 10, "margin_levels_percent": [90, 99],
                          "lead_hours": [1, 6, 12, 24],
                          "narrow_margin_m_by_lead_hour": [facts["q90_margin_m_scaled"][i] for i in (0, 5, 11, 23)] if facts else None,
                          "wide_margin_m_by_lead_hour": [facts["q99_margin_m_scaled"][i] for i in (0, 5, 11, 23)] if facts else None}  # fmt: skip
        else:
            options = [
                {"id": "follow_lightgbm", "what": "follow the LightGBM forecast, the one with the smaller backtest error", "rule_default": True},
                {"id": "take_the_higher", "what": "act on the higher of the two forecasts while they disagree"},
            ]
            case_facts = {"hours_in_disagreement": len(case["hours"]), "largest_gap_m": case["max_gap_m"],
                          "disagreement_measured_at_lead_hours": 6, "backtest_lead_hours": [1, 3, 6, 12, 24],
                          "mean_absolute_error_m_by_lead_hour": facts.get("mae_m_test")}  # fmt: skip
        out.append({"case_id": number, "case": kind, "facts": case_facts, "options": options})
    return out


def orders(timeline: dict) -> list[dict]:
    """The evacuation orders with the facts a message may use."""
    out = []
    for action in timeline["actions"]:
        if action["kind"] != "zone":
            continue
        f = action["facts"]
        shelters = sorted(f["shelters"], key=lambda s: -s["capacity"])[:2]
        out.append(
            {
                "target": action["target"], "ordered_at_utc": action["time_utc"], "trigger": action["trigger"],
                "water_expected_in_hours": action["forecast_water_in_h"], "residents": f["residents"],
                "walk_minutes_nine_in_ten_need_at_most": f["walk_p90_min"],
                "largest_shelters": [{"name": s["name"], "lon": s["lon"], "lat": s["lat"], "capacity": s["capacity"]} for s in shelters],
            }
        )  # fmt: skip
    return out


def template(order: dict) -> str:
    where = " or ".join(s["name"] for s in order["largest_shelters"]) or "higher ground"
    if order["trigger"] == "observed":
        return f"Water has reached {order['target']}. Leave now on foot for {where}."
    return f"Water is expected in {order['target']} in about {order['water_expected_in_hours']} hours. Leave now on foot for {where}."


def default_of(case: dict) -> str:
    return next(o["id"] for o in case["options"] if o.get("rule_default"))


def ask_model(open_cases: list[dict], evacuation_orders: list[dict], scenario: dict, client=None) -> dict:
    """One call. Returns {"decisions": [...], "messages": [...], "briefing": str, "usage": {...}}."""
    import anthropic
    from pydantic import BaseModel

    class Decision(BaseModel):
        case_id: int
        option: str
        reason: str

    class Message(BaseModel):
        target: str
        text: str

    class Answer(BaseModel):
        decisions: list[Decision]
        messages: list[Message]
        briefing: str

    client = client or anthropic.Anthropic()
    payload = {"scenario": scenario, "open_cases": open_cases, "evacuation_orders": evacuation_orders}
    response = client.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        output_format=Answer,
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"the model stopped with {response.stop_reason}")
    answer = response.parsed_output.model_dump()
    answer["usage"] = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
    return answer


def settle(open_cases: list[dict], evacuation_orders: list[dict], scenario: dict, answer: dict | None) -> dict:
    """Merge the model's answer with the defaults, replacing whatever fails the checks."""
    picked = {d["case_id"]: d for d in (answer or {}).get("decisions", [])}
    texts = {m["target"]: m["text"] for m in (answer or {}).get("messages", [])}
    replaced = {"options_not_on_the_list": 0, "texts_with_unknown_numbers": 0}
    decisions = []
    for case in open_cases:
        allowed = {o["id"]: o["what"] for o in case["options"]}
        choice, by = default_of(case), "rule default"
        reason = "no model was asked"
        if case["case_id"] in picked:
            want = picked[case["case_id"]]
            if want["option"] in allowed:
                choice, by, reason = want["option"], MODEL, want["reason"]
                if not number_tokens(reason) <= numbers_in(case):
                    reason, replaced["texts_with_unknown_numbers"] = "(reason dropped: it contained a number that is not in the facts)", replaced["texts_with_unknown_numbers"] + 1
            else:
                reason, replaced["options_not_on_the_list"] = f"the model chose '{want['option']}', which is not an option", replaced["options_not_on_the_list"] + 1
        decisions.append({"case_id": case["case_id"], "case": case["case"], "facts": case["facts"], "options": case["options"],
                          "chosen": choice, "what": allowed[choice], "decided_by": by, "differs_from_rule_default": choice != default_of(case), "reason": reason})  # fmt: skip
    messages = []
    for order in evacuation_orders:
        text, by = template(order), "template"
        if order["target"] in texts:
            if number_tokens(texts[order["target"]]) <= numbers_in(order):
                text, by = texts[order["target"]], MODEL
            else:
                replaced["texts_with_unknown_numbers"] += 1
        messages.append({"target": order["target"], "ordered_at_utc": order["ordered_at_utc"], "text": text, "written_by": by})
    briefing = (answer or {}).get("briefing")
    if briefing and not number_tokens(briefing) <= numbers_in([open_cases, evacuation_orders, scenario]):
        briefing, replaced["texts_with_unknown_numbers"] = None, replaced["texts_with_unknown_numbers"] + 1
    return {"decisions": decisions, "messages": messages, "briefing": briefing, "replaced_by_the_checks": replaced}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("city")
    parser.add_argument("--llm", action="store_true", help="ask Claude (costs money); without it only rule defaults and templates")
    args = parser.parse_args()
    out_dir = HERE / "results" / args.city
    timeline = json.loads((out_dir / "timeline.json").read_text())
    open_cases, evacuation_orders = cases(timeline), orders(timeline)
    answer, mode = None, "rule defaults and templates, no model call"
    if args.llm:
        answer = ask_model(open_cases, evacuation_orders, timeline["scenario"])
        mode = f"one call to {MODEL}"
    result = {"city": args.city, "mode": mode, "usage": (answer or {}).get("usage"),
              **settle(open_cases, evacuation_orders, timeline["scenario"], answer)}  # fmt: skip
    (out_dir / "agent.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"mode": mode, "cases": len(open_cases), "messages": len(evacuation_orders),
                      "differs_from_rule_default": sum(d["differs_from_rule_default"] for d in result["decisions"]),
                      "replaced_by_the_checks": result["replaced_by_the_checks"], "usage": result["usage"]}, indent=1))  # fmt: skip


if __name__ == "__main__":
    main()
