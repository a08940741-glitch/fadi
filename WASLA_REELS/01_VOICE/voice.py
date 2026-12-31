"""Reads the five scripts with the Moroccan voices of Microsoft Edge and keeps the time of every word.   usage: python voice.py  ->  <film>/<sentence>.mp3, <film>/words_edge.json
To use another recording of a film: put it in its folder and run align_recordings.py <film>, which writes words.json."""
import os, json, asyncio, sys; sys.dont_write_bytecode = True
if os.environ.get('SSL_CERT_FILE'): import certifi; certifi.where = lambda: os.environ['SSL_CERT_FILE']
import edge_tts; from script import F, VOICE; H = os.path.dirname(os.path.abspath(__file__)); sem = asyncio.Semaphore(6)
async def one(f, k, x):
    async with sem:
        for n in range(4):
            try:
                a, w = b'', []
                async for c in edge_tts.Communicate(x, f'ar-MA-{VOICE[f]}Neural', rate='+7%', boundary='WordBoundary').stream():
                    if c['type'] == 'audio': a += c['data']
                    elif c['type'] == 'WordBoundary': w.append([round(c['offset'] / 1e7, 3), round((c['offset'] + c['duration']) / 1e7, 3), c['text']])
                open(f'{H}/{f}/{k}.mp3', 'wb').write(a); return f, k, {'file': f'{k}.mp3', 'from': round(w[0][0] - .05, 3), 'to': round(w[-1][1] + .22, 3), 'words': w}
            except Exception as e: err = e; await asyncio.sleep(1 + n)
        raise err
async def main():
    for f in F: os.makedirs(f'{H}/{f}', exist_ok=True)
    R = await asyncio.gather(*(one(f, k, v[1]) for f, d in F.items() for k, v in d.items()))
    for f, d in F.items(): W = {k: next(r for g, q, r in R if (g, q) == (f, k)) for k in d}; json.dump(W, open(f'{H}/{f}/words_edge.json', 'w'), ensure_ascii=False, indent=1); print(f, 'speech', round(sum(w['words'][-1][1] - w['words'][0][0] for w in W.values()), 1), 's', {k: len(w['words']) for k, w in W.items()})
if __name__ == '__main__': asyncio.run(main())
