"""Erzeugt die Voiceover-Segmente (Edge-TTS, kostenlos, ohne API-Key).

Aufruf:  python3 tts.py [Stimme]      (V1.1-Video: de-DE-SeraphinaMultilingualNeural, muttersprachlich Deutsch)
Die mehrsprachigen Neural-Stimmen klingen auf Deutsch deutlich natuerlicher
und waermer als die klassische de-DE-TanjaNeural.
"""
import asyncio, ssl, os, sys, json, subprocess
import edge_tts, edge_tts.communicate as ec
import importlib
VOICE_CUES = importlib.import_module(os.environ.get('TL', 'timeline')).VOICE_CUES

CA = "/root/.ccr/ca-bundle.crt"
if os.path.exists(CA):                       # nur in der Cloud-Sandbox noetig
    ec.SSL_CTX = ssl.create_default_context(cafile=CA)
PROXY = os.environ.get("HTTPS_PROXY")
VOICE = sys.argv[1] if len(sys.argv) > 1 else "en-US-EmmaMultilingualNeural"
OUT = f"build/voice/{os.environ.get('TL', 'timeline')}_{VOICE}"
os.makedirs(OUT, exist_ok=True)


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse")


def speech_dur(p):
    """Dauer ohne fuehrende/nachfolgende Stille."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af",
                        TRIM,
                        "-f", "wav", "-"], capture_output=True)
    return max(0.0, (len(r.stdout) - 44) / (24000 * 2))   # edge-tts: 24 kHz mono


async def one(i, cue):
    t0, maxd, text, rate = cue
    f = f"{OUT}/seg{i}.mp3"
    for attempt in range(6):                 # Dienst bricht gelegentlich ab -> wiederholen
        try:
            await edge_tts.Communicate(text, VOICE, rate=rate, proxy=PROXY).save(f)
            if os.path.getsize(f) > 2000:
                return f
        except Exception as e:
            print(f"  seg{i} Versuch {attempt + 1}: {type(e).__name__}")
        await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"seg{i} fehlgeschlagen")


async def main():
    files = [await one(i, c) for i, c in enumerate(VOICE_CUES)]
    info = []
    for i, (f, c) in enumerate(zip(files, VOICE_CUES)):
        d = speech_dur(f)
        info.append({"i": i, "t0": c[0], "max": c[1], "dur": d, "text": c[2], "file": f})
        flag = "OK " if d <= c[1] else "ZU LANG"
        print(f"seg{i}: {d:5.2f}s / max {c[1]:.2f}s  {flag}  {c[2][:50]}")
    json.dump(info, open(f"{OUT}/info.json", "w"), indent=1, ensure_ascii=False)

asyncio.run(main())
