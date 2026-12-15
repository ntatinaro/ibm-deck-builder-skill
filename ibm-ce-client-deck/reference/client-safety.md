# Client-facing safety rules

Source documents for these decks are usually **internal** (retrospectives, account notes,
escalation threads). The client will read every word of the deck, including speaker notes.

## Never include

| Category | Examples | Do instead |
|---|---|---|
| Internal links | w3.ibm.com, github.ibm.com, ibm.box.com, SharePoint, Salesforce/Gainsight, Aha, Slack, Jira | Drop. Keep them in your report to the user. |
| Ticket and idea IDs | `TS021946173`, `LSABER-I-1148`, `ASSISTANT-I-524` | Summarise as key points ("configurable per-tool timeouts"). Only list IDs if the user explicitly asks. |
| IBM employee names | Product managers, support engineers, CSMs, sellers | Use roles ("IBM Product", "an IBM Support tiger team"). |
| Client individuals in a critical light | "X stopped attending calls" | Describe the situation, not the person. Quotes stay unattributed. |
| Sales language | "qualify the opportunity", "deal", "upsell", "win back", "at risk" | Frame around the client's outcome. |
| Competitive intel | "users are moving to <competitor>", "in-house tool threatens us" | Leave out. Neutral, factual mentions of tools the client uses (e.g. "Claude-powered agents") are fine when they serve the client's story. |
| Internal asks of leadership / product | "Leadership must commit to…" | "We are pursuing … on your behalf; we will share confirmed dates." |
| Licensing / commercial issues | entitlement tracking gaps, pricing | Leave out unless the user asks. |
| Unconfirmed availability | "available on-prem" when the notes are SaaS release notes | Say what the notes say and add a footnote: "availability … will be confirmed". |

## Always

- Every number, date and claim traceable to the sources.
- Candid about what went wrong; never defensive; never blame the client.
- Put internal-only context the presenter needs into **your report to the user**, not speaker notes.
- Before finishing, run `lint_deck.py --client` with `--deny` for each name and internal term you saw.

## Report these to the user

List anything you softened, omitted, inferred or could not verify, as numbered questions. Typical:
availability of a feature in the client's deployment model, whether a quote may be shown, whether
naming a third-party product is OK, statuses you inferred because the sources were silent.
