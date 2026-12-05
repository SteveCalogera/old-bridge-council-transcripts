# Old Bridge Township: Public Meetings Library

Old Bridge Township (NJ) public meetings in one place, filed by board in `boards/`:
- **Transcripts** of the Township Council, Planning Board and Zoning Board of Adjustment meetings, each paragraph labelled by speaker.
- **The township's official records** (minutes, and in time agendas and Summaries of Action), converted to searchable text, beside the transcript of the same meeting.

**Click any timestamp in a transcript to open the YouTube video at that exact moment**, so you can check any quote against the recording.

> **New here? Read [START HERE: a beginner's guide](START-HERE.md).** It covers finding a meeting, reading and searching transcripts, downloading them, and asking Claude, ChatGPT or Google NotebookLM about them, on free or paid accounts.
>
> **Got a link to the meetings notebook?** Read [Dig into Old Bridge: a guide to the meetings notebook](NOTEBOOK-GUIDE.md).

## How to research

- **Ask Claude.** Open this folder in Claude and ask a question in plain English, for example:
  - *"Every time Disbrow Road came up, at any board, with who said what"*
  - *"How did each council member vote on the Humana agreement?"*
  - *"Trace application 11-2025P from first hearing to decision"*

  Claude searches every board's transcripts and official records and answers with quotes, timestamps and page links. It says plainly when something isn't found. The rules it follows are in [CLAUDE.md](CLAUDE.md).
- **Each board's page** (links in the table below) lists every meeting with its transcript, minutes and video side by side. A blank cell means that record isn't available.
- **Council votes.** [boards/council/votes.md](boards/council/votes.md) lists every roll-call vote recorded in the minutes, with split votes in bold and a link to the page.
- **Planning and Zoning applications.** Each of these boards has an application index listing every application number mentioned and the moment it came up.
- **Land and property.** [land/](land/README.md) ties every Old Bridge lot (block and lot) to its building permits, its Planning and Zoning applications, the redevelopment plans and PILOT agreements that name it, and its tax-list values and sales from 2016 to 2025.
- **Search on GitHub.** Press `/` on this page, or use the search box, and choose "In this repository".
  To look within a single meeting, open it and use your browser's find (⌘F).
  Names are sometimes misheard; [config/aliases.md](config/aliases.md) lists known misspellings worth searching too.
- **Anywhere else.** Every transcript and record is a plain text file (Markdown). Download the repository as a zip (green **Code** button → **Download ZIP**) and open the files in any app.

## Accuracy

The transcripts were made automatically: speech recognition (Whisper), then speakers separated by voice.
Names come from remembered voices, the roll call, sworn testimony, and people introducing themselves.
**Treat them as a strong research draft, not an official record.** Check exact quotes, numbers and votes against the video before using them.
Official outcomes are in the township's minutes, resolutions and Summaries of Action. The library's copies are converted to text, mostly from scans read by text recognition, so names and numbers can be misread: every page heading links to that page of the township's PDF to check against.

## Meetings

<!-- meetings:start -->
899 meetings across 11 boards.

| Board | Meetings | From | To | Transcripts | Minutes | Other records | |
|---|---|---|---|---|---|---|---|
| **Township Council** | 139 | 2020-01-01 | 2026-12-01 | 38 | 133 | 142 | [Open](boards/council/README.md) · [Votes](boards/council/votes.md) |
| **Planning Board** | 146 | 2016-01-05 | 2026-12-10 | 26 | 72 | 275 | [Open](boards/planning-board/README.md) · [Applications](boards/planning-board/applications.md) |
| **Zoning Board of Adjustment** | 219 | 2016-01-07 | 2026-12-03 | 13 | 97 | 389 | [Open](boards/zoning-board/README.md) · [Applications](boards/zoning-board/applications.md) |
| **Library Board** | 137 | 2015-02-10 | 2026-12-09 | 0 | 128 | 126 | [Open](boards/library-board/README.md) |
| **Environmental Commission** | 70 | 2016-01-06 | 2026-12-02 | 0 | 51 | 61 | [Open](boards/environmental-commission/README.md) |
| **Ethics Board** | 15 | 2022-08-04 | 2026-04-09 | 0 | 5 | 11 | [Open](boards/ethics-board/README.md) |
| **Human Relations Council** | 3 | 2021-01-20 | 2021-03-10 | 0 | 2 | 3 | [Open](boards/human-relations-council/README.md) |
| **Open Space Committee** | 15 | 2023-04-05 | 2026-12-02 | 0 | 7 | 15 | [Open](boards/open-space-committee/README.md) |
| **Recreation Advisory Board** | 7 | 2016-01-28 | 2017-11-29 | 0 | 7 | 0 | [Open](boards/recreation-advisory-board/README.md) |
| **Redevelopment Agency** | 112 | 2016-02-03 | 2026-10-22 | 0 | 110 | 104 | [Open](boards/redevelopment-agency/README.md) |
| **Shade Tree Commission** | 36 | 2015-12-16 | 2026-01-28 | 0 | 29 | 17 | [Open](boards/shade-tree-commission/README.md) |
<!-- meetings:end -->

## What's in this repository

| Folder | Contents |
|---|---|
| `boards/<board>/` | **The library.** A folder per year; every record of a meeting side by side (`2026-06-23 Council Meeting - Transcript.md`, `… - Minutes.md`). Plus each board's meeting list, the Council's vote table, and the Planning and Zoning application indexes |
| `land/` | Lots, building permits, board applications by lot, redevelopment and PILOT instruments, and tax-list history (CSV files you can open in Excel). Owners' mailing addresses and private applicants' names are left out |
| `civic-web/` | **Old Bridge firms and projects:** a browsable site ([open it](https://stevecalogera.github.io/old-bridge-public-meetings/civic-web/site/)) (one page per firm and per project, every line linked to its source) and the tables behind it: professional appointments and contracts 2016–2026, payments in the bill lists, campaign gifts tied to firms (individuals' names left off), and the bid portal. See [civic-web/README.md](civic-web/README.md) |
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
