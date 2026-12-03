#!/bin/bash
# Transcribe a council meeting video with speaker names.
#
#   ./transcribe.sh "/path/to/meeting.mp4" [--title "Old Bridge Council, Jan 5 2027"] [--board council]
#       Full run. Output goes to meetings/<video name>/. --board (a key in config/boards.json)
#       picks that board's speech-recognition hints and files the meeting under that board.
#   ./transcribe.sh --rename "meetings/<video name>"
#       Rebuild the transcript after you edit that folder's names.json.
#   ./transcribe.sh --learn "meetings/<video name>"
#       Remember the named officials' voices so future meetings label them automatically.
#
# Re-running a full run resumes: finished steps are skipped.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd)
PY=("$ROOT/.venv/bin/python" -I)
MEET=("${PY[@]}" "$ROOT/scripts/meeting.py")

die() { echo "Error: $*" >&2; exit 1; }
step() { printf "\n==> %s\n" "$*"; }

[ -x .venv/bin/python ] && command -v whisper-cli >/dev/null && command -v ffmpeg >/dev/null \
  && [ -s models/ggml-large-v3-turbo.bin ] && [ -s models/diarization/nemo_en_titanet_large.onnx ] \
  || die "setup is incomplete. Run ./install.sh first."

case "${1:-}" in
  ""|-h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  --rename)
    [ -d "${2:-}" ] || die "give the meeting folder, e.g. --rename \"meetings/My Meeting\""
    "${MEET[@]}" name "$2" >/dev/null
    "${MEET[@]}" render "$2"
    exit 0 ;;
  --learn)
    [ -f "${2:-}/names.json" ] || die "give a meeting folder that has a names.json"
    "${MEET[@]}" learn "$2"
    exit 0 ;;
esac

VIDEO="$1"; shift
[ -f "$VIDEO" ] || die "video not found: $VIDEO"
TITLE=""; BOARD=""
while [ $# -gt 0 ]; do
  case "$1" in
    --title) TITLE="${2:-}"; shift 2 ;;
    --board) BOARD="${2:-}"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done

NAME=$(basename "${VIDEO%.*}")
OUT="meetings/$NAME"
W="$OUT/work"
mkdir -p "$W"
"${PY[@]}" -c 'import json,sys; json.dump({"title": sys.argv[1] or sys.argv[2], "source": sys.argv[3], "board": sys.argv[5]}, open(sys.argv[4], "w"), indent=1)' \
  "$TITLE" "$NAME" "$(basename "$VIDEO")" "$W/meta.json" "$BOARD"
START=$(date +%s)

step "Extracting audio"
if [ -s "$W/audio.wav" ]; then echo "already done"; else
  ffmpeg -nostdin -loglevel error -y -i "$VIDEO" -vn -ac 1 -ar 16000 -c:a pcm_s16le "$W/audio.wav.part.wav"
  mv "$W/audio.wav.part.wav" "$W/audio.wav"
fi
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$W/audio.wav" | cut -d. -f1)
printf "%d h %02d min of audio\n" $((DUR / 3600)) $((DUR % 3600 / 60))

step "Transcribing and detecting speakers (in parallel; roughly 10-15 min per hour of video)"
PROMPT_FILE="config/prompts/${BOARD:-council}.txt"
[ -s "$PROMPT_FILE" ] || PROMPT_FILE=config/whisper-prompt.txt
PROMPT=$(cat "$PROMPT_FILE" 2>/dev/null || echo "Township public meeting.")
WPID=""; DPID=""
if [ -s "$W/whisper.srt" ]; then echo "transcript already done"; else
  whisper-cli -m models/ggml-large-v3-turbo.bin -f "$W/audio.wav" -l en -t 8 -mc 0 \
    --prompt "$PROMPT" -osrt -otxt -of "$W/whisper.part" > "$W/whisper.log" 2>&1 &
  WPID=$!
fi
if [ -s "$W/segments.json" ]; then echo "speaker detection already done"; else
  "${PY[@]}" scripts/diarize.py "$W/audio.wav" "$W/segments.part.json" 0.6 > "$W/diarize.log" 2>&1 &
  DPID=$!
fi
while [ -n "$WPID$DPID" ]; do
  sleep 30
  if [ -n "$WPID" ]; then
    WP=$(grep -o "progress = *[0-9]*%" "$W/whisper.log" 2>/dev/null | tail -1 | grep -o "[0-9]*%" || true)
    WP=${WP:-starting}
  else WP=done; fi
  if [ -n "$DPID" ]; then
    DP=$(grep -o "^progress [0-9]*%" "$W/diarize.log" 2>/dev/null | tail -1 | grep -o "[0-9]*%" || true)
    DP=${DP:-starting}
  else DP=done; fi
  printf "  %s  transcript: %-9s speakers: %s\n" "$(date +%H:%M)" "$WP" "$DP"
  if [ -n "$WPID" ] && ! kill -0 "$WPID" 2>/dev/null; then
    wait "$WPID" || die "transcription failed; see $W/whisper.log"
    mv "$W/whisper.part.srt" "$W/whisper.srt"; mv "$W/whisper.part.txt" "$W/whisper.txt"; WPID=""
  fi
  if [ -n "$DPID" ] && ! kill -0 "$DPID" 2>/dev/null; then
    wait "$DPID" || die "speaker detection failed; see $W/diarize.log"
    mv "$W/segments.part.json" "$W/segments.json"; DPID=""
  fi
done

step "Fingerprinting voices"
if [ -s "$W/emb.npz" ]; then echo "already done"; else
  "${PY[@]}" scripts/embed.py "$W/audio.wav" "$W/segments.json" "$W/emb.part.npz"
  mv "$W/emb.part.npz" "$W/emb.npz"
fi

step "Grouping voices into speakers"
"${MEET[@]}" cluster "$OUT"

step "Naming speakers"
"${MEET[@]}" name "$OUT"

step "Writing transcript"
"${MEET[@]}" render "$OUT"

# The extracted audio (~100 MB per hour) is only needed by the steps above.
rm -f "$W/audio.wav"

ELAPSED=$(( $(date +%s) - START ))
cat <<EOF

Done in $((ELAPSED / 60)) min. Folder: $OUT
  Transcript:   $OUT/$NAME - Transcript.md
  Name helper:  $OUT/speakers-to-name.md

Next: fill in any blank names in $OUT/names.json (the helper shows what each
speaker said and who spoke just before), then run:
  ./transcribe.sh --rename "$OUT"
  ./transcribe.sh --learn "$OUT"     # so their voices are recognized next time
EOF
