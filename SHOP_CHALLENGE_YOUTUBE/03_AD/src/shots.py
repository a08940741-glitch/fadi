"""The 15 s advert of «حلاق الدرب» (a fictional barber shop), animated from this script.
usage: python shots.py <shot 1-3> <first> <last> <out_dir> [width] [samples] [step]      env CLAY=1 = without materials"""
from set3d import *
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
render()
