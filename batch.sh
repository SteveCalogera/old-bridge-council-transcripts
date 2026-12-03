#!/bin/bash
# Transcribe every meeting in a YouTube playlist whose title matches a pattern.
#
#   ./batch.sh PLAYLIST_URL [TITLE_PATTERN]
#   e.g. ./batch.sh "https://www.youtube.com/playlist?list=PL3cAujRNr3XCQGqq77RjPdEtwBGgC_Ho5" "202[56]"
#
# Goes through the playlist in order (newest first for the township's channel),
# downloads only the audio, runs transcribe.sh, then deletes the audio.
# Meetings that already have a transcript are skipped, so it can be re-run safely.
# Progress: batch.log. Per-meeting output: logs/<title>.log.
set -uo pipefail
cd "$(dirname "$0")"

URL="${1:?give a playlist URL}"
PATTERN="${2:-.}"
command -v yt-dlp >/dev/null || { echo "yt-dlp is not installed (brew install yt-dlp)"; exit 1; }
mkdir -p downloads logs
log() { echo "$(date '+%Y-%m-%d %H:%M')  $*" | tee -a batch.log; }

LIST=$(yt-dlp --flat-playlist --print "%(id)s|%(title)s" "$URL" 2>/dev/null | grep -E "\|.*($PATTERN)")
TOTAL=$(printf "%s\n" "$LIST" | grep -c .)
log "batch start: $TOTAL matching meetings"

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
  if ./transcribe.sh "$FILE" --title "$TITLE" >> "logs/$SAFE.log" 2>&1 < /dev/null; then
    DONE=$((DONE + 1))
    UNNAMED=$(grep -o "still unnamed: .*" "logs/$SAFE.log" | tail -1)
    log "[$N/$TOTAL] done: $TITLE ${UNNAMED:+($UNNAMED)}"
    rm -f "$FILE"
  else
    FAILED=$((FAILED + 1)); log "[$N/$TOTAL] TRANSCRIBE FAILED: $TITLE (see logs/$SAFE.log)"
  fi
done <<< "$LIST"

log "batch finished: $DONE transcribed, $SKIPPED already done, $FAILED failed"
[ "$FAILED" -eq 0 ]
