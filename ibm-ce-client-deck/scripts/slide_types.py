"""Slide types ("recipes") for the IBM CE Intro template.

Each type names the template slide it starts from (`base`, a 1-based slide number in
templates/IBM_CE_Intro_presentation.pptx), a schema used to validate the spec, and a
render function that rewrites that slide.

See reference/slide-types.md for the human-readable catalog.
"""
from dataclasses import dataclass, field
from typing import Callable

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

from deck_lib import (count_lines, BLACK, BLUE, BLUE10, BLUE70, COVER_EYEBROW_PREFIX, COVER_TITLE, EXTLT, EYEBROW, GRAY30,
                      GRAY50, GRAY70, LIGHT, REG, RIGHT_EDGE, SMBLD, TITLE, WHITE, BAND_LIST_PREFIX, bullets, card,
                      check_circle, clone_shape, dot, find, find_opt, find_prefix, hline, keep_only, line, note,
                      parse_emphasis, pill, rect, remove, set_runs, set_text, status_pill, std_shapes, subtitle_box,
                      tb)


# ---------------------------------------------------------------- schema
@dataclass
class F:
    kind: str = "str"            # str | lines | list | bool | num | choice
    required: bool = True
    max: int = 0                 # max characters (str / each line)
    min_items: int = 0
    max_items: int = 0
    item: object = None          # dict schema for list of objects, or F for list of str
    choices: tuple = ()


def S(maxlen, required=True):
    return F("str", required, maxlen)


def validate(schema, data, path="slide"):
    """Return (errors, warnings). Over-length text is a warning (it may still fit); structure is an error."""
    errors, warns = [], []
    for key, f in schema.items():
        v = data.get(key)
        p = f"{path}.{key}"
        if v is None or v == "" or v == []:
            if f.required:
                errors.append(f"{p}: required")
            continue
        if f.kind == "str":
            if not isinstance(v, str):
                errors.append(f"{p}: must be a string")
            elif f.max and len(v) > f.max:
                warns.append(f"{p}: {len(v)} chars, recommended max {f.max} — may overflow")
        elif f.kind == "lines":
            lines = [v] if isinstance(v, str) else v
            if not isinstance(lines, list) or not all(isinstance(x, str) for x in lines):
                errors.append(f"{p}: string or list of strings")
            else:
                if f.max_items and len(lines) > f.max_items:
                    errors.append(f"{p}: at most {f.max_items} lines")
                for i, ln in enumerate(lines):
                    if f.max and len(ln) > f.max:
                        warns.append(f"{p}[{i}]: {len(ln)} chars, recommended max {f.max} per line")
        elif f.kind == "list":
            if not isinstance(v, list):
                errors.append(f"{p}: must be a list")
                continue
            if f.min_items and len(v) < f.min_items or f.max_items and len(v) > f.max_items:
                errors.append(f"{p}: needs {f.min_items}-{f.max_items} items, got {len(v)}")
            for i, it in enumerate(v):
                if isinstance(f.item, dict):
                    if not isinstance(it, dict):
                        errors.append(f"{p}[{i}]: must be an object")
                        continue
                    e, w = validate(f.item, it, f"{p}[{i}]")
                    errors += e
                    warns += w
                    unknown = set(it) - set(f.item)
                    if unknown:
                        warns.append(f"{p}[{i}]: unknown keys {sorted(unknown)} ignored")
                elif isinstance(f.item, F):
                    if not isinstance(it, str):
                        errors.append(f"{p}[{i}]: must be a string")
                    elif f.item.max and len(it) > f.item.max:
                        warns.append(f"{p}[{i}]: {len(it)} chars, recommended max {f.item.max}")
        elif f.kind == "choice":
            if v not in f.choices:
                errors.append(f"{p}: must be one of {f.choices}")
        elif f.kind == "bool":
            if not isinstance(v, bool):
                errors.append(f"{p}: must be true/false")
        elif f.kind == "num":
            if not isinstance(v, (int, float)):
                errors.append(f"{p}: must be a number")
    return errors, warns


