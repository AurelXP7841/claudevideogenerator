"""Paysages 3D réalistes (Blender Cycles) : ocean ou montagne."""
import bpy, sys, json, math
from pathlib import Path
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import textures, objets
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

def lisse(a, b, x):
    k = min(1, max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k)

def sol(x, y):
    """Altitude du terrain : vallée devant, lac, puis montagnes à crêtes."""
    collines = 1.2 + 1.8 * noise.fractal(Vector((x / 22, y / 22, 2.7)), 1, 2, 5)
    crete = noise.ridged_multi_fractal(Vector((x / 80, y / 80, .5)), 0.9, 2.1, 9, 1.0, 2.0, noise_basis="PERLIN_ORIGINAL")
    lac = 5 * (1 - lisse(0.5, 1.2, math.hypot((x - 4) / 20, (y - 40) / 17)))
    return collines - lac + lisse(75, 190, y + abs(x) * 0.5) * crete * 26

if p["type"] == "montagne":
    sys.path.insert(0, str(Path(__file__).parent))
    import atelier
    N, X, Y = 500, 360.0, 300.0
    verts = [((i/(N-1) - .5) * X, j/(N-1) * Y - 10) for j in range(N) for i in range(N)]
    verts = [(x, y, sol(x, y)) for x, y in verts]
    faces = [(j*N+i, j*N+i+1, (j+1)*N+i+1, (j+1)*N+i) for j in range(N-1) for i in range(N-1)]
    me = bpy.data.meshes.new("t"); me.from_pydata(verts, [], faces)
    for f_ in me.polygons: f_.use_smooth = True
    # herbe en bas, roche sur les pentes, neige sur les hauteurs
    for nom in ("herbe", "roche", "neige"): me.materials.append(atelier.texture(nom))
    for f_ in me.polygons:
        z = f_.center.z + 4 * noise.noise(f_.center / 6)
        pente = 1 - f_.normal.z
        f_.material_index = 2 if z > p.get("neige", 22) and pente < 0.45 else 1 if pente > 0.22 or z > 13 else 0
    s.collection.objects.link(bpy.data.objects.new("terrain", me))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(4, 40, -0.4))
    eau = bpy.context.object; eau.scale = (60, 50, 1); eau.data.materials.append(atelier.texture("eau"))
    for o in p.get("objets", [
            {"modele": "sapin", "nombre": 500, "zone": [-90, 90, 30, 120]},
            {"modele": "sapin", "nombre": 6, "zone": [-20, -9, 18, 30], "graine": 4},
            {"modele": "rocher", "nombre": 120, "zone": [-35, 35, 12, 70]},
            {"modele": "chalet", "position": [8, 62], "rotation": -20},
            {"stl": "assets/stl/tente.stl", "texture": "toile", "position": [-3, 60], "rotation": 30}]):
        atelier.placer(o, sol)
    hauteur = 12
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
c.rotation_euler = (math.radians(92), 0, 0)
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
