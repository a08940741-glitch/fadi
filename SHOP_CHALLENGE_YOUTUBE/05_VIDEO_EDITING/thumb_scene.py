"""3D layer of the thumbnail: the shocked robot sits in the barber chair while phones fly at it from everywhere. Blender (Cycles), transparent film.
usage: python thumb_scene.py <dir with bot.glb, face.png> <out.png> [scale %] [samples]"""
import sys, os; ARGS = sys.argv[:]; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../03_AD/src'); sys.argv = ['x', '2', '0', '1', '/tmp']; os.environ['CLAY'] = ''
from set3d import *; from bpy_extras.object_utils import world_to_camera_view as proj; import json
D3, OUT = os.path.abspath(ARGS[1]), os.path.abspath(ARGS[2]); PC = int(ARGS[3]) if len(ARGS) > 3 else 100; SPP = int(ARGS[4]) if len(ARGS) > 4 else 64
R = S.render; R.resolution_x, R.resolution_y, R.resolution_percentage = 1280, 720, PC; R.film_transparent = True; R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGBA'; S.cycles.samples = SPP; S.view_settings.view_transform = 'Standard'; S.view_settings.exposure = -.55; R.use_motion_blur = False
bpy.ops.object.select_all(action='DESELECT'); bpy.ops.import_scene.gltf(filepath=D3 + '/bot.glb'); bo = list(bpy.context.selected_objects); bot = bpy.data.objects.new('bot', None); COL.objects.link(bot)
for x in bo:
    if x.parent is None: x.parent = bot
bot.location = (-1.22, 0, -1.22); bot.rotation_euler = (math.radians(4), math.radians(-6), math.radians(14)); bot.scale = (1.14,) * 3; head = next(o for o in bo if o.name.startswith('HEAD'))
im = bpy.data.images.load(f'{D3}/face.png'); m = bpy.data.materials.new('face'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); q = t.nodes.new('ShaderNodeTexImage'); q.image = im; e = t.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 2.0; tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader'); o = t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(q.outputs[0], e.inputs[0]); t.links.new(q.outputs[1], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
w, h = .585, .39; f = obj('faceq', mesh('faceq', [(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], shade=False)); f.data.materials.clear(); f.data.materials.append(m); f.parent = head; f.location = (0, -.598, .55); f.rotation_euler = (math.pi / 2, 0, 0)
for mt in bpy.data.materials:
    p = mt.node_tree and mt.node_tree.nodes.get('Principled BSDF')
    if p and mt.name.startswith('felt'): p.inputs['Base Color'].default_value = (.52, .008, .02, 1); p.inputs['Roughness'].default_value = 1
# the phones: the real screens of the site, the nearer the bigger
def scr(n, file, k): return tex(mat(n, rough=.15), file, emis=k)
OKM, NO = scr('t_wait', D3 + '/phone.png', .62), None; k = 3.0; body = box('body', .0815 * k, .0095 * k, .167 * k, BLACK, (0, -50, 0), bev=.0045 * k); body.hide_render = True
SM = mesh('scr', [(-.03525 * k, 0, 0), (.03525 * k, 0, 0), (.03525 * k, 0, .1526 * k), (-.03525 * k, 0, .1526 * k)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], shade=False); SM.materials.append(OKM); 
# (pixel x, pixel y of the centre, height in pixels, depth, lean to the right, turn, tilt)
PH = [(1120, 575, 380, -.9, -14, -16, -4), (880, 640, 330, -1.1, -20, -12, -8), (1010, 440, 235, .3, -26, -18, -4), (1225, 420, 250, .2, -8, -20, 0), (745, 470, 215, .5, -32, -10, 4), (650, 655, 210, .3, -30, -8, -6), (1165, 330, 150, 1.6, -18, -14, 0), (50, 610, 290, -.6, 24, 18, -6), (62, 330, 215, .8, 34, 16, 0), (165, 90, 170, 1.4, 48, 10, 6), (880, 350, 150, 1.7, -30, -12, 0), (560, 330, 130, 1.8, -36, -8, 6)]
for px, py, hp, y, a, b, c_ in PH:
    d = 3.9 + y; f_ = 1280 * 26 / 36; s = hp * d / f_ / (.167 * k); r = bpy.data.objects.new('p', None); COL.objects.link(r); r.scale = (s,) * 3; r.location = ((px - 640) * d / f_, y, .965 - (py - 360) * d / f_); r.rotation_euler = (math.radians(c_), math.radians(a), math.radians(b)); q = bpy.data.objects.new('b', body.data); q.modifiers.new('b', 'BEVEL').width = .012; COL.objects.link(q); q.parent = r; q.location = (0, 0, -.0835 * k); u = bpy.data.objects.new('s', SM); COL.objects.link(u); u.parent = r; u.location = (0, -.0052 * k, .0072 * k - .0835 * k)
def area(loc, at, size, col, pw): l = light('AREA', 'a', loc, col, pw, size=size); aim(l, at); l.visible_glossy = False; return l
Hd = Vector((-1.0, -.3, 1.3)); area((1.6, -3.4, 3.4), Hd, 2.0, (1, .92, .84), 260); area((-4.0, 1.4, 2.6), Hd, 1.8, (.15, .9, .55), 700); area((1.2, 1.3, 2.7), Hd, 1.5, (1, .55, .12), 420); area((3, -3.4, 2.4), (1.8, 0, .8), 2.4, (1, .95, .9), 240)
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.20, .34, .28, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .8
c = bpy.data.cameras.new('c'); c.lens = 26; cam = bpy.data.objects.new('c', c); COL.objects.link(cam); cam.location = (0, -3.9, .95); cam.rotation_euler = (Vector((0, 0, .98)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); S.camera = cam
bpy.context.view_layer.update(); P = lambda ob, v: [round(x, 1) for x in (lambda q: (q.x * 1280, (1 - q.y) * 720))(proj(S, cam, ob.matrix_world @ Vector(v)))]; print({'head': P(bot, (0, -.5, 1.75)), 'phones': [P(o, (0, 0, .25)) for o in COL.objects if o.name.startswith('p') and o.type == 'EMPTY']}); R.filepath = OUT; bpy.ops.render.render(write_still=True)
