# Storylines

One message per slide. The title states the message; the body proves it. Build toward what the
deck is for (a decision, a re-engagement, a kickoff) and end on a concrete ask.

## A. Account retrospective → path forward (client-facing, 13–16 slides)

The pattern behind `examples/verizon_atom_ai_retro.json`. Use when an engagement went sideways
and IBM wants a second chance.

| # | Type | Message |
|---|---|---|
| 1 | cover | "<Program>: looking back, moving forward" |
| 2 | agenda | Looking back · What we heard · What has changed · A path forward |
| 3 | stats | What we built together (only numbers stated in the sources) |
| 4 | timeline | The engagement chronology; setbacks marked `negative`, two phase brackets |
| 5 | quote | The client's position in their words (unattributed) + "We agree…" |
| 6 | columns4 | Where the platform/engagement fell short — candid, no blame on the client, plus the impact callout |
| 7 | table | What has changed (new release / new capability), mapped to the client's needs; highlight the headline item; footnote any availability caveat |
| 8 | themes | Where their open requests stand — grouped key points, **no ticket or RFE numbers** |
| 9 | hub | The opportunity (e.g. one control plane for agents built anywhere) |
| 10 | comparison | Meet the AI FDE: what FDEs do; before → now |
| 11 | phases | The proposal: who does what, with gates ("IBM carries the install. You judge the result.") |
| 12 | checklist | Proof at every gate: what the client can inspect at each phase |
| 13 | grid4 | FDEs become <Client>'s advocate inside IBM (what we are pursuing on their behalf) |
| 14 | needs | What we need from you + Next step / And after |
| 15 | end | |

Rules for this storyline
- Acknowledge failures plainly and factually. Don't make excuses and don't blame the client.
- Internal "asks of leadership/product" become "what we are pursuing on your behalf". They are
  never presented as IBM commitments unless the source says the commitment was made.
- The FDE slide comes **before** the path-forward phases.
- Fold a separate "The ask" into the `needs` slide's Next step / And after card.

## B. FDE introduction / pitch (new client, 7–9 slides)

Uses `reference/pitch-content.md`.

cover → comparison (the problem: pilot vs production, before → with FDE) → columns4 (four
outcomes we hold ourselves accountable for) → phases (Technical Qualification → Scope → Build →
Deploy → Adopt) → checklist (deliverables per phase) → grid4 (what we bring) → needs (what we
ask + first step) → end.

## C. Engagement status / QBR (existing client, 8–11 slides)

cover → agenda → stats (progress numbers from the sources) → timeline (since last review) →
table (requests → status, with `status` chips if the user wants statuses) → themes (risks and
open items) → phases (next quarter plan) → needs (decisions needed) → end.

## Sizing

- Live meeting: about 1.5–2 minutes per slide. A 30-minute slot is 10–14 slides.
- Pre-read: the same structure, but bodies can use the full character limits.
- If the user gives a slide count, hit it exactly.