@dataclass
class SlideType:
    base: int
    schema: dict
    render: Callable
    use_for: str = ""
    fields_common: dict = field(default_factory=dict)


TYPES = {}


def slide_type(name, base, schema, use_for):
    def deco(fn):
        TYPES[name] = SlideType(base, schema, fn, use_for)
        return fn
    return deco


def _title(slide, d, default_size=None):
    t = find(slide, TITLE)
    set_text(t, d["title"], size=d.get("title_size", default_size))
    return t


def _eyebrow(slide, d):
    set_text(find(slide, EYEBROW), d.get("eyebrow", " "))


def _note(slide, text):
    n = note(slide)
    if n is None:
        return
    if text:
        set_text(n, text)
    else:
        remove(n)


# ================================================================ cover / quote / end
COVER_TOP, COVER_LEAD, COVER_LNSPC = 0.72, 1.9, 0.8   # title box top, blank first line, 80% line spacing


def _lines_for(text, width, size):
    return count_lines(text, width, size, font=EXTLT)


def _fit_cover_text(text, width, size, max_lines):
    while size > 72 and _lines_for(text, width, size) > max_lines:
        size -= 8
    return size, _lines_for(text, width, size)


def _below_cover_text(size, n_lines):
    """Top of a card placed just under the big cover/quote text."""
    return max(7.4, COVER_TOP + COVER_LEAD + n_lines * size * 1.3 * COVER_LNSPC / 72 + 0.15)



@slide_type("cover", 1, {
    "eyebrow": S(60), "title": S(40), "subtitle": S(60, False), "date": S(30, False)},
    "Opening slide over the blue ribbon image.")
def r_cover(slide, d):
    title = [sh for sh in slide.shapes if sh.name == COVER_TITLE][0]
    size, lines = _fit_cover_text(d["title"], title.width / 914400, 132, max_lines=3)
    for p in title.text_frame.paragraphs:
        if p.runs:
            p.runs[0].text = d["title"]
            for r in p.runs[1:]:
                r.text = ""
            if size != 132:
                for r in p.runs:
                    r.font.size = Pt(size)
    eb = find_prefix(slide, COVER_EYEBROW_PREFIX)
    set_text(eb, d["eyebrow"])
    eb.width = Inches(16)
    lines = []
    if d.get("subtitle"):
        lines.append(d["subtitle"])
    if d.get("date"):
        lines.append([(d["date"], {"size": 28, "color": GRAY70})])
    if lines:
        sub_lines = count_lines(d.get("subtitle", ""), 11.9, 36) if d.get("subtitle") else 0
        h = 0.6 + 0.65 * sub_lines + (0.55 if d.get("date") else 0)
        y = _below_cover_text(size, n_lines=_lines_for(d["title"], title.width / 914400, size))
        card(slide, 0.35, y, 12.6, h, alpha=82)
        tb(slide, 0.75, y + 0.3, 11.9, h - 0.45, lines, size=36, font=LIGHT, space_after=10)


@slide_type("quote", 1, {
    "eyebrow": S(40), "quote": S(90), "response": S(90, False), "response_note": S(70, False)},
    "A single stakeholder statement (a quote, a principle) and your one-line response.")
