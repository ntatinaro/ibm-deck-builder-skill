#!/usr/bin/env python3
"""Check (and optionally fix) what this skill needs on this machine.

    python scripts/setup_check.py            # report
    python scripts/setup_check.py --fix      # pip-install missing Python packages, try to install IBM Plex

Exit code 0 when everything required is present.
"""
import importlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

REQUIRED_PY = {"pptx": "python-pptx", "lxml": "lxml", "PIL": "Pillow"}
OPTIONAL_PY = {"pymupdf": "pymupdf"}


def has_module(m):
    try:
        importlib.import_module(m)
        return True
    except ImportError:
        if m == "pymupdf":
            try:
                importlib.import_module("fitz")
                return True
            except ImportError:
                return False
        return False


def main():
    fix = "--fix" in sys.argv
    ok = True
    print(f"python {sys.version.split()[0]}", "OK" if sys.version_info >= (3, 9) else "-> need 3.9+")
    ok &= sys.version_info >= (3, 9)

    missing = [pkg for mod, pkg in REQUIRED_PY.items() if not has_module(mod)]
    opt_missing = [pkg for mod, pkg in OPTIONAL_PY.items() if not has_module(mod)]
    if missing or (fix and opt_missing):
        pkgs = missing + (opt_missing if fix else [])
        if fix:
            print("installing:", " ".join(pkgs))
            subprocess.run([sys.executable, "-m", "pip", "install", "--user", *pkgs])
            missing = [pkg for mod, pkg in REQUIRED_PY.items() if not has_module(mod)]
    for mod, pkg in REQUIRED_PY.items():
        print(f"{pkg:12}", "OK" if has_module(mod) else f"MISSING -> {sys.executable} -m pip install {pkg}")
    ok &= not missing

    from render import find_soffice
    so = find_soffice()
    print(f"{'LibreOffice':12}", so or "MISSING -> install LibreOffice (needed for render.py previews), or set SOFFICE")
    raster = has_module("pymupdf") or shutil.which("pdftoppm")
    print(f"{'rasterizer':12}", "PyMuPDF" if has_module("pymupdf") else (shutil.which("pdftoppm") or
          "MISSING -> pip install pymupdf (or install poppler for pdftoppm)"))

    from lint_deck import _scan_fonts
    fonts = _scan_fonts()
    need = {"Regular", "Light", "ExtraLight", "SemiBold"}
    have = need & set(fonts)
    if have != need and fix:
        subprocess.run([sys.executable, os.path.join(HERE, "install_fonts.py")])
        import lint_deck
        lint_deck._font_files = None
        have = need & set(lint_deck._scan_fonts())
    print(f"{'IBM Plex':12}", "OK" if have == need else
          f"MISSING {sorted(need - have)} -> python scripts/install_fonts.py (previews and overflow checks need it)")

    tpl = os.path.join(HERE, "..", "templates", "IBM_CE_Intro_presentation.pptx")
    print(f"{'template':12}", "OK" if os.path.exists(tpl) else f"MISSING {tpl}")
    ok &= os.path.exists(tpl)

    print("\nREADY" if ok else "\nNOT READY: fix the MISSING items above (or run with --fix)")
    if ok and not (so and raster):
        print("note: decks will build, but visual QA (render.py) is unavailable until LibreOffice + a rasterizer exist")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
