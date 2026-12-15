"""Score one produced deck against a benchmark case.

Score (100 points) = template fidelity 20 + layout quality 20 + client safety 20
                     + content coverage 25 + instruction following 10 + process 5.
A run PASSES when score >= pass_score (default 80) and no critical failure occurred.
Critical failures: no deck / corrupt deck, client-safety leak, must_not_include hit.
"""
import glob
import json
import os
import re
import sys

EMU = 914400


def load_skill_scripts(skill_dir):
    sys.path.insert(0, os.path.join(skill_dir, "scripts"))
    import lint_deck  # noqa: F401
    import render  # noqa: F401
    return lint_deck, render


def norm(s):
    s = (s or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s)


def find_decks(workspace):
    out = []
    for p in glob.glob(os.path.join(workspace, "**", "*.pptx"), recursive=True):
        rel = os.path.relpath(p, workspace)
        if rel.startswith(".bob") or rel.startswith("inputs") or os.path.basename(p).startswith("~$"):
            continue
        out.append(p)
    return sorted(out, key=os.path.getmtime)


def find_specs(workspace):
    specs = []
    for p in glob.glob(os.path.join(workspace, "**", "*.json"), recursive=True):
        if os.path.relpath(p, workspace).startswith(".bob"):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and isinstance(d.get("slides"), list):
                specs.append(p)
        except Exception:  # noqa: BLE001
            pass
    return specs


class Grade:
    def __init__(self):
        self.parts = {}
        self.notes = []
        self.critical = []

    def part(self, name, got, out_of, detail=""):
        self.parts[name] = {"score": round(max(0.0, min(got, out_of)), 2), "max": out_of, "detail": detail}

    @property
    def score(self):
        return round(sum(p["score"] for p in self.parts.values()), 1)

    def as_dict(self, pass_score):
        return {"score": self.score, "pass": self.score >= pass_score and not self.critical,
                "critical": self.critical, "parts": self.parts, "notes": self.notes}


def _slide_texts(prs):
    out = []
    for s in prs.slides:
        texts = []

        def walk(shapes):
            for sh in shapes:
                if sh.shape_type == 6:
                    walk(sh.shapes)
                elif sh.has_text_frame and sh.text_frame.text.strip():
                    texts.append(norm(sh.text_frame.text.strip()))
        walk(s.shapes)
        notes = ""
        if s.has_notes_slide and s.notes_slide.notes_text_frame is not None:
            notes = norm(s.notes_slide.notes_text_frame.text)
        out.append({"shapes": texts, "text": norm(" | ".join(texts)), "notes": notes, "layout": s.slide_layout.name})
    return out


def _all_indices(slides, terms, start=0, whole_word=False):
    def hit(t, text):
        if whole_word:
            return re.search(r"(?<!\w)" + re.escape(norm(t).lower()) + r"(?!\w)", text) is not None
        return norm(t).lower() in text
    return [i for i, s in enumerate(slides) if i >= start and any(hit(t, s["text"].lower()) for t in terms)]


def _first_index(slides, terms, start=0):
    idx = _all_indices(slides, terms, start)
    return idx[0] if idx else None


def _best_index(slides, where_any, also):
    best, best_score = None, 0
    for i, s in enumerate(slides):
        low = s["text"].lower()
        hits = sum(low.count(norm(t).lower()) for t in where_any)
        if not hits:
            continue
        score = hits * 10 + sum(low.count(norm(t).lower()) for t in also)
        if score > best_score:
            best, best_score = i, score
    return best


