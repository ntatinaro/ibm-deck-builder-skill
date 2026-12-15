#!/usr/bin/env python3
"""Offline stand-in for `bob run`, used by `bench.py run --dry-run` to test the harness.

It is deliberately dumb: any deck request builds the bundled Verizon example spec with the
skill's own builder; anything else writes a small Python file. Expect case 01 to pass and the
cases that need different content (03, 04) or revisions (02) to fail on content — that shows the
grader is discriminating, not that the skill is broken.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid

ap = argparse.ArgumentParser()
ap.add_argument("cmd")
ap.add_argument("--workspace", required=True)
ap.add_argument("--resume")
ap.add_argument("prompt", nargs="+")
a, _ = ap.parse_known_args()
prompt = " ".join(a.prompt).lower()
ws = a.workspace
skill = os.path.join(ws, ".bob", "skills", "ibm-ce-client-deck")
if not os.path.isdir(skill):
    skill = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ibm-ce-client-deck")

if any(w in prompt for w in ("deck", "slide", "presentation", "pptx")):
    os.makedirs(os.path.join(ws, "decks"), exist_ok=True)
    spec = os.path.join(ws, "decks", "client_deck.json")
    shutil.copy(os.path.join(skill, "examples", "verizon_atom_ai_retro.json"), spec)
    out = os.path.join(ws, "decks", "Client_Deck.pptx")
    p = subprocess.run([sys.executable, os.path.join(skill, "scripts", "build_deck.py"), spec, "-o", out],
                       capture_output=True, text=True)
    result = f"[fake] used skill ibm-ce-client-deck: {p.stdout.strip()}"
else:
    with open(os.path.join(ws, "csv_parser.py"), "w") as f:
        f.write("import csv\n\ndef parse(path):\n    with open(path, newline='') as f:\n        return list(csv.DictReader(f))\n")
    result = "[fake] wrote csv_parser.py"

print(json.dumps({"type": "result", "task_id": a.resume if a.resume and a.resume != "latest" else str(uuid.uuid4()),
                  "last_message": result, "cost": 0.0}))
