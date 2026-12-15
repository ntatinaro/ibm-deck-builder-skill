"""Drawing helpers that match the IBM Client Engineering Intro template.

Canvas: 26.67 in x 15 in (the template's custom size). All positions here are inches.
Fonts: IBM Plex Sans family, named the way the template names them.
"""
import copy
import re

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------------------------------------------------------------- palette / type
BLACK = RGBColor(0, 0, 0)
BLUE = RGBColor(0x0F, 0x62, 0xFE)      # IBM Blue 60, template accent1
BLUE70 = RGBColor(0x00, 0x43, 0xCE)
BLUE10 = RGBColor(0xED, 0xF5, 0xFF)
BLUE20 = RGBColor(0xD0, 0xE2, 0xFF)
GRAY70 = RGBColor(0x52, 0x52, 0x52)
GRAY50 = RGBColor(0x8D, 0x8D, 0x8D)
GRAY30 = RGBColor(0xC6, 0xC6, 0xC6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

LIGHT, EXTLT, REG, SMBLD = "IBM Plex Sans Light", "IBM Plex Sans ExtLt", "IBM Plex Sans", "IBM Plex Sans SmBld"

SLIDE_W, SLIDE_H = 26.67, 15.0
MARGIN_L, RIGHT_EDGE = 0.61, 25.95

# ---------------------------------------------------------------- template shape names
EYEBROW = "Speed with purpose"
TITLE = "Carbon is the foundation for IBM’s future"
FOOTER = "Footer Placeholder 6"
SUB_PREFIX = "IBM Concert"
COVER_TITLE = "Carbon utilities"
COVER_EYEBROW_PREFIX = "Carbon’s recent"
BAND_LIST_PREFIX = "Carbon Labs"


class TemplateShapeMissing(KeyError):
    pass


def find(slide, name, n=0):
    hits = [sh for sh in slide.shapes if sh.name == name]
    if len(hits) <= n:
        raise TemplateShapeMissing(f"shape {name!r} not found on slide; available: {[s.name for s in slide.shapes]}")
    return hits[n]


def find_prefix(slide, prefix):
    for sh in slide.shapes:
        if sh.name.startswith(prefix):
            return sh
    raise TemplateShapeMissing(f"no shape starting with {prefix!r}")


def find_opt(slide, name):
    return next((sh for sh in slide.shapes if sh.name == name), None)


def remove(shape):
    el = shape._element
    el.getparent().remove(el)


def keep_only(slide, keep):
    keep_ids = {id(k._element) for k in keep if k is not None}
    for sh in list(slide.shapes):
        if id(sh._element) not in keep_ids:
            remove(sh)


def footer(slide):
    return next((sh for sh in slide.shapes if sh.name == FOOTER and "Client Engineering" in sh.text_frame.text), None)


def note(slide):
    return next((sh for sh in slide.shapes if sh.name == FOOTER and "Note" in sh.text_frame.text), None)


def subtitle_box(slide):
    return next((sh for sh in slide.shapes if sh.name.startswith(SUB_PREFIX)), None)


def std_shapes(slide):
    """Eyebrow, title and footer(s): the frame every content slide keeps."""
    out = [find_opt(slide, EYEBROW), find_opt(slide, TITLE)]
    out += [sh for sh in slide.shapes if sh.name == FOOTER]
    return [s for s in out if s is not None]


# ---------------------------------------------------------------- text
def set_text(shape, lines, size=None):
    """Replace the text of an existing template shape, keeping the first run's formatting."""
    if isinstance(lines, str):
        lines = [lines]
    tf = shape.text_frame
    ps = tf.paragraphs
    tpl_p = next((p for p in ps if p.runs), ps[0])
    tpl_el = copy.deepcopy(tpl_p._p)
    body = tf._txBody
    for p in list(ps):
        body.remove(p._p)
    for line in lines:
        p_el = copy.deepcopy(tpl_el)
        runs = p_el.findall(qn("a:r"))
        for r in runs[1:]:
            p_el.remove(r)
        for tag in ("a:br", "a:fld"):
            for e in p_el.findall(qn(tag)):
                p_el.remove(e)
        if runs:
            runs[0].find(qn("a:t")).text = line
        else:
            r = etree.SubElement(p_el, qn("a:r"))
            etree.SubElement(r, qn("a:t")).text = line
        body.append(p_el)
    if size:
        for p in tf.paragraphs:
            for r in p.runs:
                r.font.size = Pt(size)


def parse_emphasis(text):
    """'plain **bold blue** plain' -> [(text, is_emphasis)]"""
    parts = re.split(r"(\*\*.+?\*\*)", text)
    return [(p[2:-2], True) if p.startswith("**") and p.endswith("**") else (p, False) for p in parts if p]


def set_runs(shape, runs):
    """Rebuild a template shape's first paragraph from [(text, is_emphasis)] keeping its style."""
    tf = shape.text_frame
    p = tf.paragraphs[0]
    for extra in tf.paragraphs[1:]:
        tf._txBody.remove(extra._p)
    for r in list(p.runs):
        p._p.remove(r._r)
    for br in p._p.findall(qn("a:br")):
        p._p.remove(br)
    for text, em in runs:
        r = p.add_run()
        r.text = text
        if em:
            r.font.name = SMBLD
            r.font.bold = True
            r.font.color.rgb = BLUE


def tb(slide, x, y, w, h, paras, size=24, font=LIGHT, color=BLACK, bold=False, italic=False,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=0, name=None):
    """Add a text box. paras: str | list of (str | list[(text, overrides dict)]).

    Overrides keys: size, font, bold, italic, color. A string paragraph may use **emphasis**.
    """
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if space_after:
            p.space_after = Pt(space_after)
        if isinstance(para, str):
            segs = [(t, {"font": SMBLD, "bold": True, "color": BLUE} if em else {}) for t, em in parse_emphasis(para)]
        else:
            segs = para
        for text, o in segs:
            r = p.add_run()
            r.text = text
            f = r.font
            f.size = Pt(o.get("size", size))
            f.name = o.get("font", font)
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = o.get("color", color)
    return box


def bullets(slide, x, y, w, h, items, size=26, font=LIGHT, color=BLACK, char="–"):
    box = tb(slide, x, y, w, h, items, size=size, font=font, color=color, space_after=10)
    for p in box.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.45))))
        pPr.set("indent", str(int(-Inches(0.45))))
        etree.SubElement(pPr, qn("a:buChar")).set("char", char)
    return box


