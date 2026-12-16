"""Gemeinsame Zeitleiste: Beat-Raster, Szenen und Sprecher-Cues.

Musik: 'addiction (Slowed)' hat 87,59 BPM (0,685 s je Beat). Der Drop liegt in der
Datei bei 5,526 s. Das Video beginnt bei Datei-Zeit MUSIC_OFFSET, damit der Drop
exakt auf Beat 5 (3,425 s) faellt.
"""
BPM = 87.59
BEAT = 60.0 / BPM
FPS = 60
W, H = 1080, 1920
MUSIC_OFFSET = 5.526 - 5 * BEAT          # = 2.101 s
N_BEATS = 43
DUR = N_BEATS * BEAT                     # 29.45 s


def B(n):
    return n * BEAT


# Szenen (in Beats)
S_HOOK = (0, 5)
S_TYPE = (5, 15)
S_TPL = (15, 25)
S_GN = (25, 33)
S_CTA = (33, 43)

# Sprecher-Cues: (Startzeit s, max. Dauer s, Text, rate)
VOICE_CUES = [
    (0.30, 3.15, "Tippen – und es sieht aus, wie deine Handschrift.", "+4%"),
    (3.50, 1.65, "Das ist NibType.", "+0%"),
    (5.35, 3.30, "Du tippst – und deine Schrift entsteht, live.", "+0%"),
    (10.45, 6.30, "Einmal die Vorlage ausfüllen – Pro-Tipp: direkt am iPad – und der Browser macht daraus Vektoren.", "+6%"),
    (17.25, 5.00, "Dann ab nach Goodnotes – echte Striche, die du sogar radieren kannst.", "+4%"),
    (22.80, 6.40, "Hundert Prozent kostenlos, Open Source und lokal im Browser. Noch in Arbeit – probier's aus!", "+4%"),
]

# ---------------------------------------------------------------------------
# Szenen-interne Zeitpunkte (Sekunden), von Renderer UND Audio benutzt
# ---------------------------------------------------------------------------
LINES = ["Hallo Welt!", "Das ist meine", "Handschrift."]
T_KB_IN = B(6.0)
T_TYPE0 = B(6.45)
KEY_DT = 0.105
LINE_PAUSE = 0.28


def typing_schedule():
    """[(t, zeile, index, zeichen)] – Zeitpunkt jedes getippten Zeichens."""
    out, t = [], T_TYPE0
    for li, line in enumerate(LINES):
        if li:
            t += LINE_PAUSE
        for ci, ch in enumerate(line):
            out.append((t, li, ci, ch))
            t += KEY_DT
    return out


TYPED = typing_schedule()
T_TYPE_END = TYPED[-1][0]
T_KB_OUT = T_TYPE_END + 0.50
T_GRID_TAP = T_KB_OUT + 0.65            # Tipp auf "Kariert"

S2 = B(15)
T_IPAD_IN = S2 + 0.05
FILL0 = S2 + 0.80
ROW_DT = 0.255
T_FILL_END = FILL0 + 10 * ROW_DT
T_PROTIP = S2 + 1.85
T_BRACKET = T_FILL_END + 0.20
T_SHRINK = T_BRACKET + 0.55
T_SCAN0 = T_SHRINK + 0.35
T_SCAN1 = T_SCAN0 + 1.85
T_SCAN_DONE = T_SCAN1 + 0.10

S3 = B(25)
T_EXPORT_TAP = S3 + 0.55
T_SHEET_IN = S3 + 0.65
T_PROG0 = S3 + 0.95
T_PROG1 = S3 + 1.75
T_NB = S3 + 2.30
T_ERASE0 = T_NB + 0.85
S4 = B(33)
T_CARDS = [B(34), B(36), B(37), B(38)]   # Free/OS, Client-Side, Pro-Tipp, WIP
T_URL1 = B(39)
T_URL2 = B(40.5)


def sfx_events():
    """[(Zeit s, Name, Gain)] – synchron zu den Bildereignissen."""
    ev = [(B(5) - 0.02, "boom", 1.0), (B(5), "whoosh_up", 0.0)]
    ev += [(B(4) - 0.9, "riser", 0.8)]
    ev += [(B(15) - 0.15, "whoosh", 0.8), (B(25) - 0.15, "whoosh", 0.8), (B(32.6), "whoosh", 0.9)]
    ev += [(B(5.25), "pop", 0.5)]
    ev += [(t, "key", 0.55) for (t, li, ci, ch) in TYPED]
    ev += [(T_KB_IN, "slide", 0.5), (T_KB_OUT, "slide", 0.4), (T_GRID_TAP, "tap", 0.7)]
    ev += [(T_IPAD_IN, "pop", 0.5), (T_PROTIP, "pop", 0.8), (T_BRACKET, "lock", 0.7)]
    ev += [(FILL0 + r * ROW_DT, "scribble", 0.35) for r in range(10)]
    ev += [(T_SCAN0, "scan", 0.7), (T_SCAN_DONE, "ding", 0.9)]
    ev += [(T_EXPORT_TAP, "tap", 0.8), (T_SHEET_IN, "slide", 0.5), (T_PROG0, "zip", 0.6),
           (T_PROG1, "ding", 0.8), (T_NB, "whoosh", 0.6)]
    ev += [(T_ERASE0 + 0.1, "erase", 0.8), (T_ERASE0 + 1.05, "erase", 0.8)]
    ev += [(t, "pop", 0.9) for t in T_CARDS] + [(T_URL1, "pop", 1.0), (T_URL2, "pop", 0.8)]
    return sorted(ev)
