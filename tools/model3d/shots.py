"""Camera shots and looks for the Seattle model. Pure data, no Blender import.

Positions are model metres: x east, y north of the grid centre (47.6076 N, 122.3420 W), z above sea level.
Landmarks used for framing: downtown towers about (850, -350), Space Needle about (-550, 1440),
Elliott Bay west of x = -1000, Lake Union about (700, 3300), Duwamish valley about (1500, -7000).

A shot: `keys` are camera stations the camera eases between over `seconds`; each has a position `pos`,
a point it looks at `look` and a lens in mm. `look_name` picks the time of day from LOOKS,
`scenario` picks what is shown: today, flood (river flood, 1-in-100-year depth) or redesign.
"""

LOOKS = {
    # late afternoon sun from the south-west, long shadows
    "golden": {"sky": "nishita", "sun_elevation": 9.0, "sun_azimuth": 235.0, "night": 0.0, "edge_glow": 0.0, "trails": 0.0, "window_light": 0.0,
               "exposure": -3.6, "haze": 0.55, "haze_colour": (0.80, 0.62, 0.45), "sky_strength": 1.0},
    # clear midday, for checking the model rather than for the film
    "day": {"sky": "nishita", "sun_elevation": 42.0, "sun_azimuth": 190.0, "night": 0.0, "edge_glow": 0.0, "trails": 0.0, "window_light": 0.0,
            "exposure": -4.4, "haze": 0.4, "haze_colour": (0.62, 0.72, 0.85), "sky_strength": 1.0},
    # just after sunset: the look of the reference (teal shadows, warm windows, light trails, outlined towers)
    "bluehour": {"sky": "dusk", "sun_azimuth": 262.0, "night": 1.0, "edge_glow": 1.2, "trails": 0.9,
                 "window_light": 0.4, "exposure": 1.7, "haze": 0.55, "haze_colour": (0.10, 0.17, 0.28), "sky_strength": 0.42},
    # a clear morning, sun from the east-south-east: the happy start of the story
    "morning": {"sky": "nishita", "sun_elevation": 16.0, "sun_azimuth": 112.0, "night": 0.0, "edge_glow": 0.0, "trails": 0.0, "window_light": 0.0,
                "exposure": -4.0, "haze": 0.7, "haze_colour": (0.72, 0.78, 0.86), "haze_depth": 16_000.0, "sky_strength": 1.0,
                "backdrop": [(0.0, (0.72, 0.78, 0.86)), (0.5, (0.72, 0.78, 0.86)), (0.54, (0.60, 0.72, 0.88)), (0.65, (0.36, 0.55, 0.85)), (1.0, (0.16, 0.34, 0.72))]},
    # the storm as the camera sees it: dark overcast, heavy grey haze
    # (no backdrop, so the compositor scales the haze colour by 0.18: the values above 1 are a mid grey on screen)
    "stormfront": {"sky": "overcast", "sun_azimuth": 200.0, "night": 0.3, "edge_glow": 0.0, "trails": 0.3, "window_light": 0.5,
                   "exposure": 0.45, "haze": 0.88, "haze_colour": (2.4, 2.55, 2.7), "haze_depth": 9_000.0, "sky_strength": 0.9},
    # the last minutes of sun: long warm light, thick haze, first lit windows, light trails on the motorways
    "sunset": {"sky": "nishita", "sun_elevation": 3.5, "sun_azimuth": 248.0, "night": 0.45, "edge_glow": 0.35, "trails": 0.5, "window_light": 1.2,
               "exposure": -2.1, "haze": 0.9, "haze_colour": (0.80, 0.56, 0.42), "haze_depth": 12_000.0, "sky_strength": 1.0,
               "backdrop": [(0.0, (0.80, 0.56, 0.42)), (0.5, (0.80, 0.56, 0.42)), (0.53, (0.74, 0.58, 0.50)), (0.6, (0.42, 0.48, 0.60)), (1.0, (0.16, 0.26, 0.48))]},
    # overcast storm light for the hazard shot
    "storm": {"sky": "overcast", "sun_azimuth": 200.0, "night": 0.25, "edge_glow": 0.0, "trails": 0.0, "window_light": 0.3,
              "exposure": 0.2, "haze": 0.8, "haze_colour": (0.32, 0.35, 0.38), "sky_strength": 0.9},
}

