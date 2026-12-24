"""500 phones, one chair. The camera flies over the phones and stops; from there three stills show the same instant: waiting, pressed, answered.
usage: python crowd.py 4 <first> <last> <out_dir> [width] [samples] [step]      env STATE = wait | press | answer (default wait), WIN = index of the phone that got the chair"""
from set3d import *; STATE = os.environ.get('STATE', 'wait'); WIN = int(os.environ.get('WIN', 335)); D2 = D
obj('floor', mesh('floor', [(-14, -18, 0), (14, -18, 0), (14, D, 0), (-14, D, 0)], [(0, 1, 2, 3)], shade=False), FLOOR); panel('back', -14, 14, 0, 2.62, D, TILE); panel('back2', -14, 14, 2.62, 7, D, DARK); box('rail', 28, .06, .07, IVORY, (0, D - .02, 2.6)); counter()
obj('stage', lathe('stage', [(0, .5), (1.12, .5), (1.18, .47), (1.18, .28), (1.4, .28), (1.45, .25), (1.45, 0)], 96), MARBLE, (0, 2.3, 0)); chair((0, 2.3, .5), lambda t: math.radians(8 + t * 4)); box('signbox', 2.7, .07, .96, mat('blue', lin(0x1d4e9e), .4), (0, D - .1, 2.78), bev=.012); picture('sign', 2.66, .945, tex(mat('sign', rough=.25, Coat_Weight=.5), 'sign.png', emis=.5), (0, D - .142, 2.787), (0, 0, 0))
for x in (-.95, .95): l = light('SPOT', 'sl', (x, D - 1.0, 4.1), (1, .78, .5), 60, spot_size=math.radians(100), spot_blend=.8, shadow_soft_size=.05); aim(l, (x * .7, D, 3.1))
l = light('SPOT', 'chair', (0, -.4, 6.2), (1, .84, .62), 1500, spot_size=math.radians(32), spot_blend=.5, shadow_soft_size=.2); aim(l, (0, 2.35, 1.0)); light('POINT', 'mirrorfill', (0, D - .5, 1.8), (1, .74, .42), 30, shadow_soft_size=.4)
def screen(name, file, tint, k): m = tex(mat(name, rough=.12), file, emis=k); t = m.node_tree; p = t.nodes['Principled BSDF']; i = next(n for n in t.nodes if n.type == 'TEX_IMAGE'); q = node(t, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); q.inputs[0].default_value = 1; q.inputs[7].default_value = (*tint, 1); t.links.new(i.outputs[0], q.inputs[6]); t.links.new(q.outputs[2], p.inputs['Emission Color']); t.links.new(q.outputs[2], p.inputs['Base Color']); m.cycles.emission_sampling = 'NONE'; return m
MAIN = {'wait': screen('wait', 'crowd_wait.png', (1, 1, 1), 1.15), 'press': screen('press', 'crowd_wait.png', (1, .93, .75), 3.2), 'answer': screen('no', 'crowd_no.png', (.60, .055, .05), .62)}[STATE]; WON = screen('won', 'crowd_yes.png', (.35, 1, .55), 3.4); k = 2.7
body = box('body', .0815 * k, .0095 * k, .167 * k, BLACK, (0, 50, 0), bev=.0045 * k); SM = mesh('scr', [(-.03525 * k, 0, 0), (.03525 * k, 0, 0), (.03525 * k, 0, .1526 * k), (-.03525 * k, 0, .1526 * k)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], shade=False); SM.materials.append(MAIN); SW = SM.copy(); SW.materials[0] = WON; rnd = random.Random(11); POS, ROOT = [], []
for row in range(20):      # the crowd is as wide as the final picture, so that all 500 phones are in it
    y = .15 - row * .44; w = (y + 17.6) * .375; c0 = 34 - round(row * .92)
    for c in range(c0): POS.append(((c - (c0 - 1) / 2) / c0 * 2 * w + rnd.uniform(-.06, .06), y + rnd.uniform(-.12, .12), .95 + rnd.uniform(-.12, .12)))
POS = POS[:500]; assert len(POS) == 500, len(POS)
for i, (x, y, z) in enumerate(POS):
    r = bpy.data.objects.new('p', None); COL.objects.link(r); ROOT.append(r); r.rotation_euler = (math.radians(-16 + rnd.uniform(-7, 7)), rnd.uniform(-.12, .12), rnd.uniform(-.14, .14) - x * .015); won = STATE == 'answer' and i == WIN; b = bpy.data.objects.new('b', body.data); b.modifiers.new('b', 'BEVEL').width = .012; COL.objects.link(b); b.parent = r; s = bpy.data.objects.new('s', SW if won else SM); COL.objects.link(s); s.parent = r; r.scale = (1.9,) * 3 if won else (1,) * 3; s.location = (0, -.0052 * k, .0072 * k); a, ph = rnd.uniform(.008, .022), rnd.uniform(0, 6.28)
    for f in range(0, S.frame_end + 2, 6): t = f / FPS; r.location = (x, y, z + a * math.sin(t * 1.9 + ph) + (.42 if won else 0)); r.keyframe_insert('location', frame=f)
    if won: light('POINT', 'win', (x, y - .7, z + .8), (.3, 1, .5), 22, shadow_soft_size=.1)
world(0x123a30, .5); l = light('AREA', 'fill', (0, -16, 7), (.45, .8, .7), 520, size=8); aim(l, (0, -4, 0))
camera(lambda t: (L3((.9, -3.9, 1.75), (0, -17.6, 7.4), smooth(-.9, 6.5, t)), L3((0, 2.3, 1.5), (0, -2.9, 1.5), smooth(-.4, 6.5, t))), 44)
if os.environ.get('QUADS'):      # where every phone is in the last picture (0-1, from the top left corner), nearest last
    import json; from bpy_extras.object_utils import world_to_camera_view as wc; S.frame_set(S.frame_end - 1); bpy.context.view_layer.update(); Q = []
    for i, r in enumerate(ROOT): p = [wc(S, CAM, r.matrix_world @ Vector((x * k, -.0052 * k, z * k))) for x, z in ((-.042, 0), (.042, 0), (.042, .169), (-.042, .169))]; Q.append([i, round(p[0].z, 3), [[round(a.x, 4), round(1 - a.y, 4)] for a in p]])
    Q.sort(key=lambda q: -q[1]); print('phones', len(Q), 'all in the picture', all(0 < x < 1 and 0 < y < 1 for q in Q for x, y in q[2])); json.dump({'winner': WIN, 'quads': [[q[0], q[2]] for q in Q]}, open(os.environ['QUADS'], 'w')); sys.exit()
render()
