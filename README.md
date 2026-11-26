# Project 18 - Banking Customer Service Multi-Agent Copilot

A bank's support queue needs answers that are correct, grounded in the published policy, and safe to show a customer. This project builds a deterministic multi-agent copilot — **router, adaptive-retrieval, compliance, and response agents** with a full audit trace — and evaluates it against a single-pass RAG baseline on a 13-ticket suite with expected routing, citation, grounding, escalation, and compliance labels.

## What this project answers
- Does explicit dynamic routing (domain classification + multi-domain tickets) beat one-pass retrieval over the whole corpus?
- What does adaptive RAG buy: when does a raw query fail and a domain-expanded query find the right policy?
- Are answers grounded — every number traceable to a cited policy section — and auditable turn by turn?
- Can a compliance layer catch guarantee-language traps that a pure retrieval system answers straight past?
- When should the copilot refuse to answer and escalate instead of hallucinating?

## Assumptions
- No external LLM/API: agents are deterministic Python components (TF-IDF scoring + rule tables). The multi-agent orchestration is the subject; an LLM would replace the scoring, not the architecture.
- The 14-section policy KB is small and non-contradictory; a real handbook's near-duplicate sections make routing/retrieval harder.
- The 13-ticket suite is a curated test harness — "1.00" means every designed scenario passes, not production accuracy.
- Compliance rules are policy-stated disclaimers, not legal advice; a bank's real rulebook is larger and reviewed by counsel.
- Tickets carry no customer identity; balances/profile lookups are out of scope by design.

## Folder structure
```
project_18_banking_multi_agent_copilot/
├── data/
│   ├── bank_kb.csv                # 14 policy sections x 6 domains
│   ├── compliance_rules.csv       # 4 trigger->disclaimer rules
│   ├── tickets.json               # 13 tickets + expected behavior labels
│   └── DATA_DOCUMENTATION.md
├── src/
│   ├── generate_data.py           # fixture generator (deterministic)
│   ├── copilot.py                 # Router/Retrieval/Compliance/Response agents,
│   │                              # Copilot + SinglePassCopilot + grader
│   └── main.py
├── notebook/
│   └── banking_multi_agent_copilot.ipynb
└── outputs/                       # charts (PNG)
```

## Install prerequisites
Python 3.11 with:
```
numpy, pandas, matplotlib, scikit-learn
```
See `requirements.txt`.

## Run the Python program
```
cd project_18_banking_multi_agent_copilot
python src/main.py
```
It replays every ticket through the copilot (printing status, routed domains, retrieved level, citations, fired compliance checks, confidence) and through the single-pass baseline, scores both on six metrics, and writes charts to `outputs/`.

## Run the notebook
```
cd notebook
jupyter notebook banking_multi_agent_copilot.ipynb
```
The notebook reads `../data/` and reproduces the analysis interactively.

## Optional: recreate the data
```
python src/generate_data.py
```
Fixtures are fixed (no randomness), so the evaluation is stable across runs.

## Key observations (what the output means)
- **The copilot passes every labeled behavior (1.00 on routing, status, cite coverage, answer keys, groundedness, compliance); the single-pass baseline fails where the copilot's agents exist**: routing 0.85, status 0.92, cite coverage 0.92, answer keys 0.91, compliance 0.00. The baseline's failure is structural: with no compliance agent it answers "Guarantee that my replacement card arrives tomorrow" straight past the guarantee trap, and with no adaptive retrieval it cites nothing for the vague rephrasing ticket.
- **Adaptive RAG is visible end to end**: T13 ("premium checking ... cost ... each year") has zero citations at level 0 (best similarity below the 0.22 threshold), and the router-expanded query finds `ca_fees` at 0.57 confidence — the $95 annual fee answer exists only because retrieval was allowed to retry. 1/13 tickets needed expansion; 1/13 (pet insurance) correctly escalated with no citations instead of answering from the nearest irrelevant section.
- **Grounding is measured, not claimed**: every numeric token in every answer appears verbatim in a cited section (1.00 for the copilot). Baseline "groundedness 1.00" partly reflects vacuous passes on tickets it cited nothing for — cite coverage is the honest companion metric.
- **Compliance is data-driven, not hardcoded**: 6 rule firings across 13 tickets (guarantee disclaimers on T05/T12, variable-APR disclosure on T08, fraud-reporting disclosure on T06, fee disclaimer on T04) all come from `compliance_rules.csv` rows — adding a rule means adding a row, not editing agent code.
- **Every ticket leaves an audit trace**: queries tried, retrieval level, cited sections with scores, fired rules, final status — the trace in stdout is the artifact an auditor would inspect, and it is the same object the grader scores against.

## Improvements / next steps
- Replace TF-IDF scoring with an LLM/embedding router while keeping the deterministic agents, rule table, and grader — the harness is model-agnostic by design.
- Grow the KB with near-duplicate and versioned policy sections to stress routing and retrieval realistically.
- Add a personalization agent (account profile lookup) with strict tool permissions, mirroring real copilot architectures.
- Escalation quality: today escalation is a status; production needs handoff payloads (trace + candidate sections) so humans resolve faster.
- Expand the suite with adversarial rephrasings and multilingual tickets, then re-score; track confidence thresholds on real traffic.
