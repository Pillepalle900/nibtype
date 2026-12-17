"""Zeitleiste V1.1-Update-Video: 'pyro (slowed)' mit 103,36 BPM, Drop auf Beat 4.

Der Drop liegt in der Datei bei 18,485 s; das Video startet bei MUSIC_OFFSET.
"""
BPM = 103.36
BEAT = 60.0 / BPM          # 0,5805 s
FPS = 60
W, H = 1080, 1920
DROP_FILE = 18.485
MUSIC_OFFSET = DROP_FILE - 4 * BEAT
N_BEATS = 48
DUR = N_BEATS * BEAT       # 27,86 s


def B(n):
    return n * BEAT


# Szenen in Beats: Hook, 6 Features, Recap, CTA
SC = dict(hook=(0, 4), f1=(4, 8), f2=(8, 12), f3=(12, 16), f4=(16, 22), f5=(22, 26),
          f6=(26, 32), recap=(32, 36), cta=(36, 48))
ORDER = ['hook', 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'recap', 'cta']

ACCENT = dict(hook='#3B82F6', f1='#3B82F6', f2='#A78BFA', f3='#F59E0B', f4='#22D3EE',
              f5='#F472B6', f6='#4CC38A', recap='#3B82F6', cta='#3B82F6')

# Sprecher: (Start s, max. Dauer s, Text, rate)
VOICE_CUES = [
    (B(0.30), 2.05, "NibType Version eins Punkt eins", "+8%"),
    (B(4.12), 2.20, "Neu: Clean-Black-Design.", "+6%"),
    (B(8.12), 2.20, "Drei Varianten pro Buchstabe.", "+6%"),
    (B(12.12), 2.20, "Natürliche Imperfektionen.", "+6%"),
    (B(16.12), 3.60, "Echte Vektor-Mathe: Brüche, Wurzeln, Griechisch.", "+8%"),
    (B(22.12), 2.35, "Viele Stiftfarben, ein Dokument.", "+8%"),
    (B(26.12), 3.45, "PDF-Arbeitsblätter importieren – fertig als Goodnotes.", "+12%"),
    (B(36.35), 6.40, "NibType Eins Punkt eins: hundert Prozent kostenlos, Open Source und lokal im Browser.", "+6%"),
]

# Treffer (Beat -> Stärke) für Shake/Chroma
HITS = {4: 1.0, 8: .7, 12: .7, 16: .7, 22: .7, 26: .7, 32: .8, 36: .9}


def sfx_events():
    ev = [(B(4) - 0.95, "riser", 0.9), (B(4) - 0.02, "boom", 1.0), (B(3), "tap", .6)]
    for b in (8, 12, 16, 22, 26, 32, 36):
        ev.append((B(b) - 0.18, "whoosh", 0.8))
    # Feature-Ereignisse
    ev += [(B(4) + .08 + .085 * i, "key", .35) for i in range(4)]
    ev += [(B(5.5), "pop", .6), (B(5.55), "tap", .8), (B(6.0), "slide", .35), (B(6.9), "pop", .6), (B(7.4), "pop", .6)]
    ev += [(B(8) + .12 + .13 * i, "pop", .6) for i in range(3)] + [(B(9.0), "pop", .5), (B(10.2), "pop", .6)]
    ev += [(B(12.9), "tap", .8), (B(13.1), "scribble", .5), (B(14.4), "pop", .7), (B(15.1), "pop", .7)]
    ev += [(B(16.9) + i * .055, "key", .45) for i in range(30)]
    ev += [(B(18.3), "scan", .35), (B(19.6), "scan", .3)]
    ev += [(B(19.0 + .42 * i), "pop", .55) for i in range(8)]
    ev += [(B(22.2 + .1 * i), "pop", .5) for i in range(5)] + [(B(23.0), "whoosh", .6), (B(25.9), "slide", .5), (B(24.9), "lock", .6)]
    ev += [(B(26.5), "tap", .8)] + [(B(27.2 + .42 * k), "tap", .75) for k in range(4)]
    ev += [(B(28.8 + .55 * k), "scribble", .55) for k in range(4)] + [(B(30.7), "zip", .7), (B(31.0), "ding", .8)]
    ev += [(B(32) + .12 + .261 * k, "pop", .9) for k in range(6)]
    ev += [(B(36.3), "ding", .9), (B(36.3 + 1.0), "pop", .8), (B(36.3 + 2.0), "pop", .8), (B(36.3 + 4.2), "pop", .9), (B(36.3 + 5.7), "pop", .8)]
    return sorted(ev)
