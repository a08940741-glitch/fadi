"""«الشرارة» — a 24 s cinematic scene, modelled, lit and animated entirely from this script.
Blender (Cycles) does the rendering; no downloaded models, textures or footage are used.
usage: python scene.py <shot 1-5> <first> <last> <out_dir> [width] [samples] [step]     (env VERTICAL=1: 9:16 picture for the short)"""
import bpy, sys, math, random, os
from mathutils import Vector, noise
import numpy as np

SHOT, F0, F1, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])
W = int(sys.argv[5]) if len(sys.argv) > 5 else 1280
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 32
STEP = int(sys.argv[7]) if len(sys.argv) > 7 else 1
FPS = 30
LEN = {1: 3.8, 2: 4.2, 3: 4.6, 4: 6.0, 5: 4.6}          # seconds
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, '..', 'assets')
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; COL = S.collection
S.render.engine = 'CYCLES'; C = S.cycles
C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = 0.03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 3; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transmission_bounces = 2; C.transparent_max_bounces = 8
C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 4; C.sample_clamp_direct = 0; C.use_light_tree = True
R = S.render; R.resolution_x = W; R.resolution_y = round(W / 2.388 / 2) * 2 if not os.environ.get('VERTICAL') else round(W * 16 / 9 / 2) * 2; R.fps = FPS; R.use_motion_blur = True; R.motion_blur_shutter = .5
R.image_settings.file_format = 'PNG'; R.image_settings.color_depth = '16'; R.use_persistent_data = True; R.film_transparent = False
S.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: S.view_settings.look = look; break
    except TypeError: pass
S.frame_start, S.frame_end = 0, int(LEN[SHOT] * FPS)

# ------------------------------------------------------------------ helpers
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
cam_d = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', cam_d); COL.objects.link(CAM); S.camera = CAM; cam_d.clip_start = .01; cam_d.clip_end = 3000

