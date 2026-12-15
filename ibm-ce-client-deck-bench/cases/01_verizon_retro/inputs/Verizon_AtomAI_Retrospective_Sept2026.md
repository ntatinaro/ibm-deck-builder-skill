# Verizon Atom AI - Account Retrospective

**Prepared by:** FDE Aro Ntatin \
**Date:** September 22, 2026 \
**Customer:** Verizon - Atom AI platform (formerly Atlas AI) \
**Primary stakeholder:** Sunny Singh \
**Status:** All IBM components deprecated in Verizon's dev environment

---

## 1\. Executive Summary

Over roughly two years, Verizon's Atom AI platform went from a strong, showcase-worthy watsonx deployment to a full deprecation of IBM software in their dev environment. The core problem was not the use cases, which succeeded, but the on-prem, air-gapped, watsonx offerings. IBM's on-prem releases lagged behind the SaaS releases by one to two months and was fragile to install and upgrade. In addition it lacked enterprise controls (RBAC, rate limiting, identity integration) that Sunny needs to run Atom AI as a shared service for other Verizon business units.

Sunny's position, stated repeatedly: **Atom AI will not be IBM's testing ground.** He wants a mature product first, then evaluation, not the reverse.

Meanwhile, Verizon's business users have shifted to building agents with Claude, and there was a mention of a VZ in-house built agent-building tool. The one remaining opportunity for WXO is the newly released **control plane**, positioned as the central monitoring layer for all agents on the platform, but only if the on-prem deployment is flawless.

---

## 2\. Platform Overview

One dev Environment (Tampa)\
Two production Environments (Arlington, Omaha)

| Component                                 | Role in Atom AI                | Current status                                                       |
|-----------------------------------------|------------------------------|--------------------------------------------------------------------|
| watsonx.ai                                | LLM inference, ML use cases    | Deprecated June 11 2026; replaced by Verizon-hosted LLMs via LiteLLM |
| watsonx Orchestrate (on-prem, air-gapped) | Agent platform                 | Down (deprecated in dev, Sept 2026)                                  |
| watsonx.data                              | Data lakehouse, Presto & Spark | Down (deprecated in dev, Sept 2026)                                  |
| DataStax Langflow                         | Agent/flow building            | Running, VZ evaluating Langflow Q4 pre-release                       |

Key environment constraints: **on-prem, air-gapped, multi-tenant** (Sunny self-hosts and provides Atom AI as a service to other Verizon BUs).

---

## 3\. Timeline for Context

| When                 | Event                                                                                                                                                                                                                              |
|--------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Jan. 2025            | Engagement begins as Atlas AI, primarily watsonx.ai. Multiple use cases explored.                                                                                                                                                  |
| 2025                 | MOP to Code runs for several months with strong results: Vectorize MOP documents from various vendors, system generates ansible/python code, executed against Verizon's network. Verizon presents the use case at IBM TechXchange. |
| July 2025            | Verizon procures and deploys watsonx Orchestrate on-prem. Verizon is among the earliest on-prem, air-gapped adopters.                                                                                                              |
| Q3 2025              | Two-day in-person working session between WXO product leadership (Gargi, Essad, and team) and Sunny to review RFEs and roadmap. Dedicated RFE team formed (Mekki, Francisco) and maintained the RFE list via weekly calls with VZ. |
| June - Dec. 2025     | Additional use cases delivered: ChatDB, Image sign analysis, PCAP analysis and 5G Splicer. All POCs successful and were transitioned to the client or TEL.                                                                         |
| Aug. 2025 - May 2026 | 10 plus Agentic AI Bootcamps delivered to VZ educating various VZ users on how to leverage the platform. Last Bootcamp was delivered via VZ's on-prem platform.                                                                    |
| Q1 Feb 2026          | Active POC blocked because an on-prem upgrade was delayed and hit multiple issues (flagged by Support).                                                                                                                            |
| Q1 2026              | Sunny stops attending RFE calls. States Atom AI will not be IBM's testing ground.                                                                                                                                                  |
| June 11 2026         | Sunny deprecates watsonx.ai entirely; moves to self-hosted LLMs served through LiteLLM (WXO consumes models via LiteLLM).                                                                                                          |
| June 2026            | Running RFE document stops being updated.                                                                                                                                                                                          |
| Aug 2026             | Demos of control plane and agent identity. Sunny is interested in agent identity but on-prem availability is December, and it only supports IBM Verify and Active Directory (Verizon uses Keycloak).                               |
| Sept 2026            | Sunny deprecates all IBM software in dev: WXO and watsonx.data taken down. WXO use cases in progress are blocked.                                                                                                                  |

