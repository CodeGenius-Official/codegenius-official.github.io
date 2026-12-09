"""Cut each HKICO paper into ONE IMAGE PER QUESTION for the practice site.

Run:  python -I render_questions.py
Output: q/<set>-qNN.jpg      the question (text, figures, options)
        q/<set>-ctxNN.jpg    shared scene for a group of questions ("Refer to the following scene...")

Question starts are found from the PDF text ("7. What is..."), so the crops follow the real layout.
A question that runs over a page break (Prelim Q11, Q13) is stitched from both pages.
"""
import os
import re
import pymupdf
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
OUT = os.path.join(HERE, "q")
ZOOM = 2.2
PAD_X = 0.04      # horizontal margin trimmed on each side (fraction of width)
GAP = 6           # pt of space kept above a question start
Q_X_MAX = 110     # a question number must start left of this x (pt)

# set -> pdf, first page, last page, top cut, bottom cut (fractions of page height),
#        groups {head question: [questions that reuse its scene]}
SETS = {
    "scratch": dict(pdf="HKICO 2019-2020_Mock_Heat_Scratch.pdf", pages=(3, 21), top=0.105, bottom=1.0,
                    n=20, groups={7: [8], 12: [13, 14], 15: [16, 17]}),
    "scratch-prelim21": dict(pdf="Scratch_2021-2022_Preliminary.pdf", pages=(2, 5), top=0.065, bottom=0.912,
                             n=16, groups={9: [10], 14: [15]}),
}


def trim_bottom(img, pad=18):
    box = ImageChops.difference(img, Image.new("RGB", img.size, (255, 255, 255))).getbbox()
    return img.crop((0, 0, img.width, min(img.height, box[3] + pad))) if box else img


def find_marks(page, expected, top_y):
    """Return ([(y, qnum)], [refer_y]) for lines in reading order below top_y."""
    marks, refers = [], []
    lines = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if txt:
                lines.append((ln["bbox"][1], ln["bbox"][0], txt))
    for y, x, txt in sorted(lines):
        if y < top_y - 12:   # small tolerance: a "Refer to" line can sit right at the cut
            continue
        if txt.startswith("Refer to the following"):
            refers.append(y)
            continue
        m = re.match(r"^(\d{1,2})\.\s", txt + " ")
        if m and x < Q_X_MAX and int(m.group(1)) == expected:
            marks.append((y, expected))
            expected += 1
    return marks, refers, expected


def shot(page, y0, y1, zoom=ZOOM):
    r = page.rect
    clip = pymupdf.Rect(r.width * PAD_X, y0, r.width * (1 - PAD_X), y1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def stack(parts):
    w = max(p.width for p in parts)
    out = Image.new("RGB", (w, sum(p.height for p in parts)), (255, 255, 255))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


def build(sid, cfg):
    doc = pymupdf.open(os.path.join(SRC, cfg["pdf"]))
    first, last = cfg["pages"]
    expected = 1
    # per page: list of segments [(kind, y0, y1, qnum_or_None)]
    segs = {}   # q -> list of images (in order)
    ctxs = {}   # head q -> image
    carry = None  # question still open at the bottom of the previous page
    for pno in range(first, last + 1):
        page = doc[pno - 1]
        H = page.rect.height
        top_y, bot_y = H * cfg["top"], H * cfg["bottom"]
        marks, refers, expected = find_marks(page, expected, top_y)
        # content before the first marker continues the previous page's last question
        first_marker = min([m[0] for m in marks[:1]] + refers[:1] + [bot_y])
        if carry is not None and first_marker - top_y > 25:
            segs[carry].append(shot(page, top_y - 5, first_marker - GAP))
        # starting y of each question = its own mark, or the "Refer to" line that precedes it
        starts = []
        for y, q in marks:
            s = y
            prior = [r for r in refers if r < y and all(r > m[0] for m in marks if m[0] < y)]
            if prior:
                s = prior[-1]
                ctxs[q] = shot(page, s - GAP, y - GAP)   # scene only
            starts.append((s, q))
        for i, (s, q) in enumerate(starts):
            e = starts[i + 1][0] if i + 1 < len(starts) else bot_y
            segs.setdefault(q, []).append(shot(page, max(top_y, s - GAP), e - GAP if i + 1 < len(starts) else e))
        carry = starts[-1][1] if starts else carry
    os.makedirs(OUT, exist_ok=True)
    for q in range(1, cfg["n"] + 1):
        if q not in segs:
            raise SystemExit(f"{sid}: question {q} not found")
        img = trim_bottom(stack(segs[q]))
        img.save(os.path.join(OUT, f"{sid}-q{q:02d}.jpg"), quality=84, optimize=True)
        print(f"{sid} Q{q}: {img.size}")
    for q, img in ctxs.items():
        trim_bottom(img).save(os.path.join(OUT, f"{sid}-ctx{q:02d}.jpg"), quality=84, optimize=True)
        print(f"{sid} scene for Q{q}")


if __name__ == "__main__":
    for sid, cfg in SETS.items():
        build(sid, cfg)