def r_quote(slide, d):
    title = [sh for sh in slide.shapes if sh.name == COVER_TITLE][0]
    q = d["quote"]
    if not q.startswith("“"):
        q = "“" + q.strip('"') + "”"
    size, _ = _fit_cover_text(q, title.width / 914400, 132, max_lines=4)
    for p in title.text_frame.paragraphs:
        if p.runs:
            p.runs[0].text = q
            for r in p.runs[1:]:
                r.text = ""
            if size != 132:
                for r in p.runs:
                    r.font.size = Pt(size)
    set_text(find_prefix(slide, COVER_EYEBROW_PREFIX), d["eyebrow"])
    if d.get("response"):
        lines = [d["response"]]
        n = count_lines(d["response"], 11.9, 40)
        h = 0.75 + 0.72 * n
        if d.get("response_note"):
            lines.append([(d["response_note"], {"size": 28, "color": GRAY70})])
            h += 0.25 + 0.5 * count_lines(d["response_note"], 11.9, 28)
        y = _below_cover_text(size, n_lines=_lines_for(q, title.width / 914400, size))
        card(slide, 0.35, y, 12.6, h, alpha=82)
        tb(slide, 0.75, y + 0.35, 11.9, h - 0.5, lines, size=40, font=LIGHT, space_after=18)


@slide_type("end", 9, {}, "Closing IBM logo slide. Always last.")
def r_end(slide, d):
    pass


# ================================================================ agenda
@slide_type("agenda", 5, {
    "eyebrow": S(30), "title": S(28),
    "items": F("list", min_items=2, max_items=4, item={"head": S(22), "body": S(110)})},
    "Agenda / sections overview, 2-4 numbered columns.")
def r_agenda(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "Rectangle 28")])
    _eyebrow(slide, d)
    _title(slide, d)
    n = len(d["items"])
    step = 26.4 / 4 if n == 4 else 25.3 / n
    for i, it in enumerate(d["items"]):
        x = 0.61 + i * step
        tb(slide, x, 5.0, step - 0.8, 1.4, f"{i + 1:02d}", size=96, font=EXTLT, color=BLUE)
        tb(slide, x, 7.0, step - 0.8, 0.8, it["head"], size=36, font=REG)
        tb(slide, x, 7.9, step - 1.0, 3.2, it["body"], size=28, font=LIGHT, color=GRAY70)


# ================================================================ stats
@slide_type("stats", 2, {
    "eyebrow": S(30), "title": S(30), "subtitle": S(170, False),
    "stats": F("list", min_items=2, max_items=3, item={"value": S(4), "label": S(100)})},
    "Two or three headline numbers in the blue band, with a framing sentence above.")
def r_stats(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "Picture 2"), subtitle_box(slide)])
    _note(slide, None)
    _eyebrow(slide, d)
    _title(slide, d)
    set_text(subtitle_box(slide), d.get("subtitle") or " ")
    for i, st in enumerate(d["stats"]):
        x = 0.61 + i * 5.0
        tb(slide, x, 8.35, 4.6, 1.6, st["value"], size=120, font=EXTLT)
        tb(slide, x, 10.25, 4.4, 2.6, st["label"], size=26, font=LIGHT)


# ================================================================ timeline
@slide_type("timeline", 4, {
    "eyebrow": S(30), "title": S(30),
    "milestones": F("list", min_items=3, max_items=10, item={
        "date": S(20), "text": S(80), "tone": F("choice", False, choices=("positive", "negative"))}),
    "phases": F("list", False, max_items=3, item={
        "label": S(30), "from": F("num"), "to": F("num"),
        "tone": F("choice", False, choices=("positive", "negative"))})},
    "Chronology of an engagement, 3-10 milestones alternating above/below a line.")
