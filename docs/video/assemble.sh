#!/usr/bin/env bash
# Assemble the final Naap demo video from the rendered scenes and YOUR live recording.
#
#   ./assemble.sh --demo ~/Movies/naap-demo.mov                     # picture + app audio + music
#   ./assemble.sh --demo demo.mov --voice narration.wav              # add your voice-over
#   ./assemble.sh --demo demo.mov --burn-captions                    # captions drawn into the picture
#   ./assemble.sh --slate                                            # rough cut with a placeholder demo
#
# Needs ffmpeg (brew install ffmpeg) and python3. Output: H.264 + AAC MP4, 1920x1080, 30 fps,
# loudness -14 LUFS (YouTube), plus a subtitle file shifted to match your demo's length.
set -euo pipefail
cd "$(dirname "$0")"

DEMO="" VOICE="" MUSIC="music/naap_ambient_bed.m4a" BURN=0 SLATE=0 OUT="naap_demo_final.mp4"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --demo) DEMO="$2"; shift 2 ;;
    --voice) VOICE="$2"; shift 2 ;;
    --no-music) MUSIC=""; shift ;;
    --burn-captions) BURN=1; shift ;;
    --slate) SLATE=1; OUT="naap_rough_cut.mp4"; shift ;;
    --out) OUT="$2"; shift 2 ;;
    *) echo "Unknown option: $1"; exit 2 ;;
  esac
done
[[ $SLATE -eq 1 || -n "$DEMO" ]] || { echo "Give --demo <your screen recording> (or --slate for a rough cut)."; exit 2; }

WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
ENC=(-c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -r 30 -profile:v high)
dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }

# 1) The demo segment, normalised to the scenes' exact encoding (fit, pad with paper colour).
if [[ $SLATE -eq 1 ]]; then
  cp scenes/slate.mp4 "$WORK/demo_v.mp4"
  DEMO_HAS_AUDIO=0
else
  ffmpeg -y -loglevel error -i "$DEMO" -map 0:v:0 -an \
    -vf "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0xf5f7f6,fps=30,setsar=1" \
    "${ENC[@]}" "$WORK/demo_v.mp4"
  if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$DEMO" | grep -q .; then
    ffmpeg -y -loglevel error -i "$DEMO" -map 0:a:0 -vn -ac 2 -ar 48000 -c:a pcm_s16le "$WORK/demo_a.wav"
    DEMO_HAS_AUDIO=1
  else
    DEMO_HAS_AUDIO=0
  fi
fi
DEMO_DUR="$(dur "$WORK/demo_v.mp4")"
DEMO_START=45

# 2) Picture: join the scene files and the demo with the concat demuxer (no re-encode).
{
  for s in hook problem intro; do echo "file '$PWD/scenes/$s.mp4'"; done
  echo "file '$WORK/demo_v.mp4'"
  for s in tech impact outro; do echo "file '$PWD/scenes/$s.mp4'"; done
} > "$WORK/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/list.txt" -c copy "$WORK/picture.mp4"
TOTAL="$(dur "$WORK/picture.mp4")"
python3 - "$TOTAL" <<'PY'
import sys
t = float(sys.argv[1])
print(f"Total length: {int(t // 60)}:{t % 60:04.1f}")
if t > 180:
    print("WARNING: longer than 3:00. Trim your demo recording to keep under the limit.")
PY

# 3) Sound: demo audio at its place, your voice-over, music ducked under both, then loudness.
INPUTS=(-f lavfi -t "$TOTAL" -i "anullsrc=r=48000:cl=stereo")
FILTER="[0:a]anull[base]"
MIX="[base]"
N=1
if [[ $DEMO_HAS_AUDIO -eq 1 ]]; then
  INPUTS+=(-i "$WORK/demo_a.wav")
  FILTER+=";[$N:a]adelay=$((DEMO_START*1000))|$((DEMO_START*1000)),apad[demo]"
  MIX+="[demo]"; N=$((N+1))
fi
if [[ -n "$VOICE" ]]; then
  INPUTS+=(-i "$VOICE")
  FILTER+=";[$N:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=10:release=200,apad[vo]"
  MIX+="[vo]"; N=$((N+1))
fi
COUNT=$(( $(grep -o "\[" <<< "$MIX" | wc -l) ))
FILTER+=";${MIX}amix=inputs=$COUNT:normalize=0:duration=first[speech]"
if [[ -n "$MUSIC" && -f "$MUSIC" ]]; then
  INPUTS+=(-i "$MUSIC")
  FILTER+=";[speech]asplit=2[sp1][sp2];[$N:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.22,afade=t=out:st=$(python3 -c "print(max(0, $TOTAL-3))"):d=3[mus]"
  FILTER+=";[mus][sp1]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[ducked]"
  FILTER+=";[sp2][ducked]amix=inputs=2:normalize=0:duration=first[pre]"
else
  FILTER+=";[speech]anull[pre]"
fi
FILTER+=";[pre]loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
ffmpeg -y -loglevel error "${INPUTS[@]}" -filter_complex "$FILTER" -map "[aout]" -t "$TOTAL" -c:a aac -b:a 192k -ar 48000 "$WORK/sound.m4a"

# 4) Captions shifted to your demo's real length.
SRT_OUT="${OUT%.mp4}.srt"
python3 - naap_captions.srt "$SRT_OUT" "$DEMO_DUR" <<'PY'
import re, sys
src, dst, demo = sys.argv[1], sys.argv[2], float(sys.argv[3])
shift_after, shift = 125.0, demo - 80.0   # cues after the demo slot move with it
def ts(s):
    h, m, rest = s.split(":"); sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000
def fmt(x):
    x = max(0, x); ms = int(round((x - int(x)) * 1000)); x = int(x)
    return f"{x // 3600:02d}:{x % 3600 // 60:02d}:{x % 60:02d},{ms:03d}"
out = []
for block in open(src, encoding="utf-8").read().strip().split("\n\n"):
    lines = block.split("\n")
    a, b = [ts(v.strip()) for v in lines[1].split("-->")]
    if a >= shift_after:
        a, b = a + shift, b + shift
    elif a >= 45 and b > 45 + demo:   # demo captions beyond a short demo are dropped
        continue
    out.append("\n".join([lines[0], f"{fmt(a)} --> {fmt(b)}", *lines[2:]]))
open(dst, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
PY

# 5) Mux (and optionally draw the captions into the picture).
if [[ $BURN -eq 1 ]]; then
  ffmpeg -y -loglevel error -i "$WORK/picture.mp4" -i "$WORK/sound.m4a" -map 0:v -map 1:a \
    -vf "subtitles=$SRT_OUT:fontsdir=src/fonts:force_style='FontName=Mukta,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=5,Shadow=0,MarginV=8'" \
    "${ENC[@]}" -c:a copy -movflags +faststart "$WORK/out.mp4"
else
  ffmpeg -y -loglevel error -i "$WORK/picture.mp4" -i "$WORK/sound.m4a" -map 0:v -map 1:a -c:v copy -c:a copy \
    -movflags +faststart "$WORK/out.mp4"
fi
mv "$WORK/out.mp4" "$OUT"
echo "Done: $OUT  (+ captions: $SRT_OUT)"