SHOTS = {
    # the reference framing: high oblique over the bay, slow push-in on the towers
    "skyline_push": {"look_name": "bluehour", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (-2600, -2300, 330), "look": (850, -300, 60), "lens": 28},
        {"pos": (-1900, -1900, 290), "look": (850, -300, 70), "lens": 28},
    ]},
    # the reference framing proper: among the towers, 25 degrees down, the motorway in view
    "downtown_dusk": {"look_name": "bluehour", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (2050, -950, 430), "look": (800, -300, 95), "lens": 30},
        {"pos": (1780, -820, 385), "look": (800, -300, 95), "lens": 30},
    ]},
    # low sun behind the camera: the aerial photo on ground and roofs carries this one
    "downtown_golden": {"look_name": "golden", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (-900, -2100, 520), "look": (900, -100, 60), "lens": 30},
        {"pos": (-650, -1850, 470), "look": (900, -100, 60), "lens": 30},
    ]},
    # where the plan both builds and empties, east of downtown: render once as today, once as redesign
    "plan_east": {"look_name": "golden", "scenario": "redesign", "seconds": 5.0, "keys": [
        {"pos": (2300, -1000, 430), "look": (3900, 700, 40), "lens": 30},
        {"pos": (2500, -800, 390), "look": (3900, 700, 40), "lens": 30},
    ]},
    # the film (#i103): high and far, long lens, slow; the model's boxes read as a city from here
    "film_today": {"look_name": "sunset", "scenario": "today", "seconds": 6.0, "keys": [
        {"pos": (-3600, -3900, 900), "look": (900, -200, 80), "lens": 55},
        {"pos": (-3100, -3500, 820), "look": (900, -200, 80), "lens": 55},
    ]},
    "film_flood": {"look_name": "storm", "scenario": "flood", "seconds": 6.0, "keys": [
        {"pos": (-900, -2300, 950), "look": (1700, -7000, 0), "lens": 45},
        {"pos": (-600, -2800, 880), "look": (1700, -7000, 0), "lens": 45},
    ]},
    "film_plan": {"look_name": "sunset", "scenario": "redesign", "seconds": 6.0, "keys": [
        {"pos": (900, -2600, 900), "look": (3900, 700, 40), "lens": 75},
        {"pos": (1300, -2200, 820), "look": (3900, 700, 40), "lens": 75},
    ]},
    # Felix's storyline (docs/film-storyline.md), all in the proposed city. The clips with the same camera are
    # rendered in two looks and blended by film.py: sun turns to storm on one camera move.
    "story_morning": {"look_name": "morning", "scenario": "redesign", "seconds": 5.0, "keys": [
        {"pos": (6600, 2100, 620), "look": (3600, 500, 30), "lens": 50},
        {"pos": (6200, 1700, 560), "look": (3600, 500, 30), "lens": 50},
    ]},
    "story_turn": {"look_name": "stormfront", "scenario": "redesign", "seconds": 5.0, "keys": [
        {"pos": (-1300, -1800, 950), "look": (1700, -7000, 0), "lens": 45},
        {"pos": (-900, -2300, 900), "look": (1700, -7000, 0), "lens": 45},
    ]},
    "story_rise": {"look_name": "stormfront", "scenario": "redesign_flood", "seconds": 5.0, "water_rise_m": 2.5, "keys": [
        {"pos": (300, -4300, 520), "look": (1700, -7600, 0), "lens": 40},
        {"pos": (600, -4800, 440), "look": (1700, -7600, 0), "lens": 40},
    ]},
    # the same camera as story_rise, the water arriving by the flood wave of #i111 (our own model, 10 hours in 6 seconds)
    "story_wave": {"look_name": "stormfront", "scenario": "redesign_flood", "seconds": 6.0, "wave": True, "keys": [
        {"pos": (300, -4300, 520), "look": (1700, -7600, 0), "lens": 40},
        {"pos": (600, -4800, 440), "look": (1700, -7600, 0), "lens": 40},
    ]},
    "story_slopes": {"look_name": "stormfront", "scenario": "redesign", "seconds": 5.0, "keys": [
        {"pos": (300, -4600, 460), "look": (-1500, -6000, 80), "lens": 50},
        {"pos": (100, -4900, 410), "look": (-1500, -6000, 80), "lens": 50},
    ]},
    "skyline_golden": {"look_name": "golden", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (-3400, -900, 180), "look": (800, -200, 110), "lens": 40},
        {"pos": (-3000, -1500, 170), "look": (800, -200, 110), "lens": 40},
    ]},
    # low over the residential hills towards downtown: houses, trees, streets
    "hills_low": {"look_name": "golden", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (2600, 2400, 140), "look": (900, -200, 90), "lens": 50},
        {"pos": (2300, 2000, 120), "look": (900, -200, 90), "lens": 50},
    ]},
    # the whole city from the south, for a model overview
    "overview": {"look_name": "day", "scenario": "today", "seconds": 5.0, "keys": [
        {"pos": (-3000, -19000, 7000), "look": (0, 0, 0), "lens": 35},
        {"pos": (-2000, -17000, 6000), "look": (0, 0, 0), "lens": 35},
    ]},
    # the Duwamish valley under the 1-in-100-year river flood of the toolkit
    "flood_valley": {"look_name": "storm", "scenario": "flood", "seconds": 5.0, "keys": [
        {"pos": (200, -4200, 420), "look": (1700, -7400, 0), "lens": 32},
        {"pos": (500, -4700, 360), "look": (1700, -7400, 0), "lens": 32},
    ]},
}
