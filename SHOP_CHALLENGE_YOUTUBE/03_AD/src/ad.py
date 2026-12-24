"""The 15 s advert of «حلاق الدرب» (a fictional barber shop), modelled, lit and animated from this script. No downloaded models or footage.
usage: python ad.py <shot 1-3> <first> <last> <out_dir> [width] [samples] [step]"""
import bpy, sys, math, random, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from mathutils import Vector; import kit3d as K
SHOT, F0, F1, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]); W = int(sys.argv[5]) if len(sys.argv) > 5 else 1280; SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 24; STEP = int(sys.argv[7]) if len(sys.argv) > 7 else 1
FPS = 30; LEN = {1: 4.2, 2: 4.6, 3: 3.6}; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets'); random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; K.COL = COL = S.collection; S.render.engine = 'CYCLES'; C = S.cycles
C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .05; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 4; C.diffuse_bounces = 2; C.glossy_bounces = 3; C.transmission_bounces = 2; C.transparent_max_bounces = 6; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 4; C.use_light_tree = True
R = S.render; R.resolution_x = W; R.resolution_y = round(W * 9 / 16 / 2) * 2; R.fps = FPS; R.use_motion_blur = True; R.motion_blur_shutter = .5; R.image_settings.file_format = 'PNG'; R.image_settings.color_depth = '16'; R.use_persistent_data = True; S.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: S.view_settings.look = look; break
    except TypeError: pass
