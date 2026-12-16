"""Hoerproben + Messwerte fuer Stimmenauswahl (nur Entwickler-Werkzeug)."""
import asyncio, ssl, os, sys, json
import numpy as np, librosa
import edge_tts, edge_tts.communicate as ec
ec.SSL_CTX = ssl.create_default_context(cafile="/root/.ccr/ca-bundle.crt")
PROXY = os.environ.get("HTTPS_PROXY")
TXT = ("Tippen – und es sieht aus wie deine Handschrift. Das ist NibType: "
       "kostenlos, Open Source und komplett lokal in deinem Browser. Noch in Arbeit – probier's einfach aus!")
CANDS = ["de-DE-TanjaNeural", "de-DE-ChristophNeural", "de-AT-IngridNeural", "de-AT-JonasNeural",
         "en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural",
         "en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural",
         "pt-BR-ThalitaMultilingualNeural"]

async def gen(n):
    out = f"build/voice_test/{n}.mp3"
    try:
        await edge_tts.Communicate(TXT, n, proxy=PROXY).save(out)
    except Exception as e:
        print("fail", n, str(e)[:100]); return None
    return out

async def main():
    res = await asyncio.gather(*[gen(n) for n in CANDS])
    for n, f in zip(CANDS, res):
        if not f: continue
        y, sr = librosa.load(f, sr=16000)
        f0, vf, _ = librosa.pyin(y, fmin=70, fmax=400, sr=sr)
        f0 = f0[~np.isnan(f0)]
        st = 12 * np.log2(f0 / np.median(f0))
        dur = len(y) / sr
        print(f"{n:36s} dur={dur:5.2f}s  f0med={np.median(f0):5.0f}Hz  pitch-std={st.std():4.2f}st  range90={np.percentile(st,95)-np.percentile(st,5):5.2f}st")
asyncio.run(main())
