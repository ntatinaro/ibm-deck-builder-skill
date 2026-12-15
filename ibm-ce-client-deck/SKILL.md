---
name: ibm-ce-client-deck
description: Build client-facing IBM Client Engineering / AI FDE PowerPoint decks (.pptx) in the IBM CE Intro template style from source material such as account retrospectives, release notes, engagement plans or proposals. Use when asked to make, revise or restyle a client deck, slides or presentation with the CE Intro or FDE pitch templates.
---

# IBM CE client deck

You turn source documents into a polished, client-safe deck that looks like the IBM Client
Engineering Intro presentation. You never draw slides freehand: you write a JSON **spec**, and
`scripts/build_deck.py` renders it onto the real template slides (imagery, fonts, footer, pills).

`SKILL_DIR` below means the folder that contains this file
(`~/.bob/skills/ibm-ce-client-deck` or `<project>/.bob/skills/ibm-ce-client-deck`).
Use `python3` (or `python` on Windows) for every command.

## Files

| Path | What it is |
|---|---|
| `templates/IBM_CE_Intro_presentation.pptx` | **Style template.** Every slide is built from one of its slides. |
| `templates/IBM_FDE_Client_Pitch_Visual.pptx` | **Content reference only** (FDE model, phases, gates, deliverables). Never used for styling. |
| `reference/slide-types.md` | Catalog of slide types, when to use each, field limits. Read before writing a spec. |
| `reference/storyline.md` | Proven deck structures (retrospective + path forward, intro pitch, status update). |
| `reference/client-safety.md` | What must never appear in a client-facing deck, and how to reframe it. |
| `reference/pitch-content.md` | Reusable FDE messages taken from the pitch deck. |
| `examples/verizon_atom_ai_retro.json` | A complete, approved 15-slide spec. Copy its patterns. |
| `scripts/` | `setup_check.py`, `build_deck.py`, `lint_deck.py`, `render.py`, `inspect_deck.py` |

## Workflow

Follow these steps in order. Do not skip QA.

1. **Check the machine once per session**
   `python3 SKILL_DIR/scripts/setup_check.py` — if it says NOT READY, run it with `--fix`
   and tell the user about anything still missing (LibreOffice is only needed for previews).

2. **Read the sources completely.** Markdown/text directly; for an attached .pptx use
   `python3 SKILL_DIR/scripts/inspect_deck.py FILE --text`. Note who the audience is.
   If the user did not say, assume **client-facing** when the request says "client", names a
   customer, or uses the pitch template; otherwise ask one short question.

3. **Plan the story** with `reference/storyline.md`. Pick one message per slide. Map each
   message to a slide type from `reference/slide-types.md` (or run
   `python3 SKILL_DIR/scripts/build_deck.py --catalog` for the exact fields and limits).
   Vary the types; start with `cover`, end with `end`.

4. **Write the spec** to `decks/<short_name>.json` in the workspace root (create `decks/`).
   - Respect the character limits; shorter is better. Titles are 1 line unless the type allows 2.
   - Use `**double asterisks**` for the one key phrase in a `columns4` body (rendered bold blue).
   - Every fact, number, date and name must come from the sources. Never invent durations,
     metrics, commitments or customer quotes. If you infer something, keep a list to report.
   - Client-facing: apply every rule in `reference/client-safety.md` while writing, not after.

5. **Build**
   `python3 SKILL_DIR/scripts/build_deck.py decks/<short_name>.json -o decks/<Deck_Name>.pptx`
   Fix every `ERROR`. Treat `WARN ... may overflow` as a signal to shorten that text.

6. **Lint** (client-facing decks always use `--client`; add `--deny` for every person's name,
   internal team or tool you saw in the sources that must not leak):
   `python3 SKILL_DIR/scripts/lint_deck.py decks/<Deck_Name>.pptx --client --deny "Name One" --deny "Name Two"`
   The deck is not done until it reports **0 errors**. Fix overlap/overflow warnings by
   shortening text in the spec and rebuilding — never by shrinking fonts below the defaults.

7. **Look at it**
   `python3 SKILL_DIR/scripts/render.py decks/<Deck_Name>.pptx`
   If you can view images, open `decks/<Deck_Name>_render/contact.png` (and single slides as
   needed) and check: text over busy imagery, cramped or empty areas, titles wrapping badly,
   anything that reads wrong. Fix in the spec, rebuild, re-lint. If you cannot view images,
   say so and give the user the contact sheet path.

8. **Report back** briefly:
   - the .pptx path (and the spec path, which is the source of truth for edits),
   - the slide list (one line each),
   - what you left out for client safety,
   - assumptions or inferred facts the user must confirm, as a short numbered list.

## Revisions

When the user asks for changes ("rename this", "combine these slides", "remove the status
column", "add a slide before X"), edit the **spec** and rebuild + lint + render. Never edit the
.pptx by hand or start over. Keep slide order changes explicit in the spec array.

## When no slide type fits

Prefer re-framing the content into an existing type. If you truly need a new layout, add a new
`@slide_type` function in `scripts/slide_types.py` modelled on the closest existing one
(same base slide, same helpers from `deck_lib.py`, same fonts/colors), then run the linter.
Tell the user you extended the skill.

## Style rules the scripts already enforce (do not fight them)

- Canvas 26.67 x 15 in; IBM Plex Sans family only; IBM Blue `#0F62FE` accents; black text.
- Eyebrow (small label) above a large ExtraLight title; footer "IBM Client Engineering / © IBM".
- Body text never smaller than the template's (22–32 pt on this canvas).
- Translucent white cards keep text readable over imagery; no decorative bars or underlines.
