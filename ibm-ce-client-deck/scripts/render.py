#!/usr/bin/env python3
"""Render a .pptx to PNG images (one per slide) plus a contact sheet, for visual QA.

    python scripts/render.py out/deck.pptx                 # -> out/deck_render/slide-01.png ... contact.png
    python scripts/render.py out/deck.pptx --slides 3 7    # only some slides
    python scripts/render.py out/deck.pptx --dpi 60

Needs LibreOffice (soffice). PDF -> PNG uses PyMuPDF if installed, else pdftoppm (poppler).
Set SOFFICE=/path/to/soffice if it is not on PATH.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

CANDIDATES = [
    os.environ.get("SOFFICE", ""),
    "soffice", "libreoffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]


def find_soffice():
    for c in CANDIDATES:
        if not c:
            continue
        p = shutil.which(c) or (c if os.path.isfile(c) else None)
        if p:
            return p
    return None


def to_pdf(pptx, outdir, timeout=240):
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError("LibreOffice not found. Install it or set SOFFICE=/path/to/soffice")
    profile = tempfile.mkdtemp(prefix="lo_profile_")
    try:
        cmd = [soffice, f"-env:UserInstallation=file://{profile.replace(os.sep, '/')}" if os.name != "nt"
               else f"-env:UserInstallation=file:///{profile.replace(os.sep, '/')}",
               "--headless", "--norestore", "--convert-to", "pdf", "--outdir", outdir, pptx]
        subprocess.run(cmd, check=True, timeout=timeout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(pptx))[0] + ".pdf")
    if not os.path.exists(pdf):
        raise RuntimeError("LibreOffice did not produce a PDF")
    return pdf


def pdf_to_pngs(pdf, outdir, dpi=50, pages=None):
    paths = []
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz  # older PyMuPDF
        doc = fitz.open(pdf)
        for i, page in enumerate(doc, 1):
            if pages and i not in pages:
                continue
            p = os.path.join(outdir, f"slide-{i:02d}.png")
            page.get_pixmap(dpi=dpi).save(p)
            paths.append(p)
        return paths, len(doc)
    except ImportError:
        pass
    if not shutil.which("pdftoppm"):
        raise RuntimeError("Need PyMuPDF (pip install pymupdf) or pdftoppm (poppler) to rasterize")
    for f in glob.glob(os.path.join(outdir, "slide-*.png")):
        os.remove(f)
    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), pdf, os.path.join(outdir, "slide")], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    all_pngs = sorted(glob.glob(os.path.join(outdir, "slide-*.png")))
    for p in all_pngs:  # normalise names to slide-NN.png
        n = int(os.path.splitext(p)[0].rsplit("-", 1)[1])
        q = os.path.join(outdir, f"slide-{n:02d}.png")
        if p != q:
            os.replace(p, q)
        if not pages or n in pages:
            paths.append(q)
    return sorted(paths), len(all_pngs)


def contact_sheet(pngs, out, cols=3):
    from PIL import Image, ImageDraw
    ims = [Image.open(p) for p in pngs]
    if not ims:
        return None
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    pad = 24
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad + 28) + pad), "white")
    dr = ImageDraw.Draw(sheet)
    for k, (p, im) in enumerate(zip(pngs, ims)):
        x = pad + (k % cols) * (w + pad)
        y = pad + (k // cols) * (h + pad + 28)
        dr.text((x, y), os.path.basename(p), fill=(60, 60, 60))
        sheet.paste(im, (x, y + 22))
        dr.rectangle([x - 1, y + 21, x + w, y + 22 + h], outline=(200, 200, 200))
    sheet.save(out)
    return out


def render(pptx, outdir=None, dpi=50, pages=None):
    pptx = os.path.abspath(pptx)
    outdir = outdir or os.path.splitext(pptx)[0] + "_render"
    os.makedirs(outdir, exist_ok=True)
    pdf = to_pdf(pptx, outdir)
    pngs, n_pages = pdf_to_pngs(pdf, outdir, dpi=dpi, pages=pages)
    sheet = contact_sheet(pngs, os.path.join(outdir, "contact.png"))
    return {"pdf": pdf, "pngs": pngs, "pages": n_pages, "contact": sheet, "outdir": outdir}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pptx")
    ap.add_argument("--out")
    ap.add_argument("--dpi", type=int, default=50)
    ap.add_argument("--slides", type=int, nargs="*")
    a = ap.parse_args()
    try:
        r = render(a.pptx, a.out, a.dpi, set(a.slides) if a.slides else None)
    except Exception as e:  # noqa: BLE001
        print("RENDER FAILED:", e)
        sys.exit(1)
    print(f"pages: {r['pages']}")
    print("contact sheet:", r["contact"])
    for p in r["pngs"]:
        print(p)


if __name__ == "__main__":
    main()
