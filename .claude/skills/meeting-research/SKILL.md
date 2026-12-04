---
name: meeting-research
description: Research and analysis across the Old Bridge public meeting transcripts (Council, Planning Board, Zoning Board and others). Use for any question about what was said, decided, voted on, proposed or complained about at a meeting; for the history of a topic, project, application, ordinance or person; for "every time X came up", "what did X say about Y", "how did the council vote on Z", "what happened with the application at ADDRESS", public comment summaries, timelines, comparisons of what someone said at different times, and written research reports. Every claim must be cited to a quote with a clickable video timestamp.
---

# Meeting research

Steve researches Old Bridge public meetings for community journalism. Accuracy beats completeness
beats speed. Read `CLAUDE.md` (the research rules) first; this skill is how to follow them.

## Tools

- `.venv/bin/python -I scripts/search.py TERM [TERM ...]` searches every transcript in `boards/`:
  - adds spelling variants from `config/aliases.md` automatically;
  - prints hits by meeting, oldest first, each with its clickable timestamp, speaker and text;
  - flags meetings whose speaker names are still a draft (not reviewed): treat their labels as unknown;
  - ends with a coverage line, including boards with no transcripts yet. Copy it into your answer.
  - Options:
    - `--board`, `--from`, `--to` limit the search.
    - `--speaker SURNAME` keeps only what that person said.
    - `--all WORD` requires a second word in the same paragraph.
    - `--around N` shows the paragraphs before and after: the question asked, the answer, the vote.
    - `--full` prints whole paragraphs.
    - `--counts` prints a table of hits per meeting.
    - `--exact` turns off the spelling variants.
    - `--regex` takes a regular expression.
    - `--records` searches the township's official records instead (minutes, agendas, Summaries of Action); hits link to the PDF page.
  - `--help` explains everything.
- Read a whole file (`boards/<board>/<year>/<date> <type> - Transcript.md`, or `- Minutes.md` beside it) when a hit needs more context than `--around` gives.
- Indexes:
  - `boards/<board>/README.md` lists every meeting with links to its transcript and official records.
  - `boards/council/votes.md` (and `votes.csv`) lists every Council roll-call vote from the minutes, with the page.
  - `boards/planning-board/applications.md` and `boards/zoning-board/applications.md` list every application number.
- The official record: the township's minutes, resolutions, Summaries of Action and ordinances. Copies are in `boards/` as text (each page links to the PDF); anything not there yet is on oldbridge.com.

## Method

1. **Restate the question** in one line. If it's ambiguous (which project? which year?), make the obvious choice and say so. Don't stop to ask.
2. **List search terms before searching.** Brainstorm every way the thing could be said:
   - Projects: the applicant, the address, the street, the block and lot, the application number, the nickname ("the warehouse on Route 9"), and the business name.
   - People: the surname alone, plus variants in `config/aliases.md`. Search what they *said* (`--speaker`) separately from what others said *about* them.
   - Topics: synonyms and the official term ("data center", "warehouse", "redevelopment", "Ordinance 2026-14", "PILOT").
   - Votes: the ordinance or resolution number, "roll call", "motion", "second", "adopt", "introduce", "table".
3. **Search wide, then narrow:**
   - Start with `--counts` across all boards to see where and when the topic lives.
   - Then pull the hits.
   - Search again with new terms you learn from the hits: an applicant's attorney, a street name, an application number.
   - Two rounds is normal. Stop when new terms only find meetings you already have.
4. **Read the context of every hit you will use** (`--around 2` or the full transcript):
   - who asked;
   - what was being discussed;
   - whether it was a motion, a question or an aside;
   - who answered.

   A keyword hit is not a finding until you've read around it.
