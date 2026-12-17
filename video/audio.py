#!/usr/bin/env python3
"""Audio-Mix fuer das NibType-Werbevideo (alles kostenlos, nur numpy + ffmpeg).

  python3 audio.py <voice_dir> <out.wav> [music.mp3]

* Stimme: Segmente aus tts.py, Stille getrimmt, auf Cue-Zeit gelegt, EQ + Kompressor
  + dezenter Raumhall (waermer, weniger 'Roboter').
* Musik: addiction (Slowed) ab MUSIC_OFFSET, Drop liegt exakt auf Beat 5,
  Sidechain-Ducking unter der Stimme.
* SFX: UI-Klicks, Whooshes, Pops, Ding ... synthetisch, synchron zu den Bildereignissen.
"""
import sys, os, json, subprocess
import numpy as np
import importlib
_m = importlib.import_module(os.environ.get('TL', 'timeline'))
globals().update({k: v for k, v in vars(_m).items() if not k.startswith('__')})

SR = 44100
rng = np.random.RandomState(7)


def ff_decode(path, extra=()):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *extra, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, np.float32).reshape(-1, 2)
    return a.copy()


def ff_filter(x, af):
    """Stereo-float-Array durch ffmpeg-Filterkette schicken."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-af", af,
                        "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def place(buf, sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i < 0:
        sig = sig[-i:]; i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n] * gain


def stereo(m, pan=0.0):
    l = np.sqrt((1 - pan) / 2) * 1.0; r = np.sqrt((1 + pan) / 2) * 1.0
    return np.stack([m * l * 1.414, m * r * 1.414], axis=1)


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def bandnoise(n, lo, hi):
    x = rng.randn(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)


# ---------------------------------------------------------------- SFX ------
def sfx(name):
    if name == "key":
        n = int(.05 * SR); k = bandnoise(n, 1800, 7000) * env_exp(n, .006)
        t = np.arange(n) / SR; k += .5 * np.sin(2 * np.pi * (1400 + rng.uniform(-150, 150)) * t) * env_exp(n, .008)
        return stereo(k * .5, rng.uniform(-.3, .3))
    if name == "tap":
        n = int(.18 * SR); t = np.arange(n) / SR
        k = np.sin(2 * np.pi * 150 * t * (1 - .3 * t / .18)) * env_exp(n, .035) + bandnoise(n, 1500, 6000) * env_exp(n, .004) * .5
        return stereo(k * .8)
    if name == "pop":
        n = int(.22 * SR); t = np.arange(n) / SR
        f = 420 + 700 * (1 - np.exp(-t / .025))
        ph = 2 * np.pi * np.cumsum(f) / SR
        return stereo(np.sin(ph) * env_exp(n, .05) * .7)
    if name == "whoosh":
        n = int(.55 * SR); x = rng.randn(n)
        # zeitvariantes Bandpass via Overlap: einfache Huellkurve + gleitender Tiefpass
        t = np.linspace(0, 1, n); a = np.sin(np.pi * t) ** 2
        y = bandnoise(n, 500, 6500) * a
        # Panorama-Sweep
        L = y * (1 - t); R = y * t
        return np.stack([L * 1.0 + y * .3, R * 1.0 + y * .3], axis=1) * .8
    if name == "boom":
        n = int(1.6 * SR); t = np.arange(n) / SR
        k = np.sin(2 * np.pi * (48 + 60 * np.exp(-t / .05)) * t) * env_exp(n, .45)
        k += bandnoise(n, 60, 900) * env_exp(n, .25) * .35
        return stereo(k * .9)
    if name == "riser":
        n = int(.9 * SR); t = np.linspace(0, 1, n)
        y = bandnoise(n, 800, 9000) * t ** 2.2
        return stereo(y * .5)
    if name == "slide":
        n = int(.3 * SR); t = np.linspace(0, 1, n)
        return stereo(bandnoise(n, 1200, 5000) * np.sin(np.pi * t) ** 2 * .35)
    if name == "scribble":
        n = int(.22 * SR); t = np.linspace(0, 1, n)
        y = bandnoise(n, 2500, 8000) * (0.5 + .5 * np.sin(2 * np.pi * 38 * t)) ** 2 * np.sin(np.pi * t)
        return stereo(y * .28)
    if name == "lock":
        n = int(.26 * SR); t = np.arange(n) / SR
        f = np.where(t < .09, 880, 1320)
        return stereo(np.sin(2 * np.pi * np.cumsum(f) / SR) * (env_exp(n, .08)) * .5)
    if name == "scan":
        n = int(1.85 * SR); t = np.linspace(0, 1, n)
        f = 380 + 1500 * t ** 1.5
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (.6 + .4 * np.sin(2 * np.pi * 14 * t)) * np.minimum(1, np.minimum(t * 12, (1 - t) * 6))
        return stereo(s * .22)
    if name == "ding":
        n = int(1.1 * SR); t = np.arange(n) / SR
        s = np.sin(2 * np.pi * 1568 * t) * env_exp(n, .35) + .5 * np.sin(2 * np.pi * 2093 * t) * env_exp(n, .25) + .25 * np.sin(2 * np.pi * 3136 * t) * env_exp(n, .12)
        return stereo(s * .45)
    if name == "zip":
        n = int(.8 * SR); t = np.linspace(0, 1, n)
        y = bandnoise(n, 2500, 9000) * (0.5 + .5 * np.sign(np.sin(2 * np.pi * 26 * t))) * np.sin(np.pi * t) ** .6
        return stereo(y * .22)
    if name == "erase":
        n = int(.85 * SR); t = np.linspace(0, 1, n)
        y = bandnoise(n, 900, 3800) * (0.55 + .45 * np.sin(2 * np.pi * 9 * t)) * np.sin(np.pi * t) ** .5
        return stereo(y * .5)
    return None


# ---------------------------------------------------------------- Stimme ---
def reverb(x, wet=.10, rt=.38):
    n = int(rt * SR); t = np.arange(n) / SR
    ir = rng.randn(n) * np.exp(-t / (rt / 4.5)); ir[:int(.012 * SR)] = 0
    ir = np.convolve(ir, np.ones(5) / 5, "same"); ir /= np.abs(ir).sum() * .12
    out = np.stack([np.convolve(x[:, c], ir)[:len(x)] for c in range(2)], axis=1)
    return x * (1 - wet * .5) + out * wet


def build_voice(vdir):
    info = json.load(open(os.path.join(vdir, "info.json")))
    n = int(DUR * SR) + SR
    v = np.zeros((n, 2), np.float32)
    TRIM = "silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse"
    for seg in info:
        a = ff_decode(seg["file"], ("-af", TRIM))
        # sanfte Kanten
        f = min(len(a), int(.012 * SR)); a[:f] *= np.linspace(0, 1, f)[:, None]; a[-f:] *= np.linspace(1, 0, f)[:, None]
        place(v, a, seg["t0"])
    # Klangformung: Hochpass, warmes Tiefmitten-Plus, Praesenz, sanfte Kompression, De-Esser-artiger Hoehenabfall
    v = ff_filter(v, "highpass=f=85,equalizer=f=180:t=q:w=1.0:g=1.5,equalizer=f=2800:t=q:w=1.1:g=1.8,"
                     "equalizer=f=7500:t=q:w=2:g=-2.5,acompressor=threshold=0.07:ratio=2.6:attack=8:release=140:makeup=2.2")
    v = reverb(v, wet=.09)
    # RMS auf Sprache normieren
    act = np.abs(v).max(axis=1) > 0.02
    rms = np.sqrt((v[act] ** 2).mean()) if act.any() else .1
    v *= .115 / max(rms, 1e-6)
    return v


def duck_envelope(v, depth=.5, attack=.035, release=.42):
    m = np.abs(v).max(axis=1)
    win = int(.02 * SR); k = np.ones(win) / win
    e = np.convolve(m, k, "same")
    e = np.clip(e / .12, 0, 1) ** .7
    out = np.zeros_like(e); g = 0.0
    blk = 441
    for i in range(0, len(e), blk):
        t = e[i:i + blk].max()
        k = attack if t > g else release
        g += (t - g) * (1 - np.exp(-blk / (k * SR)))
        out[i:i + blk] = g
    return 1 - depth * out


# ---------------------------------------------------------------- Mix ------
def main():
    vdir = sys.argv[1]; out = sys.argv[2]
    music_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", os.environ.get("MUSIC", "addiction_slowed.mp3"))
    n = int(DUR * SR)
    voice = build_voice(vdir)[:n + SR]

    # Musik
    m = ff_decode(music_path, ("-ss", f"{MUSIC_OFFSET:.4f}", "-t", f"{DUR + .5:.3f}"))[:n]
    if len(m) < n: m = np.pad(m, ((0, n - len(m)), (0, 0)))
    m *= .105 / (np.sqrt((m ** 2).mean()) + 1e-9)
    fo = int(1.4 * SR); m[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    fi = int(.05 * SR); m[:fi] *= np.linspace(0, 1, fi)[:, None]
    m *= duck_envelope(voice[:n], depth=.52)[:, None]

    # SFX
    s = np.zeros((n + 2 * SR, 2), np.float32)
    for (t, name, g) in sfx_events():
        sig = sfx(name)
        if sig is None or g <= 0: continue
        place(s, sig, t, g * .55)
    s = s[:n]

    mix = m + voice[:n] + s
    # Sanfte Limitierung + Lautheit (-14 LUFS, Social-Media-Standard)
    mix = ff_filter(mix, "alimiter=limit=0.95:attack=5:release=60,loudnorm=I=-14:TP=-1.2:LRA=9")
    mix = mix[:n]
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print("audio fertig:", out, f"{len(pcm) / SR:.2f}s")


if __name__ == "__main__":
    main()
