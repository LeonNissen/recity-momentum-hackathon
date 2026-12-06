"""Measurement-first CRT alternative; the delivered variant A stays unchanged."""

import numpy as np

import crt_scene
from crt_scene import aim as aim
from crt_scene import ease


def setup(width, samples, texture):
    scene, node, spill, camera = crt_scene.setup(width, samples, texture)
    # A readable case and keyboard in a dark room, including on a projector
    scene.view_settings.exposure = .65
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .09
    scene.objects["Distant cold window"].data.energy = 185
    scene.objects["Barely visible housing edge"].data.energy = 95
    return scene, node, spill, camera


def forecast(evidence, t):
    progress = ease((t - 3.05) / 3.10)
    hours = np.linspace(-1, -1 + 7 * progress, max(2, round(240 * progress)))
    anchors = evidence["anchors"]
    median = np.interp(hours, [a[0] for a in anchors], [a[1] for a in anchors])
    upper = median + np.interp(hours, [a[0] for a in anchors], [a[2] for a in anchors])
    return hours, median, upper


def warning_time(evidence):
    # The cue is derived from the actual revealed upper trace crossing the line
    for t in np.linspace(3.05, 6.15, 3101):
        if forecast(evidence, t)[2][-1] >= evidence["threshold"]:
            return float(t)
    raise ValueError("Saved forecast never crosses the real threshold")


def display(evidence, t, path):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    w, h = 1200, 840
    yy, xx = np.mgrid[:h, :w]
    mask = np.clip(1 - .32 * (((xx-w/2)/(w/2))**2 + ((yy-h/2)/(h/2))**2), .1, 1)
    scan = np.where(yy % 3 == 0, .68, 1.)
    background = np.stack([mask*scan*1.2, mask*scan*4.2, mask*scan*2.0], -1)
    ink = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(ink)
    warning = ease((t - evidence["warning_reveal_seconds"]) / .42)
    color = tuple(round(a+(b-a)*warning) for a,b in zip((77,234,122),(255,142,43)))
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New.ttf", 28)
    small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New.ttf", 23)
    focus = ease((t - 2.35) / .8)

    def dim(amount):
        return tuple(round(c*amount) for c in color)

    def water_point(hour, value):
        x = 95 + (hour+11)/17*1000
        full_y = 735 - (value+2.7)/5.6*620
        first_y = 265 - (value+2.7)/5.6*165
        return (x, first_y + (full_y-first_y)*focus)

    past = [r for r in evidence["past"] if r[""].startswith("2022-12-27")]
    assert len(past) == 11
    measure_progress = ease(t / 2.25)
    observed_hours = np.linspace(-11, -11+10*measure_progress, 140)
    levels = np.interp(observed_hours, np.arange(-11,0), [float(r["level"]) for r in past])
    observed_points = [water_point(x,y) for x,y in zip(observed_hours, levels)]
    d.line(observed_points, fill=dim(.78), width=4)
    x,y = observed_points[-1]
    d.ellipse((x-3,y-3,x+3,y+3), fill=color)
    d.text((95, 54), "WATER", font=font, fill=dim(.62*(1-focus)))

    # Exactly the same historical hours, separate scales, no invented axis numbers
    for field,label,bottom in [("wind_speed","WIND",480),("pressure","PRESSURE",700)]:
        if focus >= 1:
            continue
        values = np.array([float(r[field]) for r in past])
        low, high = float(values.min()), float(values.max())
        points = [(95+(x+11)/10*1000, bottom-(y-low)/(high-low)*120)
                  for x,y in zip(observed_hours,np.interp(observed_hours,np.arange(-11,0),values))]
        d.text((95,bottom-167), label, font=font, fill=dim(.62*(1-focus)))
        d.line(points, fill=dim(.74*(1-focus)), width=3)
        x,y = points[-1]
        d.ellipse((x-3,y-3,x+3,y+3), fill=dim(1-focus))

    if focus > 0:
        threshold = evidence["threshold"]
        ty = water_point(0,threshold)[1]
        d.line([(95,ty),(1095,ty)],fill=dim(.40*focus),width=2)
        d.text((95,ty-36),f"{threshold:.3f}",font=small,fill=dim(.72*focus))
        d.text((932,775),"11:00 UTC",font=small,fill=dim(.62*focus))
    if t >= 3.05:
        hours, median, upper = forecast(evidence,t)
        points = [water_point(x,y) for x,y in zip(hours,median)]
        edge = [water_point(x,y) for x,y in zip(hours,upper)]
        d.polygon(edge+points[::-1],fill=dim(.43))
        d.line(edge,fill=dim(.48),width=2)
        d.line(points,fill=color,width=4)
        x,y = points[-1]
        d.ellipse((x-4,y-4,x+4,y+4),fill=color)
    if warning > 0:
        # A single tube-drawn indicator; no triangular warning illustration
        d.ellipse((1077,748,1123,794), outline=dim(warning), width=2)
        d.line([(1100,758),(1100,776)], fill=dim(warning),width=3)
        d.ellipse((1098,782,1102,786),fill=dim(warning))
    rgb = background + np.asarray(ink)*.88 + np.asarray(ink.filter(ImageFilter.GaussianBlur(4)))*.6
    Image.fromarray(np.clip(rgb,0,255).astype(np.uint8)).save(path)
    return warning
