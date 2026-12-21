"""Textures (JSON), modèles (JSON ou STL) et dispersion d'objets."""
import bpy, bmesh, json, math, random
from pathlib import Path
from mathutils import Vector, noise
RACINE = Path(__file__).resolve().parent.parent
BIBLIO = json.loads((RACINE / "textures/bibliotheque.json").read_text(encoding="utf-8"))
_mats = {}

def rgb(h):  # couleur sRGB "#rrggbb" vers linéaire
    return tuple((int(h[i:i+2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,)

def texture(nom):
    if nom in _mats: return _mats[nom]
    d = BIBLIO[nom]
    m = bpy.data.materials.new(nom); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    pos = N.new("ShaderNodeNewGeometry")
    ech = N.new("ShaderNodeVectorMath"); ech.operation = "DIVIDE"
    L.new(pos.outputs["Position"], ech.inputs[0]); ech.inputs[1].default_value = d.get("etirement", [1, 1, 1])
    bruit = N.new("ShaderNodeTexNoise")
    bruit.inputs["Scale"].default_value = d.get("echelle", 1); bruit.inputs["Detail"].default_value = 10
    bruit.inputs["Roughness"].default_value = 0.65
    L.new(ech.outputs[0], bruit.inputs["Vector"])
    rampe = N.new("ShaderNodeValToRGB"); e = rampe.color_ramp.elements
    e[0].position, e[1].position = 0.38, 0.62
    e[0].color, e[1].color = map(rgb, d["couleurs"])
    L.new(bruit.outputs["Fac"], rampe.inputs[0]); L.new(rampe.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = d.get("rugosite", 0.8)
    if d.get("relief"):
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = min(1, d["relief"]); bump.inputs["Distance"].default_value = 0.3 * d["relief"]
        L.new(bruit.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    if d.get("emission"):
        L.new(rampe.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = d["emission"]
    _mats[nom] = m
    return m

def forme(p):
    if "stl" in p:
        bpy.ops.wm.stl_import(filepath=str(RACINE / p["stl"]))
        o = bpy.context.object; me = o.data.copy(); bpy.data.objects.remove(o)
    else:
        bm = bmesh.new(); f = p["forme"]
        if f == "cube": bmesh.ops.create_cube(bm, size=1)
        elif f in ("cylindre", "cone"):
            r = 0.5 if f == "cylindre" else 0
            bmesh.ops.create_cone(bm, cap_ends=True, segments=p.get("cotes", 16), radius1=0.5, radius2=r, depth=1)
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
            if f == "rocher":
                for v in bm.verts: v.co *= 1 + 0.5 * noise.fractal(v.co * 3, 1, 2, 4)
        me = bpy.data.meshes.new(f); bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(texture(p.get("texture", "roche")))
    return me

def pieces(objet):
    if "stl" in objet: return [objet]
    return json.loads((RACINE / f'modeles/{objet["modele"]}.json').read_text(encoding="utf-8"))

def placer(objet, sol):
    """objet : modele|stl, position [x,y] ou zone [x1,x2,y1,y2] + nombre, echelle, rotation."""
    parts = [(p, forme(p)) for p in pieces(objet)]
    rng = random.Random(objet.get("graine", 1))
    for _ in range(objet.get("nombre", 1)):
        if "zone" in objet:
            x1, x2, y1, y2 = objet["zone"]
            for essai in range(30):
                x, y = rng.uniform(x1, x2), rng.uniform(y1, y2)
                if sol(x, y) > 0.3: break
            else: continue
            k, rz = objet.get("echelle", 1) * rng.uniform(0.7, 1.3), rng.uniform(0, 6.28)
        else:
            x, y = objet["position"]; k, rz = objet.get("echelle", 1), math.radians(objet.get("rotation", 0))
        parent = bpy.data.objects.new("g", None); bpy.context.scene.collection.objects.link(parent)
        parent.location = (x, y, sol(x, y) - 0.1); parent.scale = (k, k, k); parent.rotation_euler.z = rz
        for p, me in parts:
            o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o)
            o.parent = parent; o.location = p.get("pos", (0, 0, 0)); o.scale = p.get("taille", (1, 1, 1))
            o.rotation_euler = [math.radians(a) for a in p.get("rot", (0, 0, 0))]
