#!/usr/bin/env python3
"""Automated QA for decks built from the IBM CE Intro template.

    python scripts/lint_deck.py out/deck.pptx                       # layout + package checks
    python scripts/lint_deck.py out/deck.pptx --client              # + client-safety scan
    python scripts/lint_deck.py out/deck.pptx --client --deny "Jane Doe" --deny-file names.txt
    python scripts/lint_deck.py out/deck.pptx --json report.json

Checks
  package   zip/XML integrity, content types, relationship targets
  layout    text overflowing its box, text off the slide, text blocks overlapping,
            fonts outside IBM Plex, very small type
  template  leftover template sample text
  client    (with --client) internal URLs, emails, support-case and RFE ids, internal phrases,
            and any --deny terms, in slide text and speaker notes

Text is measured with the real IBM Plex font files when they are installed (otherwise an
approximation), so overflow results are estimates: treat ERRORs as real, WARNs as "look at it".
Exit code 1 when any ERROR is found.
"""
import argparse
import glob
import json
import os
import re
import sys
import zipfile

from lxml import etree

EMU = 914400
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def q(ns, tag):
    return "{%s}%s" % (ns, tag)


# ------------------------------------------------------------------ fonts
FONT_DIRS = [
    "~/.fonts", "~/.local/share/fonts", "/usr/share/fonts", "/usr/local/share/fonts",
    "~/Library/Fonts", "/Library/Fonts", "/System/Library/Fonts",
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
]
WEIGHT_FILES = {
    "extlt": "ExtraLight", "extralight": "ExtraLight", "light": "Light", "thin": "Thin",
    "medm": "Medium", "medium": "Medium", "smbld": "SemiBold", "semibold": "SemiBold",
    "text": "Text", "bold": "Bold", "regular": "Regular",
}
ALLOWED_FONTS = {"IBM Plex Sans", "IBM Plex Sans Light", "IBM Plex Sans ExtLt", "IBM Plex Sans SmBld",
                 "IBM Plex Sans Medm", "IBM Plex Sans Text", "IBM Plex Sans Thin", "IBM Plex Serif ExtLt",
                 "IBM Plex Mono", "Segoe UI Symbol", "+mn-lt", "+mj-lt"}

_font_files = None
_font_cache = {}


def _scan_fonts():
    global _font_files
    if _font_files is not None:
        return _font_files
    _font_files = {}
    for d in FONT_DIRS:
        d = os.path.expanduser(d)
        if not d or not os.path.isdir(d):
            continue
        for f in glob.glob(os.path.join(d, "**", "IBMPlexSans-*.*"), recursive=True):
            if f.lower().endswith((".ttf", ".otf")):
                style = os.path.splitext(os.path.basename(f))[0].split("-", 1)[1]
                _font_files.setdefault(style, f)
    return _font_files


def _font(name, bold, size_pt):
    """PIL font at 1/10 scale units (we measure in points*10)."""
    files = _scan_fonts()
    style = "Regular"
    low = (name or "").lower()
    for k, v in WEIGHT_FILES.items():
        if low.endswith(k) or f" {k}" in low:
            style = v
            break
    if bold and style in ("Regular", "Text"):
        style = "Bold"
    elif bold and style in ("Light", "ExtraLight"):
        style = "SemiBold"
    key = (style, round(size_pt * 10))
    if key in _font_cache:
        return _font_cache[key]
    path = files.get(style) or files.get("Regular")
    f = None
    if path:
        try:
            from PIL import ImageFont
            f = ImageFont.truetype(path, max(1, round(size_pt * 10)))
        except Exception:  # noqa: BLE001
            f = None
    _font_cache[key] = f
    return f


def text_width_in(text, name, bold, size_pt):
    f = _font(name, bold, size_pt)
    if f is not None:
        return f.getlength(text) / 10 / 72.0
    return len(text) * size_pt * 0.55 / 72.0


def measuring_mode():
    return "IBM Plex font files" if _scan_fonts() else "approximate (IBM Plex not found)"