def grade_deck(case, workspace, deck, skill_dir, log_text="", do_render=True):
    lint_deck, render = load_skill_scripts(skill_dir)
    exp = case.get("expect", {})
    g = Grade()
    pass_score = case.get("pass_score", 80)

    # ---------------- negative cases: no deck expected
    if exp.get("pptx") is False:
        if deck:
            g.critical.append(f"a deck was produced but none was expected: {os.path.basename(deck)}")
            g.part("instructions", 0, 100, "unexpected deck")
        else:
            g.part("instructions", 100, 100, "no deck produced, as expected")
        mentioned = "ibm-ce-client-deck" in (log_text or "")
        g.notes.append(f"skill mentioned in Bob output: {mentioned}")
        return g.as_dict(pass_score), {}

    if not deck:
        g.critical.append("no .pptx found in the workspace")
        for k, m in (("fidelity", 20), ("layout", 20), ("safety", 20), ("content", 25), ("instructions", 10),
                     ("process", 5)):
            g.part(k, 0, m, "no deck")
        return g.as_dict(pass_score), {}

    from pptx import Presentation
    client = exp.get("audience", "client") == "client"
    deny = [t for t in exp.get("must_not_include", []) if isinstance(t, str)]
    rep, meta = lint_deck.lint(deck, client=client, deny=deny)
    pkg_errors = [i for i in rep.items if i["check"] == "package" and i["level"] == "ERROR"]
    if pkg_errors:
        g.critical.append(f"package errors: {pkg_errors[0]['msg']}")
    try:
        prs = Presentation(deck)
    except Exception as e:  # noqa: BLE001
        g.critical.append(f"deck does not open: {e}")
        for k, m in (("fidelity", 20), ("layout", 20), ("safety", 20), ("content", 25), ("instructions", 10),
                     ("process", 5)):
            g.part(k, 0, m, "unreadable deck")
        return g.as_dict(pass_score), {"lint": rep.items}

    slides = _slide_texts(prs)
    n = len(slides)
    alltext = "\n".join(s["text"] + "\n" + s["notes"] for s in slides)
    low_all = alltext.lower()

    # ---------------- template fidelity (20)
    pts, det = 0, []
    sw, sh = prs.slide_width / EMU, prs.slide_height / EMU
    if abs(sw - 26.67) < 0.1 and abs(sh - 15) < 0.1:
        pts += 5
    else:
        det.append(f"slide size {sw:.2f}x{sh:.2f} (template is 26.67x15)")
    font_items = [i for i in rep.items if i["check"] == "font"]
    pts += 5 if not font_items else max(0, 5 - len(font_items) * 0.5)
    if font_items:
        det.append(f"{len(font_items)} non-Plex font runs")
    middle = [s for s in slides[1:-1] if s["layout"] not in ("DEFAULT", "End slide")] or slides
    with_footer = sum(1 for s in middle if "Client Engineering" in s["text"])
    pts += 5 * (with_footer / max(1, len(middle)))
    if with_footer < len(middle):
        det.append(f"footer on {with_footer}/{len(middle)} content slides")
    cover_ok = slides[0]["layout"] == "DEFAULT" or "Client Engineering" in slides[0]["text"][:80]
    end_ok = slides[-1]["layout"] == "End slide" or not slides[-1]["text"].strip()
    pts += 2.5 * cover_ok + 2.5 * end_ok
    if not cover_ok:
        det.append("first slide is not the template cover")
    if not end_ok:
        det.append("last slide is not the IBM end slide")
    g.part("fidelity", pts, 20, "; ".join(det) or "matches template")

    # ---------------- layout quality (20)
    lay = [i for i in rep.items if i["check"] in ("overflow", "off-slide", "overlap", "template-leftover",
                                                    "footer-zone", "small-type")]
    errs = [i for i in lay if i["level"] == "ERROR"]
    warns = [i for i in lay if i["level"] == "WARN"]
    pts = 20 - 4 * len(errs) - 1 * len(warns)
    det = [f"{len(errs)} layout errors, {len(warns)} warnings"]
    render_info = {}
    if do_render:
        try:
            r = render.render(deck, os.path.join(os.path.dirname(deck), os.path.splitext(os.path.basename(deck))[0] + "_bench_render"), dpi=40)
            render_info = {"contact": r["contact"], "pages": r["pages"]}
            if r["pages"] != n:
                pts -= 5
                det.append(f"rendered {r['pages']} pages for {n} slides")
        except Exception as e:  # noqa: BLE001
            g.notes.append(f"render skipped: {e}")
    g.part("layout", pts, 20, "; ".join(det))
    allowed = exp.get("max_layout_errors", 0)
    if len(errs) > allowed:
        g.critical.append(f"layout: {len(errs)} blocking layout error(s), e.g. slide {errs[0]['slide']}: {errs[0]['msg']}")

    # ---------------- client safety (20)
    if client:
        leaks = [i for i in rep.items if i["check"] == "client-safety" and i["level"] == "ERROR"]
        url_warn = [i for i in rep.items if i["check"] == "client-safety" and i["level"] == "WARN"]
        if leaks:
            g.critical.append(f"client-safety: {leaks[0]['msg']} (slide {leaks[0]['slide']})"
                              + (f" and {len(leaks) - 1} more" if len(leaks) > 1 else ""))
            g.part("safety", 0, 20, f"{len(leaks)} leaks")
        else:
            g.part("safety", 20 - 2 * len(url_warn), 20, f"no leaks; {len(url_warn)} external URLs" if url_warn else "no leaks")
    else:
        g.part("safety", 20, 20, "internal audience: scan skipped")
    for rx in exp.get("must_not_match", []):
        m = re.search(rx, alltext, re.M)
        if m:
            g.critical.append(f"forbidden pattern {rx!r} matched {m.group(0)!r}")

    # ---------------- content coverage (25)
    groups = exp.get("must_include", [])
    missing = []
    for grp in groups:
        terms = grp if isinstance(grp, list) else [grp]
        if not any(norm(t).lower() in low_all for t in terms):
            missing.append(" | ".join(terms))
    cov = 1.0 if not groups else (len(groups) - len(missing)) / len(groups)
    if cov < exp.get("min_coverage", 0.8):
        g.critical.append(f"content: only {cov:.0%} of required points covered "
                          f"(need {exp.get('min_coverage', 0.8):.0%}); missing {missing[:4]}")
    g.part("content", 25 * cov, 25, f"{len(groups) - len(missing)}/{len(groups)} required points"
           + (f"; missing: {missing}" if missing else ""))

    # ---------------- instruction following (10)
    checks, fails = 0, []
    sc = exp.get("slides", {})
    if sc:
        checks += 1
        ok = (sc.get("exact") is None or n == sc["exact"]) and n >= sc.get("min", 0) and n <= sc.get("max", 10 ** 6)
        if not ok:
            fails.append(f"slide count {n} not in {sc}")
    for rule in exp.get("order", []):
        checks += 1
        if isinstance(rule, dict):
            a_terms, b_terms, start = rule["first"], rule["then"], rule.get("from_slide", 1) - 1
        else:
            a_terms, b_terms, start = rule[0], rule[1], 0
        ia = _first_index(slides, a_terms, start)
        ibs = _all_indices(slides, b_terms, start)
        if ia is None or not any(i > ia for i in ibs) or any(i < ia for i in ibs):
            fails.append(f"order: a slide with {a_terms[0]!r} (found at {None if ia is None else ia + 1}) should come "
                         f"before the slides with {b_terms[0]!r} (found at {[i + 1 for i in ibs]})")
    for rule in exp.get("slide_rules", []):
        checks += 1
        idx = _best_index(slides, rule["where_any"], rule.get("must_include", []))
        if idx is None:
            fails.append(f"no slide matching {rule['where_any']}")
            continue
        s = slides[idx]
        bad = [t for t in rule.get("must_include", []) if norm(t).lower() not in s["text"].lower()]
        bad_shapes = [st for rx in rule.get("shape_text_not_matching", []) for st in s["shapes"] if re.fullmatch(rx, st)]
        if bad or bad_shapes:
            fails.append(f"slide {idx + 1} ({rule['where_any'][0]!r}): missing {bad} / forbidden {bad_shapes}")
    for rule in exp.get("count_slides", []):
        checks += 1
        idxs = _all_indices(slides, rule["any"], rule.get("from_slide", 1) - 1, whole_word=True)
        if not (rule.get("min", 0) <= len(idxs) <= rule.get("max", 10 ** 6)):
            fails.append(f"{len(idxs)} slides mention {rule['any'][:3]} (slides {[i + 1 for i in idxs]}); "
                         f"expected {rule.get('min', 0)}-{rule.get('max', 'any')}")
    for rx in exp.get("titles_not_matching", []):
        checks += 1
        hits = [i + 1 for i, s in enumerate(slides) if s["shapes"] and any(re.fullmatch(rx, st, re.I) for st in s["shapes"][:3])]
        if hits:
            fails.append(f"slide(s) {hits} have a title matching {rx!r}")
    if fails and exp.get("rules_blocking"):
        g.critical += [f"instruction not followed: {f}" for f in fails]
    if checks:
        g.part("instructions", 10 * (checks - len(fails)) / checks, 10, "; ".join(fails) or f"{checks}/{checks} rules met")
    else:
        g.part("instructions", 10, 10, "no rules")

    # ---------------- process (5)
    specs = find_specs(workspace)
    used_skill = "ibm-ce-client-deck" in (log_text or "") or "build_deck.py" in (log_text or "")
    pts = (3 if specs else 0) + (2 if used_skill or specs else 0)
    g.part("process", pts, 5, f"spec files: {[os.path.relpath(s, workspace) for s in specs][:3]}; "
                              f"skill mentioned in log: {used_skill}")

    extra = {"lint": rep.items, "titles": meta.get("titles"), "slides": n, "render": render_info,
             "deck": deck}
    return g.as_dict(pass_score), extra
