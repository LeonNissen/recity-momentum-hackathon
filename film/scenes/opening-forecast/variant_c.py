"""Measured history → dashed hindcast → native-quantile fan → threshold cue."""

import hashlib
import json
import math
from pathlib import Path

import numpy as np

import crt_scene
from crt_scene import aim as aim, ease as ease
from evidence import ROOT, load_evidence_b


def load_evidence_c():
    evidence = load_evidence_b()
    path = Path(__file__).with_name("c-quantiles.json")
    extracted = json.loads(path.read_text())
    selection_path = ROOT / "hazard_ml/extreme_water/historical_results/selection.json"
    selection = json.loads(selection_path.read_text())
    assert extracted["selection_sha256"] == hashlib.sha256(selection_path.read_bytes()).hexdigest()
    assert extracted["checkpoint_sha256"] == selection["neural"]["checkpoint_sha256"]
    assert extracted["origin_utc"] == "2022-12-27 11:00:00+00:00"
    last = float(evidence["past"][-1]["level"])
    # The only forecast anchors are genuine saved native quantiles at 1/6/24h
    evidence["fan_anchors"] = [[-1, last, last, last]]
    for hour in (1, 6, 24):
        row = extracted["quantiles"][hour]
        assert row["hour"] == hour
        values = [row[f"q{q}"] for q in (.1, .5, .9)]
        assert values[0] < values[1] < values[2]
        evidence["fan_anchors"].append([hour, *values])
    widths = [a[3]-a[1] for a in evidence["fan_anchors"]]
    assert 0 == widths[0] < widths[1] < widths[2] < widths[3]
    for comparison in extracted["saved_prediction_checks"]:
        assert comparison["absolute_delta_m"] < .000001
    evidence["sources"]["film/scenes/opening-forecast/c-quantiles.json"] = hashlib.sha256(path.read_bytes()).hexdigest()
    evidence["sources"][str(selection_path.relative_to(ROOT))] = extracted["selection_sha256"]
    evidence["band"] = "Native q0.1–q0.9; model interval, not calibrated coverage or an event probability"
    evidence["interpolation"] = "Straight joins of last observed hour and native +1/+6/+24h anchors; intervening points are drawing interpolation, not new hourly model predictions"
    evidence["quantile_extraction"] = extracted
    evidence["warning_reveal_seconds"] = warning_time(evidence)
    return evidence


def revealed_hour(t):
    if t < 4:
        return -1 + 3*ease((t-2.55)/1.45)
    return 2 + 4*ease((t-4)/1.7)


def forecast(evidence, t):
    anchors = np.asarray(evidence["fan_anchors"][:3])
    hours = np.linspace(-1, revealed_hour(t), 480)
    return hours, *(np.interp(hours, anchors[:, 0], anchors[:, col]) for col in (1, 2, 3))


def warning_time(evidence):
    for t in np.linspace(4, 6.6, 2601):
        hours, low, median, upper = forecast(evidence, t)
        if upper.max() >= evidence["threshold"]:
            return float(t)
    raise ValueError("Native upper quantile never reaches threshold")


def camera_pose(t):
    push = ease(t/8)
    return (2.75-.70*push, -8.85+.70*push, 3.12-.17*push), (0, -.55, 1.70)


def setup(width, samples, texture):
    scene, node, spill, camera = crt_scene.setup(width, samples, texture)
    scene.view_settings.exposure = .75
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .09
    scene.objects["Distant cold window"].data.energy = 185
    scene.objects["Barely visible housing edge"].data.energy = 110
    camera.data.dof.aperture_fstop = 5.6
    # Keep the compound glass outside the housing even at its curved corners
    scene.objects["Compound curved CRT glass"].location.y = -.12
    glass = node.id_data.nodes.get("Principled BSDF")
    glass.inputs["Roughness"].default_value = .105
    glass.inputs["Coat Weight"].default_value = .38
    glass.inputs["Coat Roughness"].default_value = .14
    glass.inputs["Emission Strength"].default_value = 3.2
    # Smooth manufactured bevels instead of visible low-poly shading bands
    import bpy
    for obj in list(scene.objects):
        if obj.type == "MESH" and obj.modifiers.get("Soft manufactured edge"):
            obj.modifiers.new("Manufactured weighted normals", "WEIGHTED_NORMAL")
    dark = bpy.data.materials["Rubber bezel"]
    metal = bpy.data.materials["Brushed dark metal"]
    for x in (.78, .96):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.062, depth=.045,
                                          location=(x, -1.323, .65), rotation=(math.pi/2, 0, 0))
        knob = bpy.context.object
        knob.name = "Recessed round analogue trim control"
        knob.data.materials.append(dark)
        bevel = knob.modifiers.new("Rounded trim edge", "BEVEL")
        bevel.width, bevel.segments = .009, 3
        crt_scene.box("Trim pointer", (x, -1.35, .683), (.008, .008, .027), metal, .002)
    # A narrow, soft off-axis glass reflection, clear of the plot lettering
    crt_scene.light("Soft glass window reflection", (-4.5, -3.8, 5.5), (0, -1.2, 1.8),
                    (.42, .55, .66), 30, 2.2)
    return scene, node, spill, camera


