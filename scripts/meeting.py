"""Speaker clustering, naming and transcript rendering for one meeting folder.

Subcommands (MEETING is a folder under meetings/):
  cluster MEETING   group speech segments into speakers (work/speakers.json)
  name    MEETING   suggest names (known voices, "my name is ...") -> names.json
                    and write speakers-to-name.md to help name the rest
  render  MEETING   write the final transcript using names.json
  learn   MEETING   remember the named voices in config/voices.json so future
                    meetings label them automatically (public commenters skipped)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
VOICES = CONFIG / "voices.json"
CORRECTIONS = CONFIG / "corrections.json"

CLUSTER_THRESHOLD = 0.70   # cosine distance: same speaker below this
SPLIT_THRESHOLD = 0.60     # re-check each group for two voices hiding together
SPLIT_MIN_SEC = 20         # a hidden voice must have this much speech to split off
MATCH_THRESHOLD = 0.45     # max distance to a remembered voice to auto-name it
TINY_SEC = 10              # unnamed speakers with less speech become "Unidentified"
LEARN_MIN_SEC = 10         # need this much of a person's speech to remember their voice
PARA_GAP_SEC = 20          # start a new paragraph after this much silence


# ---------------------------------------------------------------- helpers

def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save(p, obj):
    # write then rename, so another process never reads a half-written file
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def hms(sec):
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def parse_srt(path):
    def sec(ts):
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    out = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8").strip()):
        lines = block.strip().splitlines()
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, z = [x.strip() for x in lines[1].split("-->")]
        text = " ".join(l.strip() for l in lines[2:]).strip()
        if text:
            out.append({"start": sec(a), "end": sec(z), "text": text})
    return out


def speaker_durations(segs):
    t = {}
    for s in segs:
        t[s["speaker"]] = t.get(s["speaker"], 0) + s["end"] - s["start"]
    return t


def centroids(segs, emb, valid):
    """Duration-weighted mean voice embedding per speaker id."""
    acc = {}
    for i, s in enumerate(segs):
        if not valid[i]:
            continue
        w = s["end"] - s["start"]
        c, tw = acc.get(s["speaker"], (0, 0))
        acc[s["speaker"]] = (c + emb[i] * w, tw + w)
    return {k: (unit(c), w) for k, (c, w) in acc.items()}


# ---------------------------------------------------------------- cluster

def cmd_cluster(m):
    w = m / "work"
    segs = load(w / "segments.json")
    data = np.load(w / "emb.npz")
    emb, valid = unit(data["emb"]), data["valid"]
    vidx = np.flatnonzero(valid)
    dur = np.array([s["end"] - s["start"] for s in segs])

    top = fcluster(linkage(emb[vidx], "average", "cosine"), CLUSTER_THRESHOLD, "distance")
    labels = np.zeros(len(segs), dtype=int)
    next_id = 1
    for g in np.unique(top):
        members = vidx[top == g]
        if len(members) >= 3:
            sub = fcluster(linkage(emb[members], "average", "cosine"), SPLIT_THRESHOLD, "distance")
            sizes = {s: dur[members[sub == s]].sum() for s in np.unique(sub)}
            big = [s for s in sizes if sizes[s] >= SPLIT_MIN_SEC]
        else:
            sub, big = np.ones(len(members), dtype=int), []
        if len(big) <= 1:
            labels[members] = next_id
            next_id += 1
            continue
        # several distinct voices: each big subgroup becomes a speaker;
        # small leftovers join the nearest big subgroup
        cents = {s: unit(emb[members[sub == s]].mean(0)) for s in big}
        ids = {s: next_id + k for k, s in enumerate(big)}
        next_id += len(big)
        for j, i in enumerate(members):
            s = sub[j]
            if s not in ids:
                s = max(big, key=lambda b: float(emb[i] @ cents[b]))
            labels[i] = ids[s]

    mids = np.array([(s["start"] + s["end"]) / 2 for s in segs])
    for i in np.flatnonzero(~valid):   # too short to fingerprint: nearest neighbour in time
        labels[i] = labels[vidx[np.argmin(np.abs(mids[vidx] - mids[i]))]]

    # renumber 1..N in order of first appearance
    order = {}
    for i in np.argsort([s["start"] for s in segs]):
        order.setdefault(labels[i], len(order) + 1)
    out = [dict(s, speaker=int(order[labels[i]])) for i, s in enumerate(segs)]
    save(w / "speakers.json", out)
    print(f"{len(order)} speakers")


# ---------------------------------------------------------------- transcript lines

def transcript_lines(m):
    """Whisper lines with silence filler removed, name fixes applied, speaker assigned."""
    w = m / "work"
    segs = load(w / "speakers.json")
    lines = parse_srt(w / "whisper.srt")

    def overlap(ln):
        return sum(max(0.0, min(s["end"], ln["end"]) - max(s["start"], ln["start"])) for s in segs)

    def near_speech(ln, pad=3.0):
        return any(s["start"] < ln["end"] + pad and s["end"] > ln["start"] - pad for s in segs)

    # Whisper invents "Thank you." in long silences (30 s windows). Short replies
    # like "Yes." are often too brief for the speaker model, so keep anything
    # within 3 s of detected speech.
    lines = [ln for ln in lines
             if near_speech(ln) and not (ln["end"] - ln["start"] >= 25 and overlap(ln) < 1.0)]

    fixes = load(CORRECTIONS) if CORRECTIONS.exists() else {}
    for ln in lines:
        for pat, rep in fixes.items():
            ln["text"] = re.sub(pat, rep, ln["text"])
        best, best_o = None, 0.0
        for s in segs:
            if s["start"] >= ln["end"]:
                break
            o = min(s["end"], ln["end"]) - max(s["start"], ln["start"])
            if o > best_o:
                best, best_o = s["speaker"], o
        if best is None:
            best = min(segs, key=lambda s: min(abs(s["start"] - ln["end"]), abs(s["end"] - ln["start"])))["speaker"]
        ln["speaker"] = best
    return lines


def paragraphs(lines, key):
    paras = []
    for ln in lines:
        k = key(ln["speaker"])
        if paras and paras[-1]["who"] == k and ln["start"] - paras[-1]["end"] < PARA_GAP_SEC:
            paras[-1]["text"].append(ln["text"])
            paras[-1]["end"] = ln["end"]
        else:
            paras.append({"who": k, "id": ln["speaker"], "start": ln["start"], "end": ln["end"], "text": [ln["text"]]})
    return paras


# ---------------------------------------------------------------- name

# Surnames may have inner capitals (McFarland, DeCruz, O'Brien).
NAME_RE = re.compile(r"\b[Mm]y name is ([A-Z][a-z]+(?:[ -](?:Mc|Mac|De|Di|Van|O')?[A-Z][a-z]+){0,2})")


def cmd_name(m):
    w = m / "work"
    segs = load(w / "speakers.json")
    data = np.load(w / "emb.npz")
    cents = centroids(segs, unit(data["emb"]), data["valid"])
    durs = speaker_durations(segs)
    names_path = m / "names.json"
    names = load(names_path) if names_path.exists() else {}
    source = {}
    lines = transcript_lines(m)
    paras = paragraphs(lines, key=lambda sid: sid)

    library = load(VOICES) if VOICES.exists() else {}
    lib_names = list(library)
    lib_mat = unit(np.array([library[n]["embedding"] for n in lib_names])) if lib_names else None

    for sid in sorted(durs):
        k = str(sid)
        if names.get(k):
            source[k] = "names.json"
            continue
        if lib_mat is not None and sid in cents:
            d = 1 - lib_mat @ cents[sid][0]
            j = int(np.argmin(d))
            if d[j] <= MATCH_THRESHOLD:
                names[k] = lib_names[j]
                source[k] = f"known voice (distance {d[j]:.2f})"
                continue
        own = " ".join(" ".join(p["text"]) for p in paras if p["id"] == sid)
        hit = NAME_RE.search(own)
        if hit:
            names[k] = f"{hit.group(1)} (public comment)"
            source[k] = 'said "my name is"'
        elif durs[sid] < TINY_SEC:
            names[k] = "Unidentified"
            source[k] = "too little speech"
        else:
            names[k] = ""
            source[k] = "NEEDS A NAME"
    save(names_path, names)

    # helper report
    out = [f"# Speakers to name: {m.name}", "",
           "Edit `names.json` in this folder: put a name next to each speaker number.",
           "Several numbers can share one name (one voice sometimes gets split).",
           "Public commenters: use the form `Name (public comment)`.",
           "Then run `./transcribe.sh --rename \"" + str(m.relative_to(ROOT)) + "\"`.", ""]
    for sid in sorted(durs, key=lambda s: -durs[s]):
        k = str(sid)
        mine = [i for i, p in enumerate(paras) if p["id"] == sid]
        if not mine:
            continue
        out.append(f"## Speaker {sid}: {names[k] or '(no name yet)'}")
        out.append(f"{durs[sid] / 60:.1f} min of speech, {len(mine)} paragraphs, first at {hms(paras[mine[0]]['start'])}. Name source: {source[k]}.")
        out.append("")
        for i in sorted(mine, key=lambda i: -len(" ".join(paras[i]["text"])))[:3]:
            before = paras[i - 1] if i > 0 else None
            if before:
                out.append(f"- just before, Speaker {before['id']}: \"…{' '.join(before['text'])[-120:]}\"")
            out.append(f"  - **[{hms(paras[i]['start'])}]** \"{' '.join(paras[i]['text'])[:300]}\"")
        out.append("")
    (m / "speakers-to-name.md").write_text("\n".join(out), encoding="utf-8")
    todo = [k for k, v in names.items() if not v]
    print(f"{len(names)} speakers: {len(names) - len(todo)} named or set aside, {len(todo)} need a name")


# ---------------------------------------------------------------- render

def is_public(name):
    return "(public comment)" in name or name.lower().startswith("public speaker")


def cmd_render(m):
    meta = load(m / "work" / "meta.json")
    names = load(m / "names.json") if (m / "names.json").exists() else {}

    def who(sid):
        return names.get(str(sid)) or f"Speaker {sid}"

    lines = transcript_lines(m)
    paras = paragraphs(lines, key=who)

    words = {}
    for p in paras:
        words[p["who"]] = words.get(p["who"], 0) + len(" ".join(p["text"]).split())
    officials = sorted((n for n in words if not is_public(n) and n != "Unidentified"), key=lambda n: -words[n])
    public = list(dict.fromkeys(p["who"] for p in paras if is_public(p["who"])))
    gaps = [(a["end"], b["start"]) for a, b in zip(lines, lines[1:]) if b["start"] - a["end"] > 300]

    h = [f"# {meta['title']}", "",
         f"**Transcript with speakers.** Source: `{meta['source']}`. "
         f"Speech runs from {hms(lines[0]['start'])} to {hms(lines[-1]['end'])}; timestamps match the video."]
    for a, b in gaps:
        h.append(f"No speech from {hms(a)} to {hms(b)} (for example, a closed executive session).")
    h += ["", "## Speakers", "", "**Officials and others**, ordered by how much they spoke:"]
    h += [f"- {n} ({words[n]:,} words)" for n in officials]
    if public:
        h += ["", "**Public comment, in speaking order.** Names are as spoken; spellings are not verified:"]
        h += [f"- {n}" for n in public]
    h += ["", "## How this was made, and its limits", "",
          "- Transcribed on this Mac with Whisper (large-v3-turbo). Expect occasional misheard words, especially names and crosstalk. Check quotes against the video.",
          "- Speakers were separated by voice and named from remembered voices and context. Treat labels as a strong draft, not an official record.",
          "- One-word replies in roll-call votes are too short to tell apart by voice; they appear inside the clerk's roll-call lines after each member's name.",
          "- Filler \"Thank you.\" that Whisper invents during silence was removed.",
          "", "---", "", "## Transcript", ""]
    body = []
    for p in paras:
        body += [f"**[{hms(p['start'])}] {p['who']}:** {' '.join(p['text'])}", ""]
    out = m / f"{m.name} - Transcript.md"
    out.write_text("\n".join(h + body), encoding="utf-8")
    unnamed = sorted({p["who"] for p in paras if p["who"].startswith("Speaker ")})
    print(f"wrote {out.relative_to(ROOT)} ({len(paras)} paragraphs, {sum(words.values()):,} words)")
    if unnamed:
        print(f"still unnamed: {', '.join(unnamed)}")


# ---------------------------------------------------------------- learn

def cmd_learn(m):
    w = m / "work"
    segs = load(w / "speakers.json")
    data = np.load(w / "emb.npz")
    cents = centroids(segs, unit(data["emb"]), data["valid"])
    names = load(m / "names.json")
    library = load(VOICES) if VOICES.exists() else {}

    per_name = {}
    for sid, (c, wt) in cents.items():
        n = names.get(str(sid), "")
        if (not n or n == "Unidentified" or is_public(n) or n.startswith("Speaker ")
                or "honoree" in n or "guest" in n or "name not stated" in n
                or "(applicant)" in n):
            continue
        acc, tw = per_name.get(n, (0, 0))
        per_name[n] = (acc + c * wt, tw + wt)

    # Each meeting's contribution is stored separately, so re-learning the same
    # meeting replaces its contribution instead of counting it twice.
    for n, (acc, wt) in per_name.items():
        if wt < LEARN_MIN_SEC:
            print(f"skipped {n}: only {wt:.0f} s of speech")
            continue
        entry = library.get(n, {})
        per = entry.get("meetings", {})
        per[m.name] = {"embedding": [round(float(x), 6) for x in unit(acc)], "seconds": round(float(wt), 1)}
        total = sum(np.array(v["embedding"]) * v["seconds"] for v in per.values())
        library[n] = {"embedding": [round(float(x), 6) for x in unit(total)],
                      "seconds": round(sum(v["seconds"] for v in per.values()), 1),
                      "meetings": per}
    CONFIG.mkdir(exist_ok=True)
    save(VOICES, library)
    print(f"remembering {len(library)} voices: " + ", ".join(sorted(library)))


if __name__ == "__main__":
    cmd, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    {"cluster": cmd_cluster, "name": cmd_name, "render": cmd_render, "learn": cmd_learn}[cmd](folder)
