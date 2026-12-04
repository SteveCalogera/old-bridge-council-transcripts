"""Make vertical, captioned social-media clips of single speakers from a meeting video.

    python clip.py words  <clips.json> <id>   # word-by-word text -> work/<id>.words.json (edit it to fix words;
                                              # mark other people's words "skip": true to time them but not caption them)
    python clip.py render <clips.json> <id>   # build "<id> - <name>.mp4" next to clips.json
    python clip.py cover  <clips.json> <id>   # cover image "<id> - <name> - cover.jpg" (needs "cover_t"; "quote" optional)
    python clip.py preview <clips.json> <id> <theme> <seconds> <out.png>   # one still, to compare color themes

clips.json:
{
  "video": "/path/to/meeting.mp4",
  "title_line": "Old Bridge Township Council",
  "date_line": "December 1, 2026 · Public comment",
  "picture": [106, 95, 1171, 633],        # x0, y0, x1, y1 of the picture inside the town's black border
  "clips": [
    {"id": "02", "name": "Steve Calogera", "role": "Old Bridge resident · Public comment",
     "start": "00:58:25", "end": "00:59:25.3", "center_x": 645}
  ]
}
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
VIDEO_Y = 440                     # top of the square video in the tall frame
WHITE = (255, 255, 255)
# Color themes; pick one with "theme" in clips.json.
THEMES = {
    "light": dict(bg=(244, 245, 247), title=(22, 42, 74), date=(31, 103, 196), rule=(31, 103, 196),
                  tag_bg=(31, 103, 196), tag_text=WHITE, role_bg=(255, 255, 255, 235), role_text=(22, 42, 74),
                  cap=WHITE, cap_hi=(92, 178, 255), cap_outline=(8, 16, 30)),
    "charcoal": dict(bg=(30, 31, 34), title=WHITE, date=WHITE, rule=(201, 182, 255),
                     tag_bg=WHITE, tag_text=(30, 31, 34), role_bg=(30, 31, 34, 230), role_text=WHITE,
                     cap=WHITE, cap_hi=(201, 182, 255), cap_outline=(0, 0, 0)),   # pale purple accent
    "blue": dict(bg=(28, 84, 150), title=WHITE, date=(200, 225, 255), rule=WHITE,
                 tag_bg=WHITE, tag_text=(28, 84, 150), role_bg=(16, 52, 98, 235), role_text=WHITE,
                 cap=WHITE, cap_hi=(120, 200, 255), cap_outline=(6, 20, 40)),
}
T = THEMES["charcoal"]
FONT_HEAVY = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
CAP_SIZE, CAP_STROKE = 72, 8
CAP_CENTER_Y = VIDEO_Y + 830      # captions sit over the lower part of the video
CAP_MAX_WORDS, CAP_MAX_CHARS = 3, 17
CAP_MAX_W = W - 260                # keep clear of the like/comment buttons on the right
FPS = "30000/1001"


def secs(t):
    if isinstance(t, (int, float)):
        return float(t)
    s = 0.0
    for part in t.split(":"):
        s = s * 60 + float(part)
    return s


def load(spec_path, clip_id):
    spec = json.load(open(spec_path))
    T.update(THEMES[spec.get("theme", "charcoal")])
    clip = next((c for c in spec["clips"] if c["id"] == clip_id), None)
    if not clip:
        sys.exit(f"no clip with id {clip_id} in {spec_path}")
    base = os.path.dirname(os.path.abspath(spec_path))
    work = os.path.join(base, "work")
    os.makedirs(work, exist_ok=True)
    return spec, clip, base, work


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(cmd[:3])}...\n{r.stderr[-2000:]}")


# ---------- step 1: word timing ----------

def words(spec_path, clip_id):
    spec, clip, base, work = load(spec_path, clip_id)
    start, end = secs(clip["start"]), secs(clip["end"])
    wav = os.path.join(work, f"{clip_id}.wav")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(start), "-t", str(end - start),
         "-i", spec["video"], "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
    prompt = open(os.path.join(ROOT, "config", "whisper-prompt.txt")).read().strip()
    prompt = f"{clip['name']}. {prompt}"
    out = os.path.join(work, clip_id)
    run(["whisper-cli", "-m", os.path.join(ROOT, "models", "ggml-large-v3-turbo.bin"), "-f", wav,
         "-l", "en", "-t", "4", "-ml", "1", "-sow", "-ojf", "--prompt", prompt, "-of", out])
    raw = json.load(open(out + ".json"))["transcription"]
    ws = [{"t0": s["offsets"]["from"] / 1000, "t1": s["offsets"]["to"] / 1000, "w": s["text"].strip()}
          for s in raw if s["text"].strip()]
    path = os.path.join(work, f"{clip_id}.words.json")
    with open(path, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(w, ensure_ascii=False) for w in ws) + "\n]\n")
    print(path)


# ---------- precise word timing (forced alignment) ----------

ALIGN_DIR = os.path.join(ROOT, "models", "align")
FRAME = 0.02                       # wav2vec2 output: one frame per 20 ms


def emissions(wav):
    """Per-frame letter probabilities (log) for a 16 kHz mono wav, computed in overlapping chunks."""
    import numpy as np
    import onnxruntime as ort
    import soundfile as sf
    audio, sr = sf.read(wav, dtype="float32")
    assert sr == 16000
    sess = ort.InferenceSession(os.path.join(ALIGN_DIR, "model_quantized.onnx"))
    chunk, pad = 20 * sr, 2 * sr
    out = []
    for c0 in range(0, len(audio), chunk):
        a0, a1 = max(0, c0 - pad), min(len(audio), c0 + chunk + pad)
        x = audio[a0:a1]
        x = (x - x.mean()) / (x.std() + 1e-7)
        logits = sess.run(None, {"input_values": x[None, :]})[0][0]
        lo = round((c0 - a0) / 320)
        n = round((min(c0 + chunk, len(audio)) - c0) / 320)
        out.append(logits[lo:lo + n])
    e = np.concatenate(out).astype("float64")
    e -= e.max(axis=1, keepdims=True)
    return e - np.log(np.exp(e).sum(axis=1, keepdims=True))


def align(wav, ws):
    """Set t0/t1 on each word from the audio itself. Words with no letters (numbers etc.) are interpolated."""
    import numpy as np
    vocab = json.load(open(os.path.join(ALIGN_DIR, "vocab.json")))
    em = emissions(wav)
    T = len(em)
    tokens, owner, first = [], [], {}
    for i, w in enumerate(ws):
        chars = [c for c in w["w"].upper().replace("\u2019", "'") if c in vocab and c.isalpha() or c == "'"]
        chars = [c for c in chars if c in vocab]
        if not chars:
            continue
        if tokens:
            tokens.append(vocab["|"]); owner.append(-1)
        first[i] = len(tokens)
        for c in chars:
            tokens.append(vocab[c]); owner.append(i)
    # CTC Viterbi over blank-interleaved states
    S = 2 * len(tokens) + 1
    lab = np.zeros(S, dtype=int)
    lab[1::2] = tokens
    can_skip = np.zeros(S, dtype=bool)
    can_skip[3::2] = np.array(tokens[1:]) != np.array(tokens[:-1])
    NEG = -1e18
    dp = np.full(S, NEG)
    dp[0], dp[1] = em[0, 0], em[0, lab[1]]
    back = np.zeros((T, S), dtype=np.int8)
    for t in range(1, T):
        stay = dp
        step = np.concatenate([[NEG], dp[:-1]])
        skip = np.where(can_skip, np.concatenate([[NEG, NEG], dp[:-2]]), NEG)
        cand = np.stack([stay, step, skip])
        b = cand.argmax(axis=0)
        dp = cand[b, np.arange(S)] + em[t, lab]
        back[t] = b
    s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    path = np.zeros(T, dtype=int)
    for t in range(T - 1, -1, -1):
        path[t] = s
        s -= int(back[t, s])
    t0, t1 = {}, {}
    for t, st in enumerate(path):
        if st % 2 == 1:
            i = owner[st // 2]
            if i >= 0:
                t0.setdefault(i, t * FRAME)
                t1[i] = (t + 1) * FRAME
    for i, w in enumerate(ws):
        if i in t0:
            w["t0"], w["t1"] = round(t0[i], 2), round(t1[i], 2)
    # words that couldn't be aligned: place between neighbours
    for i, w in enumerate(ws):
        if i not in t0:
            prev = max((j for j in t0 if j < i), default=None)
            nxt = min((j for j in t0 if j > i), default=None)
            a = ws[prev]["t1"] if prev is not None else 0.0
            b = ws[nxt]["t0"] if nxt is not None else a + 0.5
            w["t0"], w["t1"] = round(a, 2), round(max(b, a + 0.2), 2)
    return ws


# ---------- step 2: render ----------

def font(path, size):
    return ImageFont.truetype(path, size)


def background(spec, clip, path):
    """Static frame: navy background, council name and date above the video."""
    im = Image.new("RGBA", (W, H), T["bg"] + (255,))
    d = ImageDraw.Draw(im)
    d.text((W / 2, VIDEO_Y - 132), spec["title_line"].upper(), font=font(FONT_HEAVY, 46), fill=T["title"], anchor="mm")
    d.text((W / 2, VIDEO_Y - 64), spec["date_line"].upper(), font=font(FONT_HEAVY, 50), fill=T["date"], anchor="mm")
    d.rectangle([0, VIDEO_Y - 6, W, VIDEO_Y - 1], fill=T["rule"] + (255,))      # thin line above video
    d.rectangle([0, VIDEO_Y + W, W, VIDEO_Y + W + 5], fill=T["rule"] + (255,))  # and below
    im.save(path)


def name_tag(spec, clip, path):
    """Transparent overlay with the speaker's name on the video (off when clips.json has "name_tag": false)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not spec.get("name_tag", True):
        im.save(path)
        return
    d = ImageDraw.Draw(im)
    f_name, f_role = font(FONT_HEAVY, 46), font(FONT_BOLD, 30)
    name = clip["name"]
    x, y = 36, VIDEO_Y + 30
    nw = d.textlength(name, font=f_name)
    d.rounded_rectangle([x, y, x + nw + 40, y + 72], radius=10, fill=T["tag_bg"] + (255,))
    d.text((x + 20, y + 36), name, font=f_name, fill=T["tag_text"], anchor="lm")
    role = clip.get("role", "")
    if role:
        rw = d.textlength(role, font=f_role)
        d.rounded_rectangle([x, y + 80, x + rw + 32, y + 128], radius=8, fill=T["role_bg"])
        d.text((x + 16, y + 104), role, font=f_role, fill=T["role_text"], anchor="lm")
    im.save(path)