# ---------------------------------------------------------------- shapes
def rect(slide, x, y, w, h, fill=None, line=None, line_w=1.5, shape=MSO_SHAPE.RECTANGLE, radius=None,
         alpha=None, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if radius is not None:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if alpha is not None:
            clr = s.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
            etree.SubElement(clr, qn("a:alpha")).set("val", str(int(alpha * 1000)))
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, alpha=80):
    """Translucent white rounded card; use it to keep text readable over imagery."""
    return rect(slide, x, y, w, h, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1, alpha=alpha,
                name="Card")


def pill(slide, x, y, w, h, text, fill, line, color, size=18, font=LIGHT, bold=False):
    s = rect(slide, x, y, w, h, fill=fill, line=line, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, name="Pill")
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.name = font
    r.font.bold = bold
    r.font.color.rgb = color
    return s


def status_pill(slide, x, y, kind, w=1.9, h=0.56):
    kind = (kind or "").strip().lower()
    if kind == "new":
        return pill(slide, x, y, w, h, "New", BLUE, None, WHITE, size=20, font=REG)
    if kind == "partial":
        return pill(slide, x, y, w, h, "Partial", BLUE20, BLUE, BLUE70, size=20, font=REG)
    return pill(slide, x, y, w, h, "Open", WHITE, GRAY50, GRAY70, size=20, font=REG)


def hline(slide, x1, y, x2, color=GRAY30, width=1.0):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y), Inches(x2), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def line(slide, x1, y1, x2, y2, color=BLUE, width=2.0, arrow=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if arrow:
        tail = etree.SubElement(ln.line._get_or_add_ln(), qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return ln


def dot(slide, cx, cy, d, fill, line_c=None):
    return rect(slide, cx - d / 2, cy - d / 2, d, d, fill=fill, line=line_c, shape=MSO_SHAPE.OVAL)


def check_circle(slide, cx, cy, d=0.6):
    c = dot(slide, cx, cy, d, BLUE)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "✓"
    r.font.size = Pt(22)
    r.font.color.rgb = WHITE
    r.font.name = "Segoe UI Symbol"
    return c


def count_lines(text, width_in, size_pt, font=LIGHT, bold=False):
    """Greedy word-wrap line count using the real IBM Plex metrics when available."""
    from lint_deck import text_width_in
    lines, cur = 0, 0.0
    for para in str(text).split("\n"):
        lines += 1
        cur = 0.0
        for word in para.split():
            w = text_width_in(word, font, bold, size_pt)
            sp = text_width_in(" ", font, bold, size_pt)
            if cur and cur + sp + w > width_in:
                lines += 1
                cur = w
            else:
                cur += (sp if cur else 0) + w
    return lines


def clone_shape(slide, shape_el, x, y, w, h):
    """Append a deep copy of a template shape element (e.g. the outlined pill) to the slide."""
    el = copy.deepcopy(shape_el)
    slide.shapes._spTree.append(el)
    shp = slide.shapes[-1]
    shp.left, shp.top, shp.width, shp.height = Inches(x), Inches(y), Inches(w), Inches(h)
    return shp
