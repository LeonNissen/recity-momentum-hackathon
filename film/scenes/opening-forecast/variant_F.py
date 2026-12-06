"""Modern panel in a dusk workspace; D's fixed, source-verified plot and timing."""

import math

import bpy
import numpy as np
from mathutils import Vector

from crt_scene import aim, box, ease, light, mat
from variant_d import load_evidence_d, point, forecast, X_LEFT, X_RIGHT


def camera_pose(t):
    p = ease(min(t / 3.0, 1))
    return (1.10-.10*p, -8.80+.32*p, 2.12+.012*p), (0, -.02, 1.94)


def setup(width, samples, texture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, True
    s.cycles.use_adaptive_sampling = False
    s.cycles.seed, s.cycles.use_animated_seed = 41, False
    s.cycles.pixel_filter_type, s.cycles.filter_width = "BLACKMAN_HARRIS", 1.5
    s.cycles.max_bounces = 5
    s.render.resolution_x, s.render.resolution_y = width, 1080
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGB"
    s.render.use_motion_blur = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .45
    w = bpy.data.worlds.new("Blue hour")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (.22,.30,.48,1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = .18
    s.world = w
    silver = mat("Satin aluminium", (.40,.44,.48), .27, .8)
    black = mat("Fine graphite bezel", (.009,.012,.016), .29, .3)
    wood = mat("Warm oak", (.24,.115,.045), .42)
    nt = wood.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 3
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = (1,32,6)
    nt.links.new(coord.outputs["Generated"],mapping.inputs[0])
    nt.links.new(mapping.outputs["Vector"],tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.10,.041,.015,1)
    ramp.color_ramp.elements[1].color = (.38,.21,.095,1)
    nt.links.new(tex.outputs["Fac"],ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Base Color"])
    plaster = mat("Warm white plaster", (.53,.51,.46), .9)
    box("Oak desk", (0,-.2,0), (10,5.4,.15), wood,.06)
    box("Quiet wall", (0,3.2,3), (14,.15,7),plaster)
    box("Display body", (0,0,2.20),(4.90,.11,2.87),silver,.07)
    box("Thin black perimeter", (0,-.067,2.20),(4.82,.025,2.79),black,.045)
    box("Slim metal stem", (0,.07,.48),(.24,.21,.85),silver,.04)
    box("Low aluminium foot", (0,-.02,.13),(1.60,.90,.08),silver,.04)
    screen = mat("Crisp flat modern panel",(.001,.002,.003),.50)
    p = screen.node_tree.nodes["Principled BSDF"]
    image = screen.node_tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(texture))
    image.interpolation = "Linear"
    screen.node_tree.links.new(image.outputs["Color"],p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 2.0
    # Flat panel with exact UVs, no CRT curvature or scanlines
    mesh = bpy.data.meshes.new("Flat panel UV")
    mesh.from_pydata([(-2.35,-.083,.875),(2.35,-.083,.875),(2.35,-.083,3.525),(-2.35,-.083,3.525)],[],[(0,1,2,3)])
    mesh.materials.append(screen)
    mesh.uv_layers.new()
    for i,uv in enumerate(((0,0),(1,0),(1,1),(0,1))):
        mesh.uv_layers.active.data[i].uv = uv
    panel = bpy.data.objects.new("Image panel",mesh)
    s.collection.objects.link(panel)
    # Small wireless keyboard, no labels or logos
    box("Compact keyboard",(.1,-1.52,.13),(2.20,.72,.10),silver,.04)
    key = mat("Ivory keys",(.57,.57,.53),.5)
    for row in range(4):
        for col in range(14):
            box("Key",(-.88+col*.15,-1.75+row*.15,.20),(.13,.12,.055),key,.018)
    box("Space bar",(.1,-1.88,.20),(.85,.11,.055),key,.018)
    ceramic = mat("Matte stone ceramic",(.43,.39,.32),.8)
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=.31,radius2=.39,depth=.65,location=(-3.37,.6,.40))
    bpy.context.object.data.materials.append(ceramic)
    leafmat = mat("Deep green leaves",(.025,.12,.046),.6)
    stemmat = mat("Plant stems",(.033,.068,.025),.8)
    for i in range(9):
        a=i*2.4
        top = Vector((-3.37+.52*math.cos(a),.6+.45*math.sin(a),1.15+(i%3)*.29))
        base = Vector((-3.37,.6,.67))
        delta=top-base
        bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.012,depth=delta.length,location=(top+base)/2)
        stem=bpy.context.object
        stem.rotation_euler=delta.to_track_quat("Z","Y").to_euler()
        stem.data.materials.append(stemmat)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,location=top)
        leaf=bpy.context.object
        leaf.scale=(.18,.36,.055)
        leaf.rotation_euler=(.35,.3,a)
        leaf.data.materials.append(leafmat)
    # Tall cool window and wooden mullions, far behind the screen
    glass = mat("Blue dusk window",(.09,.18,.34),.4)
    wp=glass.node_tree.nodes["Principled BSDF"]
    wp.inputs["Emission Color"].default_value=(.20,.36,.67,1)
    wp.inputs["Emission Strength"].default_value=.65
    box("Window",(3.8,3.09,3.2),(3.6,.02,5.5),glass)
    for x in (2.0,3.8,5.6):
        box("Window mullion",(x,3.04,3.2),(.055,.07,5.5),silver,.01)
    box("Window crossbar",(3.8,3.04,3.35),(3.6,.07,.055),silver,.01)
    light("Blue window light",(3.4,.8,4.7),(0,0,1.5),(.40,.58,1),520,4)
    light("Soft warm room",(-3,-3,5),(0,0,1.2),(1,.75,.47),300,4)
    light("Top softbox",(0,-.2,5.5),(0,0,1.1),(.75,.83,1),110,3)
    spill=light("Steady panel bounce",(0,-.2,2.2),(0,-2,0),(.50,.72,1),9,2.5)
    spill.visible_glossy=False
    d=bpy.data.cameras.new("Slow eased push")
    d.lens=44
    cam=bpy.data.objects.new(d.name,d)
    s.collection.objects.link(cam)
    s.camera=cam
    focus=bpy.data.objects.new("Panel focus",None)
    s.collection.objects.link(focus)
    focus.location=(0,-.083,2.2)
    d.dof.use_dof,d.dof.aperture_fstop=True,6.3
    d.dof.focus_object=focus
    cam.location,target=camera_pose(0)
    aim(cam,target)
    return s,image,spill,cam


def load_evidence_F():
    return load_evidence_d()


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
        bold = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 106)
        sub = ImageFont.truetype(face, 58)
        # Warning occupies the empty upper-middle plot area; both traces remain visible
        d.rounded_rectangle((105, 390, 1430, 610), radius=16, fill=(18, 12, 5), outline=dim(amber, warning), width=4)
        d.ellipse((140, 443, 230, 533), outline=dim(amber, warning), width=7)
        d.line((185, 460, 185, 495), fill=dim(amber, warning), width=8)
        d.ellipse((181, 509, 189, 517), fill=dim(amber, warning))
        d.text((263, 408), "FLOOD WARNING", font=bold, fill=dim(amber, warning))
        d.text((267, 530), "+6 H", font=sub, fill=dim(amber, warning))
    Image.fromarray(np.clip(background+np.asarray(ink), 0, 255).astype(np.uint8)).save(path)
    return warning
