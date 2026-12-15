# Slide types

Each type starts from one slide of `templates/IBM_CE_Intro_presentation.pptx` (its "base") and keeps
that slide's background, imagery, fonts and footer. Pick types that fit the *message*, and vary
them: a good 12–16 slide deck rarely uses one type more than twice.

| Type | Base look | Use it for | Avoid when |
|---|---|---|---|
| `cover` | Blue ribbon image | Always slide 1 | — |
| `agenda` | Light gray gradient | 2–4 sections in a longer deck | Decks under 8 slides |
| `stats` | White top, blue band with 3D blocks | 2–3 headline numbers that prove a point | Numbers you would have to estimate |
| `timeline` | White to lavender wave | Chronology, 3–10 dated events; mark setbacks `"tone": "negative"` | Undated sequences (use `phases`) |
| `quote` | Ribbon image | One stakeholder statement + your one-line response | Long quotes; attributing words the source does not contain |
| `columns4` | White, 4 ruled columns | Exactly 4 findings / issues / pillars with a tag and a **key phrase** | 3 or 5 items (use `themes` or `grid4`) |
| `table` | White | Need → answer mapping, up to 8 rows; optional `highlight` row; optional `status` chips | More than 8 rows (split or summarise) |
| `themes` | Light gray gradient | 2–4 grouped key points with short bullets (status of requests, risks) | Line-by-line ticket lists |
| `hub` | Blue with purple knot | Many sources flowing into one platform (control plane, gateway) | Sequential flows |
| `comparison` | Light gray | Introduce a role/model (left) + before → now rows (right) | Pure feature lists |
| `phases` | Wave | A 3–5 step plan with owners and gates | Dated schedules you were not given |
| `checklist` | White | Deliverables / commitments per phase, with check marks | More than 5 items |
| `grid4` | Blue with stacked coins | 4 short commitments or benefits; title may be 2 lines | Long bodies (≤95 chars each) |
| `needs` | Blue with towers | What the client must provide (exactly 4) + optional "Next step / And after" card. Use as the closing ask. | — |
| `ask` | Light gray with blocks | Standalone call to action when you are not listing client needs | Decks that also have `needs` |
| `end` | IBM logo | Always last | — |

Tips
- Titles: keep to the limits below; for `phases` and `grid4` pass a list of 2 lines for a two-line title.
- `columns4.body`: wrap exactly one phrase in `**…**`; it renders bold IBM Blue.
- `table.rows[].highlight: true` shades one row (use it for the headline item).
- `timeline.phases`: `{ "label", "from", "to", "tone" }` draws a labelled bracket under milestones `from..to` (0-based).
- Any slide can carry `"notes"` (speaker notes). In client decks, notes are scanned by the linter too.
- `title_size` (pt) overrides the title size on any slide; use sparingly.

## Fields and limits (generated from the code: `python3 scripts/build_deck.py --catalog`)

