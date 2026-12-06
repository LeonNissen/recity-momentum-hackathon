"""F second pass: compact warning above the threshold, clear of both curves."""
import math
import numpy as np
from variant_F import setup as setup, camera_pose as camera_pose, aim as aim, ease as ease, load_evidence_F as load_evidence_F
from variant_d import point, forecast, X_LEFT, X_RIGHT

def display(evidence, t, path):
    from PIL import Image, ImageDraw, ImageFont

    w, h = 1536, 1080
    yy, xx = np.mgrid[:h, :w]
    vignette = np.clip(1-.22*(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2), .1, 1)
    warning = ease((t-evidence["warning_reveal_seconds"])/.14)
    green = tuple(round(a+(b-a)*warning) for a, b in zip((87, 235, 143), (255, 162, 58)))
    cyan = tuple(round(a+(b-a)*warning) for a, b in zip((106, 224, 230), (255, 162, 58)))
    amber = (255, 157, 45)
    background_color = [a+(b-a)*warning for a, b in zip((1.4, 5., 2.4), (4.6, 2.8, 1.))]
    background = np.stack([vignette*c for c in background_color], -1)
    ink = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(ink)
    face = "/System/Library/Fonts/Supplemental/Courier New.ttf"
    title, font, small = [ImageFont.truetype(face, size) for size in (48, 36, 28)]

    def dim(color, factor):
        return tuple(round(c*factor) for c in color)

    # The recent measured water is permanently on its final, common time axis
    past = [r for r in evidence["past"] if r[""].startswith("2022-12-27")][-5:]
    assert len(past) == 5
    hours = np.linspace(-5, -5+4*ease(t/.72), 180)
    water = np.interp(hours, np.arange(-5, 0), [float(r["level"]) for r in past])
    d.text((125, 85), "MEASURED", font=title, fill=dim(green, .9))
    d.line([point(x, y) for x, y in zip(hours, water)], fill=green, width=5)

    # Two genuine input traces briefly occupy otherwise empty space above water
    weather = 1-ease((t-.70)/.28)
    for field, label, bottom in (("wind_speed", "WIND", 218), ("pressure", "PRESSURE", 303)):
        if weather <= 0:
            break
        values = np.asarray([float(r[field]) for r in past])
        points = [(point(x, 0)[0], bottom-(y-values.min())/np.ptp(values)*35)
                  for x, y in zip(hours, np.interp(hours, np.arange(-5, 0), values))]
        d.text((125, bottom-72), label, font=small, fill=dim(green, .55*weather))
        d.line(points, fill=dim(green, .72*weather), width=3)

    # Threshold never changes position, including the opening measured-only beat
    threshold_y = point(0, evidence["threshold"])[1]
    d.line([(X_LEFT, threshold_y), (X_RIGHT, threshold_y)], fill=dim(amber, .46), width=2)
    d.text((125, threshold_y-48), "2.078 M", font=font, fill=dim(amber, .9))
    split = ease((t-.78)/.20)
    now_x = point(0, 0)[0]
    if split > 0:
        d.line([(now_x, 180), (now_x, 935)], fill=dim(green, .65*split), width=3)
        d.text((now_x-31, 948), "NOW", font=font, fill=dim(green, split))
        d.text((now_x+82, 85), "FORECAST", font=title, fill=dim(cyan, split))
        for hour in (1, 6):
            x = point(hour, 0)[0]
            d.line([(x, 923), (x, 936)], fill=dim(cyan, .7*split), width=2)
            d.text((x-40, 948), f"+{hour} H", font=small, fill=dim(cyan, .9*split))
    if t >= 1.275:
        hours, lower, median, upper = forecast(evidence, t)
        center = [point(x, y) for x, y in zip(hours, median)]
        low = [point(x, y) for x, y in zip(hours, lower)]
        high = [point(x, y) for x, y in zip(hours, upper)]
        fan = ease((t-1.70)/.30)
        if fan > 0:
            d.text((now_x+82, 151), "80% RANGE", font=font, fill=dim(cyan, .9*fan))
            d.polygon(high+low[::-1], fill=dim(cyan, .30*fan))
            d.line(high, fill=dim(cyan, .98*fan), width=2)
            d.line(low, fill=dim(cyan, .98*fan), width=2)
        distance, dash = 0., []
        previous = center[0]
        for p in center:
            distance += math.dist(previous, p)
            if int(distance/15) % 2 == 0:
                dash.append(p)
            elif dash:
                if len(dash) > 1:
                    d.line(dash, fill=cyan, width=4)
                dash = []
            previous = p
        if len(dash) > 1:
            d.line(dash, fill=cyan, width=4)
        for hour, lower, med, upper in evidence["fan_anchors"][1:3]:
            if hour <= hours[-1] and fan > 0:
                x, lo = point(hour, lower)
                _, hi = point(hour, upper)
                d.line([(x, hi), (x, lo)], fill=dim(cyan, fan), width=2)
                d.line([(x-7, hi), (x+7, hi)], fill=cyan, width=3)
                d.line([(x-7, lo), (x+7, lo)], fill=cyan, width=3)
    if warning > 0:
        d.ellipse((1304, 158, 1390, 244), outline=dim(amber, warning), width=5)
        d.line([(1347, 176), (1347, 208)], fill=dim(amber, warning), width=6)
        d.ellipse((1344, 219, 1350, 225), fill=dim(amber, warning))
        anchors = np.asarray(evidence["fan_anchors"])
        crossing = float(np.interp(evidence["threshold"], anchors[1:3, 3], anchors[1:3, 0]))
        x, y = point(crossing, evidence["threshold"])
        d.ellipse((x-12, y-12, x+12, y+12), outline=dim(amber, warning), width=4)
    d.text((125, 1021), "HISTORICAL REPLAY  /  27 DEC 2022", font=small, fill=dim(green, .58))
    if warning > 0:
        bold = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 56)
        sub = ImageFont.truetype(face, 36)
        # Warning occupies the upper-left empty area below MEASURED, above threshold; both traces remain visible
        d.rounded_rectangle((110, 150, 745, 295), radius=16, fill=(18, 12, 5), outline=dim(amber, warning), width=4)
        d.ellipse((140, 234, 186, 280), outline=dim(amber, warning), width=7)
        d.line((163, 243, 163, 260), fill=dim(amber, warning), width=8)
        d.ellipse((160, 267, 166, 273), fill=dim(amber, warning))
        d.text((138, 163), "FLOOD WARNING", font=bold, fill=dim(amber, warning))
        d.text((208, 235), "+6 H", font=sub, fill=dim(amber, warning))
    Image.fromarray(np.clip(background+np.asarray(ink), 0, 255).astype(np.uint8)).save(path)
    return warning
