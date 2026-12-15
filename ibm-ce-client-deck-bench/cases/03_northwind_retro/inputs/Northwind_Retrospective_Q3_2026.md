# Northwind Logistics – Account Retrospective (INTERNAL ONLY)

**Prepared by:** FDE team, IBM Client Engineering
**Date:** September 30, 2026
**Customer:** Northwind Logistics (Rotterdam HQ, EU operations in 9 countries)
**Primary stakeholder:** Lena Vos, Head of Digital Operations
**IBM account team:** Tom Becker (CSM), Dan Okafor (seller), Priya Raman (watsonx Orchestrate PM)
**Status:** Production pilot paused; renewal at risk ($1.2M ARR, renewal date Jan 2027)

---

## 1. Executive summary

Northwind adopted watsonx Orchestrate SaaS in March 2025 to automate freight quoting and
carrier invoice matching. Both use cases worked in pilot: the freight-quote agent cut average
quote turnaround from 4 hours to 20 minutes for the Benelux desk, and the invoice-matching agent
auto-matched 71% of carrier invoices in its first month.

The customer-facing rollout stalled on three platform gaps: response latency in the customer
service agent (p95 of 9–11 seconds), no single sign-on with Northwind's Okta tenant, and EU data
residency (Northwind's legal team requires processing inside the EU). Audit logging was also too
thin for their compliance team.

Lena's position, in her words: "We can't put agents in front of customers if they take ten
seconds to answer."

Internal note: the client is also running a Copilot Studio pilot in their UK unit. Dan wants us to
qualify the expansion opportunity before the renewal conversation.

## 2. Timeline

| When | Event |
|---|---|
| Mar 2025 | watsonx Orchestrate SaaS purchased; two use cases scoped |
| Jun 2025 | Freight-quote agent live for the Benelux desk (4 h → 20 min quote turnaround) |
| Sep 2025 | Invoice-matching agent live; 71% auto-match rate in month one |
| Jan 2026 | Customer-service agent pilot starts; p95 latency 9–11 s |
| Apr 2026 | Okta SSO blocker raised; workaround with shared service accounts rejected by Northwind security |
| Jun 2026 | Legal requires EU data residency; tenant is hosted in US-East |
| Sep 2026 | Customer-facing rollout paused by Northwind |

## 3. Key issues

- **Latency**: customer-service agent p95 9–11 s, target < 3 s. Support case TS019283746
  (https://w3.ibm.com/tools/caseviewer/case/TS019283746). Root cause traced to tool-call chaining.
- **SSO**: no SAML/OIDC SSO for the Okta tenant. RFE ORCH-I-2231
  (https://ibm-data-and-ai.ideas.aha.io/ideas/ORCH-I-2231).
- **EU data residency**: tenant in US-East; no EU region available at purchase. Case TS019455120.
- **Audit logging**: compliance needs exportable audit logs of agent actions. RFE ORCH-I-2240.
- Internal GitHub tracking: https://github.ibm.com/wxo/escalations/issues/8812

## 4. What the October 2026 SaaS release delivers (from release notes)

- SAML 2.0 and OIDC single sign-on, including Okta
- New EU region: Frankfurt (eu-de), with in-region processing for agent runtime and knowledge
- Parallel tool execution and response streaming (IBM benchmark: ~45% lower p95 latency for multi-tool agents)
- Audit log export API (agent actions, tool calls, admin changes) to S3-compatible storage or a SIEM

## 5. Recommended path forward

1. FDEs migrate the tenant to the Frankfurt region with Northwind's platform team.
2. FDEs configure Okta SSO and retire shared service accounts.
3. FDEs re-architect the customer-service agent for parallel tool calls and streaming; success
   criterion: p95 latency under 3 seconds on Northwind's own test set.
4. Enable audit log export into Northwind's SIEM (Splunk) and review with their compliance lead.
5. Joint go/no-go on the customer-facing rollout after a two-week shadow run.

Asks of leadership: approve FDE capacity (2 engineers, 8 weeks); Priya to confirm the Frankfurt
migration tooling is GA.
