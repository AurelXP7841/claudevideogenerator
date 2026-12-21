"""Textures procédurales : aucune image à télécharger."""
import bpy

def _noeud(nt, genre, **entrees):
    n = nt.nodes.new(genre)
    for k, v in entrees.items(): n.inputs[k].default_value = v
    return n

def matiere(nom, c1, c2, echelle=1.0, rugosite=0.9, relief=0.5):
    """Deux couleurs mélangées par un bruit fractal, avec relief."""
    m = bpy.data.materials.new(nom); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rugosite
    geo = _noeud(nt, "ShaderNodeNewGeometry")
    br = _noeud(nt, "ShaderNodeTexNoise", Scale=echelle, Detail=12, Roughness=0.65)
    L(geo.outputs["Position"], br.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.62
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c1, 1), (*c2, 1)
    L(br.outputs["Fac"], r.inputs["Fac"]); L(r.outputs["Color"], b.inputs["Base Color"])
    bu = _noeud(nt, "ShaderNodeBump", Strength=relief, Distance=1.0 / echelle)
    L(br.outputs["Fac"], bu.inputs["Height"]); L(bu.outputs["Normal"], b.inputs["Normal"])
    return m

def terrain(neige=20.0):
    """Herbe en bas, roche sur les pentes, neige en altitude sur les replats."""
    m = matiere("terrain", (0.07, 0.055, 0.045), (0.25, 0.21, 0.17), 0.35, 0.92, 1.0)
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes["Principled BSDF"]
    roche = b.inputs["Base Color"].links[0].from_socket
    geo = _noeud(nt, "ShaderNodeNewGeometry")
    pos = _noeud(nt, "ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], pos.inputs[0])
    nor = _noeud(nt, "ShaderNodeSeparateXYZ"); L(geo.outputs["True Normal"], nor.inputs[0])
    br = _noeud(nt, "ShaderNodeTexNoise", Scale=0.25, Detail=8)
    L(geo.outputs["Position"], br.inputs["Vector"])
    def plage(src, a, z):
        n = _noeud(nt, "ShaderNodeMapRange"); L(src, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = a, z
        return n.outputs[0]
    def op(o, x, y):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = o
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def melange(fac, a, couleur):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        L(fac, n.inputs[0]); L(a, n.inputs[6]); n.inputs[7].default_value = (*couleur, 1)
        return n.outputs[2]
    h = op("ADD", pos.outputs["Z"], op("MULTIPLY", br.outputs["Fac"], 9.0))
    plat = plage(nor.outputs["Z"], 0.55, 0.8)
    herbe = op("MULTIPLY", plat, plage(h, 13, 8))
    c = melange(herbe, roche, (0.035, 0.075, 0.015))
    blanc = op("MULTIPLY", plage(nor.outputs["Z"], 0.4, 0.7), plage(h, neige, neige + 4))
    L(melange(blanc, c, (0.8, 0.82, 0.85)), b.inputs["Base Color"])
    return m
