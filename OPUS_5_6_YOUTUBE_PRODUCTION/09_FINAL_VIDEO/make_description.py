"""Writes YOUTUBE_DESCRIPTION.txt with chapters taken from the current timeline."""
import json, os; H = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(H + '/../05_VIDEO_EDITING/timeline.json')); M, L = T['marks'], T['lines']; m = lambda s: f'{int(s // 60)}:{int(s % 60):02d}'
C = [(0, 'ثلاثة ديال التحديات'), (M['pre_i1'][0], 'القاعدة: كنجربو'), (L['o1']['t0'], 'شكون هو Claude Opus 5.6؟'), (M['pre_g1'][0], 'الباب 1: لعبة سيارات'), (L['g12']['t0'], 'الاختبار اللي طاح'), (M['pre_c1'][0], 'الباب 2: مشهد سينمائي'), (M['post_c8'][0], 'المشهد كامل'), (M['pre_s1'][0], 'الباب 3: موقع فندق'), (M['pre_r1'][0], 'المقارنة'), (M['pre_v1'][0], 'الحكم النهائي'), (L['e1']['t0'], 'نوبتك')]
open(H + '/YOUTUBE_DESCRIPTION.txt', 'w').write('''العنوان المقترح:
عطيت Claude Opus 5.6 ثلاثة تحديات... وكاين اللي طاح

الوصف:
لعبة سيارات، مشهد سينمائي، وموقع ديال أوطيل. عطيتهم لـ Claude Opus 5.6، وكل مشروع داز من اختبار حقيقي. شكون اللي طاح؟

المحطات:
''' + '\n'.join(f'{m(a)} {b}' for a, b in C) + '''

المصادر:
إعلان Anthropic: https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6
مواصفات النموذج: https://platform.claude.com/docs/en/models/opus-5-6/overview

باش نكونو واضحين:
• Claude كتب الكود. الصور ديال المشهد حسبها Blender، واللعبة كتخدم بـ three.js.
• التعليق الصوتي صوت اصطناعي (ElevenLabs).
• صور الفندق من Unsplash، وماشي ديال شي فندق حقيقي بهاد السمية.
• أرقام المقارنة نشراتها Anthropic براسها.
• Claude Opus 5.6 كيحتاج اشتراك مدفوع.

ANOUAR MANSOURI
تعلم التكنولوجيا، اصنع المستقبل.
''')
