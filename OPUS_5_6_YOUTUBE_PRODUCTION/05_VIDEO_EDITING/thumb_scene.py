"""3D part of the thumbnail: the shocked robot and the real car model of the game, rendered in Blender (Cycles) on a transparent film.
usage: python thumb_scene.py <dir with bot.glb, car.glb, face.png> <out.png> [scale %] [samples]"""
import bpy, sys, math, os, json
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view as proj
D, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); PC = int(sys.argv[3]) if len(sys.argv) > 3 else 100; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection; S.render.engine = 'CYCLES'; C = S.cycles
C.device = 'CPU'; C.samples = SPP; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 6
R = S.render; R.resolution_x, R.resolution_y, R.resolution_percentage = 1280, 720, PC; R.film_transparent = True; R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGBA'; S.view_settings.view_transform = 'Standard'
S.view_settings.exposure = -1.15
def load(f):
    bpy.ops.object.select_all(action='DESELECT'); bpy.ops.import_scene.gltf(filepath=f'{D}/{f}'); o = list(bpy.context.selected_objects); r = bpy.data.objects.new(f, None); COL.objects.link(r)
    for x in o:
        if x.parent is None: x.parent = r
    return r, o
bot, bo = load('bot.glb'); car, co = load('car.glb')
bot.location = (-1.13, -.06, -1.33); bot.rotation_euler = (math.radians(5), math.radians(-8), math.radians(16)); bot.scale = (1.17,) * 3
car.location = (1.38, .98, .24); car.rotation_euler = Euler((math.radians(-4), math.radians(10), math.radians(180 - 24)), 'XYZ'); car.scale = (.92,) * 3
head = next(o for o in bo if o.name.startswith('HEAD'))
# face: a glowing screen texture
im = bpy.data.images.load(f'{D}/face.png'); m = bpy.data.materials.new('face'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); q = t.nodes.new('ShaderNodeTexImage'); q.image = im; e = t.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 2.6; tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader'); o = t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(q.outputs[0], e.inputs[0]); t.links.new(q.outputs[1], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
me = bpy.data.meshes.new('face'); w, h = .585, .39; me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]; me.materials.append(m)
f = bpy.data.objects.new('face', me); COL.objects.link(f); f.parent = head; f.location = (0, -.598, .55); f.rotation_euler = (math.pi / 2, 0, 0)
for mt in bpy.data.materials:                                                       # richer paint
    p = mt.node_tree and mt.node_tree.nodes.get('Principled BSDF')
    if not p: continue
    r, g, b, _ = p.inputs['Base Color'].default_value
    if mt.name.startswith('felt') or (abs(p.inputs['Roughness'].default_value - .92) < .01): p.inputs['Base Color'].default_value = (.52, .008, .02, 1); p.inputs['Sheen Weight'].default_value = .5; p.inputs['Roughness'].default_value = 1; continue
    if r > .5 and g < .15 and b < .1: p.inputs['Base Color'].default_value = (.72, .012, .006, 1)
    if p.inputs['Metallic'].default_value > .2 or (r > .5 and g < .15): p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .04
def area(loc, at, size, col, pw, sy=None):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = pw; l.color = col; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('a', l); COL.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
H = Vector((-1.2, -.3, 1.7))
k = area((1.6, -3.2, 3.4), H, 2.0, (1, .90, .80), 300); k.visible_glossy = False; area((-4.2, 1.3, 2.6), H, 1.6, (.12, .32, 1), 1100, 4); k = area((1.1, 1.0, 2.7), H, 1.5, (1, .30, .05), 620); k.visible_glossy = False; area((-3.2, -3.4, .6), H, 2, (.35, .45, 1), 90)
k = area((2.6, -2.8, 3.8), (1.6, 2, .8), 2.4, (1, .93, .85), 720); k.visible_glossy = False; area((1.5, -1.2, 4.2), (1.5, 1.2, .8), 4.6, (1, .97, .93), 240, .22); k = area((5.0, 3.6, 2.4), (1.6, 2, .8), 2.2, (1, .45, .08), 1300); k.visible_glossy = False; k = area((.2, 5.4, 3.0), (1.6, 2, .9), 2, (1, .6, .2), 800); k.visible_glossy = False; area((1.4, 6.5, 3.4), (1.5, 1.2, .8), 7, (1, .85, .6), 420, .35); k = area((1.0, -1.6, -1.2), (1.6, 1.6, .5), 2.2, (1, .42, .12), 260); k.visible_glossy = False
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.10, .10, .28, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .7
c = bpy.data.cameras.new('c'); c.lens = 24; cam = bpy.data.objects.new('c', c); COL.objects.link(cam); cam.location = (0, -3.55, .95); cam.rotation_euler = (Vector((0, 0, 1.30)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); S.camera = cam
bpy.context.view_layer.update(); P = lambda ob, v: [round(x, 1) for x in (lambda q: (q.x * 1280, (1 - q.y) * 720))(proj(S, cam, ob.matrix_world @ Vector(v)))]
pts = {'lampL': P(car, (-.62, 1.98, .68)), 'lampR': P(car, (.62, 1.98, .68)), 'nose': P(car, (0, 2.2, .4)), 'tail': P(car, (0, -2.2, .6)), 'wheels': [P(car, (s * .86, z, 0)) for s in (-1, 1) for z in (-1.36, 1.36)], 'head': P(bot, (0, -.5, 1.75)), 'hat': P(bot, (.2, 0, 2.7))}
json.dump(pts, open(os.path.splitext(OUT)[0] + '.json', 'w')); print(pts); R.filepath = OUT; bpy.ops.render.render(write_still=True)
