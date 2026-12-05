import sys, re, subprocess, pymupdf, pathlib
OCR = sys.argv[1]
for f in sys.argv[2:]:
    pdf = pathlib.Path(f)
    out = pdf.with_suffix('.txt')
    if out.exists(): continue
    doc = pymupdf.open(pdf)
    texts = [p.get_text().strip() for p in doc]
    scanned = [i for i, t in enumerate(texts) if len(t) < 50]
    if scanned:
        o = subprocess.run([OCR, str(pdf)], capture_output=True, text=True).stdout
        parts = re.split(r"^=== Page (\d+) ===\n", o, flags=re.M)
        pages = {int(parts[i]): parts[i+1].strip() for i in range(1, len(parts), 2)}
        for i in scanned: texts[i] = pages.get(i+1, '')
    out.write_text(''.join(f'\n=== Page {i+1}{" (OCR)" if i in scanned else ""} ===\n{t}\n' for i, t in enumerate(texts)))
    print(len(texts), 'pages', len(scanned), 'ocr', pdf.name)
