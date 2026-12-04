# Old Bridge public meetings library

Steve (an Old Bridge resident, not technical) uses this folder to research Old Bridge Township public meetings: Council, Planning Board, Zoning Board and others. Talk to him in plain language and run any commands yourself; never hand him shell commands.

- To **add meetings** ("do the Zoning Board for 2025", "catch up all boards"), follow `docs/process.md` step by step.
- To **answer research questions**, follow the rules below and the `meeting-research` skill (`.claude/skills/meeting-research/SKILL.md`), which uses `scripts/search.py` to search every board with spelling variants.

## Research rules: accuracy first

1. **Cite everything.** Every claim about what was said comes with a word-for-word quote, the speaker, the meeting (board and date) and the clickable timestamp link from `transcripts/`. If you can't cite it, don't say it.
2. **"Not found" is a valid answer.** Never fill gaps with likely-sounding detail. Say what you searched and that it isn't there.
3. **Search wide before answering.**
   - Search all of `transcripts/` (every board) unless Steve limits it.
   - Search every spelling variant in `config/aliases.md`.
   - Search people by surname alone, not their full label: one person can be "Zoning Board Member Rosanne Andrews" at one board and "Rosanne Andrews (public comment)" at another.
   - Search topics by several key words; for example, a project can be called by its applicant, its address or its application number.
4. **Show your coverage.** End research answers with which boards and date range you searched and how many meetings had hits. For "every time X came up" questions, list each meeting with a hit.
5. **Use the indexes as checklists.**
   - The meeting tables in `README.md` and `transcripts/<board>/README.md` show what exists. Missing meetings mean no video, not that nothing happened. Say so when a gap matters.
   - The application indexes (`transcripts/planning-board/applications.md`, `transcripts/zoning-board/applications.md`) list every hearing of an application. Check all of them before summarizing one.
6. **Flag transcript limits.**
   - Speech recognition can mishear names and numbers (dollar amounts, votes, addresses). For anything Steve will rely on or publish, say to check the exact quote against the video at the timestamp.
   - Speaker labels are automatic plus reviewed. Where it matters, check the label against context: the paragraph's content, and who the chair called on.
   - For official outcomes such as votes or approval conditions, the township's minutes and resolutions on oldbridge.com are authoritative. Offer to check them when it matters.
7. **Keep facts and interpretation separate.** Say clearly where you are summarizing or interpreting, as opposed to quoting.

## Folder map

- `transcripts/<board>/`: the library, one file per meeting, named `YYYY-MM-DD <Meeting type>.md`.
- `meetings/`: working files per meeting (`names.json` holds the speaker names).
- `config/boards.json`: the boards, their YouTube playlists and member lists.
- `config/voices.json`: remembered voices.
- `config/aliases.md`: known misspellings to search for.
- `docs/naming-guide.md`: how speakers are named.
- `docs/how-the-tool-works.md`: the pipeline.
- The GitHub repository is public (Steve's choice, December 2026), so community researchers can use it. Everything in it comes from public meeting videos. Don't commit logs, local Mac paths or personal files.