---

## 4\. WXO Key Issues Encountered

### 4.1 On-prem lagging SaaS

- WXO product development is geared toward the SaaS offering; on-prem is secondary.

- Fixes for on-prem issues shipped in the *next* release, and on-prem releases trail SaaS by one to two months, so every fix and feature arrives late along with other regressions.

### 4.2 Fragile installs/upgrades for air-gapped environment

- Nearly every install, upgrade, or backup required Support on live calls to work through failures.

- Custom patches were applied during installs/upgrades and, as far as I can determine, were never documented (raised by Support; details still outstanding).

- Net effect: every upgrade became a risk event for the customer, and dev reliability suffered.

- Active RFE: Need to include '\_' in the names of instances. https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1274

- Active RFE: Need option to rename the wxO instances on-prem. https://ibm-data-and-ai.ideas.aha.io//ideas/ASSISTANT-I-524

- Support Ticket: Python tool import issues between ADK running in Windows and Linux to import custom python packages from VZ’s air-gapped private registry regardless of **-extra-index-url** https://w3.ibm.com/tools/caseviewer/case/TS021946173

- Support Tickets from Tyler Philips: Verizon had experienced problems during a CPD upgrade with the multiple cert managers in both of their environments. https://github.ibm.com/PrivateCloud-analytics/Zen/issues/43592 (FDEs don’t have access to github issues) This caused a lot of issues and Sunny was frustrated from it.

### 4.3 Licensing Service

- There was an open issue where IBM Licensing Service didn't support proper tracking of WXO in terms of WXO's entitlements.

- Partially resolved? Erik Fiedorowicz mentioned it is still an open item Sept 2026.

- Could be potential future issue if VZ needs to start reporting.

- FDEs activly testing WXO on-prem and licesing service for both Software-Hub and Software-Hub independent WXO installations.

### 4.4 Missing enterprise controls for a shared platform

- **WXO RBAC:** No way to scope visibility. Every user sees every agent in the instance; no publish/hide model.

  - Active RFE: Need direct link to access Watsonx Orchestrate https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1096

- **Resource protection / rate limiting:** Any BU user can, e.g., deploy a knowledge base without approval and overload Sunny's underlying infrastructure. No rate limiting per user or BU.

  - Active RFE: Throttling/Rate Limiting https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1148

  - Active RFE: When we upload files on to the knowledge base, there is no indication of upload progress. https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1107

  - Active RFE: Tool calls should have individual configurable timeouts https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1692

  - ^^ Langflow integration blocker

- **Error Handling:** When a failure occurs with the underlying infrastructure WXO logging should provide basic root cause level errors

  - Active RFE: Improve Error Handling and User Feedback for Context Window Exceedance and vLLM Failures https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1155

  - Active RFE: Instead of 504 errors, concise errors should be surfaced to the user, instead of having to dig through CP4D/vLLM logs https://ibm-data-and-ai.ideas.aha.io//ideas/LSABER-I-1154

  - Support Ticket: /v1/orchestrate/agents/external-chat 500s on any include= query param — unresolved https://w3.ibm.com/tools/caseviewer/case/TS022743341

### 4.5 Agent Identity Feature

