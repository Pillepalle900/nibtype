#!/usr/bin/env bash
# NibType-Werbevideo komplett neu bauen (1080x1920, 60 fps, ~29,5 s).
#   ./build.sh                       -> out/NibType_Werbung.mp4
#   VOICE=en-US-AndrewMultilingualNeural ./build.sh
# Voraussetzungen: ffmpeg, python3, pip install numpy skia-python scikit-image librosa edge-tts
set -euo pipefail
cd "$(dirname "$0")"
VOICE="${VOICE:-en-US-EmmaMultilingualNeural}"
OUT="${OUT:-out/NibType_Werbung.mp4}"
MUSIC="assets/addiction_slowed.mp3"          # eigene Musik hier ablegen (87,59 BPM, Drop bei 5,526 s)
mkdir -p build out
[ -f "$MUSIC" ] || { echo "Musik fehlt: $MUSIC (aus Urheberrechtsgruenden nicht im Repo)"; exit 1; }

python3 glyphs.py                              # Vektor-Handschrift (Skelett-Vektorisierung)
python3 tts.py "$VOICE"                        # Voiceover (Edge-TTS, kostenlos, ohne Key)
python3 render.py build/video_silent.mp4       # 60-fps-Frames (Skia, 4 Prozesse)
python3 audio.py "build/voice/$VOICE" build/mix.wav "$MUSIC"
ffmpeg -v error -y -i build/video_silent.mp4 -i build/mix.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
echo "fertig: $OUT"
