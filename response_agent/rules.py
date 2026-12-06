"""The rule part of the response agent. Pure functions, no data access.

An asset is anything with a level at which water reaches it (`floods_at_m`) and a time the
action on it needs before the water arrives (`lead_h`): an evacuation zone, a road, a
substation. One rule covers all of them:

    Act on an asset when the forecast says water reaches it within lead_h + SLACK_H hours,
    or when the observed level is already there.

"The forecast says" means the upper forecast: the model's forecast plus the q90 error margin of
its backtest at that lead hour. So the backtest error is a number the decision uses, and a
later crossing can wait: the nearer the hour, the smaller the margin.
"""

from dataclasses import dataclass, field

SLACK_H = 2  # decide this many hours before the last possible moment


@dataclass
class Asset:
    kind: str  # "zone" | "roads" | "substation"
    name: str
    floods_at_m: float
    lead_h: float
    facts: dict = field(default_factory=dict)


@dataclass
class Action:
    hour: int  # index into the scenario at which the action is ordered
    asset: Asset
    reason: str  # "forecast" | "observed"
    expected_in_h: int | None  # forecast hours until the water reaches the asset
    upper_m: float | None  # the upper forecast that triggered it


def first_crossing(path, threshold: float) -> int | None:
    """1-based lead hour at which the path first reaches the threshold, or None."""
    for lead, value in enumerate(path, start=1):
        if value == value and value >= threshold:
            return lead
    return None


def decide(hour: int, observed_m: float | None, upper_path, assets: list[Asset], done: set[str]) -> list[Action]:
    """Actions to order now. `upper_path[i]` is the upper forecast for hour + i + 1; `done` is updated."""
    actions = []
    for asset in assets:
        if asset.name in done:
            continue
        if observed_m is not None and observed_m == observed_m and observed_m >= asset.floods_at_m:
            actions.append(Action(hour, asset, "observed", 0, observed_m))
        else:
            lead = first_crossing(upper_path, asset.floods_at_m)
            if lead is None or lead > asset.lead_h + SLACK_H:
                continue
            actions.append(Action(hour, asset, "forecast", lead, float(upper_path[lead - 1])))
        done.add(asset.name)
    return actions


def outcome(action_hour: int | None, crossing_hour: int | None, lead_h: float) -> str:
    """How an action compares with what the water really did (both as scenario hour indices)."""
    if crossing_hour is None:
        return "not needed" if action_hour is None else "false alarm"
    if action_hour is None:
        return "missed"
    return "in time" if crossing_hour - action_hour >= lead_h else "late"


def all_clear(observed_m: float, upper_path, lowest_active_m: float) -> bool:
    """Stand down when the level and the whole upper forecast are below the lowest asset acted on."""
    return observed_m < lowest_active_m and all(v != v or v < lowest_active_m for v in upper_path)