- Agent identity (the feature Sunny found most differentiated) supports only IBM Verify and Active Directory in initial release. Verizon uses **Keycloak** and IBM support for keycloak is further out. A compelling feature that cannot be used by this customer.

- Client mentioned potential consideration of IBM Verify deployment to accelerate but introduces additional risk

---

## 5\. Competitive Pressure

- Verizon business users Sunny works with are now largely **building agents with Claude**.

- A contractor on Sunny's team reports they have built an **in-house agent-building tool**.

- Sunny is already self-sufficient for LLM inference (LiteLLM) and has no clear plan to return to watsonx.ai for ML use cases.

---

## 6\. FDE Recommended Path Forward

The **control plane** is WXO's last realistic opening at Verizon. It maps directly to Sunny's actual need: a single place to monitor and govern all agents on Atom AI, regardless of where they were built (Claude, LangGraph, in-house, WXO).\
\
Proposed FDE Action plan directly addresses Sunny’s recent comment “WXO is too heavy to support”:

1. Sunny provides IBM FDEs access to a fresh OpenShift Environment in Dev(Tampa) with minor VZ support from Sandeep and others on his team.

2. IBM FDEs will lead and execute the entire air-gapped on-prem WXO installation with the support form IBM Support Tiger Team and Product as needed. This Installation will include the on-Prem mid October release with the software hub independent installation. 

3. Once the software has been installed successfully IBM and VZ will define the success criteria on an initial use case for proper re-evaluation of WXO. (Ex. Onboard and monitor custom Claude powered agents with WXO’s control plane).

4. IBM FDEs will build and deploy this initial use case on this newly deployed WXO instance hands free from the client. 

5. Under the new IBM CE FDE mission FDEs are put in this position to advocate for the client and properly articulate specific product related issues with complete transparency during escalations. This engagement model eliminates IBM/VZ friction during escalations.

6. In the case the client is unwilling to provide the required infrastructure to execute this POC we will request the client to share VZ’s infrastructure configurations so the FDE team can replicate the clients environment in TZ. (Ex. Air Gapped, LiteLLM for inference, JFrog for artifactory, etc)

Asks of leadership and product:

1. Ensure the client is willing to **fully engage** one last time with the above plan. The sales opportunity must still be qualified. 

2. Ensure the **on-prem, air-gapped, Software-Hub Independent** control plane October release is delivered flawlessly to rebuild trust with Sunny. A single failed install reintroduces friction to the conversation.

3. Proper support for the FDE team both from IBM Support and IBM Product. Clear defined **escalation channels**. 

4. **Commit to a open RFE resolution timeline** either committed dates for RFE resolution or clear communication from IBM product if not considered.

5. **Close the on-prem/SaaS gap** for this account: same-release fixes, documented patches, IBM tested air-gap upgrade path. Enable VZ specific on-prem air-gapped private preview prior to GA releases to identify and resolve issues prior to GA release. Expedite Keycloack support for agent identity, or the feature is not viable for Verizon.

6. **Deliver enterprise controls** required for a multi-tenant shared service protecting underlying infrastructure.

7. **Re-establish the RFE cadence** with a visibly updated tracker and firm dates.

If these are met, there is a credible case to ask Sunny to re-evaluate WXO. Without them, the remaining watsonx footprint at Verizon will remain at risk.

---

## 7\. References

- Gainsight support ticket history: https://ibmsc.lightning.force.com/lightning/r/Account/0013h00000w1gmCAAQ/view

- RFE tracking list (Mekki, Francisco): https://ibm-my.sharepoint.com/:x:/p/francisco_becker/IQAiaRZDNBzQQafz4vm67phWATJkC7ZdEjsfyowhuusAAck?e=Cug4kM

- Prior CSM (Kapil) transition document (context and history): https://ibm.box.com/s/8g5l40n21yb15imrbiys8kluqd4omdlc

- AI FDE RFE Box Folder: https://ibm.box.com/s/x80yyx1strsr1oqv5nintujd2iwm85ms