def r_timeline(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "流程 38")])
    _eyebrow(slide, d)
    _title(slide, d)
    ms = d["milestones"]
    n = len(ms)
    LY, x0, w = 9.55, 1.1, 4.1
    step = (25.8 - w - x0) / (n - 1)
    hline(slide, 0.86, LY, RIGHT_EDGE, color=GRAY50, width=1.5)
    xs = []
    for i, m in enumerate(ms):
        cx = x0 + i * step
        xs.append(cx)
        neg = m.get("tone") == "negative"
        c = GRAY70 if neg else BLUE
        if i % 2 == 0:
            line(slide, cx, 7.0, cx, LY, color=c, width=1.0)
            tb(slide, cx + 0.15, 6.85, w, 0.45, m["date"], size=22, font=REG, color=c)
            tb(slide, cx + 0.15, 7.35, w, 1.9, m["text"], size=22, font=LIGHT)
        else:
            line(slide, cx, LY, cx, 12.3, color=c, width=1.0)
            tb(slide, cx + 0.15, 10.0, w, 0.45, m["date"], size=22, font=REG, color=c)
            tb(slide, cx + 0.15, 10.5, w, 1.9, m["text"], size=22, font=LIGHT)
        dot(slide, cx, LY, 0.32, WHITE if neg else c, line_c=c)
    for ph in d.get("phases") or []:
        a, b = int(ph["from"]), int(ph["to"])
        a, b = max(0, min(a, n - 1)), max(0, min(b, n - 1))
        c = GRAY70 if ph.get("tone") == "negative" else BLUE
        x_end = RIGHT_EDGE if b == n - 1 else xs[b] + step * 0.7
        hline(slide, xs[a] - (0.1 if a else 0), 13.05, x_end, color=c, width=2)
        tb(slide, xs[a] - (0.1 if a else 0), 13.2, 9, 0.5, ph["label"], size=22, font=REG, color=c)


# ================================================================ columns4
@slide_type("columns4", 10, {
    "title": S(30), "intro": S(170), "callout": S(140, False), "callout_lead": S(20, False),
    "columns": F("list", min_items=4, max_items=4, item={"head": S(22), "tag": S(34), "body": S(220)})},
    "Exactly four findings/issues/pillars, each with a short tag and a body using **emphasis**.")
def r_columns4(slide, d):
    for sh in list(slide.shapes):
        if sh.shape_type == 13:
            remove(sh)
    ph = {p.placeholder_format.idx: p for p in slide.placeholders}
    set_text(ph[0], d["title"])
    desc = [sh for sh in slide.shapes if sh.name == "Titre 1" and not sh.is_placeholder][0]
    set_text(desc, d["intro"])
    tags = sorted([sh for sh in slide.shapes if sh.name.startswith("ZoneTexte")], key=lambda z: z.left)
    heads = sorted([ph[i] for i in (33, 34, 36, 38)], key=lambda z: z.left)
    bodies = sorted([ph[i] for i in (12, 13, 17, 18)], key=lambda z: z.left)
    for x, h, t, b, col in zip([0.59, 7.26, 13.93, 20.60], heads, tags, bodies, d["columns"]):
        set_text(h, col["head"])
        h.left, h.top, h.width = Inches(x), Inches(7.56), Inches(6.0)
        set_text(t, col["tag"])
        t.left, t.top, t.width = Inches(x), Inches(8.28), Inches(6.0)
        set_runs(b, parse_emphasis(col["body"]))
        b.left, b.top, b.width, b.height = Inches(x), Inches(9.0), Inches(5.6), Inches(5.0)
    if d.get("callout"):
        segs = []
        if d.get("callout_lead"):
            segs.append((d["callout_lead"] + " ", {"font": REG}))
        segs.append((d["callout"], {}))
        tb(slide, 13.93, 1.45, 11.9, 3.0, [segs], size=36, font=EXTLT)


# ================================================================ table
@slide_type("table", 2, {
    "eyebrow": S(30), "title": S(32), "subtitle": S(110, False),
    "col_headers": F("list", False, min_items=2, max_items=3, item=F("str", max=30)),
    "rows": F("list", min_items=2, max_items=8, item={
        "need": S(34), "detail": S(140), "highlight": F("bool", False),
        "status": F("choice", False, choices=("New", "Partial", "Open"))}),
    "footnote": S(150, False)},
    "Two-column mapping (need -> answer), up to 8 rows; optional status chips and one highlighted row.")
