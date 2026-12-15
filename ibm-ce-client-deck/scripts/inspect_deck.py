#!/usr/bin/env python3
"""Dump every slide's shapes (name, type, position in inches, fonts, text) for a .pptx.

Use it to read a source deck the user attached, or to look up shape names before
extending slide_types.py.

    python scripts/inspect_deck.py templates/IBM_FDE_Client_Pitch_Visual.pptx
    python scripts/inspect_deck.py deck.pptx --text        # text only, slide by slide
"""
import sys

from pptx import Presentation

EMU = 914400


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    text_only = "--text" in sys.argv
    prs = Presentation(sys.argv[1])
    print(f"slide size: {prs.slide_width / EMU:.2f} x {prs.slide_height / EMU:.2f} in, {len(prs.slides)} slides")
    for i, s in enumerate(prs.slides, 1):
        print(f"\n=== slide {i}  layout={s.slide_layout.name!r}")
        for sh in s.shapes:
            t = sh.text_frame.text.strip().replace("\n", " | ") if sh.has_text_frame else ""
            if text_only:
                if t:
                    print("  ", t)
                continue
            fonts = set()
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        fonts.add((r.font.name, r.font.size.pt if r.font.size else None))
            pos = (f"x={sh.left / EMU:5.2f} y={sh.top / EMU:5.2f} w={sh.width / EMU:5.2f} h={sh.height / EMU:5.2f}"
                   if sh.left is not None else "")
            print(f"  {str(sh.shape_type):24} {sh.name[:34]:34} {pos} {sorted(fonts, key=str)[:3]} {t[:60]!r}")
        if text_only and s.has_notes_slide:
            n = s.notes_slide.notes_text_frame.text.strip()
            if n:
                print("   [notes]", n[:200])


if __name__ == "__main__":
    main()
