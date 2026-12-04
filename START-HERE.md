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

Whichever tool you use, ask it to **quote and give timestamps**, so you can check each answer against the video. This question works well:

> Using only these Old Bridge meeting transcripts, tell me everything said about [topic]. For each point, give the meeting date, the speaker, the timestamp, and a short exact quote. If something isn't in the transcripts, say so; don't guess.

**How much an AI can read at once:** two years of one board's meetings is several hundred thousand words, more than any chat can hold at one time. For questions across many meetings, either narrow them ("in 2026", "at the Planning Board"), or use NotebookLM, which is built for large collections.

Menus in these apps change often. If a button is named slightly differently from what's written here, look for the closest match.

### Claude, free or paid: connect it straight to this library

Claude can read this library directly from GitHub, so there's nothing to download. You need a free GitHub account (**Sign up** at the top right of GitHub).

**One-time setup**
1. In Claude, open the GitHub connector page, [claude.ai/customize/connectors/integration-github](https://claude.ai/customize/connectors/integration-github), or go to **Settings → Connectors → GitHub**. Then click **Connect**.
2. Sign in to GitHub when asked, and approve.

**In any chat (all plans, including Free)**
1. Click **+** at the lower left of the message box → **Add from GitHub**.
2. Paste the library's address, `https://github.com/SteveCalogera/old-bridge-council-transcripts`, and click **Add repository**.
3. Ask your question. Claude opens the transcripts it needs.

**In a Project (paid plans: Pro, Max, Team), for a lasting research workspace.** A Project keeps the transcripts loaded for every chat inside it.
1. Click **Projects → New project** and give it a name, for example "Old Bridge Planning Board".
2. In **Project knowledge**, click **+** → **GitHub**, and paste the library's address.
3. Open the `transcripts` folder and tick the board, the year or the meetings you want. Then click **Add files**.
4. Watch the capacity meter in Project knowledge. If it's full, choose fewer meetings, such as one year of one board.
5. **To pick up new meetings later,** click the library in Project knowledge → **Sync now**.

### ChatGPT, paid (Plus or Pro)

**Easiest: a Project with uploaded files**
1. Download the meetings you want, as in step 4.
2. In ChatGPT, click **Projects → New project**.
3. Add the meeting files to the project. Plus allows about 20 files per project and Pro about 40, so choose a year of one board or the meetings on your topic.
4. Ask your questions in chats inside that project. The files stay loaded.

**Advanced: let ChatGPT read the library on GitHub.** ChatGPT only connects to libraries in *your own* GitHub account, so make your own copy first.
1. Sign in to GitHub, open the library, and click **Fork** (top right) → **Create fork**. You now have your own copy.
2. In ChatGPT, open **Settings → Plugins** (called **Apps** or **Connectors** in some versions) → **GitHub**, and connect. When GitHub asks which repositories ChatGPT may use, pick your copy.
3. Ask your question and name the library, for example "In my old-bridge-council-transcripts repository, …". On some plans, GitHub works only in **Deep research** or **Agent mode**, not in ordinary chat.
4. **To pick up new meetings later,** open your copy on GitHub and click **Sync fork → Update branch**.

### ChatGPT or Claude, free accounts: attach a few meetings

1. Download one to three meeting files, as in step 4.
2. Open a new chat and attach them with the paperclip or **+** button.
3. Ask your question, using the example at the top of this section.

### Many meetings at once, with Google NotebookLM (free)

NotebookLM is now called **Gemini Notebook**. If someone sent you a link to a ready-made meetings notebook, skip the steps below and read [Dig into Old Bridge: a guide to the meetings notebook](NOTEBOOK-GUIDE.md).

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
