"""Objets : sapins, rochers, chalets et modèles .glb. Les copies partagent le même maillage."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, noise
from textures import matiere

def _maillage(nom, bm, mats):
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    return me

def sapin():
    rng = random.Random(3); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.12, radius2=0.05, depth=3,
                          matrix=Matrix.Translation((0, 0, 1.5)))
    for f in bm.faces: f.material_index = 1
    for e in range(11):
        z, r = 0.8 + e * 0.33, 1.25 * (1 - e / 13)
        cone = bmesh.ops.create_cone(bm, cap_ends=False, segments=18, radius1=r, radius2=0.02,
                                     depth=0.75, matrix=Matrix.Translation((0, 0, z)))
        for v in cone["verts"]:
            k = rng.uniform(0.65, 1.2); v.co.x *= k; v.co.y *= k; v.co.z += rng.uniform(-0.1, 0.1)
    return _maillage("sapin", bm, [matiere("aiguilles", (0.008, 0.028, 0.012), (0.03, 0.08, 0.03), 9),
                                   matiere("tronc", (0.04, 0.02, 0.01), (0.1, 0.06, 0.03), 12)])

def rocher():
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts: v.co *= 1 + 0.45 * noise.fractal(v.co * 1.7, 0.8, 2.0, 5)
    return _maillage("rocher", bm, [matiere("pierre", (0.06, 0.055, 0.05), (0.27, 0.25, 0.22), 2.5)])

def chalet():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale((0, 0, 0.8), None, (2.6, 2, 1.6)))
    pts = [bm.verts.new(p) for x in (-1.55, 1.55) for p in ((x, -1.25, 1.55), (x, 1.25, 1.55), (x, 0, 2.6))]
    for i in ((0, 3, 5, 2), (1, 2, 5, 4), (0, 2, 1), (3, 4, 5)):
        bm.faces.new([pts[j] for j in i]).material_index = 1
    for x in (-0.6, 0.6):
        for f in bmesh.ops.create_grid(bm, size=0.25, x_segments=1, y_segments=1,
                matrix=Matrix.Translation((x, -1.01, 0.85)) @ Matrix.Rotation(math.pi / 2, 4, "X"))["verts"][0].link_faces:
            f.material_index = 2
    feu = bpy.data.materials.new("fenetre"); feu.use_nodes = True
    b = feu.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1, 0.55, 0.15, 1); b.inputs["Emission Strength"].default_value = 4
    return _maillage("chalet", bm, [matiere("bois", (0.07, 0.03, 0.012), (0.2, 0.1, 0.04), 6),
                                    matiere("toit", (0.03, 0.025, 0.025), (0.09, 0.07, 0.06), 4), feu])

def placer(me, pos, taille=1.0, angle=0.0):
    o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o)
    o.location, o.scale, o.rotation_euler.z = pos, (taille,) * 3, angle
    return o

def importer(fichier, pos, taille=1.0, angle=0.0):
    """Modèle .glb/.gltf (par exemple un modèle CC0 de Poly Haven) placé dans assets/."""
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fichier)
    base = bpy.data.objects.new("modele", None); bpy.context.scene.collection.objects.link(base)
    for o in set(bpy.data.objects) - avant - {base}:
        if o.parent is None: o.parent = base
    base.location, base.scale, base.rotation_euler.z = pos, (taille,) * 3, angle
