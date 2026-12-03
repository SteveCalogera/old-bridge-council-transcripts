# Start here: a beginner's guide

This library holds full written transcripts of Old Bridge Township public meetings: the Township Council, the Planning Board and the Zoning Board. Every paragraph says who is speaking, and every timestamp links to that moment in the township's YouTube video.

**You don't need an account to read it.** Everything below works from any web browser, on a computer or a phone.

---

## 1. Find a meeting

1. Go to the library's front page, the page you're on now if you came from the main link. Scroll down to **Meetings**.
2. Click **Meetings** next to a board, for example **Township Council**.
3. You'll see a table of meetings, newest first. Click the meeting name in the **Meeting** column to open its transcript. The **YouTube** column opens the original video.

To get back, use your browser's Back button, or click the library's name at the top of the page.

## 2. Read a transcript

Each transcript has three parts:

- **The top:** the date, a link to the video, and any long silent stretches. A silent stretch is usually a closed executive session.
- **Speakers:** everyone who spoke. Officials are listed first, ordered by how much they said. Residents who spoke at public comment follow, in speaking order.
- **The transcript itself:** paragraphs that start like this:

  **[01:14:22] Councilman Erik DePalma:** …what was said…

  **Click the timestamp** (the `[01:14:22]` part) and the YouTube video opens at that exact moment. Use it to hear the tone or check a quote.

What the labels mean:

| Label | Meaning |
|---|---|
| `(public comment)` | A resident speaking during public comment. The name is spelled as it sounded, so it may be wrong. |
| `Public speaker 2 (name not stated)` | A resident who didn't give a name. The number counts unnamed speakers within that meeting only. |
| `(guest)` / `(honoree)` | A presenter, an applicant's attorney or expert, or someone being recognised |
| `Unidentified` | A few words that couldn't be matched to anyone, such as "Second." |
| `Speaker 7` | Not yet named. This only appears in meetings marked *Draft*. |

## 3. Search

- **Within one meeting:** open the transcript and use your browser's Find, ⌘F on a Mac or Ctrl+F on Windows. On a phone, use the browser menu → **Find in page**.
- **Across every meeting:** use the search box at the top of GitHub and choose **"In this repository"**. GitHub only lets you search after you sign in, but a free account is enough: click **Sign up** at the top right.
- **Names are sometimes misheard.** If a search finds nothing, try a shorter piece of the name, such as `Joknow` instead of `Joknowitz`. Also try known misspellings, which are listed in [config/aliases.md](config/aliases.md).

## 4. Download transcripts

- **One meeting:** open the transcript, then click the **download** button. It's a small arrow icon at the top right of the text, next to **Raw**. You get a plain text file (`.md`) that opens in any text editor or word processor.
- **Everything:** on the front page, click the green **Code** button → **Download ZIP**. It's about 30 MB. The transcripts are in the `transcripts` folder inside it, in one folder per board.

## 5. Ask an AI about the meetings

### A few meetings, with ChatGPT or Claude (free accounts work)

1. Download one to three meeting files, as in step 4.
2. Open a new chat in ChatGPT or Claude and attach the files with the paperclip or **+** button.
3. Paste a question like this one:

   > Using only the attached transcripts, tell me everything said about [topic]. For each point, give the speaker, the timestamp, and a short exact quote. If something isn't in the transcripts, say so; don't guess.

Free accounts limit how much you can attach. A whole year of meetings is far too much text, so keep it to a few meetings at a time.

### Many meetings at once, with Google NotebookLM (free)

NotebookLM is built for asking questions across a pile of documents, and it shows exactly which passage each answer came from.

1. Download the ZIP, as in step 4, and unzip it.
2. Go to **notebooklm.google.com** and sign in with any Google account.
3. Click **Create new notebook** → **Upload**, and add the meeting files from one board's folder. A free notebook holds up to 50 files, so one board's two years of meetings fits.
4. Ask your question in the chat box. Click the little numbers in the answer to see the exact transcript passage it came from.

## 6. Before you publish anything

These transcripts were made automatically: a computer transcribed the speech and told voices apart. They are very good, but they are **a research draft, not an official record**.

- **Check every quote against the video** by clicking its timestamp before you use it.
- **Check names, numbers and votes extra carefully.** Short "Yes" votes in a roll call are often credited to the clerk, because they're too short to tell apart by voice.
- **Official outcomes are in the township's minutes and resolutions** on oldbridge.com.
- Occasionally two people who spoke back to back are merged under one name. The video settles it.

## Questions or corrections

If you spot a wrong name or a mistake, tell the person who shared this library with you, and include the meeting and the timestamp.
