# Process: any board + time frame → transcribed, named, published

Steve says a board and a time frame ("do the Zoning Board for 2025", "add the Library Board", "catch up all boards"). Claude runs everything and reports back in plain language; Steve never runs commands. Work from the project root, and read `CLAUDE.md` and `docs/naming-guide.md` first.

## 1. Board

- Look the board up in `config/boards.json`. Steve's wording maps to its keys: "zoning" is `zoning-board`, "council" is `council`, and so on.
- **New board:**
  1. List the township channel's playlists: `yt-dlp --flat-playlist --print "%(id)s|%(title)s" "https://www.youtube.com/channel/UCW9229bJpOSZ6Fl6yWZSQbA/playlists"`.
  2. Find its member list on oldbridge.com.
  3. Add an entry to `config/boards.json` and a prompt in `config/prompts/<key>.txt`. The prompt is one paragraph: the board's full name, its members' names, and its usual terms.
  4. Show Steve what you found in two or three lines before continuing.
- A board that isn't on YouTube needs a different video source. Tell Steve, and don't improvise a scraper.

## 2. Meetings and plan

- Run `.venv/bin/python -I scripts/select_meetings.py <board> <from> <to> --plan`.
  - Dates can be `2025`, `2025-03`, `2025-03-15` or `now`.
  - For "catch up", use the day after the newest meeting already in `boards/<folder>/` (see its README), through `now`.
- Meetings already transcribed are skipped automatically later.
- Tell Steve:
  - how many meetings and hours of video;
  - when it will finish: about 10 minutes of processing per hour of video;
  - any meetings not ready on YouTube yet;
  - obvious gaps in the dates.
- Go ahead without waiting for a reply. Downloading the township's own public meeting audio for this library is approved.
- If the Mac is on battery (`pmset -g batt`), tell him to plug it in and keep the lid open.

## 3. Transcribe

- Run in the background: `caffeinate -i ./batch.sh <board> <from> <to>`. Run one board after another (chain them with `&&`), never two batches at once.
- The batch:
  - downloads audio only;
  - retries if the internet drops;
  - resumes if it is stopped;
  - logs to `batch.log`;
  - deletes the audio afterwards.
- Wait for the completion notice; don't poll. Then:
  1. Read `batch.log`.
  2. Rerun the same command for any meeting marked FAILED.
  3. If the same meeting fails twice, read `logs/<title>.log`.
  4. If YouTube asks to prove you're not a bot, stop and tell Steve. Never try to get around it.

## 4. Name speakers

- Voice memory has already named the people it knows. For the rest:
  1. Spread the meetings across about 4 helper agents (Sonnet, run in parallel), about 30–40 unnamed speakers each.
  2. Point each helper at `docs/naming-guide.md` and its meeting folders. Tell it to touch only those folders, run `--rename` but not `--learn`, and report briefly.
- When they're done:
  1. Read their reports.
  2. Fix doubtful or inconsistent names, and make each person's spelling the same in every meeting (a short python pass over `meetings/*/names.json`).
  3. Add new misspellings to `config/aliases.md`. Add new recurring people and lessons to `docs/naming-guide.md`.
  4. For each meeting, one at a time, run `./transcribe.sh --rename "meetings/<title>"`, then `./transcribe.sh --learn "meetings/<title>"`.
- Spot-check voice matches that look wrong. For example, a former official now speaking as a resident: check what they actually say.

## 5. Publish

1. Run `.venv/bin/python -I scripts/publish.py`. It:
   - files transcripts by board and year in `boards/<folder>/<year>/`, beside that meeting's official records, and links them to each other;
   - leaves out meetings that still have "Speaker N" labels (it lists them), so only named meetings are published;
   - links every timestamp to the YouTube moment;
   - rebuilds the meeting tables;
   - rebuilds the application index for Planning and Zoning.
2. Commit only this run's files: the meeting folders, `boards/`, `README.md`, `config/` and `docs/`. Never commit unrelated work in progress.
3. Write a plain message, then `git push`. The repository is public: commit with the repo's configured no-reply email, and never commit logs, local Mac paths or anything outside this run's files.
4. Run `.venv/bin/python -I scripts/export_notebooklm.py` to refresh the NotebookLM files in `exports/` (not committed), and offer Steve the new ones.

## 6. Report to Steve

Keep it short and plain:
- what was added (board, how many meetings, date range);
- what's missing and why;
- anything he should double-check;
- where to find it: the GitHub link, plus one example question he could ask.