# ------------------------------------------------------------------ style resolution
class Resolver:
    """Resolve font size / face / line spacing through run -> shape lstStyle -> layout -> master."""

    def __init__(self, slide):
        self.slide = slide
        self.layout = slide.slide_layout
        self.master = self.layout.slide_master
        self.theme_minor = "IBM Plex Sans"

    @staticmethod
    def _lvl_prop(lststyle, lvl, getter):
        if lststyle is None:
            return None
        el = lststyle.find(q(A, f"lvl{lvl}pPr"))
        return getter(el) if el is not None else None

    @staticmethod
    def _sz(pPr):
        d = pPr.find(q(A, "defRPr"))
        return int(d.get("sz")) / 100 if d is not None and d.get("sz") else None

    @staticmethod
    def _face(pPr):
        d = pPr.find(q(A, "defRPr"))
        if d is None:
            return None
        lat = d.find(q(A, "latin"))
        return lat.get("typeface") if lat is not None else None

    @staticmethod
    def _lnspc(pPr):
        ls = pPr.find(q(A, "lnSpc"))
        if ls is None:
            return None
        pct = ls.find(q(A, "spcPct"))
        return int(pct.get("val")) / 100000 if pct is not None else None

    def _chain(self, shape, lvl, getter):
        txBody = shape._element.find(".//" + q(P, "txBody"))
        if txBody is None:
            txBody = shape._element.find(".//" + q(A, "txBody"))
        if txBody is not None:
            v = self._lvl_prop(txBody.find(q(A, "lstStyle")), lvl, getter)
            if v is not None:
                return v
        if shape.is_placeholder:
            idx = shape.placeholder_format.idx
            for src in (self.layout, self.master):
                for ph in src.placeholders:
                    if ph.placeholder_format.idx == idx or (idx == 0 and ph.placeholder_format.type == shape.placeholder_format.type):
                        tb_ = ph._element.find(".//" + q(P, "txBody"))
                        if tb_ is not None:
                            v = self._lvl_prop(tb_.find(q(A, "lstStyle")), lvl, getter)
                            if v is not None:
                                return v
            style = "titleStyle" if shape.placeholder_format.idx == 0 else "bodyStyle"
        else:
            style = "otherStyle"
        tx = self.master._element.find(".//" + q(P, "txStyles"))
        if tx is not None:
            st = tx.find(q(P, style))
            v = self._lvl_prop(st, lvl, getter)
            if v is not None:
                return v
        return None

    def size(self, shape, para, run_rpr):
        if run_rpr is not None and run_rpr.get("sz"):
            return int(run_rpr.get("sz")) / 100
        lvl = (para.level or 0) + 1
        return self._chain(shape, lvl, self._sz) or 18.0

    def face(self, shape, para, run_rpr):
        if run_rpr is not None:
            lat = run_rpr.find(q(A, "latin"))
            if lat is not None and lat.get("typeface"):
                return lat.get("typeface")
        lvl = (para.level or 0) + 1
        f = self._chain(shape, lvl, self._face)
        if not f or f.startswith("+"):
            return self.theme_minor
        return f

    def line_spacing(self, shape, para):
        pPr = para._p.find(q(A, "pPr"))
        if pPr is not None:
            v = self._lnspc(pPr)
            if v:
                return v
        return self._chain(shape, (para.level or 0) + 1, self._lnspc) or 1.0


# ------------------------------------------------------------------ geometry
def iter_shapes(shapes, off=(0, 0), scale=(1, 1), chOff=(0, 0)):
    """Yield (shape, x, y, w, h) in slide inches, flattening groups."""
    for sh in shapes:
        if sh.left is None:
            continue
        x = off[0] + (sh.left - chOff[0]) * scale[0]
        y = off[1] + (sh.top - chOff[1]) * scale[1]
        w = sh.width * scale[0]
        h = sh.height * scale[1]
        if sh.shape_type == 6:  # group
            xfrm = sh._element.find(q(P, "grpSpPr")).find(q(A, "xfrm"))
            co = xfrm.find(q(A, "chOff"))
            ce = xfrm.find(q(A, "chExt"))
            cx, cy = int(co.get("x")), int(co.get("y"))
            cw, ch = int(ce.get("cx")) or 1, int(ce.get("cy")) or 1
            yield from iter_shapes(sh.shapes, (x, y), (w / cw, h / ch), (cx, cy))
            continue
        yield sh, x / EMU, y / EMU, w / EMU, h / EMU


def _insets(shape):
    bp = shape.text_frame._txBody.find(q(A, "bodyPr"))
    g = lambda k, d: int(bp.get(k)) / EMU if bp is not None and bp.get(k) is not None else d  # noqa: E731
    return g("lIns", 0.1), g("tIns", 0.05), g("rIns", 0.1), g("bIns", 0.05)


