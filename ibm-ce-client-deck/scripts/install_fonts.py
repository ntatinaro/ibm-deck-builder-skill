#!/usr/bin/env python3
"""Install the IBM Plex Sans fonts for the current user (macOS, Linux, Windows).

Tries, in order: fonts already installed -> npm package @ibm/plex-sans (converted from WOFF
with fontTools). If neither works it prints the manual download link.

    python scripts/install_fonts.py
"""
import glob
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile

STYLES = ["Regular", "Light", "ExtraLight", "SemiBold", "Medium", "Bold", "Italic", "LightItalic"]


def font_dir():
    sysname = platform.system()
    if sysname == "Darwin":
        return os.path.expanduser("~/Library/Fonts")
    if sysname == "Windows":
        return os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")
    return os.path.expanduser("~/.local/share/fonts")


def main():
    dest = font_dir()
    os.makedirs(dest, exist_ok=True)
    npm = shutil.which("npm")
    if not npm:
        print("npm not found. Download IBM Plex from https://github.com/IBM/plex/releases (IBM Plex Sans), "
              "install the TTF/OTF files, then re-run setup_check.py")
        sys.exit(1)
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "--user", "fonttools"], check=True)
        from fontTools.ttLib import TTFont
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([npm, "pack", "@ibm/plex-sans"], cwd=tmp, check=True, stdout=subprocess.PIPE)
        tgz = glob.glob(os.path.join(tmp, "*.tgz"))[0]
        with tarfile.open(tgz) as t:
            t.extractall(tmp)
        n = 0
        for style in STYLES:
            src = glob.glob(os.path.join(tmp, "package", "fonts", "complete", "woff", f"IBMPlexSans-{style}.woff"))
            if not src:
                continue
            f = TTFont(src[0])
            f.flavor = None
            out = os.path.join(dest, f"IBMPlexSans-{style}.ttf")
            f.save(out)
            n += 1
        print(f"installed {n} IBM Plex Sans styles into {dest}")
        if platform.system() == "Linux" and shutil.which("fc-cache"):
            subprocess.run(["fc-cache", "-f"], stdout=subprocess.DEVNULL)
        if platform.system() == "Windows":
            print("Windows: open the folder above and choose 'Install' on the .ttf files if PowerPoint does not see them.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
