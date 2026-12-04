# Old Bridge Township: Public Meeting Transcripts

Full transcripts of Old Bridge Township (NJ) public meetings, with each paragraph labelled by speaker:
the Township Council, the Planning Board and the Zoning Board of Adjustment, filed by board in `transcripts/`.
**Click any timestamp in a transcript to open the YouTube video at that exact moment**, so you can check any quote against the recording.

> **New here? Read [START HERE: a beginner's guide](START-HERE.md).** It covers finding a meeting, reading and searching transcripts, downloading them, and asking Claude, ChatGPT or Google NotebookLM about them, on free or paid accounts.
>
> **Got a link to the meetings notebook?** Read [Dig into Old Bridge: a guide to the meetings notebook](NOTEBOOK-GUIDE.md).

## How to research

- **Ask Claude.** Open this folder in Claude and ask a question in plain English, for example:
  - *"Every time Disbrow Road came up, at any board, with who said what"*
  - *"How did each council member vote on the Humana agreement?"*
  - *"Trace application 11-2025P from first hearing to decision"*

  Claude searches every board's transcripts and answers with quotes and timestamps. It says plainly when something isn't found. The rules it follows are in [CLAUDE.md](CLAUDE.md).
- **Planning and Zoning applications.** Each of these boards has an application index listing every application number mentioned and the moment it came up. The links are in the table below.
- **Search on GitHub.** Press `/` on this page, or use the search box, and choose "In this repository".
  To look within a single meeting, open it and use your browser's find (⌘F).
  Names are sometimes misheard; [config/aliases.md](config/aliases.md) lists known misspellings worth searching too.
- **Anywhere else.** Every transcript is a plain text file (Markdown). Download the repository as a zip (green **Code** button → **Download ZIP**) and open the files in any app.

## Accuracy

The transcripts were made automatically: speech recognition (Whisper), then speakers separated by voice.
Names come from remembered voices, the roll call, sworn testimony, and people introducing themselves.
**Treat them as a strong research draft, not an official record.** Check exact quotes, numbers and votes against the video before using them.
Official outcomes are in the township's minutes and resolutions on oldbridge.com.
Meetings marked *Draft* still have some speakers listed as "Speaker N".

## Meetings

<!-- meetings:start -->
77 meetings across 3 boards.

| Board | Meetings | From | To | Speakers named | |
|---|---|---|---|---|---|
| **Township Council** | 38 | 2025-01-07 | 2026-12-01 | 38 of 38 | [Meetings](transcripts/council/README.md) |
| **Planning Board** | 26 | 2025-01-23 | 2026-11-12 | 26 of 26 | [Meetings](transcripts/planning-board/README.md) · [Applications](transcripts/planning-board/applications.md) |
| **Zoning Board of Adjustment** | 13 | 2026-05-07 | 2026-12-03 | 13 of 13 | [Meetings](transcripts/zoning-board/README.md) · [Applications](transcripts/zoning-board/applications.md) |
<!-- meetings:end -->

## What's in this repository

| Folder | Contents |
|---|---|
| `transcripts/<board>/` | **The library.** One file per meeting, named by date, plus each board's meeting list and (Planning, Zoning) application index |
| `meetings/` | Working files for each meeting (speaker names, raw speech-recognition output) |
| `scripts/`, `*.sh`, `config/` | The tool that makes the transcripts. See [docs/how-the-tool-works.md](docs/how-the-tool-works.md); adding a board or date range: [docs/process.md](docs/process.md) |

## Public comment clips (vertical, captioned)

Short social-media clips of chosen public-comment speakers, made with `scripts/clip.py`.
Everything for a meeting lives in `meetings/<video name>/clips/`: `clips.json` (who, where each turn starts and ends, theme) and the finished files, numbered in speaking order.

| File | What it is |
|---|---|
| `NN - Name.mp4` | 1080×1920 clip: header ("Old Bridge Township Council" + date), square shot of the speaker, pop-up captions |
| `NN - Name - cover.jpg` | Cover image (header + close shot of the speaker). Also stored inside the MP4 as its thumbnail |

Steps for each speaker (`PY` is `.venv/bin/python -I`):

```bash
PY scripts/clip.py words  clips/clips.json 03   # text with rough timing -> work/03.words.json
# fix misheard names and places in work/03.words.json; mark other people's words "skip": true
PY scripts/clip.py render clips/clips.json 03   # times every word to the audio, builds the MP4
PY scripts/clip.py cover  clips/clips.json 03   # cover JPG (set "cover_t" to a moment the face is up)
```

Checks before sharing:
- Start each clip where the person starts talking. The town often mutes the mic between speakers, so check the sound level and cut any dead air.
- End after the whole exchange, not when the speaker stops: keep the clerk calling time, anyone talking over the speaker, and any back-and-forth, all with captions. Stop before the next speaker starts and trim trailing silence. These clips are an archive.
- The first frame shows the speaker (there's no fade-in from black), so phones and messaging apps show a real preview. The cover is built into the file for apps that use it.

Word timing uses a small speech model in `models/align/` (wav2vec2, about 95 MB) and `onnxruntime`. Pillow draws the text.