def chunks(ws):
    """Group words into short caption groups, breaking at punctuation and pauses."""
    groups, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if (nxt is None or len(cur) >= CAP_MAX_WORDS or w["w"][-1] in ".,?!;:"
                or len(text + " " + nxt["w"]) > CAP_MAX_CHARS or nxt["t0"] - w["t1"] > 0.6):
            groups.append(cur)
            cur = []
    return groups


def caption_png(group, hi, path, f_cap):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    words_up = [w["w"].upper() for w in group]
    space = d.textlength(" ", font=f_cap)
    widths = [d.textlength(w, font=f_cap) for w in words_up]
    total = sum(widths) + space * (len(widths) - 1)
    scale_font = f_cap
    if total > CAP_MAX_W:   # very long word: shrink to fit
        scale_font = font(FONT_HEAVY, int(CAP_SIZE * CAP_MAX_W / total))
        widths = [d.textlength(w, font=scale_font) for w in words_up]
        space = d.textlength(" ", font=scale_font)
        total = sum(widths) + space * (len(widths) - 1)
    x = (W - total) / 2
    for i, w in enumerate(words_up):
        d.text((x, CAP_CENTER_Y), w, font=scale_font, fill=T["cap_hi"] if i == hi else T["cap"],
               anchor="lm", stroke_width=CAP_STROKE, stroke_fill=T["cap_outline"])
        x += widths[i] + space
    im.save(path)


