#!/bin/sh
# Rebuild "The Emu War" from scratch: sh episodes/emu-war/build.sh (from any folder). Needs the lemo-opuscar library (LIB, default ../lemo-opuscar beside this repo; pinned commit in LIBRARY.md) with its core + voice tiers, and ffmpeg 7+.
# The voice comes from one Gemini TTS request (key: GEMINI_API_KEY or C:/Thornbyte/katha-reels/.env), cached in voices/.cache/.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$(cd "$HERE/../../../lemo-opuscar" 2>/dev/null && pwd)}; export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder"; exit 1; }
[ -d /c/Thornbyte/tools/ffmpeg-9.1-essentials_build/bin ] && PATH="/c/Thornbyte/tools/ffmpeg-9.1-essentials_build/bin:$PATH"
cd "$LIB"; PY=.venv/bin/python; [ -x "$PY" ] || PY=.venv/Scripts/python.exe; SZ=1080x1920
$PY "$HERE/tools/fonts.py"                                                      # 0. fonts (OFL)
$PY "$HERE/tools/prep.py"                                                       # 1. archive scans → textures
$PY "$HERE/tools/tts_gemini.py" "$HERE/lines.json" "$HERE/voices"               # 2. one narrator, one request (cached)
$PY "$HERE/tools/split.py"                                                      # 3. cut the take into lines at real pauses, word timings
$PY "$HERE/tools/asr_hi.py" "$HERE/lines.json" "$HERE/voices" --threshold .68 || true   # 4. Whisper check (Whisper spells एमू as इमु)
$PY "$HERE/tools/plan.py"                                                       # 5. voice → timeline (timing.js, timeline.json, cues.json)
node core/render/events.mjs "$HERE" --size $SZ                                  # 6. page events → events.json
node core/render/readcheck.mjs "$HERE" --size $SZ                               # 7. every text on screen long enough to read
$PY "$HERE/mix.py"                                                              # 8. score + foley + beds + voice → out/mix.wav
$PY -c "import json;c=json.load(open('$HERE/cues.json',encoding='utf-8'));json.dump(c,open('$HERE/out/cues_srt.json','w',encoding='utf-8'),ensure_ascii=False)"
$PY core/render/srt.py "$HERE/out/cues_srt.json" "$HERE/subtitles_hinglish.srt"  # 9. subtitles (burned in; this file is for the platforms)
node core/render/video.mjs "$HERE" --fps 60 --workers 2 --size $SZ --out "$HERE/out/video.mp4"   # 10. picture
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/emu-war.mp4" 60 1          # 11. mux, −14 LUFS, light grain
node core/render/still.mjs "$HERE" 106.2 --size $SZ --q nosubs=1 --prefix poster_ --out "$HERE/out" && cp "$HERE/out/poster_106.2.jpg" "$HERE/poster.jpg"
# Posting format v1 (../../POSTING.md): the Instagram file has no burned-in subtitles, so Meta AI voice translation can be switched on
node core/render/video.mjs "$HERE" --fps 60 --workers 2 --size $SZ --q nosubs=1 --out "$HERE/out/video_nosubs.mp4"
sh core/render/mux.sh "$HERE/out/video_nosubs.mp4" "$HERE/out/mix.wav" "$HERE/emu-war_nosubs.mp4" 60 1
