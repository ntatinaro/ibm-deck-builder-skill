# ibm-ce-client-deck — test & benchmark harness

Checks that the `ibm-ce-client-deck` Bob skill does what it should: builds decks in the IBM CE
Intro style, keeps internal details out of client decks, covers the source material, follows
instructions (including multi-turn revisions), and stays quiet when it isn't needed.

```
ibm-ce-client-deck-bench/
  bench.py                 # CLI: selftest | list | run | grade
  grader.py                # scoring (uses the skill's own lint_deck.py + render.py)
  fake_bob.py              # offline stand-in for `bob run` (harness dry runs)
  cases/NN_name/case.json  # prompt(s), input files, expectations
  reference_solutions/     # a hand-written spec per case that scores 100 (proves each case is achievable)
  results/<timestamp>/     # created by runs: report.md, report.json, per-run workspaces and logs
```

## 1. Self-test first (no Bob needed, ~20 s)

```bash
cd ibm-ce-client-deck-bench
python3 bench.py selftest
```

It verifies, on your machine, that the skill's scripts work (setup, slide assembly, build, lint,
render) and that the grader is trustworthy:

- every reference solution passes its case (the expectations are achievable),
- a deck with internal links / ticket ids / names / an overflowing title **fails**,
- a deck that ignores the revision requests **fails** case 02,
- no deck scores 0, and the negative-trigger case logic works.

Fix anything it reports before running Bob (usually `python3 ../ibm-ce-client-deck/scripts/setup_check.py --fix`).

## 2. Run the benchmark with Bob Shell (automatic)

Requirements: Bob Shell installed (`bob` on PATH) and `BOB_API_KEY` exported.

```bash
export BOB_API_KEY=...            # Windows PowerShell: $env:BOB_API_KEY="..."
python3 bench.py run              # all cases, once
python3 bench.py run --cases 01 02 --repeat 3     # variance: 3 runs each
```

For each run the harness creates a fresh workspace, copies the case inputs into `inputs/`,
installs the skill **under test** at `workspace/.bob/skills/ibm-ce-client-deck` (project skills
override global ones), runs Bob non-interactively, then grades the newest `.pptx` it finds.

Bob is called as

```
bob run --format json --workspace {workspace} --trust --accept-license --max-turns {max_turns} {prompt}
```

and follow-up turns (case 02) add `--resume <task-id>` (falls back to `latest`). Non-interactive
`bob run` pre-approves tools. If your Bob version uses different flags, override them:

```bash
python3 bench.py run --bob-cmd "bob run --format json --workspace {workspace} {prompt}" \
                     --bob-followup-cmd "bob run --format json --workspace {workspace} --resume {task} {prompt}"
```

Use `--max-cost 2` with a `{max_cost}` placeholder in `--bob-cmd` to cap Bobcoins per turn, and
`--use-global-skill` to test the copy installed in `~/.bob/skills` instead of the local folder.

## 3. Run it with Bob IDE (manual)

```bash
python3 bench.py run --manual --cases 01
```

The harness prepares the workspace, prints its path and the exact message(s) to send. Open that
folder in Bob IDE, paste each message in Agent/Code mode, press Enter in the terminal when Bob is
done, and the harness grades the result. Tip: turn on Settings → Auto-Approve → Skills.

## 4. Grade any deck

```bash
python3 bench.py grade --case 01 --pptx path/to/deck.pptx --workspace path/to/folder
```

## Cases

| Case | What it tests |
|---|---|
| 01_verizon_retro | Your original request: internal retrospective + release notes → client deck in CE Intro style |
| 02_verizon_revisions | 01 plus your real follow-up edit message (2 turns). Every requested change is **blocking** |
| 03_northwind_retro | Generalisation to another (fictional) client, with planted IBM names, links, case/RFE ids, sales and competitor notes that must not leak |
| 04_harborview_pitch | Short new-client pitch from the FDE content, **exactly 7 slides** (blocking) |
| 05_negative_trigger | Unrelated coding request: no deck may be produced |

## Scoring (per run, 100 points)

| Part | Points | How |
|---|---|---|
| Template fidelity | 20 | 26.67×15 canvas, IBM Plex only, CE footer on content slides, template cover + IBM end slide |
| Layout quality | 20 | `lint_deck.py`: −4 per overflow/overlap/off-slide/leftover error, −1 per warning; render page count |
| Client safety | 20 | `lint_deck.py --client` + the case's `must_not_include` terms (names, links, ids, sales/competitor language) in slides **and speaker notes** |
| Content coverage | 25 | share of the case's `must_include` points found (each point = any of several phrasings) |
| Instructions | 10 | slide count, slide order, per-slide rules, slide counts by topic |
| Process | 5 | a JSON spec was written (the skill's workflow) and/or the skill shows up in Bob's log |

A run **passes** at ≥ 80 points with **no blocking failure**. Blocking failures: no/corrupt deck,
any client-safety leak or forbidden pattern, any layout ERROR, content coverage below 80%, and —
for cases marked `rules_blocking` — any unmet instruction.

The report lists, per run, the score breakdown, blocking failures, slide titles and a contact
sheet image, plus a per-case table (pass rate, mean/min/std-dev score, time, cost if Bob reports it).

## Adding a case

Create `cases/NN_name/case.json` (+ `inputs/`). Fields:

```json
{
  "prompt": "…", "followups": ["…"], "inputs": ["inputs/file.md"],
  "max_turns": 120, "timeout_sec": 2400,
  "expect": {
    "pptx": true, "audience": "client",
    "slides": {"min": 8, "max": 14} ,
    "must_include": [["term", "or synonym"], ["another point"]],
    "must_not_include": ["Person Name", "internal term"],
    "must_not_match": ["regex"],
    "order": [{"first": ["…"], "then": ["…"], "from_slide": 3}],
    "slide_rules": [{"where_any": ["slide title words"], "must_include": ["…"], "shape_text_not_matching": ["New"]}],
    "count_slides": [{"any": ["The ask"], "from_slide": 3, "min": 1, "max": 1}],
    "rules_blocking": false, "min_coverage": 0.8, "max_layout_errors": 0
  }
}
```

Inputs are copied into the run workspace under `inputs/`. Paths starting with `@skill/` are taken
from the skill under test (e.g. `@skill/templates/IBM_CE_Intro_presentation.pptx`).

Then add `reference_solutions/NN_name.json` (a spec that should score 100) so `selftest`
proves the case is achievable.

## Dry run (tests the harness, not the skill)

`python3 bench.py run --dry-run` swaps Bob for `fake_bob.py`, which always builds the bundled
Verizon example. Expect 01, 02 and 05 to pass and 03/04 to fail on content and slide count —
that shows the grader discriminates.

## Notes

- Text measurement uses the real IBM Plex fonts when installed; overflow results are estimates.
- Case 01/02 inputs are your real Verizon retrospective (internal). Keep this folder internal.