def render(spec_path, clip_id):
    spec, clip, base, work = load(spec_path, clip_id)
    start, end = secs(clip["start"]), secs(clip["end"])
    dur = end - start
    wpath = os.path.join(work, f"{clip_id}.words.json")
    if not os.path.exists(wpath):
        sys.exit(f"run 'words' first: {wpath} is missing")
    ws = [w for w in json.load(open(wpath)) if w["w"].strip()]
    wav = os.path.join(work, f"{clip_id}.wav")
    if True:   # always re-cut, in case start/end changed
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(start), "-t", str(dur),
             "-i", spec["video"], "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
    ws = align(wav, ws)
    with open(os.path.join(work, f"{clip_id}.aligned.json"), "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(w, ensure_ascii=False) for w in ws) + "\n]\n")
    ws = [w for w in ws if not w.get("skip")]    # other people's words: timed, but not captioned

    tmp = tempfile.mkdtemp(prefix=f"clip{clip_id}-", dir=work)
    bg, tag = os.path.join(tmp, "bg.png"), os.path.join(tmp, "tag.png")
    background(spec, clip, bg)
    name_tag(spec, clip, tag)

    # caption track: one image per word (that word highlighted), blanks in the gaps
    f_cap = font(FONT_HEAVY, CAP_SIZE)
    blank = os.path.join(tmp, "blank.png")
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    events, n = [], 0                      # (start, end, png)
    groups = chunks(ws)
    for gi, g in enumerate(groups):
        g_end = g[-1]["t1"]
        if gi + 1 < len(groups) and groups[gi + 1][0]["t0"] - g_end < 0.6:
            g_end = groups[gi + 1][0]["t0"]          # hold until the next group appears
        for wi, w in enumerate(g):
            png = os.path.join(tmp, f"c{n:05d}.png")
            n += 1
            caption_png(g, wi, png, f_cap)
            t1 = g[wi + 1]["t0"] if wi + 1 < len(g) else g_end
            events.append((w["t0"], t1, png))
    lst = os.path.join(tmp, "captions.txt")
    t = 0.0
    with open(lst, "w") as f:
        for t0, t1, png in events:
            t0, t1 = max(t0, t), max(t1, t0 + 0.05)
            if t0 > t:
                f.write(f"file '{blank}'\nduration {t0 - t:.3f}\n")
            f.write(f"file '{png}'\nduration {t1 - t0:.3f}\n")
            t = t1
        f.write(f"file '{blank}'\nduration {max(dur - t, 0.1):.3f}\nfile '{blank}'\n")

    x0, y0, x1, y1 = spec["picture"]
    side = y1 - y0
    cx = max(x0, min(x1 - side, int(clip["center_x"] - side / 2)))
    out = os.path.join(base, f"{clip_id} - {clip['name']}.mp4")
    fade = 0.3
    graph = (
        f"[0:v]setpts=PTS-STARTPTS,crop={side}:{side}:{cx}:{y0},scale={W}:{W}:flags=lanczos,unsharp=5:5:0.6,setsar=1[vid];"
        f"[1:v][vid]overlay=0:{VIDEO_Y}:shortest=1[a];"
        f"[a][2:v]overlay=0:0[b];"
        f"[3:v]fps={FPS},format=rgba[cap];"
        f"[b][cap]overlay=0:0:eof_action=pass,format=yuv420p,"
        f"fade=t=out:st={dur - fade:.3f}:d={fade}[v];"       # no fade-in: the first frame is the preview picture
        f"[0:a]asetpts=PTS-STARTPTS,afade=t=in:st=0:d={fade},afade=t=out:st={dur - fade:.3f}:d={fade}[aud]"
    )
    run(["ffmpeg", "-nostdin", "-v", "error", "-y",
         "-ss", str(start), "-t", f"{dur:.3f}", "-i", spec["video"],
         "-loop", "1", "-framerate", FPS, "-i", bg,
         "-loop", "1", "-framerate", FPS, "-i", tag,
         "-f", "concat", "-safe", "0", "-i", lst,
         "-filter_complex", graph, "-map", "[v]", "-map", "[aud]",
         "-t", f"{dur:.3f}", "-r", FPS,
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])
    embed_cover(base, clip)
    print(out)


