"""
Shorts Maker - Shape Drops scene (runs inside Blender).

Builds one "N Faces" cloth drop scene and renders it to PNG frames:
a stack of gold wire nets hangs at the top, a shape floats in the middle and an open stone box waits at the
bottom. One after another, nets with 4, 16, 64, 256 and 1024 faces drop onto the shape, drape over it, slide
off and fall into the box. Real cloth physics, so every shape drapes differently.

Run by shapedrop.py, either with Blender itself:
    blender -b --factory-startup -P shapedrop_scene.py -- job.json
or with the free "bpy" Python package:
    python shapedrop_scene.py job.json

License: MIT (see LICENSE)
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

# --------------------------------------------------------------------------- job

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
with open(argv[0], encoding="utf-8") as f:
    JOB = json.load(f)

FPS = JOB.get("fps", 30)
LEVELS = JOB.get("levels", [2, 4, 8, 16, 32])        # grid cuts per side: 4, 16, 64, 256, 1024 faces
STARTS = JOB["starts"]                                # frame each net starts to fall
END = JOB["end"]                                      # last frame
SEED = JOB.get("seed", 1)
PAL = JOB["palette"]
SHAPE = JOB["shape"]
SHEET = 3.4                                           # net size (metres)
STACK_Z = 3.05                                        # height of the bottom net in the stack
BOX_TOP = -1.9


def rgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a]


# --------------------------------------------------------------------------- materials

def material(name, color, metallic=0.0, rough=0.5, noise=None, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    if coat and "Coat Weight" in p.inputs:
        p.inputs["Coat Weight"].default_value = coat
    if noise:   # stone / concrete: blotchy colour and a little bump
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 15
        tex.inputs["Roughness"].default_value = 0.65
        streak = nt.nodes.new("ShaderNodeMapping")
        streak.inputs["Scale"].default_value = (1.0, 1.0, 3.0)   # stretched sideways, like layered stone
        coord = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(coord.outputs["Object"], streak.inputs["Vector"])
        nt.links.new(streak.outputs["Vector"], tex.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = [c * 0.45 for c in rgb(color)[:3]] + [1]
        ramp.color_ramp.elements[1].color = [min(1, c * 1.2) for c in rgb(color)[:3]] + [1]
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.15
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = noise * 18
        nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def finish(obj, mat, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def apply_mods(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear()
    old = obj.data
    obj.data = me
    bpy.data.meshes.remove(old)


# --------------------------------------------------------------------------- shapes (the collider)

def sphere(r, loc, segs=48):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    return bm


def merge(name, parts):
    bm = bmesh.new()
    for p in parts:
        me = bpy.data.meshes.new("tmp")
        p.to_mesh(me)
        p.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return mesh_obj(name, bm)


def prism(points, depth, z0=0.0, bevel=0.03):
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z0)) for x, y in points]
    face = bm.faces.new(verts)
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_obj("shape", bm)
    if bevel:
        b = obj.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        apply_mods(obj)
    return obj


def build_shape(kind):
    """The thing the nets fall on. Centred around (0, 0, 0.9), about 2 m wide."""
    c = 0.9
    if kind == "spheres":
        r = 0.5
        parts = [sphere(r, (x * 0.48, y * 0.48, c - 0.12)) for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
        parts.append(sphere(r, (0, 0, c + 0.32)))
        return merge("shape", parts)
    if kind == "orb":
        return merge("shape", [sphere(0.95, (0, 0, c))])
    if kind == "pearls":
        parts = [sphere(0.32, (x * 0.62, y * 0.62, c - 0.1)) for x in (-1, 0, 1) for y in (-1, 0, 1)]
        return merge("shape", parts)
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.45, location=(0, 0, c))
        o = bpy.context.active_object
        o.rotation_euler = (math.radians(45), math.radians(35.26), 0)   # balanced on a corner
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = 0.08, 4
        return o
    if kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.26, major_segments=64, minor_segments=24,
                                         location=(0, 0, c))
        o = bpy.context.active_object
        o.rotation_euler = (math.radians(90), 0, 0)   # standing up, like a wheel
        return o
    if kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.95, depth=1.6, location=(0, 0, c - 0.1))
        o = bpy.context.active_object
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = 0.05, 4
        return o
    if kind == "pyramid":
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.15, depth=1.4, location=(0, 0, c - 0.1))
        o = bpy.context.active_object
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = 0.05, 4
        return o
    if kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.8, depth=1.0, location=(0, 0, c - 0.1))
        o = bpy.context.active_object
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = 0.06, 4
        return o
    if kind == "gem":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, c))
        return bpy.context.active_object
    if kind == "star":
        pts = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            rr = 1.1 if i % 2 == 0 else 0.48
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        o = prism(pts, 0.45, -0.22, bevel=0.06)
        o.rotation_euler = (math.radians(90), 0, 0)   # standing up
        return o
    if kind == "heart":
        pts = []
        for i in range(72):
            t = i / 72 * 2 * math.pi
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((x / 15, y / 15 + 0.2))
        o = prism(pts, 0.5, -0.25, bevel=0.08)
        o.rotation_euler = (math.radians(90), 0, 0)   # standing up, like a heart balloon
        return o
    if kind == "rings":
        parts = []
        for loc, rot in (((-0.35, 0, c), 0), ((0.35, 0, c + 0.05), 90)):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.14, major_segments=48,
                                             minor_segments=16, location=loc, rotation=(math.radians(rot), 0, 0))
            parts.append(bpy.context.active_object)
        for p in parts[1:]:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        return parts[0]
    if kind == "pillars":
        parts = []
        for i, (x, y, h) in enumerate(((-0.55, -0.3, 1.1), (0.0, 0.35, 1.5), (0.55, -0.25, 0.8))):
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.3, depth=h, location=(x, y, c - 0.6 + h / 2))
            o = bpy.context.active_object
            b = o.modifiers.new("bevel", "BEVEL")
            b.width, b.segments = 0.12, 5
            apply_mods(o)
            parts.append(o)
        for p in parts[1:]:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        return parts[0]
    if kind == "steps":
        parts = []
        for i, (x, y, z, s) in enumerate(((0, 0, c - 0.35, 1.5), (0, 0, c + 0.25, 1.0), (0, 0, c + 0.65, 0.55))):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
            o = bpy.context.active_object
            o.scale = (s, s, 0.4 if i < 2 else 0.4)
            o.rotation_euler = (0, 0, math.radians(i * 22))
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            b = o.modifiers.new("bevel", "BEVEL")
            b.width, b.segments = 0.04, 3
            apply_mods(o)
            parts.append(o)
        for p in parts[1:]:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        return parts[0]
    if kind == "spikes":
        parts = []
        for i in range(7):
            a = i / 6 * 2 * math.pi
            x, y, h = (0, 0, 1.5) if i == 6 else (0.6 * math.cos(a), 0.6 * math.sin(a), 1.1)
            bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.42, depth=h, location=(x, y, c - 0.6 + h / 2))
            parts.append(bpy.context.active_object)
        for p in parts[1:]:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        return parts[0]
    raise ValueError("unknown shape " + kind)


SHAPES = ["spheres", "orb", "pearls", "cube", "torus", "cone", "pyramid", "cylinder", "gem", "star", "heart",
          "rings", "pillars", "steps", "spikes"]


# --------------------------------------------------------------------------- scene

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    sc.render.resolution_x, sc.render.resolution_y = JOB.get("width", 1080), JOB.get("height", 1920)
    sc.render.resolution_percentage = 100

    # world: soft studio light for reflections, mostly hidden behind the backdrop
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    hdri = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", "studio.exr")
    if os.path.exists(hdri):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35

    # backdrop: a floor far below and a wall behind, both one flat colour
    bpy.ops.mesh.primitive_plane_add(size=400, location=(-18, 18, 0), rotation=(math.radians(90), 0, math.radians(45)))
    wall = bpy.context.active_object
    finish(wall, material("backdrop", PAL["backdrop"], rough=0.95), smooth=False)

    # lights: a big soft key, a fill and a rim
    def area(name, loc, power, size, color="#ffffff"):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size, d.color = power, size, rgb(color)[:3]
        o = link(bpy.data.objects.new(name, d))
        o.location = loc
        direction = Vector((0, 0, 0.4)) - Vector(loc)
        o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return o
    area("key", (5, -1, 6), 1100, 8)
    area("fill", (-2, -6, 1), 300, 6, PAL.get("fill", "#dfe8ff"))
    area("rim", (-4, 5, 5), 700, 7)
    area("top", (0, 0, 8), 300, 3)
    wash = area("wash", (2, -2, 9), JOB.get("wash", 2500), 8)    # a soft pool of light on the wall behind
    wash.rotation_euler = (Vector((-18, 18, 2)) - wash.location).to_track_quat("-Z", "Y").to_euler()

    # the shape, sized so every shape fills the same space in the middle of the frame
    shape = build_shape(SHAPE)
    shape.name = "shape"
    if SHAPE == "cube":
        sub = shape.modifiers.new("smooth", "SUBSURF")
        sub.levels = sub.render_levels = 1
    bpy.ops.object.select_all(action="DESELECT")
    shape.select_set(True)
    bpy.context.view_layer.objects.active = shape
    apply_mods(shape)
    shape.rotation_euler.z += math.radians(JOB.get("shape_turn", 0))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    xs = [v.co for v in shape.data.vertices]
    lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
    hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
    size = max(hi.x - lo.x, hi.y - lo.y)
    k = JOB.get("shape_size", 2.3) / size
    if (hi.z - lo.z) * k > 1.9:
        k = 1.7 / (hi.z - lo.z)
    mid = (lo + hi) / 2
    for v in shape.data.vertices:
        v.co = (v.co - mid) * k + Vector((0, 0, 0.75))
    finish(shape, material("shape", PAL["shape"], metallic=PAL.get("shape_metal", 1.0),
                           rough=PAL.get("shape_rough", 0.16), coat=PAL.get("shape_coat", 0.0)),
           smooth=SHAPE not in ("gem", "pyramid", "steps", "star"))
    col = shape.modifiers.new("collision", "COLLISION")
    shape.collision.cloth_friction = JOB.get("friction", 1.0)
    shape.collision.thickness_outer = 0.025

    # the open stone box at the bottom
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, BOX_TOP - 2.5))
    box = bpy.context.active_object
    box.scale = (3.4, 3.4, 5.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, BOX_TOP - 1.5))
    hole = bpy.context.active_object
    hole.scale = (2.96, 2.96, 3.2)
    bpy.ops.object.transform_apply(scale=True)
    boolean = box.modifiers.new("hole", "BOOLEAN")
    boolean.operation, boolean.object = "DIFFERENCE", hole
    bpy.context.view_layer.objects.active = box
    apply_mods(box)
    bpy.data.objects.remove(hole)
    bev = box.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method = 0.05, 4, "ANGLE"
    apply_mods(box)
    finish(box, material("box", PAL["box"], rough=0.8, noise=1.6), smooth=False)
    box.modifiers.new("collision", "COLLISION")
    box.collision.cloth_friction = 8
    box.collision.thickness_outer = 0.03

    # a gentle sideways pull that tips each net off the shape once it has settled...
    heading = math.radians(JOB.get("slide_dir", 270))
    reach = JOB.get("pull_reach", 2.5)
    bpy.ops.object.effector_add(type="FORCE", location=(math.cos(heading) * reach, math.sin(heading) * reach, 0.0))
    wind = bpy.context.active_object
    wind.name = "tip"
    wind.field.falloff_type = "SPHERE"
    wind.field.falloff_power = 0
    wind.field.strength = 0
    wind.field.keyframe_insert("strength", frame=1)
    # ...and, if asked, a catch zone around the mouth of the box that steers falling nets inside
    if JOB.get("catch"):
        bpy.ops.object.effector_add(type="FORCE", location=(0, 0, BOX_TOP - 1.7))
        catch = bpy.context.active_object
        catch.name = "catch"
        catch.field.falloff_type = "SPHERE"
        catch.field.falloff_power = 0
        catch.field.use_max_distance = True
        catch.field.distance_max = JOB.get("catch_size", 2.9)
        catch.field.strength = -JOB["catch"]

    # the nets: coarse at the bottom of the stack, finest on top
    wire = material("wire", PAL["wire"], metallic=1.0, rough=PAL.get("wire_rough", 0.25))
    for i, cuts in enumerate(LEVELS):
        start = STARTS[i]
        stop = STARTS[i + 1] if i + 1 < len(STARTS) else END
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=cuts, y_subdivisions=cuts, size=SHEET,
                                        location=(0, 0, STACK_Z + i * 0.06))
        net = bpy.context.active_object
        net.name = f"net{cuts * cuts}"
        net.rotation_euler.z = math.radians(JOB.get("net_turn", 0))
        # just before its turn the net peels away from the stack. Every net but the last ends up a little
        # off-centre, so its heavy side tips it off the shape
        off = JOB.get("offsets", [0.2, 0.25, 0.3, 0.3, 0.0])[i]
        net.keyframe_insert("location", frame=max(1, start - 9))
        net.location.x += math.cos(heading) * off
        net.location.y += math.sin(heading) * off
        net.location.z -= 0.2 + i * 0.06
        net.keyframe_insert("location", frame=start)
        cloth = net.modifiers.new("cloth", "CLOTH")
        s = cloth.settings
        s.quality = 8 if cuts <= 16 else (12 if cuts <= 16 else 16)
        s.mass = 0.3
        s.tension_stiffness = s.compression_stiffness = 15
        s.shear_stiffness = 5
        s.bending_stiffness = 0.05 + 0.6 / cuts
        s.air_damping = JOB.get("air", 1.5)
        c = cloth.collision_settings
        c.use_collision = True
        c.distance_min = 0.02
        c.collision_quality = 5
        c.use_self_collision = False
        c.self_distance_min = 0.01
        cache = cloth.point_cache
        cache.frame_start = start
        cache.frame_end = min(END, stop + int(1.2 * FPS))
        wf = net.modifiers.new("wire", "WIREFRAME")
        wf.thickness = 0.034 if cuts <= 2 else max(0.011, 0.09 / cuts + 0.008)
        wf.use_even_offset = True
        wf.use_boundary = True
        finish(net, wire)
        # hide each net once it has fallen away (found by a first simulation pass; a net still on the shape stays)
        gone = min(END, stop + int(1.2 * FPS))
        if gone < END and HIDE.get(net.name):
            net.hide_render = False
            net.keyframe_insert("hide_render", frame=1)
            net.hide_render = True
            net.keyframe_insert("hide_render", frame=gone)
        GONE[net.name] = gone
        # push it off the shape after it has settled
        settle = start + int(JOB.get("settle", 1.4) * FPS)
        push = JOB.get("push", [1, 1, 1, 2.5, 0])[i]
        if settle < stop and push:
            wind.field.strength = 0
            wind.field.keyframe_insert("strength", frame=settle)
            wind.field.strength = -JOB.get("pull", 6) * push
            wind.field.keyframe_insert("strength", frame=settle + 8)
            wind.field.keyframe_insert("strength", frame=stop - 2)
            wind.field.strength = 0
            wind.field.keyframe_insert("strength", frame=stop)

    # camera: a corner view, a little above the nets, looking down into the box
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = JOB.get("lens", 42)
    cam = link(bpy.data.objects.new("cam", cam_d))
    az = math.radians(JOB.get("cam_az", -45))
    dist = JOB.get("cam_dist", 11.5)
    cam.location = (math.sin(az) * dist * -1, -math.cos(az) * dist, JOB.get("cam_z", 3.6))
    aim = Vector((0, 0, JOB.get("aim_z", 0.35)))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    # render settings
    eng = JOB.get("engine", "cycles")
    if eng == "eevee":
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = JOB.get("samples", 32)
    else:
        sc.render.engine = "CYCLES"
        cy = sc.cycles
        cy.samples = JOB.get("samples", 32)
        cy.use_denoising = True
        cy.max_bounces, cy.glossy_bounces = 6, 4
        cy.transparent_max_bounces = 4
        cy.use_adaptive_sampling = True
        if JOB.get("gpu", True):
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                    try:
                        prefs.compute_device_type = kind
                        prefs.get_devices()
                        if any(d.type == kind for d in prefs.devices):
                            for d in prefs.devices:
                                d.use = True
                            cy.device = "GPU"
                            print("SHAPEDROP gpu", kind, flush=True)
                            break
                    except (TypeError, ValueError):
                        continue
            except Exception as err:   # no GPU support: CPU is fine, just slower
                print("SHAPEDROP cpu", err, flush=True)
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in
                                                          sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = os.path.join(JOB["frames_dir"], "f_")
    return sc


HIDE, GONE = {}, {}


def bake(sc, last=None, measure=False):
    """Simulate every net frame by frame. With measure, note which nets have fallen below the shape when their
    time is up, so the second pass can hide them."""
    last = last or (max(JOB["only_frames"]) if JOB.get("only_frames") else END)
    for f in range(1, last + 1):
        sc.frame_set(f)
        if f % 15 == 0:
            print(f"SHAPEDROP sim {f} {END}", flush=True)
        if measure:
            dg = bpy.context.evaluated_depsgraph_get()
            for name, gone in GONE.items():
                if f == gone:
                    o = bpy.data.objects[name]
                    ev = o.evaluated_get(dg)
                    me = ev.to_mesh()
                    top = max(((o.matrix_world @ v.co).z for v in me.vertices), default=0)
                    ev.to_mesh_clear()
                    HIDE[name] = top < -0.2   # every part of it is below the shape


def render(sc):
    step = JOB.get("frame_step", 1)
    first = JOB.get("first_frame", 1)
    frames = JOB.get("only_frames") or range(first, END + 1, step)
    for f in frames:
        path = os.path.join(JOB["frames_dir"], f"f_{f:05d}.png")
        if os.path.exists(path) and JOB.get("resume", True):
            continue
        sc.frame_set(f)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f"SHAPEDROP frame {f} {END}", flush=True)


if __name__ == "__main__":
    scene = build()
    bake(scene, last=END, measure=True)
    scene = build()
    if JOB.get("save_blend"):
        bpy.ops.wm.save_as_mainfile(filepath=JOB["save_blend"])
    bake(scene)
    if not JOB.get("sim_only"):
        render(scene)
    print("SHAPEDROP done", flush=True)
