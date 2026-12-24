"""Clay view of the same village being assembled tower by tower (used in the video to show how the set is built).
usage: python build_view.py <out_dir> <first> <last> [width] [samples]"""
import sys, os, math
H = os.path.dirname(os.path.abspath(__file__)); out, a, b = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); w = sys.argv[4] if len(sys.argv) > 4 else '960'; spp = sys.argv[5] if len(sys.argv) > 5 else '6'
sys.argv = ['scene.py', '5', '0', '0', out, w, spp]; __file__ = os.path.join(H, 'scene.py'); exec(open(__file__).read().split('os.makedirs(OUT')[0])
R.resolution_y = round(W * .75 / 2) * 2; clay = bpy.data.materials.new('clay'); clay.use_nodes = True; p = clay.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = lin(0xe9dcc3); p.inputs['Roughness'].default_value = .85
S.view_layers[0].material_override = clay; bg = S.world.node_tree.nodes['Background']; [S.world.node_tree.links.remove(l) for l in list(bg.inputs[0].links)]; bg.inputs[0].default_value = lin(0x2333c8); bg.inputs[1].default_value = 1.1
for o in list(bpy.data.objects):
    if o.name.startswith(('mt', 'tr', 'fr')) and o.parent is None: o.hide_render = True
    if o.type == 'LIGHT' and o.data.type == 'AREA': o.hide_render = True
m = bpy.data.objects['moon']; m.data.color = (1, .86, .66); m.data.energy = 4.2; m.data.angle = .02; m.rotation_euler = Vector((.62, .55, -.62)).to_track_quat('-Z', 'Y').to_euler()
tw = sorted([o for o in bpy.data.objects if o.name.startswith('tw')], key=lambda o: math.hypot(o.location.x - 2.2, o.location.y - 52)); N = 90
CAM.animation_data_clear(); cam_d.animation_data_clear(); cam_d.angle = math.radians(42)
os.makedirs(out, exist_ok=True)
for f in range(a, b + 1):
    fn = f'{out}/{f + 1:05d}.png'
    if os.path.exists(fn): continue
    for i, o in enumerate(tw): k = max(0, min(1, (f - 3 - i * 3.3) / 14)); k = 1 - (1 - k) ** 3; o.scale = (1, 1, max(.001, k)); o.hide_render = k <= 0; [setattr(c, 'hide_render', k <= .01) for c in o.children if c.type == 'MESH']
    an = math.radians(-64 + f * .32); c = Vector((3, 58, 4)); CAM.rotation_mode = 'QUATERNION'; CAM.location = c + Vector((math.cos(an) * 47, math.sin(an) * 47, 15)); CAM.rotation_quaternion = (c - CAM.location).to_track_quat('-Z', 'Y'); S.frame_set(100); R.filepath = fn; bpy.ops.render.render(write_still=True)
print('BUILD_DONE')
