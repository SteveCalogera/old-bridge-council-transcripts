import sys, re, subprocess, pymupdf, pathlib, tempfile, os
OCR = sys.argv[1]; MAXP = int(sys.argv[2])
for f in sys.argv[3:]:
    pdf = pathlib.Path(f); out = pdf.with_suffix('.txt')
    if out.exists(): continue
    doc = pymupdf.open(pdf); n = min(len(doc), MAXP)
    texts = [doc[i].get_text().strip() for i in range(n)]
    scanned = [i for i, t in enumerate(texts) if len(t) < 50]
    if scanned:
        sub = pymupdf.open(); sub.insert_pdf(doc, from_page=0, to_page=n-1)
        tmp = tempfile.mktemp(suffix='.pdf'); sub.save(tmp)
        o = subprocess.run([OCR, tmp], capture_output=True, text=True).stdout; os.remove(tmp)
        parts = re.split(r"^=== Page (\d+) ===\n", o, flags=re.M)
        pages = {int(parts[i]): parts[i+1].strip() for i in range(1, len(parts), 2)}
        for i in scanned: texts[i] = pages.get(i+1, '')
    out.write_text(f'[first {n} of {len(doc)} pages]\n' + ''.join(f'\n=== Page {i+1}{" (OCR)" if i in scanned else ""} ===\n{t}\n' for i, t in enumerate(texts)))
    print(n, 'of', len(doc), 'pages;', len(scanned), 'ocr', pdf.name, flush=True)