def r_table(slide, d):
    keep_only(slide, std_shapes(slide) + [subtitle_box(slide)])
    _eyebrow(slide, d)
    _title(slide, d)
    set_text(subtitle_box(slide), d.get("subtitle") or " ")
    _note(slide, d.get("footnote"))
    rows = d["rows"]
    has_status = any(r.get("status") for r in rows)
    hdr = d.get("col_headers") or ["Your need", "What it means", "Status"]
    TY = 5.7
    C1, C2, C3 = 0.61, 8.0, 23.6
    detail_w = (C3 - C2 - 0.5) if has_status else 17.7
    tb(slide, C1, TY, 6.5, 0.45, hdr[0], size=22, font=REG, color=GRAY70)
    tb(slide, C2, TY, 15, 0.45, hdr[1], size=22, font=REG, color=GRAY70)
    if has_status:
        tb(slide, C3, TY, 2.5, 0.45, hdr[2] if len(hdr) > 2 else "Status", size=22, font=REG, color=GRAY70)
    RH = min(1.3, 7.45 / len(rows))
    y = TY + 0.55
    hline(slide, C1, y, RIGHT_EDGE, color=GRAY50, width=1.25)
    for r in rows:
        hi = r.get("highlight")
        if hi:
            rect(slide, C1, y + 0.04, RIGHT_EDGE - C1, RH - 0.08, fill=BLUE10)
        tb(slide, C1 + (0.2 if hi else 0), y + 0.1, 7.0, RH - 0.2, r["need"], size=24, font=REG,
           color=BLUE70 if hi else BLACK, anchor=MSO_ANCHOR.MIDDLE)
        tb(slide, C2, y + 0.1, detail_w, RH - 0.2, r["detail"], size=22, font=REG if hi else LIGHT,
           anchor=MSO_ANCHOR.MIDDLE)
        if has_status and r.get("status"):
            status_pill(slide, C3, y + (RH - 0.56) / 2, r["status"])
        y += RH
        hline(slide, C1, y, RIGHT_EDGE)


# ================================================================ themes (2x2 bullets)
@slide_type("themes", 5, {
    "eyebrow": S(30), "title": S(30), "subtitle": S(110, False),
    "themes": F("list", min_items=2, max_items=4, item={
        "head": S(36), "tag": S(45, False), "tag_tone": F("choice", False, choices=("blue", "gray")),
        "bullets": F("list", min_items=1, max_items=3, item=F("str", max=90))})},
    "Key points grouped into 2-4 themes with short bullets (status summaries, open requests).")
