"""Paysages 3D réalistes (Blender Cycles) : ocean ou montagne."""
import bpy, sys, json, math
from mathutils import noise, Vector
p = json.loads(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene

def matiere(couleur, rugosite, metal=0.0):
    m = bpy.data.materials.new("m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*couleur, 1)
    b.inputs["Roughness"].default_value = rugosite
    b.inputs["Metallic"].default_value = metal
    return m

w = bpy.data.worlds.new("ciel"); s.world = w; w.use_nodes = True
ciel = w.node_tree.nodes.new("ShaderNodeTexSky"); ciel.sky_type = "NISHITA"
ciel.sun_elevation = math.radians(p.get("soleil", 6)); ciel.sun_rotation = math.radians(p.get("azimut", 15))
ciel.sun_intensity = 0.3
fond = w.node_tree.nodes["Background"]
w.node_tree.links.new(ciel.outputs[0], fond.inputs[0]); fond.inputs[1].default_value = 0.12

if p["type"] == "montagne":
    N, T = 300, 240.0
    verts = []
    for j in range(N):
        for i in range(N):
            x, y = (i / (N - 1) - .5) * T, j / (N - 1) * T
            h = noise.fractal(Vector((x / 45, y / 45, 0.3)), 0.9, 2.1, 8)
            verts.append((x, y, abs(h) * 30 * min(1, max(0, (y - 25) / 70))))
    faces = [(j*N+i, j*N+i+1, (j+1)*N+i+1, (j+1)*N+i) for j in range(N-1) for i in range(N-1)]
    me = bpy.data.meshes.new("t"); me.from_pydata(verts, [], faces)
    for f_ in me.polygons: f_.use_smooth = True
    me.materials.append(matiere((0.28, 0.22, 0.17), 0.95))
    s.collection.objects.link(bpy.data.objects.new("terrain", me))
    hauteur = 9
else:
    bpy.ops.mesh.primitive_plane_add()
    o = bpy.context.object
    m = o.modifiers.new("o", "OCEAN")
    m.geometry_mode = "GENERATE"; m.repeat_x = m.repeat_y = 8; m.resolution = 14
    m.spatial_size = 60; m.wave_scale = p.get("vagues", 1.2); m.choppiness = 1.0
    o.location = (-240, -60, 0)
    o.data.materials.append(matiere((0.005, 0.03, 0.045), 0.08))
    for f, t in ((1, 1.0), (p["frames"], 1.0 + p["frames"] / 24)):
        m.time = t; m.keyframe_insert("time", frame=f)
    hauteur = 4

cam = bpy.data.cameras.new("c"); cam.lens = 28; cam.clip_end = 2000
c = bpy.data.objects.new("c", cam); s.collection.objects.link(c); s.camera = c
c.rotation_euler = (math.radians(91), 0, 0)
for f, y in ((1, 0), (p["frames"], 8)):
    c.location = (0, y, hauteur); c.keyframe_insert("location", frame=f)

s.render.engine = "CYCLES"; s.cycles.samples = p["samples"]; s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = p["W"], p["H"]
s.view_settings.view_transform = "AgX"; s.view_settings.exposure = p.get("exposition", 0.2 if p["type"] == "montagne" else -0.3)
s.render.use_persistent_data = True
for k in range(p["frames"]):
    s.frame_set(k + 1)
    s.render.filepath = f'{p["out"]}/{k:04d}.png'
    bpy.ops.render.render(write_still=True)
