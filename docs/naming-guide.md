# Naming speakers: guide for Claude and helper agents

Read this before filling in `meetings/<meeting>/names.json`. It applies to every board. The board's member list is in `config/boards.json`. Known voices are in `config/voices.json`; its keys are the exact name strings already in use.

## What's in a meeting folder

- `names.json`: speaker number → name. `""` means NEEDS A NAME. Voice memory has already filled in the people it recognized.
- `speakers-to-name.md`: each unnamed speaker's longest paragraphs, plus the line spoken just before each one.
- `<title> - Transcript.md`: the full transcript, grouped by speaker, with timestamps.

## Steps

1. Fill every `""`. Edit the JSON and keep it valid.
   Evidence, from strongest to weakest:
   - a name spelled out for the record ("Smith, S-M-I-T-H"): use that spelling;
   - a self-introduction ("my name is", "John Smith on behalf of the applicant");
   - the roll call (the secretary or clerk reads a name, then that person answers);
   - the chair calling on someone;
   - a vote ("Mr. Izzo?" then "Yes.");
   - what the person talks about.

   Read the transcript around a speaker's timestamps when the helper file isn't enough.
2. Correct an existing entry only when it is clearly wrong. Example: a name cut off by the automatic "my name is" rule.
3. Rebuild with `./transcribe.sh --rename "meetings/<title>"`. Run `--learn` only after all names in the meeting are checked; when several helpers work in parallel, the coordinating session runs it once at the end.

## Name formats

**Keep the exact strings that already exist** in `config/voices.json` for known people, even when their title differs in another meeting or board. Mayor Debbie Walker, Councilman Erik DePalma (both on the Planning Board) and Township Planner (Veena) are examples. That keeps their voices linked.

| Who | Format | Example |
|---|---|---|
| Board member | `<Board> <Role> First Last` | `Zoning Board Chairman James Sullivan`, `Planning Board Member Tina Masella` |
| Board attorney, secretary, professional | `<Board> Attorney First Last` / `Role First Last` | `Planning Board Attorney Joseph Sordillo`, `Zoning Officer Daniel Holihan` |
| Township staff | `Role First Last`, or `Role (FirstName)` if only one name is said | `Township Planner (Veena)` |
| Applicant's lawyer or expert | `First Last, applicant's <role>` | `John Smith, applicant's attorney`, `Mary Jones, applicant's traffic engineer` |
| The applicant (person or company representative) | `First Last (applicant)` | `Juan Figueroa (applicant)` |
| Objector's lawyer or expert | `First Last, objector's <role>` | |
| Resident speaking or testifying from the public | `First Last (public comment)` | |
| Resident with no name given | `Public speaker N (name not stated)`, numbered in order of appearance within the meeting | |
| Honoree or outside presenter | `Name (honoree)` / `Name (guest)` | |
| A few words with no evidence | `Unidentified` | |

A short fragment of a known person that the tool split off (a "Yes." at their voting turn) gets that person's name.

Spell names the way they are said or spelled for the record. Where the transcript's spelling is a guess, keep it and mention it in your report. Never invent a surname.

## Planning and Zoning hearings

- The chair or secretary calls each application by its number and name, for example `#27-2023Z Vision Old Bridge LLC` or `#11-2025P 403 Ticetown, LLC`. The P/Z suffix marks the board.
- The board attorney swears in witnesses ("raise your right hand… state your name and spell your last name"). The spelled name is the authoritative spelling.
- The same professionals (applicants' attorneys, engineers, planners, traffic experts) appear across many hearings. Name them consistently every time.
- Board members vote by roll call at the end of each application.
- **Check every pre-filled name.** Voice memory learned mostly from Council meetings. At Planning and Zoning it has mislabelled residents as council members (Merwin and DeCaro speaking as residents) and applicants' professionals as "(public comment)". The automatic "my name is" rule makes them public commenters, so relabel them as "applicant's attorney", "applicant's engineer" and so on.
- Board consultants who are named only by first name or surname: `Planning Board Engineer (Ryan)`, `Planning Board Traffic Engineer (Mr. Tetreault)`.

### Planning Board strings (learned December 2026)

Planning Board Chairman Edward Lauer · Planning Board Vice Chair Barbara Cannon · Planning Board Member Daniel Renna / Joseph Pedi / Tina Masella / Keith McIsaac / Edward Ferrara / Gary Agopian (2025) · Councilman Erik DePalma · Mayor Debbie Walker · Public Works Director (Casey) · Planning Board Attorney Joseph Sordillo (heard as "Cedillo"; substitutes: Board Attorney Pat Varga, Planning Board Attorney (Mr. DeFazio)) · Zoning Officer Daniel Holihan and Recording Secretary Maureen Porcelli (they call the roll) · Board Engineer Rakesh Darji · Planning Board Landscape Architect (Tim) · Township Planner (Veena)

- Public Works Director (Casey) is Casey Lenning, the board's Secretary officer. Keep this string: it links his voice to Council meetings.
- Recurring applicants' professionals: Peter Clauser, Kenneth Pape, Frank Petrino, Larry Calley, Lawrence Sachs and Matthew Posada (attorneys); Allison Coffin (planner); Frank Miskovich and Justin Taylor (traffic engineers); Scott Turner and Josh Seewald (engineers); Michael Testa (architect). Use the `, applicant's <role>` form.

### Zoning Board strings (learned December 2026)

Zoning Board Chairman James Sullivan · Zoning Board Vice Chairman Louis Izzo · Zoning Board Member Rosanne Andrews / Dolores Gomez / Carmela Spinelli / Leon Scogno / Charles Mannino / Devinder Singh / Catherine Furnbach · Zoning Board Attorney Joe McKeown, Zoning Board Attorney (Mr. Buckley) (Dasti firm stand-ins) · Recording Secretary Maureen Porcelli · Zoning Officer Daniel Holihan · Township Planner (Veena)

- **Consultants who serve both boards get a board-neutral name**, so one voice keeps one label: Board Attorney Pat Varga (the regular Zoning attorney), Board Engineer Rakesh Darji, Board Engineer Ryan McCarthy, Board Traffic Engineer Paul Desi, Board Traffic Engineer (Mr. Tetreault), Board Planner (Mr. Van Buren) (swore in as "Pat Van Burnham"; spelling unsure).
- Gomez and Spinelli are easy to swap. Check each against the voice library (centroid similarity), not only seating order.
- Voice memory mislabels Izzo as "Planning Board Member Gary Agopian", and board members as "Christine Nazzaro-Cofone, applicant's planner" or "Township Clerk (Kate)". Check every pre-fill.

## Council

- Jill DeCaro was on the council in 2025. In 2026 she speaks as a resident, so use `Former Councilwoman Jill DeCaro (public comment)` there.
- `Township Attorney (Mark)` (likely Mark Roselli) is the regular attorney. `Assistant Township Attorney (Ken)` is a stand-in.

## Recurring residents: use these spellings

Steve Calogera · Joe Milo Russo · Nina Jochnowitz · Richard Pucciarelli · Barbara D'Amico · Doreen Chevalier · Lisa Pascarello · Theresa Burns · Paul Moravec · Catherine Whitley · Ruth · Enrique Mercado

Some residents also sit on a board. Rosanne Andrews, Dolores Gomez and Carmela Spinelli are Zoning Board members. Label them by the role they're speaking in at that meeting.

## Report back (short)

For each meeting:
- how many speakers you named;
- new officials, board members or professionals, with their exact string and the evidence;
- spellings you're unsure of;
- speakers that seem to be two people merged together.