```

cover  (template slide 1) - Opening slide over the blue ribbon image.
    eyebrow: text <= 60 chars
    title: text <= 40 chars
    subtitle: text <= 60 chars (optional)
    date: text <= 30 chars (optional)

quote  (template slide 1) - A single stakeholder statement (a quote, a principle) and your one-line response.
    eyebrow: text <= 40 chars
    quote: text <= 90 chars
    response: text <= 90 chars (optional)
    response_note: text <= 70 chars (optional)

end  (template slide 9) - Closing IBM logo slide. Always last.

agenda  (template slide 5) - Agenda / sections overview, 2-4 numbered columns.
    eyebrow: text <= 30 chars
    title: text <= 28 chars
    items: list of 2-4 x {head: text <= 22 chars, body: text <= 110 chars}

stats  (template slide 2) - Two or three headline numbers in the blue band, with a framing sentence above.
    eyebrow: text <= 30 chars
    title: text <= 30 chars
    subtitle: text <= 170 chars (optional)
    stats: list of 2-3 x {value: text <= 4 chars, label: text <= 100 chars}

timeline  (template slide 4) - Chronology of an engagement, 3-10 milestones alternating above/below a line.
    eyebrow: text <= 30 chars
    title: text <= 30 chars
    milestones: list of 3-10 x {date: text <= 20 chars, text: text <= 80 chars, tone: one of ['positive', 'negative'] (optional)}
    phases: list of 0-3 x {label: text <= 30 chars, from: num, to: num, tone: one of ['positive', 'negative'] (optional)} (optional)

columns4  (template slide 10) - Exactly four findings/issues/pillars, each with a short tag and a body using **emphasis**.
    title: text <= 30 chars
    intro: text <= 170 chars
    callout: text <= 140 chars (optional)
    callout_lead: text <= 20 chars (optional)
    columns: list of 4-4 x {head: text <= 22 chars, tag: text <= 34 chars, body: text <= 220 chars}

table  (template slide 2) - Two-column mapping (need -> answer), up to 8 rows; optional status chips and one highlighted row.
    eyebrow: text <= 30 chars
    title: text <= 32 chars
    subtitle: text <= 110 chars (optional)
    col_headers: list of 2-3 x text <= 30 chars (optional)
    rows: list of 2-8 x {need: text <= 34 chars, detail: text <= 140 chars, highlight: bool (optional), status: one of ['New', 'Partial', 'Open'] (optional)}
    footnote: text <= 150 chars (optional)

themes  (template slide 5) - Key points grouped into 2-4 themes with short bullets (status summaries, open requests).
    eyebrow: text <= 30 chars
    title: text <= 30 chars
    subtitle: text <= 110 chars (optional)
    themes: list of 2-4 x {head: text <= 36 chars, tag: text <= 45 chars (optional), tag_tone: one of ['blue', 'gray'] (optional), bullets: list of 1-3 x text <= 90 chars}

hub  (template slide 3) - Many sources flowing into one platform/capability (control plane, gateway, hub).
    eyebrow: text <= 30 chars
    title: text <= 20 chars
    subtitle: text <= 100 chars (optional)
    sources_label: text <= 20 chars (optional)
    sources: list of 3-5 x text <= 28 chars
    hub_title: text <= 36 chars
    capabilities: list of 2-3 x {label: text <= 10 chars, text: text <= 55 chars}
    band: text <= 80 chars (optional)

comparison  (template slide 8) - Introduce a role/model on the left; before -> now comparison rows on the right.
    eyebrow: text <= 30 chars
    title: text <= 20 chars
    lead: text <= 95 chars
    body: text <= 180 chars (optional)
    chips_label: text <= 30 chars (optional)
    chips: list of 0-2 x text <= 24 chars (optional)
    chips_note: text <= 120 chars (optional)
    before_label: text <= 28 chars
    after_label: text <= 34 chars
    rows: list of 2-4 x {label: text <= 24 chars, before: text <= 75 chars, after: text <= 70 chars}

phases  (template slide 4) - A 3-5 step plan with owners and gates (proposal, engagement plan).
    eyebrow: text <= 30 chars
    title: text or list of up to 2 lines, <= 26 chars each
    phases: list of 3-5 x {head: text <= 10 chars, lead: text <= 50 chars, detail: text <= 100 chars, owner: text <= 18 chars (optional), gate: text <= 32 chars (optional)}
    footnote: text <= 90 chars (optional)

checklist  (template slide 2) - Numbered rows with a check mark: deliverables, commitments, acceptance criteria.
    eyebrow: text <= 30 chars
    title: text <= 30 chars
    subtitle: text <= 110 chars (optional)
    items: list of 3-5 x {label: text <= 12 chars, text: text <= 110 chars}

grid4  (template slide 6) - Four short commitments/benefits in a 2x2 grid beside the coins image.
    eyebrow: text <= 30 chars
    title: text or list of up to 2 lines, <= 30 chars each
    items: list of 4-4 x {head: text <= 24 chars, body: text <= 95 chars}
    footnote: text <= 130 chars (optional)

needs  (template slide 7) - What we need from the client (4 items) plus an optional next-step / and-after card. Use as the closing ask.
    eyebrow: text <= 30 chars
    title: text <= 24 chars
    items: list of 4-4 x {head: text <= 20 chars, body: text <= 95 chars}
    next_step: text <= 130 chars (optional)
    after: text <= 120 chars (optional)
    next_label: text <= 16 chars (optional)
    after_label: text <= 16 chars (optional)

ask  (template slide 8) - Standalone call to action beside the blocks image (use 'needs' if you also list client requirements).
    eyebrow: text <= 30 chars
    title: text <= 20 chars
    request: text <= 140 chars
    after_label: text <= 20 chars (optional)
    after: text <= 140 chars (optional)

All types also accept: notes (speaker notes), title_size (pt).
```