# ------------------------------------------------------------------ pierced brass
def pierced_image():
    p = os.path.join(ASSETS, 'pierced.png')
    if os.path.exists(p): return bpy.data.images.load(p)
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n * 2 - 1 + 1 / n; a = .60
    def tile(x, y):
        sq = np.maximum(np.abs(x), np.abs(y)); di = (np.abs(x) + np.abs(y)) / math.sqrt(2); star = np.minimum(sq, di)      # 8-point star distance
        r = np.hypot(x, y); th = np.arctan2(y, x); hole = np.zeros_like(x, bool)
        hole |= (star < a - .055) & (star > a - .20) & (np.abs(np.sin(th * 8)) > .16)                                        # star outline, cut into slots
        pet = np.abs(np.sin(th * 4 + math.pi / 2)); hole |= (r < .33) & (r > .12) & (np.abs((r - .225) / .10) ** 2 + ((1 - pet) / .72) ** 2 < 1)   # rosette
        hole |= r < .062
        cx, cy = 1 - np.abs(x), 1 - np.abs(y); q = np.hypot(cx, cy); ct = np.arctan2(cy, cx); hole |= (q < .30) & (q > .10) & (np.abs(np.sin(ct * 2)) > .30); hole |= q < .055
        ex, ey = 1 - np.maximum(np.abs(x), np.abs(y)), np.minimum(np.abs(x), np.abs(y)); hole |= np.hypot(ex, ey) < .085
        return hole
    s = 3; big = np.zeros((n, n), np.float32)
    for i in range(s):
        for j in range(s): big += tile(x + (i - 1) * 2 / n / s, y + (j - 1) * 2 / n / s)
    al = 1 - big / (s * s); im = bpy.data.images.new('pierced', n, n); px = np.ones((n, n, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = al; im.pixels.foreach_set(px.ravel()); os.makedirs(ASSETS, exist_ok=True); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); return im

def brass(name, pierced=None, color=(.80, .47, .16, 1), rough=.24):
    m = mat(name, color, rough, 1.0); t = m.node_tree; p = t.nodes['Principled BSDF']; tc = node(t, 'ShaderNodeTexCoord')
    n1 = node(t, 'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 9; n1.inputs['Detail'].default_value = 5; t.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    r = node(t, 'ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .75; r.inputs['To Min'].default_value = rough - .06; r.inputs['To Max'].default_value = rough + .24; t.links.new(n1.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], p.inputs['Roughness'])
    mx = node(t, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = color; mx.inputs[7].default_value = (color[0] * .38, color[1] * .3, color[2] * .28, 1); rr = node(t, 'ShaderNodeMapRange'); rr.inputs['From Min'].default_value = .5; rr.inputs['From Max'].default_value = .78; t.links.new(n1.outputs[0], rr.inputs[0]); t.links.new(rr.outputs[0], mx.inputs[0]); t.links.new(mx.outputs[2], p.inputs['Base Color'])
    vo = node(t, 'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 75; t.links.new(tc.outputs['Object'], vo.inputs['Vector']); bp = node(t, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .16; bp.inputs['Distance'].default_value = .004; t.links.new(vo.outputs['Distance'], bp.inputs['Height']); t.links.new(bp.outputs[0], p.inputs['Normal'])
    if pierced:
        mp = node(t, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (pierced[0], pierced[1], 1); mp.inputs['Location'].default_value = (0, pierced[2], 0); im = node(t, 'ShaderNodeTexImage', image=pierced_image()); im.image.colorspace_settings.name = 'Non-Color'; t.links.new(tc.outputs['UV'], mp.inputs[0]); t.links.new(mp.outputs[0], im.inputs[0]); t.links.new(im.outputs[0], p.inputs['Alpha'])
    return m
BR = brass('brass'); TILE = .098   # metres per pattern tile
def lantern(loc, s=1.0, energy=0.0, chain=None, turn=0.0, tint=(1, .46, .13)):
    """returns dict with light + flame so the shot can ignite it. Body radius .125 m."""
    par = bpy.data.objects.new('L', None); COL.objects.link(par); par.location = loc; par.scale = (s, s, s); par.rotation_euler = (0, 0, turn); parts = []
    belly = spline([(.062, .055), (.098, .085), (.124, .15), (.128, .205), (.112, .27), (.086, .318), (.070, .342)], 8)
    around = 8; per = 2 * math.pi * .125 / around
    if 'belly' not in bpy.data.meshes:
        me = lathe('belly', belly); me.materials.append(brass('pierced', (around, 1 / per, .05)))
        dome = spline([(.074, .362), (.082, .385), (.070, .425), (.040, .462), (.018, .482)], 8); me2 = lathe('dome', dome); me2.materials.append(brass('pierced2', (6, 1 / .078, .02)))
        rings = []
        lathe('trim', spline([(.0, .0), (.012, .004), (.05, .006), (.062, .014), (.056, .026), (.046, .034), (.060, .046), (.0655, .054), (.062, .060)], 6)).materials.append(BR)
        lathe('trim2', spline([(.068, .338), (.076, .341), (.079, .349), (.074, .356), (.078, .363), (.074, .369)], 6)).materials.append(BR)
        lathe('trim3', spline([(.022, .476), (.026, .482), (.018, .490), (.010, .497), (.016, .507), (.018, .516), (.010, .526), (.004, .535), (.0005, .545)], 6)).materials.append(BR)
        lathe('band', spline([(.1255, .197), (.1315, .2005), (.1325, .2065), (.1315, .2125), (.1255, .216)], 5)).materials.append(BR)
    for n in ('belly', 'dome', 'trim', 'trim2', 'trim3', 'band'): o = obj(n, bpy.data.meshes[n]); o.parent = par; parts.append(o)
    if 'ring' not in bpy.data.meshes: bpy.ops.mesh.primitive_torus_add(major_radius=.024, minor_radius=.0032, major_segments=40, minor_segments=10); o = bpy.context.object; o.data.name = 'ring'; o.data.materials.append(BR); bpy.data.objects.remove(o)
    o = obj('ring', bpy.data.meshes['ring'], None, (0, 0, .566), (math.pi / 2, 0, .5)); o.parent = par
    if chain:
        c = obj('chain', bpy.data.meshes.get('chain') or lathe('chain', [(.0022, 0), (.0022, 1)], 6), BR, (0, 0, .585), sc=(1, 1, max(.05, (chain - loc[2]) / s - .585))); c.parent = par
    l = light('POINT', 'flame', (0, 0, .19), tint, energy, shadow_soft_size=.0016); l.parent = par
    m, e = emit('fl', (1, .42, .10, 1), 0); f = lathe('fl', spline([(.0005, 0), (.007, .006), (.0095, .016), (.006, .032), (.0006, .05)], 5), 16); fo = obj('fl', f, m, (0, 0, .165)); fo.parent = par; fo.visible_shadow = False
    return dict(par=par, light=l, em=e, fl=fo)
def ignite(L, fn, power):
    for f in range(S.frame_start, S.frame_end + 2):
        k = fn(f / FPS); fk = 1 + .07 * math.sin(f * .9 + L['par'].location.x * 9) + .05 * math.sin(f * 2.3 + L['par'].location.y * 7)
        L['light'].data.energy = power * k * fk; L['light'].data.keyframe_insert('energy', frame=f); L['em'].inputs[1].default_value = 60 * k * fk; L['em'].inputs[1].keyframe_insert('default_value', frame=f)

# ------------------------------------------------------------------ the spark
def spark(fn, size=.006, power=1.2, trail=46, spread=.05, on=lambda t: 1.0, glow=70, tsize=.42, tlife=1.0):
    m, e = emit('spark', (1, .46, .12, 1), glow); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=size); o = bpy.context.object; o.data.materials.append(m); o.visible_shadow = False; l = light('POINT', 'sl', (0, 0, 0), (1, .5, .16), power, shadow_soft_size=size)
    for f in range(-2, S.frame_end + 2):
        p = fn(f / FPS); k = on(f / FPS); fl = 1 + .14 * math.sin(f * 1.7) + .08 * math.sin(f * 3.9); o.location = l.location = p; o.scale = (max(k, .001),) * 3
        for q in (o, l): q.keyframe_insert('location', frame=f)
        o.keyframe_insert('scale', frame=f); l.data.energy = power * k * fl; l.data.keyframe_insert('energy', frame=f)
    me = o.data
    for i in range(trail):
        q = obj('t', me); q.visible_shadow = False; off = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))) * spread; ph = i / trail; life = (.75 + random.random() * .5) * tlife
        for f in range(0, S.frame_end + 2):
            age = ((f / FPS) / life + ph) % 1.0; b = f / FPS - age * life; g = fn(b); q.location = g + off * age * 1.4 + Vector((0, 0, -.10 * age * age * spread / .05)); s = (1 - age) ** 1.6 * tsize * on(b) * (1 if b > 0 else 0); q.scale = (max(s, .0005),) * 3
            q.keyframe_insert('location', frame=f); q.keyframe_insert('scale', frame=f)
    return o, l

