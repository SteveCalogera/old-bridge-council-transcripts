#!/bin/bash
# Transcribe one board's meetings for a time frame, straight from the township's YouTube playlist.
#
#   ./batch.sh BOARD FROM TO
#   e.g. ./batch.sh zoning-board 2025 2026      ./batch.sh council 2026-11 now
#
# BOARD is a key in config/boards.json (council, planning-board, zoning-board, library-board).
# FROM/TO: 2025, 2025-03, 2025-03-15 or now. The meeting date is the date in its YouTube title.
# Downloads only the audio, runs transcribe.sh, then deletes the audio.
# Meetings that already have a transcript are skipped, so it can be re-run safely.
# Progress: batch.log. Per-meeting output: logs/<title>.log.
set -uo pipefail
cd "$(dirname "$0")"

BOARD="${1:?give a board, e.g. zoning-board (see config/boards.json)}"
FROM="${2:?give a start date, e.g. 2025}"
TO="${3:-now}"
command -v yt-dlp >/dev/null || { echo "yt-dlp is not installed (brew install yt-dlp)"; exit 1; }
mkdir -p downloads logs
log() { echo "$(date '+%Y-%m-%d %H:%M')  $*" | tee -a batch.log; }

LIST=$(.venv/bin/python -I scripts/select_meetings.py "$BOARD" "$FROM" "$TO") || { log "could not list $BOARD meetings"; exit 1; }
TOTAL=$(printf "%s\n" "$LIST" | grep -c .)
log "batch start: $BOARD $FROM to $TO, $TOTAL meetings"

N=0; DONE=0; SKIPPED=0; FAILED=0
while IFS='|' read -r ID TITLE; do
  [ -n "$ID" ] || continue
  N=$((N + 1))
  SAFE=$(printf "%s" "$TITLE" | tr '/:' '--')
  if [ -s "meetings/$SAFE/$SAFE - Transcript.md" ]; then
    SKIPPED=$((SKIPPED + 1)); log "[$N/$TOTAL] already done: $TITLE"; continue
  fi
  log "[$N/$TOTAL] downloading audio: $TITLE"
  rm -f downloads/"$SAFE".*
  # Retry with growing waits, so a dropped Wi-Fi connection doesn't fail the rest of the batch.
  OK=""
  for WAIT in 0 60 300 900; do
    sleep "$WAIT"
    if yt-dlp -q --no-warnings --no-playlist -f "bestaudio[ext=m4a]/bestaudio" \
          -o "downloads/$SAFE.%(ext)s" "https://www.youtube.com/watch?v=$ID" >> "logs/$SAFE.log" 2>&1; then
      OK=1; break
    fi
    log "[$N/$TOTAL] download problem, will retry: $TITLE"
  done
  if [ -z "$OK" ]; then
    FAILED=$((FAILED + 1)); log "[$N/$TOTAL] DOWNLOAD FAILED: $TITLE (see logs/$SAFE.log)"; continue
  fi
  FILE=$(ls downloads/"$SAFE".* 2>/dev/null | head -1)
  log "[$N/$TOTAL] transcribing: $TITLE"
  if ./transcribe.sh "$FILE" --title "$TITLE" --board "$BOARD" >> "logs/$SAFE.log" 2>&1 < /dev/null; then
    DONE=$((DONE + 1))
    UNNAMED=$(grep -o "still unnamed: .*" "logs/$SAFE.log" | tail -1)
    log "[$N/$TOTAL] done: $TITLE ${UNNAMED:+($UNNAMED)}"
    rm -f "$FILE"
  else
    FAILED=$((FAILED + 1)); log "[$N/$TOTAL] TRANSCRIBE FAILED: $TITLE (see logs/$SAFE.log)"
  fi
done <<< "$LIST"

log "batch finished ($BOARD): $DONE transcribed, $SKIPPED already done, $FAILED failed"
[ "$FAILED" -eq 0 ]