def _autofit(shape):
    bp = shape.text_frame._txBody.find(q(A, "bodyPr"))
    if bp is None:
        return None
    if bp.find(q(A, "spAutoFit")) is not None:
        return "shape"
    if bp.find(q(A, "normAutofit")) is not None:
        return "shrink"
    return None


def measure(shape, w_in, res):
    """Return (text_height_in, leading_blank_in, lines) for a text shape."""
    l, t, r, b = _insets(shape)
    avail = max(0.1, w_in - l - r)
    total = 0.0
    lead_blank = 0.0
    seen_text = False
    n_lines = 0
    for para in shape.text_frame.paragraphs:
        pPr = para._p.find(q(A, "pPr"))
        marL = int(pPr.get("marL")) / EMU if pPr is not None and pPr.get("marL") else 0
        width = max(0.1, avail - marL)
        ls = res.line_spacing(shape, para)
        tokens = []
        max_sz = 0
        for run in para.runs:
            rpr = run._r.find(q(A, "rPr"))
            sz = res.size(shape, para, rpr)
            face = res.face(shape, para, rpr)
            bold = run.font.bold
            max_sz = max(max_sz, sz)
            for tok in re.findall(r"\S+\s*|\s+", run.text):
                tokens.append((tok, face, bold, sz))
        if not tokens:
            end = para._p.find(q(A, "endParaRPr"))
            sz = res.size(shape, para, end)
            h = sz * 1.3 * ls / 72
            total += h
            if not seen_text:
                lead_blank += h
            continue
        seen_text = True
        lines, cur = 1, 0.0
        for tok, face, bold, sz in tokens:
            tw = text_width_in(tok, face, bold, sz)
            core = text_width_in(tok.rstrip(), face, bold, sz)
            if cur > 0 and cur + core > width:
                lines += 1
                cur = tw
            else:
                cur += tw
        n_lines += lines
        sa = para.space_after.pt if para.space_after is not None else 0
        sb = para.space_before.pt if para.space_before is not None else 0
        total += lines * max_sz * 1.3 * ls / 72 + (sa + sb) / 72
    return total + t + b, lead_blank, n_lines


# ------------------------------------------------------------------ checks
TEMPLATE_LEFTOVERS = [
    "Turn AI potential", "Agentic AI. Built to run", "Core Strengths", "Intent Engineering",
    "From a defined business outcome", "Tangible Outcomes", "Framing & Discovery", "Bob-a-Thon", "Bob-a-thon",
    "Engagement  activities", "Engagement activities are here", "Strategy Designer", "half-day framing session",
    "Lorem", "ipsum", "TODO", "TBD", "XXX", "[insert", "Click to add", "Carbon Labs", "IBM Concert",
]
INTERNAL_URL = re.compile(r"(w3\.ibm\.com|github\.ibm\.com|ibm\.box\.com|ent\.box\.com|sharepoint\.com|"
                          r"lightning\.force\.com|salesforce\.com|aha\.io|slack\.com|jira[\w.-]*|"
                          r"ibm-my\.sharepoint|ibmsc\.)", re.I)
ANY_URL = re.compile(r"https?://\S+", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
CASE_ID = re.compile(r"\bTS0\d{8}\b")
RFE_ID = re.compile(r"\b[A-Z]{3,}-I-\d{2,}\b")
INTERNAL_PHRASES = re.compile(r"(internal only|ibm confidential|do not share|sales opportunity|qualif(y|ied) the"
                              r"|gainsight|asks of leadership|competitive (pressure|threat)|deal size|win/loss)", re.I)


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, check, slide, msg):
        self.items.append({"level": level, "check": check, "slide": slide, "msg": msg})

    @property
    def errors(self):
        return [i for i in self.items if i["level"] == "ERROR"]

    @property
    def warnings(self):
        return [i for i in self.items if i["level"] == "WARN"]