S.frame_start, S.frame_end = 0, int(LEN[SHOT] * FPS); lin, smooth, mat, emit, node, obj, mesh, box, lathe, spline, light, aim = K.lin, K.smooth, K.mat, K.emit, K.node, K.obj, K.mesh, K.box, K.lathe, K.spline, K.light, K.aim
cam_d = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', cam_d); COL.objects.link(CAM); S.camera = CAM; cam_d.clip_start = .01
# ------------------------------------------------------------------ materials
def tex(m, file, color=True, bump=None, strength=.5, emis=0):
    t = m.node_tree; p = t.nodes['Principled BSDF']
    if color: i = node(t, 'ShaderNodeTexImage', image=bpy.data.images.load(os.path.join(A, file))); t.links.new(i.outputs[0], p.inputs['Base Color'])
    if color and emis: t.links.new(i.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emis
    if bump: b = bpy.data.images.load(os.path.join(A, bump)); b.colorspace_settings.name = 'Non-Color'; j = node(t, 'ShaderNodeTexImage', image=b); q = node(t, 'ShaderNodeBump'); q.inputs['Strength'].default_value = strength; q.inputs['Distance'].default_value = .006; t.links.new(j.outputs[0], q.inputs['Height']); t.links.new(q.outputs[0], p.inputs['Normal'])
    return m
TILE = tex(mat('tile', rough=.13, Coat_Weight=.4), 'tiles.png', bump='tiles_h.png'); CHROME = mat('chrome', lin(0xdfe4e6), .09, 1); RED = mat('leather', lin(0xb01522), .34, Coat_Weight=.25, Coat_Roughness=.3); IVORY = mat('ivory', lin(0xf4efe2), .25, Coat_Weight=.3); WOOD = K.wood('wood', lin(0x5a2f18)); WOOD.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .34; WOOD.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .35
PLASTER = mat('plaster', lin(0xe9dfca), .8); DARK = mat('dark', lin(0x14211e), .5); MARBLE = mat('marble', lin(0xeceae4), .12, Coat_Weight=.4); BLACK = mat('black', lin(0x0c0d0f), .28); STEEL = mat('steel', lin(0xc9ced1), .16, 1); MIRROR = mat('mirror', lin(0xf1f5f4), .015, 1); BRASS = mat('brass', lin(0xd29a45), .2, 1)
t = MARBLE.node_tree; n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 7; n.inputs['Distortion'].default_value = 2.4; r = node(t, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .46; r.color_ramp.elements[0].color = lin(0xf2f0ea); r.color_ramp.elements[1].position = .56; r.color_ramp.elements[1].color = lin(0xf2f0ea); e = r.color_ramp.elements.new(.505); e.color = lin(0x9ba4a3); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color'])
FLOOR = mat('floor', rough=.16, Coat_Weight=.3); t = FLOOR.node_tree; g = node(t, 'ShaderNodeTexCoord'); k = node(t, 'ShaderNodeTexChecker'); k.inputs['Scale'].default_value = 3.1; k.inputs[1].default_value = lin(0xe8e4d8); k.inputs[2].default_value = lin(0x15201d); t.links.new(g.outputs['Object'], k.inputs['Vector']); t.links.new(k.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color'])
STREET = mat('street', lin(0x23272b), .3); t = STREET.node_tree; g = node(t, 'ShaderNodeTexCoord'); n = node(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 8; r = node(t, 'ShaderNodeMapRange'); r.inputs[1].default_value = .38; r.inputs[2].default_value = .62; r.inputs[3].default_value = .06; r.inputs[4].default_value = .55; t.links.new(g.outputs['Object'], n.inputs['Vector']); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], t.nodes['Principled BSDF'].inputs['Roughness']); v = node(t, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 5; b = node(t, 'ShaderNodeBump'); b.inputs['Strength'].default_value = .35; b.inputs['Distance'].default_value = .02; t.links.new(g.outputs['Object'], v.inputs['Vector']); q = node(t, 'ShaderNodeMath', operation='MINIMUM'); q.inputs[1].default_value = .12; t.links.new(v.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
def panel(name, x0, x1, z0, z1, y, m, scale=1.5, face=-1):
    """upright rectangle in the xz plane, uv in metres / scale; face -1 looks to -y"""
    v = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; u = [(a / scale, b / (scale * .8)) for a, b in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; f = (0, 1, 2, 3)
    if face > 0: f = (3, 2, 1, 0); u = u[::-1]
    return obj(name, mesh(name, v, [f], u, shade=False), m)
def picture(name, w, h, m, loc, rot): return obj(name, mesh(name, [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], shade=False), m, loc, rot)
def tube(name, P, r, m, parent=None, smoothp=True):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 5; c.use_fill_caps = True; pts = spline(P, 8) if smoothp else P; s = c.splines.new('POLY'); s.points.add(len(pts) - 1); [setattr(s.points[i], 'co', (*p, 1)) for i, p in enumerate(pts)]; c.materials.append(m); o = bpy.data.objects.new(name, c); COL.objects.link(o); o.parent = parent; return o
def soft(name, w, d, h, m, loc, rot=(0, 0, 0), bev=.03, parent=None):
    o = box(name, w, d, h, m, loc, rot, bev=bev); o.modifiers['b'].segments = 5; [setattr(p, 'use_smooth', True) for p in o.data.polygons]; o.parent = parent; return o
# ------------------------------------------------------------------ the shop: street at y < 0, room from y = 0 to y = 4
X0, X1, D, H = -2.3, 2.3, 4.0, 3.0; WX0, WX1, WZ0, WZ1, DX0, DX1, DZ = -1.75, .45, .85, 2.35, .85, 1.75, 2.35
def shell():
    o = obj('floor', mesh('floor', [(X0, 0, 0), (X1, 0, 0), (X1, D, 0), (X0, D, 0)], [(0, 1, 2, 3)], shade=False), FLOOR); obj('ceil', mesh('ceil', [(X0, 0, H), (X1, 0, H), (X1, D, H), (X0, D, H)], [(3, 2, 1, 0)], shade=False), PLASTER)
    panel('back', X0, X1, 0, 1.75, D, TILE); panel('back2', X0, X1, 1.75, H, D, PLASTER); box('rail', X1 - X0, .05, .06, IVORY, (0, D - .02, 1.73))
    for s, x in ((1, X0), (-1, X1)):
        for z0, z1, m in ((0, 1.75, TILE), (1.75, H, PLASTER)): v = [(x, 0, z0), (x, D, z0), (x, D, z1), (x, 0, z1)]; u = [(a / 1.5, b / 1.2) for a, b in ((0, z0), (D, z0), (D, z1), (0, z1))]; obj('side', mesh('side', v, [(0, 1, 2, 3)], u, shade=False), m)
    for x0, x1, z0, z1 in ((-5, WX0, 0, 2.45), (WX0, WX1, 0, WZ0), (WX1, DX0, 0, 2.45), (DX1, 5, 0, 2.45), (WX0, WX1, WZ1, 2.45), (DX0, DX1, DZ, 2.45)): panel('front', x0, x1, z0, z1, -.16, TILE); panel('inner', max(x0, X0), min(x1, X1), z0, z1, .0, PLASTER, face=1)
    panel('upper', -5, 5, 2.45, 6, -.16, mat('lime', lin(0xd8c6a4), .85)); box('ledge', 10, .12, .07, IVORY, (0, -.2, 2.45), bev=.01)
    for x0, x1, z0, z1 in ((WX0, WX1, WZ0, WZ1), (DX0, DX1, .0, DZ)):
        for w, h, x, z in ((x1 - x0 + .1, .09, (x0 + x1) / 2, z0 - .03), (x1 - x0 + .1, .09, (x0 + x1) / 2, z1 - .03), (.08, z1 - z0, x0, z0), (.08, z1 - z0, x1, z0)): box('frame', w, .24, h, WOOD, (x, -.08, z), bev=.008)
    box('mullion', .05, .1, WZ1 - WZ0, WOOD, ((WX0 + WX1) / 2, -.08, WZ0)); dr = bpy.data.objects.new('door', None); COL.objects.link(dr); dr.location = (DX1, -.05, 0); dr.rotation_euler[2] = math.radians(-68)
    for w, h, x, z in ((.9, .5, -.45, .02), (.9, .1, -.45, 2.2), (.09, 2.2, -.045, .02), (.09, 2.2, -.855, .02)): q = box('leaf', w, .045, h, WOOD, (x, 0, z), bev=.006); q.parent = dr
    obj('street', mesh('street', [(-8, -9, 0), (8, -9, 0), (8, -.16, 0), (-8, -.16, 0)], [(0, 1, 2, 3)], shade=False), STREET); box('step', 1.1, .3, .1, MARBLE, (1.3, -.3, 0), bev=.012)
    box('signbox', 2.5, .07, .89, mat('blue', lin(0x1d4e9e), .4), (-.1, -.22, 2.72), bev=.012); SM = tex(mat('sign', rough=.25, Coat_Weight=.5), 'sign.png', emis=.12); picture('sign', 2.46, .875, SM, (-.1, -.262, 2.727), (0, 0, 0))
    for x in (-.95, .75): tube('goose', [(x, -.2, 3.78), (x, -.45, 3.95), (x, -.78, 3.88), (x, -.84, 3.72)], .014, BRASS); obj('shade', lathe('shade', [(.02, .0), (.05, -.02), (.12, -.1), (.13, -.11)], 40), BRASS, (x, -.84, 3.74)); l = light('SPOT', 'signlight', (x, -.84, 3.66), (1, .78, .5), 85, spot_size=math.radians(112), spot_blend=.8, shadow_soft_size=.05); aim(l, (x * .7, -.2, 2.9))
def pole(x, y, z):
    PM = tex(mat('pole', rough=.3), 'pole.png', emis=1.25); inner = obj('pole', lathe('polein', [(.075, 0), (.075, .72)], 48), PM, (x, y, z)); uv = inner.data.uv_layers[0].data; [setattr(d, 'uv', (d.uv[0], d.uv[1] * 2)) for d in uv]
    G = mat('poleglass', (1, 1, 1, 1), .03, IOR=1.45, Transmission_Weight=1.0); G.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .16; obj('glass', lathe('pg', [(.095, 0), (.095, .72)], 48), G, (x, y, z))
    for zz, s in ((z + .72, 1), (z, -1)): obj('cap', lathe('cap', [(.0, .15 * s), (.03, .145 * s), (.045, .11 * s), (.05, .085 * s), (.105, .05 * s), (.115, .03 * s), (.115, -.01 * s)], 48), CHROME, (x, y, zz))
    for zz in (z - .02, z + .74): box('arm', .05, .22, .035, CHROME, (x, y + .12, zz), bev=.006)
    for f in range(0, S.frame_end + 2): inner.rotation_euler[2] = f / FPS * 2.6; inner.keyframe_insert('rotation_euler', index=2, frame=f)
    light('POINT', 'polelight', (x, y - .3, z + .36), (1, .86, .8), 5, shadow_soft_size=.15)
def chair(loc, turn):
    root = bpy.data.objects.new('chair', None); COL.objects.link(root); root.location = loc; obj('base', lathe('base', [(0, 0), (.34, 0), (.345, .015), (.33, .035), (.2, .06), (.1, .085), (.085, .12), (.08, .3), (.07, .31), (.06, .46), (0, .46)], 72), CHROME, loc)
    p = root; soft('pan', .5, .5, .05, CHROME, (0, 0, .44), bev=.02, parent=p)
    for i in range(5): soft('seat', .112, .54, .13, RED, ((i - 2) * .108, -.01, .485), bev=.045, parent=p)
    b = bpy.data.objects.new('backrest', None); COL.objects.link(b); b.parent = p; b.location = (0, .24, .6); b.rotation_euler[0] = math.radians(-13)
    for i in range(5): soft('back', .108, .12, .62, RED, ((i - 2) * .104, 0, 0), bev=.045, parent=b)
    soft('shell', .50, .045, .56, CHROME, (0, .066, .03), bev=.021, parent=b); [tube('post', [(x, .02, .6), (x, .02, .76)], .011, CHROME, b, False) for x in (-.07, .07)]; soft('head', .27, .1, .15, RED, (0, 0, .72), bev=.045, parent=b)
    for s in (-1, 1): soft('arm', .075, .4, .05, IVORY, (s * .335, -.02, .75), bev=.022, parent=p); tube('armt', [(s * .335, .15, .76), (s * .34, .16, .6), (s * .31, .1, .5), (s * .2, .04, .47)], .017, CHROME, p); tube('armf', [(s * .335, -.18, .76), (s * .34, -.2, .62), (s * .31, -.12, .5), (s * .2, -.04, .47)], .017, CHROME, p); tube('leg', [(s * .17, -.2, .46), (s * .18, -.36, .38), (s * .18, -.47, .2), (s * .17, -.6, .14)], .016, CHROME, p)
    soft('foot', .42, .2, .022, CHROME, (0, -.6, .12), (math.radians(12), 0, 0), bev=.008, parent=p); [soft('rib', .36, .014, .012, BLACK, (0, -.6 + d, .146 + d * .2), (math.radians(12), 0, 0), bev=.004, parent=p) for d in (-.05, 0, .05)]
    for f in range(0, S.frame_end + 2): root.rotation_euler[2] = turn(f / FPS); root.keyframe_insert('rotation_euler', index=2, frame=f)
def bottle(x, y, z, h, r, col, kind=0):
    m = mat('b', lin(col), .08, Coat_Weight=.6, Transmission_Weight=.55, IOR=1.4); obj('bottle', lathe('b', [(0, 0), (r * .95, 0), (r, .01), (r, h * .58), (r * .85, h * .68), (r * .35, h * .77), (r * .33, h * .86), (0, h * .86)], 40), m, (x, y, z)); obj('cap', lathe('c', [(0, 0), (r * .42, 0), (r * .42, h * .15), (0, h * .15)], 32), BRASS if kind else BLACK, (x, y, z + h * .855)); obj('label', lathe('l', [(r * 1.006, h * .16), (r * 1.006, h * .46)], 40), IVORY, (x, y, z)); obj('band', lathe('l2', [(r * 1.01, h * .27), (r * 1.01, h * .33)], 40), mat('bandm', lin(col), .4), (x, y, z))
CZ = .90
def counter():
    box('cab', 2.7, .42, CZ - .05, WOOD, (0, D - .22, 0), bev=.01); box('top', 2.8, .5, .05, MARBLE, (0, D - .25, CZ - .05), bev=.012); [box('drawer', .8, .02, .2, WOOD, (x, D - .44, .58), bev=.012) for x in (-.88, 0, .88)]; [obj('knob', lathe('k', [(0, .03), (.016, .028), (.02, .018), (.01, .008), (.01, 0)], 24), BRASS, (x, D - .45, .68), (math.radians(90), 0, 0)) for x in (-.88, 0, .88)]
    w, h, z = 1.7, 1.12, 1.2; box('mframe', w + .2, .05, h + .2, WOOD, (0, D - .03, z - .1), bev=.015); panel('mirror', -w / 2, w / 2, z, z + h, D - .058, MIRROR); BULB, _ = emit('bulb', (1, .74, .42, 1), 26)
    P = [(-w / 2 - .05, z + h * (i + .5) / 4) for i in range(4)] + [(w / 2 + .05, z + h * (i + .5) / 4) for i in range(4)] + [(w * (i + .5) / 6 - w / 2, z + h + .05) for i in range(6)]
    for x, zz in P: obj('bulb', lathe('bu', [(0, .032)] + [(.032 * math.sin(a), .032 * math.cos(a)) for a in [math.pi * i / 10 for i in range(1, 10)]] + [(0, -.032)], 20), BULB, (x, D - .1, zz)); obj('sock', lathe('so', [(.02, 0), (.02, .03)], 20), BRASS, (x, D - .055, zz), (math.radians(90), 0, 0))
    for a in ((-1.05, D - .2, .25, .042, 0x1b6fa8, 0), (-.93, D - .13, .20, .036, 0xb4651a, 1), (-.80, D - .18, .28, .04, 0x1f7a52, 1), (.84, D - .15, .24, .04, 0xa5202c, 1), (.97, D - .2, .19, .045, 0xb4651a, 0), (1.10, D - .14, .27, .038, 0x1b6fa8, 1)): bottle(a[0], a[1], CZ, a[2], a[3], a[4], a[5])
def tools(cx, cy):
    z = CZ + .012
    def blade(s, open_):   # half of a pair of scissors, lying on the marble
        r = bpy.data.objects.new('sc', None); COL.objects.link(r); r.location = (cx - .19, cy - .06, z + s * .0022); r.rotation_euler[2] = math.radians(58) + s * open_; me = mesh('bl', [(-.007, 0, 0), (.007, 0, 0), (.0035, .10, 0), (0, .106, 0), (-.007, 0, .0035), (.005, 0, .003), (.002, .10, .002), (0, .106, .001)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], shade=False); o = obj('bl', me, STEEL); o.parent = r; tube('sh', [(0, .002, .002), (s * .006, -.03, .002), (s * .016, -.062, .002)], .0042, STEEL, r); bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0), major_radius=.0165, minor_radius=.0042, major_segments=40, minor_segments=12); q = bpy.context.object; q.data.materials.append(STEEL); q.parent = r; q.location = (s * .022, -.078, .002); [setattr(f, 'use_smooth', True) for f in q.data.polygons]; return r
    blade(1, .17), blade(-1, .17); obj('screw', lathe('s', [(0, .004), (.005, .0035), (.006, 0)], 20), BRASS, (cx - .19, cy - .06, z + .004))
    c = bpy.data.objects.new('comb', None); COL.objects.link(c); c.location = (cx + .16, cy - .09, z - .006); c.rotation_euler[2] = math.radians(-24); q = box('spine', .19, .012, .006, BLACK, (0, .012, 0), bev=.002); q.parent = c
    for i in range(34): q = box('t', .0022 if i > 14 else .003, .026, .004, BLACK, (-.092 + i * .0056, -.006, .001)); q.parent = c
    obj('mug', lathe('mug', [(0, 0), (.035, 0), (.042, .01), (.043, .075), (.040, .077), (.038, .07), (.036, .015), (0, .012)], 56), IVORY, (cx + .27, cy + .05, CZ)); tube('mugh', [(cx + .312, cy + .05, CZ + .06), (cx + .338, cy + .05, CZ + .055), (cx + .338, cy + .05, CZ + .028), (cx + .312, cy + .05, CZ + .02)], .005, IVORY); obj('brush', lathe('br', [(0, 0), (.013, 0), (.016, .012), (.009, .03), (.012, .045), (.013, .05), (.019, .075), (.021, .092), (.012, .102), (0, .105)], 40), WOOD, (cx + .265, cy + .045, CZ + .045), (math.radians(14), math.radians(-12), 0))
def phone(x, y, turn=.0, glow=.62):
    r = bpy.data.objects.new('phone', None); COL.objects.link(r); r.location = (x, y, CZ + .004); r.rotation_euler = (math.radians(-15), 0, turn); b = soft('body', .0765, .0085, .160, BLACK, (0, 0, 0), bev=.0038, parent=r); m = tex(mat('screen', rough=.08, Coat_Weight=1), 'ticket.png', emis=glow); q = picture('screen', .0705, .1526, m, (0, -.0046, .0037), (0, 0, 0)); q.parent = r; soft('stand', .05, .035, .012, BRASS, (0, .012, -.004), bev=.003, parent=r)
def world(col, k): w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin(col); w.node_tree.nodes['Background'].inputs[1].default_value = k
def camera(fn, fov, fstop=None):
    cam_d.sensor_width = 36; cam_d.dof.use_dof = bool(fstop)
    if fstop: cam_d.dof.aperture_fstop = fstop
    for f in range(0, S.frame_end + 2):
        p, a, *z = fn(f / FPS); CAM.location = p; aim(CAM, a); CAM.keyframe_insert('location', frame=f); CAM.keyframe_insert('rotation_euler', frame=f); cam_d.lens = 18 / math.tan(math.radians((z[0] if z else fov) / 2)); cam_d.keyframe_insert('lens', frame=f)
        if fstop: cam_d.dof.focus_distance = (Vector(p) - Vector(z[1] if len(z) > 1 else a)).length; cam_d.keyframe_insert('dof.focus_distance', frame=f)
L3 = lambda a, b, k: tuple(x + (y - x) * k for x, y in zip(a, b))
shell(); counter(); chair((.0, 2.25, 0), (lambda t: math.radians(200 - 205 * smooth(.0, 3.4, t))) if SHOT == 2 else (lambda t: math.radians(22)))
light('AREA', 'ceiling', (0, 2.0, H - .04), (1, .80, .55), 95, size=1.6); light('POINT', 'mirrorfill', (0, D - .5, 1.8), (1, .74, .42), 22, shadow_soft_size=.4)
if SHOT == 1:
    world(0x1c3358, .42); pole(-2.12, -.36, 1.35); l = light('SPOT', 'lamp', (4.6, -5.0, 5.2), (1, .66, .34), 1100, spot_size=math.radians(70), spot_blend=1, shadow_soft_size=.25); aim(l, (.6, 0, 1.0)); l = light('AREA', 'moon', (-5, -6, 6), (.45, .62, 1), 430, size=4); aim(l, (0, 0, 1))
    camera(lambda t: (L3((2.0, -6.9, 1.15), (.1, -5.0, 1.5), smooth(-.6, 4.6, t)), L3((-.1, 0, 1.9), (-.2, 0, 2.22), smooth(0, 4.2, t))), 56)
elif SHOT == 2:
    world(0x1c3358, .6); l = light('AREA', 'key', (-1.7, .7, 2.3), (1, .84, .66), 70, size=.9); aim(l, (0, 2.2, .8)); l = light('AREA', 'rim', (2.0, 3.0, 2.2), (.55, .75, 1), 34, size=.7); aim(l, (0, 2.2, .9))
    camera(lambda t: (L3((-1.25, .22, .6), (.62, .18, 1.1), smooth(-.8, 5.2, t)), L3((.0, 2.4, .80), (0, 2.6, .92), smooth(0, 4.6, t))), 60, 5.6)
else:
    tools(.12, D - .33); phone(.10, D - .28, math.radians(-7)); world(0x1c3358, .5); l = light('AREA', 'key', (-.7, 2.7, 1.9), (1, .86, .7), 14, size=.5); aim(l, (.1, D - .3, CZ))
    camera(lambda t: (L3((-.26, 3.16, 1.13), (.03, 3.29, 1.02), smooth(-.5, 3.9, t)), L3((.08, D - .3, .955), (.10, D - .285, .985), smooth(0, 3.6, t)), 44, (.1, D - .285, .98)), 44, 4.0)
for o in COL.objects:      # lamps light the room but are not seen in the mirror
    if o.type == 'LIGHT': o.visible_glossy = False; o.visible_camera = False
os.makedirs(OUT, exist_ok=True)
for f in range(F0, F1, STEP):
    fn = os.path.join(OUT, f's{SHOT}_{f:04d}.png')
    if os.path.exists(fn): continue
    S.frame_set(f); C.seed = f; R.filepath = fn + '.part.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); os.replace(fn + '.part.png', fn); print('FRAME', SHOT, f, f'{time.time() - t0:.1f}s', flush=True)