# ------------------------------------------------------------------ interior set: the lantern maker's workshop
def plaster(name, col, bump=.35, scale=2.2):
    m = mat(name, col, .85); t = m.node_tree; p = t.nodes['Principled BSDF']; tc = node(t, 'ShaderNodeTexCoord'); n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .62; t.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = node(t, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = tuple(c * .55 for c in col[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, c * 1.35) for c in col[:3]) + (1,); r = node(t, 'ShaderNodeMapRange'); r.inputs['From Min'].default_value = .32; r.inputs['From Max'].default_value = .68; t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], mx.inputs[0]); t.links.new(mx.outputs[2], p.inputs['Base Color'])
    b = node(t, 'ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .03; t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal']); return m
def wood(name, col):
    m = mat(name, col, .55); t = m.node_tree; p = t.nodes['Principled BSDF']; tc = node(t, 'ShaderNodeTexCoord'); mp = node(t, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 14, 14); n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.4; n.inputs['Detail'].default_value = 8; n.inputs['Distortion'].default_value = 1.2; t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], n.inputs['Vector'])
    mx = node(t, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = tuple(c * .35 for c in col[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, c * 1.5) for c in col[:3]) + (1,); t.links.new(n.outputs[0], mx.inputs[0]); t.links.new(mx.outputs[2], p.inputs['Base Color']); b = node(t, 'ShaderNodeBump'); b.inputs['Strength'].default_value = .3; b.inputs['Distance'].default_value = .006; t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal']); return m
def arch_wall(name, w, h, aw, ah, spring, m, thick=.35):
    """wall in the XZ plane with a pointed-horseshoe opening aw wide / ah high starting at z=spring"""
    hw = aw / 2; pts = [(-hw, spring)]; N = 22; side = ah * .52; r = hw * 1.10
    for i in range(N + 1):
        a = math.pi * (1 - i / N); pts.append((math.cos(a) * r * (1 if 0 < i < N else hw / r), spring + side + (math.sin(a) ** .92) * (ah - side)))
    pts.append((hw, spring)); outer = []
    for x, z in pts:
        outer.append((x, z))
    v, f = [], []; B = [(-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0)]
    import bmesh; bm = bmesh.new(); hole = [bm.verts.new((x, 0, z)) for x, z in pts]; rect = [bm.verts.new((x, 0, z)) for x, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]
    ed = [bm.edges.new((hole[i], hole[(i + 1) % len(hole)])) for i in range(len(hole))] + [bm.edges.new((rect[i], rect[(i + 1) % 4])) for i in range(4)]
    bmesh.ops.triangle_fill(bm, edges=ed, use_beauty=True); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(name, me, m); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = thick; so.offset = 0; bv = o.modifiers.new('b', 'BEVEL'); bv.width = .02; bv.segments = 2; bv.limit_method = 'ANGLE'; return o, pts
def workshop():
    wall = plaster('wall', lin(0xa8714a)); W2 = wood('wood', lin(0x5b3a22)); dark = wood('dark', lin(0x3a2416))
    # x right, y away from camera, z up.  room x[-2.6, 2.6]  y[-3, 2.2]  z[0, 3]
    box('floor', 9, 9, .1, plaster('floor', lin(0x6d4a36), .5, 3), (0, 0, -.1)); box('ceil', 9, 9, .1, plaster('ceil', lin(0x5a3d2b)), (0, 0, 3.0))
    back, pts = arch_wall('back', 7, 3.1, 1.75, 2.0, .62, wall); back.location = (.0, 2.2, 0); box('nicheback', 2.4, .2, 3, plaster('niche', lin(0x7d4f35)), (0, 2.75, 0))
    left, pts = arch_wall('left', 8, 3.1, 1.15, 1.55, 1.05, wall, .4); left.rotation_euler = (0, 0, math.pi / 2); left.location = (-2.6, .55, 0); box('right', .3, 9, 3.1, wall, (2.75, 0, 0))
    for i in range(7): box('beam', 6, .14, .18, dark, (0, -2.6 + i * .8, 2.84), bev=.012)
    # lattice (mashrabiya) in the window
    for i in range(-5, 6): box('lv', .028, .022, 1.7, dark, (-2.6, .55 + i * .105, 1.0))
    for i in range(16): box('lh', .022, 1.2, .022, dark, (-2.6, .55, 1.08 + i * .105))
    # bench and tools
    box('top', 2.5, .95, .075, W2, (0, .35, .80), bev=.012)
    for x in (-1.1, 1.1):
        for y in (0, .7): box('leg', .09, .09, .8, dark, (x, y, 0), bev=.008)
    st = mat('steel', (.35, .36, .38, 1), .38, 1); box('hh', .035, .035, .12, st, (.62, .14, .895), (math.pi / 2, 0, .5), .006); box('hs', .24, .02, .018, W2, (.70, .20, .886), (0, 0, .5), .006)
    for i, (x, y, r) in enumerate([(-.62, .16, .1), (-.70, .30, .075), (.48, .42, .06)]): o = obj('disc', lathe(f'd{i}', [(.004, 0), (r, 0), (r, .003)], 48), BR, (x, y, .877 + i * .004), (0, 0, 0))
    for i in range(16): a = random.random() * 6.28; box('shav', .012 + random.random() * .02, .004, .002, BR, (-.32 + random.random() * .9, .02 + random.random() * .3, .878), (random.random() * .4, .2, a))
    bl = lathe('bowl', spline([(.0, .0), (.04, .002), (.075, .03), (.09, .065), (.086, .066), (.07, .033), (.03, .01)], 6), 48); obj('bowl', bl, mat('clay', lin(0x2c5f6b), .25, 0, Coat_Weight=.6), (-.98, .42, .875))
    # moonlight + soft sky fill through the window
    sun = light('SUN', 'moon', (0, 0, 0), (.42, .60, 1.0), 26, angle=.012); sun.rotation_euler = Vector((1.0, -.42, -.62)).to_track_quat('-Z', 'Y').to_euler()
    a = light('AREA', 'sky', (-2.95, .55, 1.9), (.35, .52, 1.0), 150, shape='RECTANGLE', size=1.2, size_y=1.6); aim(a, (2, .2, .9)); f = light('AREA', 'fill', (1.4, -2.6, 2.6), (.28, .42, .9), 42, size=2.5); aim(f, (0, .6, 1))
    # visible moonbeam: thin additive sheets that follow the light direction
    bm = bpy.data.materials.new('beam'); bm.use_nodes = True; t = bm.node_tree; t.nodes.clear(); tc = node(t, 'ShaderNodeTexCoord'); sp = node(t, 'ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['UV'], sp.inputs[0]); e = node(t, 'ShaderNodeEmission'); e.inputs[0].default_value = (.32, .5, 1, 1); tr = node(t, 'ShaderNodeBsdfTransparent'); ad = node(t, 'ShaderNodeAddShader'); out = node(t, 'ShaderNodeOutputMaterial')
    n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; t.links.new(tc.outputs['Object'], n.inputs['Vector']); f1 = node(t, 'ShaderNodeMath', operation='POWER'); f1.inputs[1].default_value = 1.6; iv = node(t, 'ShaderNodeMath', operation='SUBTRACT'); iv.inputs[0].default_value = 1; t.links.new(sp.outputs[0], iv.inputs[1]); t.links.new(iv.outputs[0], f1.inputs[0])
    ed = node(t, 'ShaderNodeMath', operation='SINE'); mu = node(t, 'ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = math.pi; t.links.new(sp.outputs[1], mu.inputs[0]); t.links.new(mu.outputs[0], ed.inputs[0]); m1 = node(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(f1.outputs[0], m1.inputs[0]); t.links.new(ed.outputs[0], m1.inputs[1]); m2 = node(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(m1.outputs[0], m2.inputs[0]); t.links.new(n.outputs[0], m2.inputs[1]); m3 = node(t, 'ShaderNodeMath', operation='MULTIPLY'); m3.inputs[1].default_value = .20; t.links.new(m2.outputs[0], m3.inputs[0]); t.links.new(m3.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], ad.inputs[0]); t.links.new(tr.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], out.inputs[0])
    d = Vector((1.0, -.42, -.62)) * 2.9
    for i in range(5):
        y = .15 + i * .2; P = [Vector((-2.5, y, 1.1)), Vector((-2.5, y, 2.55))]; v = [P[0], P[0] + d, P[1] + d, P[1]]; o = obj('bs', mesh('bs', [tuple(p) for p in v], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)]), bm); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    # dust
    dm, _ = emit('dust', (.55, .7, 1, 1), 5); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); base = bpy.context.object; base.data.materials.append(dm); dme = base.data; bpy.data.objects.remove(base)
    for i in range(240):
        k = random.random(); p = Vector((-2.4, random.uniform(0, 1.1), random.uniform(1.2, 2.5))) + d * k * .95; q = obj('du', dme, None, p, sc=(random.uniform(.0008, .0022),) * 3); q.visible_shadow = q.visible_diffuse = False
        dr = Vector((random.gauss(0, .03), random.gauss(0, .03), random.gauss(-.006, .02))); q.keyframe_insert('location', frame=0); q.location = p + dr * LEN[SHOT]; q.keyframe_insert('location', frame=S.frame_end)
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .035, .09, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
HANG = [(-1.35, 1.35, 1.72, .95, .0), (1.45, 1.1, 1.62, 1.15, .4), (.78, 1.75, 2.02, .8, .9), (-.72, 1.75, 2.08, .75, .2), (2.05, .1, 1.98, .85, .6), (-1.95, -.1, 2.1, .8, .3), (.25, 1.95, 1.62, .62, .5)]

