#!/usr/bin/env python3
"""Build an IBM Client Engineering deck from a JSON spec.

    python scripts/build_deck.py deck.json -o out/Client_Deck.pptx
    python scripts/build_deck.py deck.json --check        # validate only

Spec shape (see reference/slide-types.md and examples/*.json):

    {
      "title": "Deck name (metadata only)",
      "slides": [
        {"type": "cover", "eyebrow": "...", "title": "...", "subtitle": "...", "date": "..."},
        ...
        {"type": "end"}
      ]
    }

Every slide may also carry "notes" (speaker notes). Exit code 0 = built, 1 = spec errors.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pptx import Presentation  # noqa: E402

from pptx_package import assemble  # noqa: E402
from slide_types import TYPES, validate  # noqa: E402

DEFAULT_TEMPLATE = os.path.join(HERE, "..", "templates", "IBM_CE_Intro_presentation.pptx")


def check_spec(spec):
    errors, warns = [], []
    slides = spec.get("slides")
    if not isinstance(slides, list) or not slides:
        return ["spec.slides must be a non-empty list"], []
    for i, s in enumerate(slides, 1):
        t = s.get("type")
        if t not in TYPES:
            errors.append(f"slide {i}: unknown type {t!r}; known: {sorted(TYPES)}")
            continue
        e, w = validate(TYPES[t].schema, s, f"slide {i} ({t})")
        errors += e
        warns += w
        unknown = set(s) - set(TYPES[t].schema) - {"type", "notes", "title_size"}
        if unknown:
            warns.append(f"slide {i} ({t}): unknown keys {sorted(unknown)} ignored")
    if slides[0].get("type") != "cover":
        warns.append("first slide is not a 'cover'")
    if slides[-1].get("type") != "end":
        warns.append("last slide is not an 'end' slide")
    return errors, warns


def build(spec, out, template=DEFAULT_TEMPLATE):
    order = [TYPES[s["type"]].base for s in spec["slides"]]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    assemble(template, order, out)
    prs = Presentation(out)
    for slide, s in zip(prs.slides, spec["slides"]):
        TYPES[s["type"]].render(slide, s)
        if s.get("notes"):
            slide.notes_slide.notes_text_frame.text = s["notes"]
    if spec.get("title"):
        prs.core_properties.title = spec["title"]
    prs.save(out)
    return out


def _describe(f):
    from slide_types import F
    req = "" if f.required else " (optional)"
    if f.kind == "str":
        return f"text <= {f.max} chars{req}"
    if f.kind == "lines":
        return f"text or list of up to {f.max_items} lines, <= {f.max} chars each{req}"
    if f.kind == "choice":
        return f"one of {list(f.choices)}{req}"
    if f.kind in ("bool", "num"):
        return f"{f.kind}{req}"
    if f.kind == "list":
        if isinstance(f.item, F):
            inner = f"text <= {f.item.max} chars"
        else:
            inner = "{" + ", ".join(f"{k}: {_describe(v)}" for k, v in f.item.items()) + "}"
        return f"list of {f.min_items}-{f.max_items} x {inner}{req}"
    return f.kind


def print_catalog():
    for name, t in TYPES.items():
        print(f"\n{name}  (template slide {t.base}) - {t.use_for}")
        for k, f in t.schema.items():
            print(f"    {k}: {_describe(f)}")
    print("\nAll types also accept: notes (speaker notes), title_size (pt).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?")
    ap.add_argument("-o", "--out", help="output .pptx (default: next to the spec)")
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--check", action="store_true", help="validate the spec only")
    ap.add_argument("--catalog", action="store_true", help="print the slide types and their fields")
    a = ap.parse_args()
    if a.catalog:
        print_catalog()
        return
    if not a.spec:
        ap.error("spec is required (or use --catalog)")
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    errors, warns = check_spec(spec)
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit(1)
    if a.check:
        print(f"spec OK: {len(spec['slides'])} slides")
        return
    out = a.out or os.path.splitext(a.spec)[0] + ".pptx"
    build(spec, out, a.template)
    print("built", out, f"({len(spec['slides'])} slides)")


if __name__ == "__main__":
    main()
