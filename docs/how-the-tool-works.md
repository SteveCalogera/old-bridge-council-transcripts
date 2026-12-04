# How the transcription tool works

Turns a public meeting video (Council, Planning Board, Zoning Board, ...) into a transcript with a timestamp and a speaker name on every paragraph.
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
./batch.sh zoning-board 2025 2026        # board key from config/boards.json, then from/to dates
./batch.sh council 2026-11 now
```

`scripts/select_meetings.py` lists the board's YouTube playlist (from `config/boards.json`) and picks the meetings whose title date falls in the range; add `--plan` to see the list and hours first.
The batch downloads only the audio, transcribes it with that board's speech hints (`config/prompts/<board>.txt`), then deletes the audio.
Meetings that already have a transcript are skipped, and dropped downloads are retried. Progress goes to `batch.log`.
The whole process, including naming and publishing, is in [process.md](process.md).

## Updating the research library

```bash
.venv/bin/python scripts/publish.py
```

Rebuilds the transcripts in `boards/<board>/<year>/` (one dated file per meeting, timestamps linked to YouTube, next to the meeting's minutes and other official records from `scripts/records.py`), each board's meeting list,
the Planning and Zoning application indexes (`applications.md`, built from application numbers mentioned in the transcripts), and the board overview in `README.md`.
Run it after any new meeting or name change, then commit and push.
