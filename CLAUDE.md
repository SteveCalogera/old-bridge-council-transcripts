# Old Bridge public meetings library

Steve (an Old Bridge resident, not technical) uses this folder to research Old Bridge Township public meetings: Council, Planning Board, Zoning Board and others. Talk to him in plain language and run any commands yourself; never hand him shell commands.

- To **add meetings** ("do the Zoning Board for 2025", "catch up all boards"), follow `docs/process.md` step by step.
- To **answer research questions**, follow the rules below and the `meeting-research` skill (`.claude/skills/meeting-research/SKILL.md`), which uses `scripts/search.py` to search every board with spelling variants.
- To **add official records** (minutes, agendas, Summaries of Action), use `scripts/records.py` (see its header). `config/records-inventory.csv` lists every document found on oldbridge.com.

## Research rules: accuracy first

1. **Cite everything.** Every claim about what was said comes with a word-for-word quote, the speaker, the meeting (board and date) and the clickable timestamp link from the transcript. A claim from an official record cites the document and its page link. If you can't cite it, don't say it.
2. **"Not found" is a valid answer.** Never fill gaps with likely-sounding detail. Say what you searched and that it isn't there.
3. **Search wide before answering.**
   - Search every board's transcripts unless Steve limits it, and the official records too (`scripts/search.py --records`) whenever the question touches a decision, vote, motion or approval.
   - Search every spelling variant in `config/aliases.md`.
   - Search people by surname alone, not their full label: one person can be "Zoning Board Member Rosanne Andrews" at one board and "Rosanne Andrews (public comment)" at another.
   - Search topics by several key words; for example, a project can be called by its applicant, its address or its application number.
4. **Show your coverage.** End research answers with which boards and date range you searched and how many meetings had hits. For "every time X came up" questions, list each meeting with a hit.
5. **Use the indexes as checklists.**
   - The meeting tables in `README.md` and `boards/<board>/README.md` show every meeting and which records exist for it (transcript, minutes, agenda…). A blank cell means no video or no published document, not that nothing happened. Say so when a gap matters.
   - The application indexes (`boards/planning-board/applications.md`, `boards/zoning-board/applications.md`) list every hearing of an application. Check all of them before summarizing one.
6. **Flag transcript limits.**
   - Speech recognition can mishear names and numbers (dollar amounts, votes, addresses). For anything Steve will rely on or publish, say to check the exact quote against the video at the timestamp.
   - Speaker labels are automatic plus reviewed. Where it matters, check the label against context: the paragraph's content, and who the chair called on.
   - For official outcomes such as votes or approval conditions, the township's minutes, resolutions and Summaries of Action are authoritative. Check the copies in `boards/` first (`boards/council/votes.md` lists every Council roll call); if a meeting's minutes aren't there yet, offer to check oldbridge.com.
   - Official records were mostly scanned and read by text recognition: names and numbers can be misread there too. Cite the page link so it can be checked against the PDF.
7. **Keep facts and interpretation separate.** Say clearly where you are summarizing or interpreting, as opposed to quoting.

## Folder map

- `boards/<board>/<year>/`: the library. Every record of a meeting side by side, named `YYYY-MM-DD <Meeting type> - <Document>.md` (Transcript, Minutes, Agenda, Summary of Action). Each board folder also has `README.md` (every meeting and its records) and, where built, `votes.md` (Council) or `applications.md` (Planning, Zoning).
- `pdfs/`: the township's original PDFs, kept on this Mac only (gitignored); the library stores their text and links to the township's copy.
- `land/`: lots keyed by block and lot (`1215_<block>_<lot>`): parcels, building permits, Planning/Zoning applications by lot with decisions, redevelopment and PILOT instruments, tax-list history 2016–2025. See `land/README.md` for sources and cautions. Public copy: no owners' mailing addresses or private applicants' names; don't add them.
- `civic-web/`: firms and projects: the public edition of the civic-web site (`site/`) and its tables (`data/`: firms, appointments, gifts tied to firms with individuals' names left off, payments matched to firms, bids). Built by `private/civic-web/site/build_site.py --export-repo`; the private edition (people and property pages) stays in `private/`. Don't add individual donors' or private applicants' names.
- `meetings/`: working files per meeting (`names.json` holds the speaker names).
- `config/boards.json`: the boards, their YouTube playlists and member lists.
- `config/voices.json`: remembered voices.
- `config/aliases.md`: known misspellings to search for.
- `docs/naming-guide.md`: how speakers are named.
- `docs/how-the-tool-works.md`: the pipeline.
- The GitHub repository (SteveCalogera/old-bridge-public-meetings) is public (Steve's choice, December 2026), so community researchers can use it. Everything in it comes from public meeting videos and the township's public records. Don't commit logs, local Mac paths or personal files.