# ------------------------------------------------------------------ exterior set: a ksar in the dunes
def village(lit):
    mud = plaster('mud', lin(0xb27a52), .5, .55); sand = plaster('sand', lin(0x9c6c48), .25, .12); darkw = mat('dw', (.012, .010, .012, 1), .9)
    n = 190; ext = 260; v = []
    def gz(x, y):
        r = math.hypot(x - 8, y - 62); fl = smooth(16, 60, r); h = noise.fractal(Vector((x * .016, y * .016, 3)), .9, 2, 4) * 9 + 3.2 * abs(noise.noise(Vector((x * .03 + 9, y * .018, 1)))) * 3; return h * fl - .3 * (1 - fl) + max(0, (y - 120)) * .06
    for j in range(n + 1):
        for i in range(n + 1): x = (i / n - .5) * ext; y = -40 + (j / n) * 230; v.append((x, y, gz(x, y)))
    me = mesh('dunes', v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    # wind ripples
    t = sand.node_tree; b = [q for q in t.nodes if q.type == 'BUMP'][0]; wv = node(t, 'ShaderNodeTexWave'); wv.inputs['Scale'].default_value = .9; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail'].default_value = 3; wv.inputs['Detail Scale'].default_value = .7; tc = [q for q in t.nodes if q.type == 'TEX_COORD'][0]; t.links.new(tc.outputs['Object'], wv.inputs['Vector']); t.links.new(wv.outputs[1], b.inputs['Height']); b.inputs['Distance'].default_value = .10; b.inputs['Strength'].default_value = .22
    obj('dunes', me, sand); wins = []
    def tower(x, y, w, h, rot=0.0, key=False):
        z = gz(x, y) - .5; o = box('tw', w, w, h, mud, (x, y, z), (0, 0, rot), .12, .86); tw = w * .86
        for sx in (-1, 1):
            for sy in (-1, 1): c = box('cr', w * .17, w * .17, w * .3, mud, (0, 0, 0), bev=.04, taper=.35); c.parent = o; c.location = (sx * tw * .41, sy * tw * .41, h - .02)
        for i in range(-1, 2): c = box('cr', w * .09, w * .08, w * .11, mud, taper=.6); c.parent = o; c.location = (i * tw * .22, -tw * .45, h - .02)
        rows = 2 if h > 9 else 1
        for r in range(rows):
            for i in ((0,) if key and r == 0 else (-1, 1) if w > 3.4 else (0,)):
                zz = h * (.80 - r * .24); hw = w / 2 * (1 - .14 * zz / h); m, e = emit('win', (1, .50, .17, 1), 0); big = key and r == 0
                ww, hh = (.95, 1.5) if big else (.55, .95); fr = box('fr', ww + .22, .12, hh + .22, mud, bev=.03); fr.parent = o; fr.location = (i * w * .2, -hw - .005, zz - .11); dk = box('dk', ww, .14, hh, darkw); dk.parent = o; dk.location = (i * w * .2, -hw - .02, zz); g = box('gl', ww * .9, .15, hh * .94, m); g.parent = o; g.location = (i * w * .2, -hw - .03, zz + hh * .03)
                for k in range(-1, 2): lt = box('lt', .035, .17, hh, darkw); lt.parent = o; lt.location = (i * w * .2 + k * ww * .26, -hw - .035, zz)
                L = light('AREA', 'wl', (0, 0, 0), (1, .5, .17), 0, shape='RECTANGLE', size=ww, size_y=hh); L.parent = o; L.location = (i * w * .2, -hw - .3, zz + hh / 2); L.rotation_euler = (math.radians(68), 0, 0); wins.append((e, L.data, key and r == 0, math.hypot(x - 2.2, y - 52) + r * 1.5 + abs(i), big))
        return o
    tower(2.2, 52, 5.0, 15.5, .12, True)
    for a in [(-4.2, 55, 4.2, 9.5, -.1), (8.6, 54.5, 4.6, 10.5, .2), (-9.8, 58, 4.8, 12, .05), (14.8, 57, 4.4, 8.2, -.15), (-1.0, 61, 5.2, 13, .1), (6.5, 63, 5.4, 11.5, -.05), (20.5, 61, 5, 11.4, .2), (-15.8, 63, 4.4, 8.8, .15), (13.0, 67, 5.6, 13.8, 0), (-7.5, 69, 5.2, 10.8, .1), (27, 66, 4.4, 8.4, .1), (-22, 69, 4.8, 9.6, 0)]: tower(*a)
    for a in [(-7.2, 53.6, 6, 4.2, .1), (5.8, 51.6, 4.6, 4.6, .15), (11.8, 55, 5, 5.2, 0), (17.6, 58.6, 5, 4.6, .1), (-12.8, 60, 5.5, 5, 0), (23.8, 63, 5, 4.6, .2)]: tower(*a)
    # palms
    tr = mat('trunk', lin(0x4a3322), .9); lf = mat('leaf', lin(0x2d4a24), .7); fr = []
    vv, ff = [], []
    for i in range(13):
        a = i / 13 * 6.283 + (i % 3) * .2; el = .5 - (i % 3) * .35; L = 3.1; prev = None
        for k in range(11):
            u = k / 10; rr = L * u * (1 - .18 * u); zz = math.sin(el) * L * u - 2.3 * u * u; w = .46 * math.sin(min(1, u * 1.02 + .06) * math.pi) ** .6; cx, cy = math.cos(a) * rr, math.sin(a) * rr; nx, ny = -math.sin(a), math.cos(a); b0 = len(vv); vv += [(cx - nx * w, cy - ny * w, zz - w * .7), (cx, cy, zz), (cx + nx * w, cy + ny * w, zz - w * .7)]
            if prev is not None: ff += [(prev, prev + 1, b0 + 1, b0), (prev + 1, prev + 2, b0 + 2, b0 + 1)]
            prev = b0
    lm = mesh('fronds', vv, ff); tm = lathe('trunk', [(.3, 0), (.2, 2), (.17, 5), (.16, 7), (.05, 7.2)], 10)
    for x, y, s in [(-1.6, 47.5, 1.0), (-3.4, 46.0, .82), (8.8, 48.6, 1.1), (11.2, 47.2, .85), (18, 53, 1.05), (-13, 53, 1.1), (-15.5, 51, .8), (25, 57, 1), (4.9, 45.6, .7)]:
        z = gz(x, y) - .2; rt = (random.uniform(-.09, .09), random.uniform(-.09, .09), random.random() * 6); obj('tr', tm, tr, (x, y, z), rt, (s, s, s)); q = obj('fr', lm, lf, (x, y, z), rt, (s, s, s)); q.location = Vector((x, y, z)) + q.rotation_euler.to_matrix() @ Vector((0, 0, 7.05 * s))
    for k, (Y, H, c) in enumerate([(330, 58, 0x22305a), (260, 26, 0x141e3a)]):
        vs = [];
        for i in range(901): x = (i / 900 - .5) * 900; h = H * (.16 + .92 * sum((1 - abs(noise.noise(Vector((x * .0058 * 2 ** o + k * 7 + o * 3, k * 3, o)))) * 1.9) * .52 ** o for o in range(6)) / 1.9); vs += [(x, Y, -10), (x, Y, h)]
        m, e = emit('mt', lin(c), 1.0); obj('mt', mesh('mt', vs, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(900)]), m)
    moon = light('SUN', 'moon', (0, 0, 0), (.45, .60, 1.0), 2.1, angle=.01); moon.rotation_euler = Vector((.82, .38, -.62)).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; tc = node(t, 'ShaderNodeTexCoord'); sx = node(t, 'ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sx.inputs[0]); rp = node(t, 'ShaderNodeValToRGB'); cr = rp.color_ramp; cr.elements[0].position = .0; cr.elements[0].color = lin(0x5a6aa0); cr.elements[1].position = .62; cr.elements[1].color = lin(0x070b1e); q = cr.elements.new(.10); q.color = lin(0x33447c); q = cr.elements.new(.28); q.color = lin(0x141d42); t.links.new(sx.outputs[2], rp.inputs[0])
    vo = node(t, 'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 150; t.links.new(tc.outputs['Generated'], vo.inputs['Vector']); st = node(t, 'ShaderNodeMapRange'); st.inputs['From Min'].default_value = .10; st.inputs['From Max'].default_value = .02; t.links.new(vo.outputs['Distance'], st.inputs[0]); wn = node(t, 'ShaderNodeSeparateColor'); t.links.new(vo.outputs['Color'], wn.inputs[0]); pw = node(t, 'ShaderNodeMath', operation='POWER'); pw.inputs[1].default_value = 7; t.links.new(wn.outputs[0], pw.inputs[0]); ml = node(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(st.outputs[0], ml.inputs[0]); t.links.new(pw.outputs[0], ml.inputs[1]); m9 = node(t, 'ShaderNodeMath', operation='MULTIPLY'); m9.inputs[1].default_value = 9; t.links.new(ml.outputs[0], m9.inputs[0])
    # milky way band
    dp = node(t, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); dp.inputs[1].default_value = Vector((.62, .28, -.73)).normalized(); t.links.new(tc.outputs['Generated'], dp.inputs[0]); ab = node(t, 'ShaderNodeMath', operation='ABSOLUTE'); t.links.new(dp.outputs['Value'], ab.inputs[0]); mr = node(t, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs['From Min'].default_value = .34; mr.inputs['From Max'].default_value = .0; t.links.new(ab.outputs[0], mr.inputs[0]); nn = node(t, 'ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 5; nn.inputs['Detail'].default_value = 10; nn.inputs['Roughness'].default_value = .65; t.links.new(tc.outputs['Generated'], nn.inputs['Vector']); np_ = node(t, 'ShaderNodeMath', operation='POWER'); np_.inputs[1].default_value = 3.2; t.links.new(nn.outputs[0], np_.inputs[0]); mk = node(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(mr.outputs[0], mk.inputs[0]); t.links.new(np_.outputs[0], mk.inputs[1])
    a1 = node(t, 'ShaderNodeMix', data_type='RGBA', blend_type='ADD'); a1.inputs[0].default_value = 1; t.links.new(rp.outputs[0], a1.inputs[6]); cm = node(t, 'ShaderNodeMix', data_type='RGBA'); cm.inputs[6].default_value = (0, 0, 0, 1); cm.inputs[7].default_value = (1.0, .92, 1.25, 1); cm.clamp_factor = False; t.links.new(mk.outputs[0], cm.inputs[0]); t.links.new(cm.outputs[2], a1.inputs[7]); a2 = node(t, 'ShaderNodeMix', data_type='RGBA', blend_type='ADD'); a2.inputs[0].default_value = 1; t.links.new(a1.outputs[2], a2.inputs[6]); cs = node(t, 'ShaderNodeCombineColor'); [t.links.new(m9.outputs[0], cs.inputs[i]) for i in range(3)]; t.links.new(cs.outputs[0], a2.inputs[7]); t.links.new(a2.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = .75
    for e, L, key, d, big in wins:
        for f in range(0, S.frame_end + 2):
            k = lit(f / FPS, key, d) * (1 + .06 * math.sin(f * .8 + d * 5)); e.inputs[1].default_value = (7 if big else 5.0) * k; e.inputs[1].keyframe_insert('default_value', frame=f); L.energy = (110 if big else 42) * k; L.keyframe_insert('energy', frame=f)
    return gz

# ------------------------------------------------------------------ shots
def camera(fn, fov, fstop=None):
    cam_d.angle = math.radians(fov); cam_d.dof.use_dof = fstop is not None
    if fstop: cam_d.dof.aperture_fstop = fstop; cam_d.dof.aperture_blades = 7
    for f in range(-1, S.frame_end + 2):
        t = f / FPS; p, tg, foc = fn(t); sh = Vector((noise.noise(Vector((t * .7, 1, 0))), noise.noise(Vector((t * .7, 5, 0))), noise.noise(Vector((t * .7, 9, 0))))) * .006 * (Vector(tg) - Vector(p)).length * .3
        CAM.location = Vector(p); aim(CAM, Vector(tg) + sh); CAM.rotation_mode = 'QUATERNION'; CAM.rotation_quaternion = (Vector(tg) + sh - Vector(p)).to_track_quat('-Z', 'Y'); CAM.keyframe_insert('location', frame=f); CAM.keyframe_insert('rotation_quaternion', frame=f)
        if fstop: cam_d.dof.focus_distance = foc if isinstance(foc, (int, float)) else (Vector(foc) - Vector(p)).length; cam_d.dof.keyframe_insert('focus_distance', frame=f)
lerp = lambda a, b, t: Vector(a).lerp(Vector(b), t)
TOP = .875   # bench top

if SHOT == 1:      # a star falls towards the ksar
    village(lambda t, key, d: 0)
    A, B = (-46, 80, 74), (1.9, 49.1, 13.2); P = [A, (-24, 66, 47), (-7, 52, 26), (-.6, 46.5, 16.6), B]
    f = lambda t: path(P, 1 - (1 - max(0, min(1, (t - .55) / 3.1))) ** 1.7)
    spark(f, .15, 520, 230, .11, lambda t: smooth(.5, .9, t), 24, .36, .85)
    camera(lambda t: (lerp((-7, 6, 3.4), (-5.2, 13, 3.9), smooth(-.5, 4.6, t)), lerp((0.5, 60, 18.5), (1.5, 58, 14.5), smooth(.8, 3.9, t)), 50), 47)
elif SHOT == 2:    # the spark finds the window
    workshop(); lantern((0, .35, TOP), 1.0, 0, turn=.2)
    for x, y, z, s, r in HANG: lantern((x, y, z), s, 0, 2.95, r)
    P = [(-3.6, .9, 2.5), (-2.9, .66, 2.12), (-2.2, .5, 1.9), (-1.55, .22, 1.78), (-1.05, .05, 1.42), (-.62, .02, 1.36), (-.34, .16, 1.46)]
    f = lambda t: path(P, smooth(-.4, 4.9, t)) + Vector((math.sin(t * 5.1) * .012, math.cos(t * 4.3) * .012, math.sin(t * 6.4) * .02))
    spark(f, .0085, 14, 90, .045, tsize=.26)
    camera(lambda t: (lerp((1.62, -1.25, 1.36), (1.02, -1.18, 1.30), smooth(-1, 5.4, t)), lerp((-1.6, .5, 1.62), (-.40, .34, 1.25), smooth(.5, 4.3, t)), f(t)), 42, 2.0)
elif SHOT == 3:    # macro: it circles the cold lantern, hesitates, slips inside
    workshop(); lantern((0, .35, TOP), 1.0, 0, turn=.2)
    for x, y, z, s, r in HANG: lantern((x, y, z), s, 0, 2.95, r)
    c = Vector((0, .35, TOP)); g = lambda a, r, z: tuple(c + Vector((math.cos(a) * r, math.sin(a) * r, z)))
    P = [g(3.3, .34, .56), g(3.9, .25, .42), g(4.5, .205, .31), g(5.1, .20, .27), g(5.5, .205, .30), g(5.0, .20, .36), g(4.75, .165, .355), g(4.72, .11, .30), g(4.7, .02, .2)]
    f = lambda t: path(P, smooth(-.5, 4.9, t) ** .92) + Vector((math.sin(t * 7) * .003, 0, math.sin(t * 8.4) * .004))
    rim = light('AREA', 'rim', (-1.3, 1.2, 1.5), (.35, .55, 1.0), 22, size=.7); aim(rim, (0, .35, 1.1)); spark(f, .0042, 2.0, 80, .013, tsize=.24)
    camera(lambda t: (lerp((-.40, -.50, 1.26), (-.10, -.44, 1.17), smooth(-1, 5.4, t)), lerp((-.03, .35, 1.17), (.0, .35, 1.125), smooth(0, 4.6, t)), lerp((-.09, .235, 1.12), (0, .225, 1.12), .5)), 36, 2.4)
elif SHOT == 4:    # ignition, then the light spreads from lantern to lantern
    workshop(); H = lantern((0, .35, TOP), 1.0, 0, turn=.2); ignite(H, lambda t: smooth(.35, .6, t) * 1.5 - .5 * smooth(.6, 1.2, t), 110)
    order = [3, 0, 2, 6, 1, 5, 4]
    for i, (x, y, z, s, r) in enumerate(HANG): t0 = 1.9 + order.index(i) * .36; ignite(lantern((x, y, z), s, 0, 2.95, r), lambda t, t0=t0: smooth(t0, t0 + .22, t) * 1.35 - .35 * smooth(t0 + .22, t0 + .7, t), 46)
    camera(lambda t: (lerp((-.06, -.66, 1.20), (.12, -2.6, 1.50), smooth(.45, 6.4, t)), lerp((0, .35, 1.12), (0, .7, 1.40), smooth(.6, 6.0, t)), lerp((0, .24, 1.1), (0, .9, 1.3), smooth(1, 4, t))), 50, 9.0)
elif SHOT == 5:    # the whole village wakes up
    village(lambda t, key, d: smooth(-.2, .1, t) if key else smooth(.7 + d * .085, .95 + d * .085, t))
    camera(lambda t: (lerp((-3.0, 23, 4.6), (-8, 0, 13.5), smooth(0, 5.4, t)), lerp((2.0, 52, 11.8), (1.5, 62, 20.5), smooth(.1, 4.9, t)), 50), 48)

os.makedirs(OUT, exist_ok=True)
import time
for f in range(F0, min(F1, S.frame_end) + 1, STEP):
    fn = os.path.join(OUT, f's{SHOT}_{f:04d}.png')
    if os.path.exists(fn): continue
    S.frame_set(f); C.seed = f; R.filepath = fn; t0, c0 = time.time(), time.process_time(); bpy.ops.render.render(write_still=True); print(f'FRAME {SHOT} {f} {time.time() - t0:.1f}s cpu {time.process_time() - c0:.0f}s', flush=True)