def embed_cover(base, clip):
    """Store the cover JPG inside the MP4 as its thumbnail (cover art), if both exist."""
    mp4 = os.path.join(base, f"{clip['id']} - {clip['name']}.mp4")
    jpg = os.path.join(base, f"{clip['id']} - {clip['name']} - cover.jpg")
    if not (os.path.exists(mp4) and os.path.exists(jpg)):
        return
    tmp = mp4 + ".tmp.mp4"
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mp4, "-i", jpg,
         "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0", "-c", "copy",
         "-disposition:v:0", "default", "-disposition:v:1", "attached_pic",
         "-movflags", "+faststart", tmp])
    os.replace(tmp, mp4)


# ---------- cover image (thumbnail) ----------

def cover(spec_path, clip_id):
    """Cover JPG: header and a close shot of the speaker at clip["cover_t"] seconds.
    Optional clip["quote"] (the speaker's exact words) is drawn over the photo; words in clip["quote_hi"] get the accent color."""
    spec, clip, base, work = load(spec_path, clip_id)
    tmp = tempfile.mkdtemp(prefix="cover-", dir=work)
    frame = os.path.join(tmp, "frame.png")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(secs(clip["start"]) + float(clip["cover_t"])),
         "-i", spec["video"], "-frames:v", "1", frame])
    x0, y0, x1, y1 = spec["picture"]
    side = int((y1 - y0) * 0.8)                       # a bit tighter than the video, for a closer face
    cx = max(x0, min(x1 - side, int(clip["center_x"] - side / 2)))
    top = y0 + int(clip.get("cover_top", 0))
    photo = Image.open(frame).crop((cx, top, cx + side, top + side)).resize((W, W), Image.LANCZOS)
    from PIL import ImageFilter
    photo = photo.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2)).convert("RGBA")
    # darken the lower part of the photo so the quote reads clearly
    quote = clip.get("quote", "").strip()             # optional: no quote gives a clean photo
    if quote:
        shade = Image.new("L", (W, W), 0)
        sd = ImageDraw.Draw(shade)
        g0 = int(W * 0.55)
        for y in range(g0, W):
            sd.line([(0, y), (W, y)], fill=int(225 * ((y - g0) / (W - g0)) ** 1.1))
        photo = Image.composite(Image.new("RGBA", (W, W), (0, 0, 0, 255)), photo, shade)

    background(spec, clip, os.path.join(tmp, "bg.png"))
    im = Image.open(os.path.join(tmp, "bg.png")).convert("RGBA")
    im.paste(photo, (0, VIDEO_Y))
    d = ImageDraw.Draw(im)
    d.rectangle([0, VIDEO_Y + W, W, VIDEO_Y + W + 5], fill=T["rule"] + (255,))

    out = os.path.join(base, f"{clip_id} - {clip['name']} - cover.jpg")
    if not quote:
        im.convert("RGB").save(out, quality=92)
        embed_cover(base, clip)
        print(out)
        return
    words_q = quote.upper().split()
    hi = {w.upper().strip(".,!?\u201c\u201d") for w in clip.get("quote_hi", [])}
    size = 84
    while True:
        f = font(FONT_HEAVY, size)
        space = d.textlength(" ", font=f)
        lines, cur, cur_w = [], [], 0
        for w in words_q:
            ww = d.textlength(w, font=f)
            if cur and cur_w + space + ww > W - 100:
                lines.append(cur); cur, cur_w = [], 0
            cur_w += (space if cur else 0) + ww
            cur.append(w)
        lines.append(cur)
        if len(lines) <= 3 or size <= 60:
            break
        size -= 6
    line_h = size * 1.12
    y_last = VIDEO_Y + W - 60                         # centre of the last line
    for li, line in enumerate(lines):
        texts = list(line)
        texts[0] = "\u201c" + texts[0] if li == 0 else texts[0]
        texts[-1] = texts[-1] + "\u201d" if li == len(lines) - 1 else texts[-1]
        widths = [d.textlength(t, font=f) for t in texts]
        x = (W - sum(widths) - space * (len(texts) - 1)) / 2
        y = y_last - (len(lines) - 1 - li) * line_h
        for t, wdt, w in zip(texts, widths, line):
            color = T["cap_hi"] if w.strip(".,!?") in hi else WHITE
            d.text((x, y), t, font=f, fill=color, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
            x += wdt + space
    out = os.path.join(base, f"{clip_id} - {clip['name']} - cover.jpg")
    im.convert("RGB").save(out, quality=92)
    embed_cover(base, clip)
    print(out)


def preview(spec_path, clip_id, theme, t, out):
    """One still frame at t seconds into the clip, in the given theme (needs a rendered aligned.json)."""
    spec, clip, base, work = load(spec_path, clip_id)
    T.update(THEMES[theme])
    t = float(t)
    ws = [w for w in json.load(open(os.path.join(work, f"{clip_id}.aligned.json"))) if not w.get("skip")]
    tmp = tempfile.mkdtemp(prefix="preview-", dir=work)
    frame = os.path.join(tmp, "frame.png")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(secs(clip["start"]) + t), "-i", spec["video"],
         "-frames:v", "1", frame])
    x0, y0, x1, y1 = spec["picture"]
    side = y1 - y0
    cx = max(x0, min(x1 - side, int(clip["center_x"] - side / 2)))
    vid = Image.open(frame).crop((cx, y0, cx + side, y0 + side)).resize((W, W), Image.LANCZOS)
    background(spec, clip, os.path.join(tmp, "bg.png"))
    name_tag(spec, clip, os.path.join(tmp, "tag.png"))
    im = Image.open(os.path.join(tmp, "bg.png")).convert("RGBA")
    im.paste(vid, (0, VIDEO_Y))
    im.alpha_composite(Image.open(os.path.join(tmp, "tag.png")))
    for g in chunks(ws):
        if g[0]["t0"] <= t <= g[-1]["t1"] + 0.3:
            hi = max(i for i, w in enumerate(g) if w["t0"] <= t) if g[0]["t0"] <= t else 0
            caption_png(g, hi, os.path.join(tmp, "cap.png"), font(FONT_HEAVY, CAP_SIZE))
            im.alpha_composite(Image.open(os.path.join(tmp, "cap.png")))
            break
    im.convert("RGB").save(out)
    print(out)


if __name__ == "__main__":
    cmds = {"words": (words, 4), "render": (render, 4), "cover": (cover, 4), "preview": (preview, 7)}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds or len(sys.argv) != cmds[sys.argv[1]][1]:
        sys.exit(__doc__)
    cmds[sys.argv[1]][0](*sys.argv[2:])
