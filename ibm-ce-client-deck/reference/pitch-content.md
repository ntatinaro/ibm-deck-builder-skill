# Reusable content from the FDE client pitch

Taken from `templates/IBM_FDE_Client_Pitch_Visual.pptx` (content reference only; it uses a
different dark visual style, so never copy its look). Reuse the messages, not the wording
verbatim. Run `python3 scripts/inspect_deck.py templates/IBM_FDE_Client_Pitch_Visual.pptx --text`
for the full text.

## Positioning
- "From working demo to working business." IBM embeds senior engineers inside the client team,
  on their systems, data and workflows, to take one high-value AI use case from idea to a
  production system people use.
- The hard part of enterprise AI isn't the model. It's the gap between a pilot that impressed and
  a system the business depends on. The pitch deck cites "~95% of enterprise gen-AI initiatives
  deliver no measurable return (2025 industry research)". Only use it with that attribution.
- What makes pilots stall: data and integration gaps, no sponsor or ROI metric, workflows that
  never change, governance that stalls approval.

## The model
- An IBM engineer, embedded in your team, accountable for the outcome.
- Two capabilities, one person: **engineering depth** (designs, builds, integrates, hardens
  systems on real data and load) and **organizational judgment** (finds the true problem, builds
  trust with users, steers through to adoption).
- Not staff augmentation: access and pairing are what make the outcome and the handover real.

## Four commitments
1. Speed: problem to production, baseline and target measured from day one.
2. Adoption, not just go-live: redesign the workflow with users; drive measurable daily use.
3. Complexity: take the problems where the path to value is unclear.
4. Leverage: trained people, reusable patterns, an evaluation framework that keeps the system honest.

## Five phases (checkpoints, not calendars)
| Phase | Gate / deliverable |
|---|---|
| Technical Qualification (2–4 weeks) | Signed problem statement; documented baseline (accuracy, speed, cost) |
| Scope | Written definition of done with an acceptance threshold the client signs; eval set authored by client experts |
| Build | End-to-end system on real data, scored weekly; security & model-risk sign-off; rollback tested; observability live |
| Deploy | Shadow → limited live → cutover; production volume at a stable error rate; adoption tracked from day one |
| Adopt | Client engineer ships a change end to end, alone; ownership transfer and value review against baseline |

## Regulated reality
Shadow mode → limited live → full production, with gates: error ≤ threshold, overrides stable.
Weekly eval scores, rollback tested, model-risk & security sign-off, observability live.

## Platform
watsonx Orchestrate (agents, tools, integrations; AgentOps monitoring), watsonx.governance
(audit, monitoring, compliance), IBM engineering tooling incl. IBM Bob. Field learning flows back
to IBM product teams.

## We bring / we ask
- We bring: senior engineers embedded; the full IBM bench; discipline to production; capability transfer.
- We ask: an executive sponsor; your experts' time; a pairing engineer; governance at the table early.

## First step
A half-day working session with the sponsor and domain leads to shortlist workflows → select one
use case → a 2–4 week Technical Qualification inside the client environment.
