import bpy,bmesh,math
from mathutils import Vector
from pathlib import Path
SW,SH,DESK,DRAFT,KEY=1280,628,False,False,0.73
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if DRAFT else 220
scene.cycles.use_denoising = True
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(dev.type == backend for dev in prefs.devices):
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        continue
scene.render.resolution_x, scene.render.resolution_y = SW, SH
scene.render.resolution_percentage = 100
scene.render.film_transparent = not DESK
scene.render.image_settings.color_mode = "RGB" if DESK else "RGBA"
scene.world = bpy.data.worlds.new("Soft studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.42, 0.44, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"


def material(name, color, metal=0.0, rough=0.4, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.06
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.08, 0.07, 0.06)
    return m


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)
def finish(obj, name, mat, bevel=0.0, segments=4):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Rolled edge", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        normal = obj.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return obj


def box(name, loc, dims, mat, bevel=0.035, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def cyl(name, loc, r, h, mat, rot=(0, 0, 0), bevel=0.012, n=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return finish(o, name, mat, bevel)


def fluted(name, x, y, z0, r, h, flutes, depth, mat, bevel=0.010):
    """A knurled skirt: a prism whose rim waves in and out `flutes` times."""
    bm = bmesh.new()
    seg = flutes * 4
    ring0, ring1 = [], []
    for i in range(seg):
        a = i * math.tau / seg
        rr = r * (1.0 - depth * (0.5 + 0.5 * math.cos(flutes * a)))
        ring0.append(bm.verts.new((rr * 1.015 * math.cos(a), rr * 1.015 * math.sin(a), 0)))
        ring1.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), h)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    return finish(o, name, mat, bevel, 3)

def area(name, loc, power, color, size, height, aim=(0, 0, 1.0)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = (Vector(aim) - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.data.energy = power
    ob.data.color = color
    ob.data.shape = "RECTANGLE"
    ob.data.size = size
    ob.data.size_y = height


area("Key softbox", (-8.5, 6.9, 12), 1500 * KEY, (1.0, 0.97, 0.92), 9, 7)
area("Front fill", (1.5, -11, 7.0), 420 * KEY, (1.0, 0.98, 0.95), 10, 3)
area("Right edge", (9, 1, 5.5), 420 * KEY, (0.86, 0.92, 1.0), 4, 6)
area("Back strip", (0, 11, 7.0), 380 * KEY, (1.0, 0.92, 0.82), 10, 1.2)