def r_themes(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "Rectangle 28")])
    _eyebrow(slide, d)
    _title(slide, d)
    if d.get("subtitle"):
        tb(slide, 0.61, 3.75, 24, 0.6, d["subtitle"], size=28, font=LIGHT, color=GRAY70)
    for i, th in enumerate(d["themes"]):
        x = 0.61 + (i % 2) * 13.0
        y = 5.2 + (i // 2) * 4.3
        hline(slide, x, y, x + 12.3, color=GRAY50, width=1.25)
        tb(slide, x, y + 0.35, 12.3, 0.6, th["head"], size=36, font=REG)
        off = 1.1
        if th.get("tag"):
            tb(slide, x, y + 1.1, 12.3, 0.45, th["tag"], size=24, font=REG, italic=True,
               color=BLUE if th.get("tag_tone", "blue") == "blue" else GRAY70)
            off = 1.75
        bullets(slide, x, y + off, 12.0, 2.2, th["bullets"], size=26)


# ================================================================ hub diagram
@slide_type("hub", 3, {
    "eyebrow": S(30), "title": S(20), "subtitle": S(100, False), "sources_label": S(20, False),
    "sources": F("list", min_items=3, max_items=5, item=F("str", max=28)),
    "hub_title": S(36),
    "capabilities": F("list", min_items=2, max_items=3, item={"label": S(10), "text": S(55)}),
    "band": S(80, False)},
    "Many sources flowing into one platform/capability (control plane, gateway, hub).")
def r_hub(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "Rectangle 28"), find(slide, "Picture 46")])
    _eyebrow(slide, d)
    _title(slide, d)
    if d.get("subtitle"):
        tb(slide, 0.61, 3.7, 16.5, 1.2, d["subtitle"], size=32, font=LIGHT)
    if d.get("sources_label"):
        tb(slide, 0.61, 5.35, 6, 0.5, d["sources_label"], size=24, font=REG, color=BLUE70)
    srcs = d["sources"]
    BOXX, BOXY, BOXW, BOXH = 8.0, 6.05, 8.7, 5.44
    gap, ph_ = 0.32, 0.8
    total = len(srcs) * ph_ + (len(srcs) - 1) * gap
    y0 = BOXY + (BOXH - total) / 2
    mid = len(srcs) // 2
    for i, name in enumerate(srcs):
        yy = y0 + i * (ph_ + gap)
        pill(slide, 0.61, yy, 5.6, ph_, name, WHITE, BLUE, BLACK, size=22, font=LIGHT)
        line(slide, 6.21, yy + ph_ / 2, BOXX - 0.05, BOXY + BOXH / 2, color=BLUE, width=1.5, arrow=(i == mid))
    rect(slide, BOXX, BOXY, BOXW, BOXH, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06, name="Hub")
    tb(slide, BOXX + 0.5, BOXY + 0.4, BOXW - 1, 0.6, d["hub_title"], size=30, font=REG)
    for i, cap in enumerate(d["capabilities"]):
        yy = BOXY + 1.35 + i * 1.3
        tb(slide, BOXX + 0.5, yy, 2.2, 1.0, cap["label"], size=24, font=SMBLD, bold=True, color=BLUE)
        tb(slide, BOXX + 2.7, yy, BOXW - 3.2, 1.1, cap["text"], size=24, font=LIGHT)
    if d.get("band"):
        pill(slide, 0.61, 12.15, 16.09, 0.85, d["band"], BLUE, None, WHITE, size=22, font=REG)


# ================================================================ comparison (before / now)
@slide_type("comparison", 8, {
    "eyebrow": S(30), "title": S(20), "lead": S(95), "body": S(180, False),
    "chips_label": S(30, False), "chips": F("list", False, max_items=2, item=F("str", max=24)),
    "chips_note": S(120, False), "before_label": S(28), "after_label": S(34),
    "rows": F("list", min_items=2, max_items=4, item={"label": S(24), "before": S(75), "after": S(70)})},
    "Introduce a role/model on the left; before -> now comparison rows on the right.")
