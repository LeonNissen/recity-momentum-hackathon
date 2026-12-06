"""The agents of the design loop (#i115): one specialist per scoring criterion, and an integrator.

Each specialist sees the whole plan's numbers but may change only its own settings and place only its own kinds
of project; the checker refuses anything outside that domain. Each is briefed with the section of
docs/research/city-design-principles.md that belongs to its criterion and must cite principle IDs from it.
"""

from __future__ import annotations

import re
from pathlib import Path

PRINCIPLES = Path(__file__).resolve().parents[1] / "docs" / "research" / "city-design-principles.md"

ROLES = {
    "hazard": {
        "title": "Hazard-proof specialist",
        "criterion": "Hazard-proof, 30 points: fewer residents AND fewer built m2 than today in every worst-case zone, "
                     "hazard by hazard; any rise in one zone costs points. Zones are fixed: only where people and buildings "
                     "sit lowers the count.",
        "section": "## 1. Hazard-proof",
        "may_change": ["receive_outside", "margin_cells", "cap"],
        "projects": ["shelter"],
        "focus": "Which residents and built m2 are still in a zone, and what rule would take them out without pushing "
                 "anyone into another zone. Shelters for residents who stay in landslide or liquefaction zones.",
    },
    "housing": {
        "title": "Everyone-stays specialist",
        "criterion": "Lock: today's population is all housed in the city, nobody moved out. Within it: short moves keep "
                     "communities together, floor area per person kept, admired mid-rise rather than towers.",
        "section": "## 2. Everyone stays",
        "may_change": ["cap", "max_floors", "site_coverage", "edge_m"],
        "projects": [],
        "focus": "Mean move distance, share moved within 3 km, how many residents move at all, storeys of the new "
                 "blocks and how much new ground the homes take. Note: the cap is lowered automatically until the "
                 "blocks fit max_floors (plan.cap_used shows the cap in force), so a higher cap needs more floors "
                 "or more site coverage to take effect.",
    },
    "smart": {
        "title": "Smart-systems specialist",
        "criterion": "Smart, 15 points: power sized for peak cooling, transit where people live, shade and green where "
                     "heat lands, shelters on safe ground near the people who need them. Each system cites the numbers "
                     "that place it.",
        "section": "## 3. Smart",
        "may_change": [],
        "projects": ["shelter", "transit_stop", "park"],
        "focus": "Share of residents within 800 m of a shelter, 500 m of a stop, 300 m of green; residents in "
                 "landslide or liquefaction zones without a shelter in reach.",
    },
    "sustainable": {
        "title": "Sustainability specialist",
        "criterion": "Sustainable, 15 points: clean power sited on the solar and wind atlases, land kept green or "
                     "carbon-rich against today (land cover, biomass, soil carbon).",
        "section": "## 4. Sustainable",
        "may_change": ["green_reserve", "freed_land_becomes", "freed_dry_land_becomes"],
        "projects": ["solar_field", "park"],
        "focus": "Rooftop and field solar against cooling demand, tree cover and biomass against today, what the "
                 "emptied land becomes.",
    },
    "flair": {
        "title": "Urbanist (Flair) specialist",
        "criterion": "Flair, 40 points: creativity, looks, a city everyone wants to live in, features beyond the "
                     "minimum, each passing the same checks and with a stated reason.",
        "section": "## 5. Flair",
        "may_change": ["max_floors", "site_coverage", "freed_land_becomes", "freed_dry_land_becomes"],
        "projects": ["park"],
        "focus": "Block form (storeys, site coverage), the character of the emptied land, parks that make a "
                 "neighbourhood loved. No code measures Flair: argue it, and keep every lock.",
    },
}

INTEGRATOR = {
    "title": "Integrator",
    "focus": "Merge the specialists' proposals into one change for this round. You see each proposal with the change "
             "the checker measured when it was applied alone, and the checker's verdict. Prefer changes that passed and "
             "raised the score proxy; combine changes that touch different settings; where two touch the same setting, "
             "pick one value and say why. Never include a refused change unchanged. You may drop everything.",
}


def principles_section(heading: str) -> str:
    """The section of the principles document under `heading`, up to the next level-2 heading."""
    text = PRINCIPLES.read_text()
    start = text.find(heading)
    if start < 0:
        return ""
    end = text.find("\n## ", start + len(heading))
    section = text[start: end if end > 0 else len(text)]
    return re.sub(r"\n{3,}", "\n\n", section)


def known_ids() -> set[str]:
    return set(re.findall(r"^\| ([HRSF]\d+) \|", PRINCIPLES.read_text(), re.M))