def display(evidence, t, path):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    w, h = 1536, 1080
    yy, xx = np.mgrid[:h, :w]
    vignette = np.clip(1-.22*(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2), .1, 1)
    background = np.stack([vignette*1.4, vignette*5.0, vignette*2.4], -1)
    ink = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(ink)
    plot = Image.new("RGB", (w, h))
    pd = ImageDraw.Draw(plot)
    face = "/System/Library/Fonts/Supplemental/Courier New.ttf"
    title, font, small = [ImageFont.truetype(face, size) for size in (48, 36, 28)]
    focus = ease((t-1.65)/.65)
    split = ease((t-2.15)/.35)
    warning = ease((t-evidence["warning_reveal_seconds"])/.28)
    green = (87, 235, 143)
    cyan = tuple(round(a+(b-a)*warning) for a, b in zip((106, 224, 230), (255, 162, 58)))
    amber = (255, 157, 45)
    detail = ease((t-3.25)/.85)
    # A genuine vertical viewport zoom, following the growing forecast tip
    # No quantile is multiplied or moved relative to another quantile
    anchors = np.asarray(evidence["fan_anchors"][:3])
    tip_median = float(np.interp(revealed_hour(t), anchors[:, 0], anchors[:, 2]))
    close_low, close_span = tip_median-.82, 1.12

    def dim(color, factor):
        return tuple(round(c*factor) for c in color)

    # Common physical x/y scale, with NOW at issue time and a one-hour lag gap
    def point(hour, value):
        x = 125+(hour+5)/11*1280
        # The close view spends the tube on the forecast rather than empty past
        x += (125+(hour-1)/5*1280-x)*detail
        full_y = 904-(value+2.7)/5.65*660
        close_y = 904-(value-close_low)/close_span*660
        full_y += (close_y-full_y)*detail
        first_y = 350-(value+2.7)/5.65*190
        return x, first_y+(full_y-first_y)*focus

    past = [r for r in evidence["past"] if r[""].startswith("2022-12-27")]
    assert len(past) == 11
    measured_hours = np.linspace(-11, -11+10*ease(t/1.6), 180)
    values = np.interp(measured_hours, np.arange(-11, 0), [float(r["level"]) for r in past])
    measured = [point(x, y) for x, y in zip(measured_hours, values)]
    d.text((125, 85), "MEASURED", font=title, fill=dim(green, .9*(1-detail)))
    d.text((125, 157), "WATER", font=font, fill=dim(green, .55*(1-focus)))
    for field, label, bottom in (("wind_speed", "WIND", 630), ("pressure", "PRESSURE", 884)):
        if focus >= 1:
            continue
        numbers = np.asarray([float(r[field]) for r in past])
        points = [(125+(x+11)/10*1280, bottom-(y-numbers.min())/np.ptp(numbers)*135)
                  for x, y in zip(measured_hours, np.interp(measured_hours, np.arange(-11, 0), numbers))]
        # Water also starts at full width, then contracts into measured left side
        d.text((125, bottom-194), label, font=font, fill=dim(green, .68*(1-focus)))
        pd.line(points, fill=dim(green, .80*(1-focus)), width=4)
    if focus < 1:
        # Match the three full-width input traces before the temporal split
        water_wide = [(125+(x+11)/10*1280, y) for (x, _), (_, y) in zip(zip(measured_hours, values), measured)]
        blended = [((1-focus)*a[0]+focus*b[0], b[1]) for a, b in zip(water_wide, measured)]
        pd.line(blended, fill=green, width=5)
    else:
        pd.line(measured, fill=green, width=5)
    if split > 0:
        now_x = point(0, 0)[0]
        if 115 < now_x < 1420:
            d.line([(now_x, 180), (now_x, 935)], fill=dim(green, .65*split), width=3)
            d.text((now_x-31, 948), "NOW", font=font, fill=dim(green, split))
        heading_x = (1-detail)*(now_x+82)+detail*125
        d.text((heading_x, 85), "FORECAST", font=title, fill=dim(cyan, split))
        if detail > 0:
            d.text((heading_x, 151), "80% RANGE", font=font, fill=dim(cyan, .9*detail))
        threshold_y = point(0, evidence["threshold"])[1]
        pd.line([(125, threshold_y), (1405, threshold_y)], fill=dim(amber, .45*split), width=2)
        if 275 < threshold_y < 890:
            d.text((125, threshold_y-48), "2.078 M", font=font, fill=dim(amber, .90*split))
        for hour in (1, 6):
            x = point(hour, 0)[0]
            d.line([(x, 923), (x, 936)], fill=dim(cyan, .6*split), width=2)
            # +1 is a small tick; separate its label from NOW
            if hour != 1:
                d.text((x-48, 948), f"+{hour} H", font=font, fill=dim(cyan, .9*split))
            else:
                d.text((x-31, 948), "+1 H", font=small, fill=dim(cyan, .65*split))
    if t >= 2.55:
        hours, lower, median, upper = forecast(evidence, t)
        center = [point(x, y) for x, y in zip(hours, median)]
        low = [point(x, y) for x, y in zip(hours, lower)]
        high = [point(x, y) for x, y in zip(hours, upper)]
        fan = ease((t-3.8)/.5)
        if fan > 0:
            pd.polygon(high+low[::-1], fill=dim(cyan, .30*fan))
            pd.line(high, fill=dim(cyan, .95*fan), width=3)
            pd.line(low, fill=dim(cyan, .90*fan), width=3)
        # Physical dash lengths in texture pixels; history stays solid
        distance, dash = 0., []
        previous = center[0]
        for p in center:
            distance += math.dist(previous, p)
            if int(distance/15) % 2 == 0:
                dash.append(p)
            elif dash:
                if len(dash) > 1:
                    pd.line(dash, fill=cyan, width=5)
                dash = []
            previous = p
        if len(dash) > 1:
            pd.line(dash, fill=cyan, width=5)
        # Mark actual model anchors, never synthetic numeric values
        for hour, lower, med, upper in evidence["fan_anchors"][1:3]:
            if hour <= hours[-1] and fan > 0:
                x, lo = point(hour, lower)
                _, hi = point(hour, upper)
                pd.line([(x, hi), (x, lo)], fill=dim(cyan, fan), width=2)
                pd.line([(x-6, hi), (x+6, hi)], fill=cyan, width=3)
                pd.line([(x-6, lo), (x+6, lo)], fill=cyan, width=3)
    if warning > 0:
        d.ellipse((1304, 158, 1390, 244), outline=dim(amber, warning), width=5)
        d.line([(1347, 176), (1347, 208)], fill=dim(amber, warning), width=6)
        d.ellipse((1344, 219, 1350, 225), fill=dim(amber, warning))
        # The first band/threshold contact is a data-derived position
        anchors = np.asarray(evidence["fan_anchors"])
        crossing = float(np.interp(evidence["threshold"], anchors[1:3, 3], anchors[1:3, 0]))
        x, y = point(crossing, evidence["threshold"])
        pd.ellipse((x-12, y-12, x+12, y+12), outline=dim(amber, warning), width=4)
    # Clip the animated plot to its physical viewport, preserving tube lettering
    from PIL import ImageChops
    plot = plot.crop((115, 215, 1420, 925))
    ink.paste(ImageChops.lighter(ink.crop((115, 215, 1420, 925)), plot), (115, 215))
    d.text((125, 1021), "HISTORICAL REPLAY  /  27 DEC 2022", font=small, fill=dim(green, .58))
    # Scanlines modulate actual phosphor too, with a barely perceptible flicker
    phosphor = np.asarray(ink)*.82+np.asarray(ink.filter(ImageFilter.GaussianBlur(3)))*.40
    scan = np.where(yy % 4 == 0, .76, 1.)[..., None]
    flicker = 1+.012*math.sin(t*2*math.pi*7)+.006*math.sin(t*2*math.pi*11)
    rgb = (background+phosphor)*scan*flicker
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path)
    return warning