def r_comparison(slide, d):
    keep_only(slide, std_shapes(slide) + [find(slide, "Rectangle 15")])
    _eyebrow(slide, d)
    _title(slide, d)
    tb(slide, 0.61, 4.3, 8.9, 2.2, d["lead"], size=36, font=LIGHT)
    if d.get("body"):
        tb(slide, 0.61, 6.75, 8.6, 2.4, d["body"], size=24, font=LIGHT, color=GRAY70)
    if d.get("chips_label"):
        tb(slide, 0.61, 9.55, 8.6, 0.5, d["chips_label"], size=22, font=REG, color=BLUE70)
    for i, chip in enumerate(d.get("chips") or []):
        pill(slide, 0.61 + i * 4.39, 10.2, 4.2, 0.75, chip, WHITE, BLUE, BLACK, size=22, font=REG)
    if d.get("chips_note"):
        tb(slide, 0.61, 11.2, 8.6, 1.9, d["chips_note"], size=22, font=LIGHT, color=GRAY70)
    BX, NX = 10.4, 17.55
    tb(slide, BX, 4.35, 6.5, 0.5, d["before_label"], size=24, font=REG, color=GRAY70)
    tb(slide, NX, 4.35, 8.4, 0.5, d["after_label"], size=24, font=REG, color=BLUE70)
    rows = d["rows"]
    RH = min(2.1, 8.4 / len(rows))
    y = 5.05
    for r in rows:
        hline(slide, BX, y, RIGHT_EDGE, color=GRAY30)
        tb(slide, BX, y + 0.2, 6.6, 0.45, r["label"], size=20, font=REG, color=GRAY70)
        tb(slide, BX, y + 0.7, 6.4, RH - 0.8, r["before"], size=24, font=LIGHT, color=GRAY70)
        rect(slide, NX, y + 0.2, 8.4, RH - 0.4, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
        tb(slide, NX + 0.35, y + 0.2, 7.7, RH - 0.4, r["after"], size=26, font=REG, anchor=MSO_ANCHOR.MIDDLE)
        line(slide, BX + 6.55, y + RH / 2 + 0.1, NX - 0.15, y + RH / 2 + 0.1, color=BLUE, width=1.5, arrow=True)
        y += RH


# ================================================================ phases
@slide_type("phases", 4, {
    "eyebrow": S(30), "title": F("lines", max=26, max_items=2),
    "phases": F("list", min_items=3, max_items=5, item={
        "head": S(10), "lead": S(50), "detail": S(100), "owner": S(18, False), "gate": S(32, False)}),
    "footnote": S(90, False)},
    "A 3-5 step plan with owners and gates (proposal, engagement plan).")
def r_phases(slide, d):
    pill_el = next(sh for sh in slide.shapes if "coins" in sh.name)._element
    import copy as _c
    pill_xml = _c.deepcopy(pill_el)
    keep_only(slide, std_shapes(slide) + [find(slide, "流程 38")])
    _eyebrow(slide, d)
    _title(slide, d)
    n = len(d["phases"])
    step = 25.3 / n
    w = step - 0.45
    for i, ph in enumerate(d["phases"]):
        x = 0.86 + i * step
        tb(slide, x, 5.7, 1.5, 0.5, f"{i + 1:02d}", size=24, font=REG, color=BLUE)
        tb(slide, x, 6.2, w, 0.9, ph["head"], size=48, font=REG)
        tb(slide, x, 7.35, w - 0.1, 1.9, ph["lead"], size=30, font=LIGHT)
        tb(slide, x, 9.3, w - 0.2, 2.0, ph["detail"], size=22, font=LIGHT, color=GRAY70)
        for j, key in enumerate(("owner", "gate")):
            if ph.get(key):
                shp = clone_shape(slide, pill_xml, x, 11.55 + j * 0.8, min(4.3, w - 0.3), 0.62)
                set_text(shp, ph[key])
    if d.get("footnote"):
        tb(slide, 0.86, 13.35, 20, 0.5, d["footnote"], size=22, font=LIGHT, italic=True, color=GRAY70)


# ================================================================ checklist
@slide_type("checklist", 2, {
    "eyebrow": S(30), "title": S(30), "subtitle": S(110, False),
    "items": F("list", min_items=3, max_items=5, item={"label": S(12), "text": S(110)})},
    "Numbered rows with a check mark: deliverables, commitments, acceptance criteria.")
def r_checklist(slide, d):
    keep_only(slide, std_shapes(slide) + [subtitle_box(slide)])
    _note(slide, None)
    _eyebrow(slide, d)
    _title(slide, d)
    set_text(subtitle_box(slide), d.get("subtitle") or " ")
    y = 6.05
    for i, it in enumerate(d["items"]):
        tb(slide, 0.61, y, 1.0, 1.15, f"{i + 1:02d}", size=24, font=REG, color=BLUE, anchor=MSO_ANCHOR.MIDDLE)
        tb(slide, 1.6, y, 3.6, 1.15, it["label"], size=34, font=REG, anchor=MSO_ANCHOR.MIDDLE)
        rect(slide, 5.4, y, 20.55, 1.15, fill=BLUE10, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
        check_circle(slide, 6.05, y + 0.575)
        tb(slide, 6.75, y, 18.9, 1.15, it["text"], size=26, font=LIGHT, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.55


# ================================================================ grid4 (2x2 next to image)
@slide_type("grid4", 6, {
    "eyebrow": S(30), "title": F("lines", max=30, max_items=2),
    "items": F("list", min_items=4, max_items=4, item={"head": S(24), "body": S(95)}),
    "footnote": S(130, False)},
    "Four short commitments/benefits in a 2x2 grid beside the coins image.")
def r_grid4(slide, d):
    _eyebrow(slide, d)
    t = find(slide, TITLE)
    two = isinstance(d["title"], list) and len(d["title"]) > 1
    set_text(t, d["title"], size=d.get("title_size", 80 if two else None))
    hs = sorted([sh for sh in slide.shapes if sh.name == "Text Placeholder 1"], key=lambda z: (round(z.top / 914400), z.left))
    bs = sorted([sh for sh in slide.shapes if sh.name == "Text Placeholder 7"], key=lambda z: (round(z.top / 914400), z.left))
    if two:
        t.top = Inches(1.55)
        for sh in hs + bs:
            sh.top = sh.top + Inches(0.7)
    for h, b, it in zip(hs, bs, d["items"]):
        set_text(h, it["head"], size=36)
        set_text(b, it["body"])
    _note(slide, d.get("footnote"))


# ================================================================ needs (+ next step)
@slide_type("needs", 7, {
    "eyebrow": S(30), "title": S(24),
    "items": F("list", min_items=4, max_items=4, item={"head": S(20), "body": S(95)}),
    "next_step": S(130, False), "after": S(120, False),
    "next_label": S(16, False), "after_label": S(16, False)},
    "What we need from the client (4 items) plus an optional next-step / and-after card. Use as the closing ask.")
def r_needs(slide, d):
    _eyebrow(slide, d)
    _title(slide, d)
    groups = sorted([sh for sh in slide.shapes if sh.name in ("Group 1", "Group 2", "Group 3", "Group 4")],
                    key=lambda z: z.left)
    body_bottom = 0
    for g, it in zip(groups, d["items"]):
        txt = sorted([sh for sh in g.shapes if sh.has_text_frame], key=lambda z: z.top)
        set_text(txt[0], it["head"])
        set_text(txt[1], it["body"])
        off = (txt[1].top - g.top) / 914400 if txt[1].top >= g.top else 0.93
        g.top = Inches(4.05)
        n = count_lines(it["body"], txt[1].width / 914400 - 0.2, 32, font=EXTLT)
        body_bottom = max(body_bottom, 4.05 + off + n * 32 * 1.3 / 72)
    if d.get("next_step") or d.get("after"):
        cy = max(7.35, body_bottom + 0.25)
        card(slide, 0.35, cy, 20.3, 2.05)
        dy = cy - 7.35
        if d.get("next_step"):
            tb(slide, 0.8, 7.6 + dy, 9.2, 1.7, [[(d.get("next_label", "Next step"), {"font": REG, "color": BLUE70})],
                                           d["next_step"]], size=24, font=LIGHT, space_after=4)
        if d.get("after"):
            tb(slide, 10.7, 7.6 + dy, 9.6, 1.7, [[(d.get("after_label", "And after"), {"font": REG, "color": BLUE70})],
                                            d["after"]], size=24, font=LIGHT, space_after=4)


# ================================================================ ask (standalone)
@slide_type("ask", 8, {
    "eyebrow": S(30), "title": S(20), "request": S(140), "after_label": S(20, False), "after": S(140, False)},
    "Standalone call to action beside the blocks image (use 'needs' if you also list client requirements).")
def r_ask(slide, d):
    _eyebrow(slide, d)
    _title(slide, d)
    set_text(subtitle_box(slide), d["request"])
    after = find_prefix(slide, BAND_LIST_PREFIX)
    if d.get("after"):
        set_text(after, [d.get("after_label", "And after"), d["after"]])
    else:
        remove(after)