5. **Check speaker labels where they matter.**
   - Labels are automatic plus reviewed, and a roll call can be mislabeled (for example, the clerk's "Councilman X?" attached to a council member).
   - Judge by content and by who the chair called on.
   - If a label looks wrong, say so: "labelled Councilman Razzoli, but this reads as the clerk calling the roll".
6. **Verify every quote before you report it.**
   - Run `scripts/search.py --exact "the exact words"` and confirm it returns that meeting and timestamp.
   - Quote word for word, trimming only with "…".
   - Never fix grammar inside quotation marks. If a transcription error affects meaning, add [sic] or a bracketed note.
7. **Write the answer** in the format below.

## Question types

- **Every time X came up:**
  - one entry per meeting, oldest first;
  - for each: date, board, link, who raised it, one or two quotes, and a one-line plain summary marked as a summary.
  - Then the coverage line.
- **What did person P say about Y:**
  - search `--speaker P` for Y, and also Y with `--all P` to catch others addressing P;
  - separate "P said" from "others said about P".
- **Votes and outcomes:**
  - find the roll call (`--all "roll call" --around 2`) and report each member's answer as quoted;
  - give the item's number and title as read aloud;
  - speech recognition is weakest on votes and numbers, so tell Steve to check the video at the timestamp;
  - check the official result in `boards/council/votes.md` and the minutes (`--records`); cite the minutes page. If the minutes aren't in the library yet, say so and offer to check oldbridge.com.
- **An ordinance or resolution's path:**
  - Follow it through every step: discussion, introduction (first reading), public hearing and adoption (second reading), any amendments.
  - Item labels change from meeting to meeting (for example FR3 on one agenda becomes H3 at the hearing), so track it by its title words and its code sections ("250-42", "prohibited uses"), not by the agenda label.
  - For each step: the date, what was read aloud, the motion and second, and the roll call as quoted.
  - "Motion carries" after a second-reading hearing usually means adoption. Say what the transcript literally says and confirm the result in the minutes.
- **An application's history (Planning or Zoning):**
  1. Start from `applications.md` for the number.
  2. Then search the applicant, address and attorney.
  3. List every hearing: date, what happened (carried, testimony, vote), the key testimony and the public objections, each quoted.
  4. Search `--records` for the number and the applicant: the Summary of Action and minutes give the official decision.
- **Public comment on a topic:** list each commenter by name as labelled, with a short quote. Summarize the themes only after listing the people, and label it as a summary.
- **Comparison or contradiction:** put the quotes side by side with dates and links. Describe the difference in neutral words, and let the quotes carry the weight.
- **Numbers (money, counts, dates):** quote the sentence, give the timestamp, and flag that numbers are often misheard.

## Answer format

1. **Short answer**: two to five sentences, every claim traceable to the evidence below. If the answer is "not found", say exactly that and what you searched.
2. **Evidence**: grouped by meeting, oldest first.
   - Each item: **date, board, [timestamp](link), speaker**: "quote".
   - Any interpretation goes on its own line, starting with *Summary:* or *Interpretation:*.
3. **Coverage**:
   - which boards and dates were searched;
   - the terms used;
   - how many meetings had hits.
   - Name the gaps that matter: meetings with no video (see the board README), boards not yet in the library, and dates outside the library.
4. **Check before publishing**: which quotes, names, numbers or labels to verify against the video, and whether the official minutes should be checked.

For a long research report, or when Steve asks for something to share:
- write it to `reports/<YYYY-MM-DD> <topic>.md` in the same format;
- send it with SendUserFile;
- mention it can be published as a private web page if he wants one.

## Big questions

When a topic has more than about 40 hits, or spans many boards:
- split the reading across a few helper agents, one per board or year;
- give each one this skill's method and the exact files;
- each returns its findings with quotes and timestamps.

Then verify every quote yourself with `--exact` before it goes in the answer. A helper's paraphrase is never evidence.

## Never

- Never state what was said without a quote and a link.
- Never fill a gap with what probably happened.
- Never characterize motives ("he tried to hide…"). Report what was said and done.
- Never treat a transcript's vote as official when the minutes are available. Say which source you used.