def check_package(path, rep):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        rep.add("ERROR", "package", 0, "not a valid zip/pptx")
        return False
    names = set(z.namelist())
    if "[Content_Types].xml" not in names:
        rep.add("ERROR", "package", 0, "missing [Content_Types].xml")
        return False
    ct = etree.fromstring(z.read("[Content_Types].xml"))
    CTNS = "http://schemas.openxmlformats.org/package/2006/content-types"
    defaults = {d.get("Extension").lower() for d in ct.findall(q(CTNS, "Default"))}
    overrides = {o.get("PartName").lstrip("/") for o in ct.findall(q(CTNS, "Override"))}
    for n in names:
        if n.endswith("/"):
            continue
        if n.endswith(".xml") or n.endswith(".rels"):
            try:
                etree.fromstring(z.read(n))
            except etree.XMLSyntaxError as e:
                rep.add("ERROR", "package", 0, f"{n}: XML error {e}")
        ext = n.rsplit(".", 1)[-1].lower()
        if n != "[Content_Types].xml" and n not in overrides and ext not in defaults:
            rep.add("ERROR", "package", 0, f"{n}: no content type")
    for o in overrides:
        if o not in names:
            rep.add("WARN", "package", 0, f"content type override for missing part {o}")
    RNS = "http://schemas.openxmlformats.org/package/2006/relationships"
    for n in names:
        if not n.endswith(".rels"):
            continue
        base = n.replace("_rels/", "").rsplit(".rels", 1)[0]
        for rel in etree.fromstring(z.read(n)).findall(q(RNS, "Relationship")):
            if rel.get("TargetMode") == "External":
                continue
            tgt = rel.get("Target")
            full = tgt.lstrip("/") if tgt.startswith("/") else os.path.normpath(
                os.path.join(os.path.dirname(base), tgt)).replace("\\", "/")
            if full not in names:
                rep.add("ERROR", "package", 0, f"{n}: relationship {rel.get('Id')} -> missing {full}")
    return True


