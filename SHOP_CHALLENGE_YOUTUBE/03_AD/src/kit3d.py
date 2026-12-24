"""Small modelling helpers for Blender, shared with the lantern scene of the first video."""
import bpy, math, random; from mathutils import Vector
COL = None
def lin(h): return tuple(((c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in ((h >> 16) & 255, (h >> 8) & 255, h & 255)) + (1,)
def smooth(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def mat(name, color=(.5, .5, .5, 1), rough=.6, metal=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = color; p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    for a, v in k.items(): p.inputs[a.replace('_', ' ')].default_value = v
    return m
def emit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = color; e.inputs[1].default_value = strength; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); m['e'] = 1; return m, e
def node(t, kind, **k):
    n = t.nodes.new(kind)
    for a, v in k.items(): setattr(n, a, v)
    return n
def obj(name, me, m=None, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    o = bpy.data.objects.new(name, me); COL.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = sc
    if m is not None and hasattr(me, 'materials') and not me.materials: me.materials.append(m)
    return o
def mesh(name, v, f, uv=None, shade=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    if shade: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if uv: l = me.uv_layers.new(); l.data.foreach_set('uv', [c for q in uv for c in q])
    return me
def box(name, w, d, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bev=.0, taper=1.0):
    v = [(x * w / 2 * (taper if z else 1), y * d / 2 * (taper if z else 1), z * h) for z in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = mesh(name, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], shade=False); o = obj(name, me, m, loc, rot)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2
    return o
def lathe(name, prof, seg=96, wrap=1.0):
    """prof = [(r, z)] -> mesh with uv (u = angle, v = arc length)"""
    L = [0]
    for a, b in zip(prof, prof[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    v = [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for r, z in prof for j in range(seg)]
    f, uv = [], []
    for i in range(len(prof) - 1):
        for j in range(seg):
            k = (j + 1) % seg; f.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j)); a, b = j / seg * wrap, (j + 1) / seg * wrap
            uv += [(a, L[i]), (b, L[i]), (b, L[i + 1]), (a, L[i + 1])]
    return mesh(name, v, f, uv)
def spline(P, n=10):
    out = []; P = [P[0]] + list(P) + [P[-1]]
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(P[i - 1], P[i], P[i + 1], P[i + 2])))
    return out + [tuple(P[-1])]
def path(P, u):
    """Catmull-Rom position at u in 0..1"""
    u = max(0, min(.9999, u)) * (len(P) - 1); i = int(u); t = u - i; g = lambda j: P[max(0, min(len(P) - 1, j))]
    return Vector(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(g(i - 1), g(i), g(i + 1), g(i + 2))))
def light(kind, name, loc, color, energy, **k):
    l = bpy.data.lights.new(name, kind); l.color = color[:3]; l.energy = energy
    for a, v in k.items(): setattr(l, a, v)
    o = bpy.data.objects.new(name, l); COL.objects.link(o); o.location = loc; return o
def aim(o, target): o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
def wood(name, col):
    m = mat(name, col, .55); t = m.node_tree; p = t.nodes['Principled BSDF']; tc = node(t, 'ShaderNodeTexCoord'); mp = node(t, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 14, 14); n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.4; n.inputs['Detail'].default_value = 8; n.inputs['Distortion'].default_value = 1.2; t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], n.inputs['Vector'])
    mx = node(t, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = tuple(c * .35 for c in col[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, c * 1.5) for c in col[:3]) + (1,); t.links.new(n.outputs[0], mx.inputs[0]); t.links.new(mx.outputs[2], p.inputs['Base Color']); b = node(t, 'ShaderNodeBump'); b.inputs['Strength'].default_value = .3; b.inputs['Distance'].default_value = .006; t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal']); return m
