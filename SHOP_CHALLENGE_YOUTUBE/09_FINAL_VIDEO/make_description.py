"""Title, description and chapters for YouTube; the times come from the timeline.   python make_description.py"""
import json, os; H = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(H + '/../05_VIDEO_EDITING/timeline.json')); L, M = T['lines'], T['marks']
C = [(0, '500 كليان، كرسي واحد'), (M['pre_i1'][0], 'عطيت Claude محل ديال حلاق'), (L['p1']['t0'], 'غير 5 دقايق!'), (M['pre_w1'][0], 'الموقع: 4 ديال الضغطات'), (M['pre_r1'][0], 'الزحام: 500 طلب فنفس اللحظة'), (L['c1']['t0'], 'الاختبار اللي طاح: الساعة'), (M['pre_a1'][0], 'الإعلان: بلا كاميرا وبلا محل'), (M['ad'][0], 'الإعلان كامل'), (M['pre_v1'][0], 'الحكم: واش يقدر؟'), (L['e1']['t0'], 'نوبتك')]
assert all(b[0] - a[0] >= 10 for a, b in zip(C, C[1:])), 'YouTube wants 10 s or more per chapter'; ts = lambda s: f'{int(s) // 60}:{int(s) % 60:02}'
open(H + '/YOUTUBE_DESCRIPTION.txt', 'w').write(f"""العنوان المقترح:
عطيت Claude محل ديال حلاق... و500 كليان فنفس اللحظة!

الوصف:
500 كليان بغاو نفس الكرسي، فنفس الدقيقة. واش الموقع اللي صاوب Claude غادي يشد؟ وفالطريق كاينة غلطة ديال الساعة... ما غاديش تتوقعها.

المحطات:
{chr(10).join(f'{ts(t)} {n}' for t, n in C)}

المصدر ديال تغيير الساعة (المرسوم 2.26.530):
https://medias24.com/2026/06/25/المغرب-يعود-إلى-الساعة-القانونية-توقي-17/
https://www.newarab.com/news/morocco-turns-back-clock-permanent-return-gmt

باش نكونو واضحين:
• «حلاق الدرب» محل خيالي. الموقع والحجز كيخدمو بصح، والكليان كانو برنامج ديال الاختبار.
• Claude كتب الكود. الصور ديال الإعلان حسبها Blender.
• التعليق الصوتي صوت اصطناعي (ElevenLabs).
• الموسيقى والمؤثرات أصلية، مصاوبة بالكود.

شنو هي الحاجة اللي كتضيع ليك الوقت فالخدمة ديالك؟ كتبها فالتعليقات 👇

ANOUAR MANSOURI
تعلم التكنولوجيا، اصنع المستقبل.

#ClaudeAI #الذكاء_الاصطناعي #برمجة #المغرب #AnouarMansouri

عند النشر: جاوب بـ «نعم» إلا سولك YouTube على المحتوى المولد بالذكاء الاصطناعي.
"""); print(open(H + '/YOUTUBE_DESCRIPTION.txt').read()[:900])
