# IBM CE client deck — Bob skill + benchmark

Two folders:

- `ibm-ce-client-deck/` — the Bob skill. Builds client-facing decks in the IBM Client Engineering
  Intro template style from retrospectives, release notes, briefs and proposals.
- `ibm-ce-client-deck-bench/` — a self-test and benchmark harness that runs the skill through Bob
  and scores the results.

## Install the skill

1. Copy the skill folder to your global Bob skills (or into a project's `.bob/skills/`):

   ```bash
   mkdir -p ~/.bob/skills
   cp -R ibm-ce-client-deck ~/.bob/skills/
   ```

   Windows: copy it to `%USERPROFILE%\.bob\skills\`.

2. Check the machine (Python 3.9+, python-pptx, lxml, Pillow; LibreOffice + PyMuPDF for previews;
   IBM Plex fonts):

   ```bash
   python3 ~/.bob/skills/ibm-ce-client-deck/scripts/setup_check.py --fix
   ```

3. Optional: Bob Settings → Auto-Approve → **Skills** so Bob doesn't ask each time.

4. Try it in Bob: *"Turn inputs/retro.md into a client-facing deck for <client> using our CE Intro template."*
   Bob writes `decks/<name>.json` (the editable spec) and `decks/<Name>.pptx`, lints it, renders a
   contact sheet, and reports what it left out and what you should confirm.

You can also use the scripts without Bob:

```bash
S=~/.bob/skills/ibm-ce-client-deck/scripts
python3 $S/build_deck.py --catalog                               # slide types + field limits
python3 $S/build_deck.py my_deck.json -o decks/My_Deck.pptx      # build
python3 $S/lint_deck.py decks/My_Deck.pptx --client --deny "Some Name"
python3 $S/render.py decks/My_Deck.pptx                          # PNGs + contact sheet
```

## Test it

```bash
cd ibm-ce-client-deck-bench
python3 bench.py selftest          # offline, no Bob
export BOB_API_KEY=...
python3 bench.py run               # all cases through `bob run`, report in results/
```

See `ibm-ce-client-deck-bench/README.md` for manual (Bob IDE) runs, repeats, scoring and adding cases.

## Keep internal

The templates, the Verizon example spec and the Verizon benchmark inputs are IBM-internal
material. Don't push these folders to a public repository.
