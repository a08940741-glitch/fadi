"""The narration, one sentence at a time, with the start and end of every word.   usage: python voice.py [folder]
Voice: ar-MA-JamalNeural (Microsoft Edge read-aloud). To use another recording, put its sentences in this folder as a1.mp3 ... e2.mp3 and edit words.json."""
import sys, os, json, asyncio, re
if os.environ.get('SSL_CERT_FILE'): import certifi; certifi.where = lambda: os.environ['SSL_CERT_FILE']
import edge_tts; O = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
# spoken spelling (what the voice reads)
S = {'a1': 'أصدقائي... لا تنسوا!', 'a2': 'إطلاق منصة وَصْلا يقترب.', 'a3': 'الموعد: يوم فاتح يَنايِر.',
     'b1': 'وَصْلا، منصة مغربية، تجمع لك طلبيات الدفع عند الاستلام، في مكان واحد.',
     'c1': 'ادخل الآن، وسَجِّل معلوماتك، لتكون من الأوائل.',
     'd1': 'وتستفيد من سبعة أيام مجانية بجميع المميزات، ورَبْطِ مَتجرك في يوكان بالمجان.',
     'e1': 'فاتح يَنايِر قريب.', 'e2': 'سَجِّل الآن، وكُنْ أنتَ الأوّل!'}
async def one(k, x):
    for n in range(4):
        try:
            a, w = b'', []
            async for c in edge_tts.Communicate(x, 'ar-MA-JamalNeural', rate='+4%', boundary='WordBoundary').stream():
                if c['type'] == 'audio': a += c['data']
                elif c['type'] == 'WordBoundary': w.append([round(c['offset'] / 1e7, 3), round((c['offset'] + c['duration']) / 1e7, 3), c['text']])
            open(f'{O}/{k}.mp3', 'wb').write(a); return k, w
        except Exception as e: err = e; await asyncio.sleep(1 + n)
    raise err
async def main(): return dict(await asyncio.gather(*(one(k, x) for k, x in S.items())))
if __name__ == '__main__':
    W = asyncio.run(main()); json.dump(W, open(O + '/words.json', 'w'), ensure_ascii=False, indent=1)
    for k, w in W.items(): print(k, w[-1][1], ' '.join(f'{x[2]}@{x[0]}' for x in w))