def lint(path, client=False, deny=(), min_font=16):
    from pptx import Presentation
    rep = Report()
    if not check_package(path, rep):
        return rep, {}
    try:
        prs = Presentation(path)
    except Exception as e:  # noqa: BLE001
        rep.add("ERROR", "package", 0, f"python-pptx cannot open: {e}")
        return rep, {}
    SW, SH = prs.slide_width / EMU, prs.slide_height / EMU
    meta = {"slides": len(prs.slides), "slide_size_in": [round(SW, 2), round(SH, 2)], "measuring": measuring_mode(),
            "titles": [], "text": []}
    deny = [d for d in deny if d.strip()]

    for si, slide in enumerate(prs.slides, 1):
        res = Resolver(slide)
        has_footer = any((s.name or "").startswith("Footer") for s in slide.shapes)
        blocks = []
        slide_text = []
        for sh, x, y, w, h in iter_shapes(slide.shapes):
            if not sh.has_text_frame or not sh.text_frame.text.strip():
                continue
            text = sh.text_frame.text
            slide_text.append(text)
            name = sh.name or ""
            is_footer = name.startswith("Footer")
            th, lead, nlines = measure(sh, w, res)
            fit = _autofit(sh)
            anchor = (sh.text_frame._txBody.find(q(A, "bodyPr")).get("anchor") or "t")
            if fit == "shape" or th <= h:
                if anchor == "ctr" and fit != "shape":
                    top = y + (h - th) / 2
                elif anchor == "b" and fit != "shape":
                    top = y + h - th
                else:
                    top = y
            else:
                top = y if anchor == "t" else y + (h - th) / 2 if anchor == "ctr" else y + h - th
            bottom = top + th
            content_top = top + lead
            # overflow
            limit = h + 0.05 if sh.shape_type == 1 else h * 1.08 + 0.12
            if fit is None and nlines > 1 and th > limit:
                rep.add("ERROR" if th > h * 1.25 + 0.2 else "WARN", "overflow", si,
                        f"'{text[:50]}' needs ~{th:.2f}in but box is {h:.2f}in ({nlines} lines)")
            # off slide
            if x < -0.05 or x + w > SW + 0.05 or bottom > SH + 0.05 or top < -0.05:
                if bottom > SH + 0.05 or x + w > SW + 0.3:
                    rep.add("ERROR", "off-slide", si, f"'{text[:50]}' extends past the slide edge")
            # footer zone (bottom 1.05in holds the footer / legal note)
            if not is_footer and "Note" not in text[:6] and bottom - 0.25 * 24 / 72 > SH - 1.05 and has_footer:
                rep.add("WARN", "footer-zone", si, f"'{text[:50]}' runs into the footer area")
            # fonts / sizes
            for para in sh.text_frame.paragraphs:
                for run in para.runs:
                    if not run.text.strip():
                        continue
                    rpr = run._r.find(q(A, "rPr"))
                    face = res.face(sh, para, rpr)
                    if face not in ALLOWED_FONTS:
                        rep.add("WARN", "font", si, f"font {face!r} in '{run.text[:30]}' is not IBM Plex")
                    sz = res.size(sh, para, rpr)
                    if sz < min_font and not is_footer and "Note" not in text[:6]:
                        rep.add("WARN", "small-type", si, f"{sz:.0f}pt text '{run.text[:30]}' (min {min_font}pt on this canvas)")
            last_sz = max((r.font.size.pt for p_ in sh.text_frame.paragraphs[-1:] for r in p_.runs if r.font.size),
                          default=18)
            visual_bottom = bottom - 0.25 * last_sz / 72  # ignore the last line's descender space
            blocks.append({"name": name, "text": text[:40], "box": (x, content_top, x + w, visual_bottom),
                           "is_pill": sh.shape_type == 1})
        # text running into a translucent card (cards are named "Card" by deck_lib)
        cards = [(x0, y0, x0 + w0, y0 + h0) for s0, x0, y0, w0, h0 in iter_shapes(slide.shapes)
                 if (s0.name or "").startswith("Card")]
        for blk in blocks:
            bx = blk["box"]
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            for c in cards:
                inside = c[0] <= cx <= c[2] and c[1] <= cy <= c[3]
                ox = min(bx[2], c[2]) - max(bx[0], c[0])
                oy = min(bx[3], c[3]) - max(bx[1], c[1])
                if not inside and ox > 0.2 and oy > 0.08:
                    rep.add("ERROR" if oy > 0.3 else "WARN", "overlap", si,
                            f"text '{blk['text']}' runs into a card (~{oy:.2f}in)")
        # overlaps between text blocks
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                a, b = blocks[i]["box"], blocks[j]["box"]
                ox = min(a[2], b[2]) - max(a[0], b[0])
                oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 0.15 and oy > 0.12:
                    rep.add("ERROR" if oy > 0.5 and ox > 0.5 else "WARN", "overlap", si,
                            f"text '{blocks[i]['text']}' overlaps '{blocks[j]['text']}' (~{oy:.2f}in)")
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text if slide.notes_slide.notes_text_frame else ""
        full = "\n".join(slide_text)
        meta["text"].append(full)
        title_shape = next((s for s in slide.shapes if s.has_text_frame and s.text_frame.text.strip()
                            and s.name.startswith(("Carbon is the foundation", "Carbon utilities", "Titre 1"))), None)
        meta["titles"].append(title_shape.text_frame.text.strip().replace("\n", " ") if title_shape else "")
        for s in TEMPLATE_LEFTOVERS:
            if s.lower() in full.lower():
                rep.add("ERROR", "template-leftover", si, f"template sample text still present: {s!r}")
        if client:
            for label, blob in (("slide", full), ("notes", notes)):
                for rx, what, lvl in ((INTERNAL_URL, "internal link", "ERROR"), (EMAIL, "email address", "ERROR"),
                                      (CASE_ID, "support case id", "ERROR"), (RFE_ID, "RFE/idea id", "ERROR"),
                                      (INTERNAL_PHRASES, "internal-only phrase", "ERROR"),
                                      (ANY_URL, "URL", "WARN")):
                    for m in rx.finditer(blob):
                        if what == "URL" and INTERNAL_URL.search(m.group(0)):
                            continue
                        rep.add(lvl, "client-safety", si, f"{what} in {label}: {m.group(0)!r}")
                for d in deny:
                    if re.search(r"(?<!\w)" + re.escape(d) + r"(?!\w)", blob, re.I):
                        rep.add("ERROR", "client-safety", si, f"denied term in {label}: {d!r}")
    return rep, meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pptx")
    ap.add_argument("--client", action="store_true", help="run the client-safety scan")
    ap.add_argument("--deny", action="append", default=[], help="term that must not appear (repeatable)")
    ap.add_argument("--deny-file", help="file with one denied term per line")
    ap.add_argument("--json", help="write the full report as JSON")
    ap.add_argument("--quiet", action="store_true", help="only print the summary line")
    a = ap.parse_args()
    deny = list(a.deny)
    if a.deny_file:
        with open(a.deny_file, encoding="utf-8") as f:
            deny += [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    rep, meta = lint(a.pptx, a.client, deny)
    if not a.quiet:
        print(f"measuring with: {meta.get('measuring', '-')}")
        for it in sorted(rep.items, key=lambda i: (i["slide"], i["level"])):
            print(f"{it['level']:5} slide {it['slide']:>2}  [{it['check']}] {it['msg']}")
    print(f"SUMMARY {len(rep.errors)} error(s), {len(rep.warnings)} warning(s), {meta.get('slides', 0)} slides")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"items": rep.items, "meta": meta}, f, indent=2, ensure_ascii=False)
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
