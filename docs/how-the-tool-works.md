# How the transcription tool works

Turns a council meeting video into a transcript with a timestamp and a speaker name on every paragraph.
Everything runs on this Mac: no uploads and no per-minute cost.

## One-time setup

```bash
./install.sh
```

This installs ffmpeg and whisper.cpp with Homebrew, sets up a Python environment, and downloads the speech and voice models (about 1.7 GB).
It's safe to run again.

## Transcribe a meeting

```bash
./transcribe.sh "/path/to/meeting video.mp4" --title "Old Bridge Township Council Meeting, January 5, 2027"
```

A 3-hour meeting takes about 25 minutes. Results go in `meetings/<video name>/`:

| File | What it is |
|---|---|
| `<video name> - Transcript.md` | The transcript, with a speaker list and notes on accuracy at the top |
| `speakers-to-name.md` | Help for naming anyone the script couldn't: what each speaker said and who spoke just before |
| `names.json` | Speaker number → name. Edit this to fix or fill in names |
| `work/` | Intermediate files (raw Whisper output, voice data) |

If a run is interrupted, run the same command again and it picks up where it stopped.

## How speakers get named

1. **Remembered voices.** Council members and township staff from earlier meetings are recognized by voice.
   Right now that's the 15 officials from the December 1, 2026 meeting.
2. **"My name is…"** Public commenters who say this are named automatically, as `Name (public comment)`.
3. **Everyone else** shows as `Speaker N`. Open `speakers-to-name.md`, put names in `names.json`, then run:

```bash
./transcribe.sh --rename "meetings/<video name>"
```

Several speaker numbers can share one name, because one voice is sometimes split in two.
Use `Unidentified` for crosstalk you can't place.

After the names look right, teach the script the officials' voices for next time:

```bash
./transcribe.sh --learn "meetings/<video name>"
```

Public commenters, `(honoree)` and `(guest)` entries, and anyone with under 10 seconds of speech are not remembered.
The more meetings you add with `--learn`, the more reliably regular speakers are recognized, for example after a new council member joins.

## Settings (`config/`)

- `whisper-prompt.txt`: names and terms that help Whisper spell things right. Update it when the council changes.
- `corrections.json`: spelling fixes applied to the transcript (a pattern and its replacement). Add one when a name keeps coming out wrong.
- `voices.json`: remembered voices, written by `--learn`.

## Limits

- Whisper mishears some words, especially names and crosstalk. Check quotes against the video.
- One-word replies in roll-call votes are often too short to identify by voice. They appear inside the clerk's lines, right after each member's name.
- Speaker labels are a strong draft, not an official record.

## Many meetings at once

```bash
./batch.sh "https://www.youtube.com/playlist?list=PL3cAujRNr3XCQGqq77RjPdEtwBGgC_Ho5" "202[56]"
```

Downloads only the audio of each matching playlist video, transcribes it, then deletes the audio.
Meetings that already have a transcript are skipped. Progress goes to `batch.log`.

## Updating the research library

```bash
.venv/bin/python scripts/publish.py
```

Rebuilds `transcripts/` (one dated file per meeting, timestamps linked to YouTube) and the meeting table in `README.md`.
Run it after any new meeting or name change, then commit and push.
