# NibType – Werbevideo (9:16, 60 fps, ~29,5 s)

Komplett kostenlos erzeugt: Python + Skia (Vektor-Rendering), ffmpeg, Edge-TTS (Stimme), numpy (SFX/Mix).
Keine API-Keys, keine proprietaeren Tools.

| Datei | Zweck |
|---|---|
| `timeline.py` | Beat-Raster (87,59 BPM, Drop = Beat 5 = 3,425 s), Szenen, Sprecher-Cues, SFX-Ereignisse |
| `glyphs.py` | Handschrift-Strokes: Schrift rastern → Skelett → Pfade (wie der Scanner der App) |
| `render.py` | Alle Szenen: Tippen mit iOS-Tastatur → Handschrift-Morphing, iPad-Vorlage + Scan, Export, schrittweises Radieren, Abspann |
| `tts.py` | Voiceover-Segmente (Standard: `en-US-EmmaMultilingualNeural`, spricht natuerliches Deutsch) |
| `audio.py` | Mix: Stimme (EQ/Kompressor/Raum), Musik mit Sidechain-Ducking, synthetische UI-SFX, -14 LUFS |
| `voice_lab.py` | Hilfsmittel zum Vergleich von Stimmen |
| `build.sh` | Alles in einem Rutsch |

## Stimme wechseln
```bash
VOICE=en-US-AndrewMultilingualNeural ./build.sh     # maennlich
VOICE=en-US-AvaMultilingualNeural ./build.sh
```
Der Text steht in `timeline.py` (`VOICE_CUES`); `tts.py` meldet, wenn ein Satz nicht ins Zeitfenster passt.

## Musik
`assets/addiction_slowed.mp3` ist aus Urheberrechtsgruenden **nicht** im Repo. Lege deine eigene Datei dorthin.
Der Schnitt erwartet 87,59 BPM mit dem Drop bei 5,526 s in der Datei (`MUSIC_OFFSET` in `timeline.py`).

## Hinweise
* Die gezeigte Handschrift ist die OFL-Schrift *Caveat*, per Skelett-Vektorisierung in echte Monoline-Striche
  umgewandelt – als Stand-in fuer „deine Handschrift“. Der Scan-Ablauf im Video zeigt die echten Zwischenschritte
  (Foto → Skelett → Vektor) eines Zeichens.
* Das Notizbuch-Mockup ist generisch gehalten (kein fremdes Logo). Im Abspann: „Inoffizielles Tool – keine Verbindung zu GoodNotes“.
