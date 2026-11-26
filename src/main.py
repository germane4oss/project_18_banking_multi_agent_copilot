import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from copilot import (Copilot, SinglePassCopilot, evaluate, load_data,
                     RETRIEVE_THRESHOLD)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

METRICS = ["routing_accuracy", "status_accuracy", "cite_coverage",
           "key_accuracy", "groundedness", "compliance_ok"]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    kb, rules, tickets = load_data()
    agent = Copilot(kb, rules)
    baseline = SinglePassCopilot(kb)

    agent_results, baseline_results = [], []
    for t in tickets:
        answer_a, trace_a = agent.handle(t)
        answer_b, trace_b = baseline.handle(t)
        agent_results.append((answer_a, trace_a))
        baseline_results.append((answer_b, trace_b))
        exp = t["expected"]
        print(f"\n{t['ticket_id']} [{exp['status']}] {t['text']}")
        print(f"  agent    status={trace_a['status']:9s} domains={trace_a['domains']} "
              f"cites={trace_a['citations']} checks={trace_a['checks']} "
              f"conf={trace_a['confidence']:.3f} hops={trace_a['hops']}")
        print(f"  baseline status={trace_b['status']:9s} cites={trace_b['citations']} "
              f"conf={trace_b['confidence']:.3f}")

    m_agent = evaluate(agent_results, tickets, kb)
    m_base = evaluate(baseline_results, tickets, kb)
    table = pd.DataFrame({"multi_agent": m_agent, "single_pass": m_base})
    print("\n== evaluation ==")
    print(table.round(3).to_string())

    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(METRICS))
    ax.bar([i - 0.2 for i in x], [m_agent[m] for m in METRICS], width=0.4,
           label="multi-agent copilot", color="#2b6cb0")
    ax.bar([i + 0.2 for i in x], [m_base[m] for m in METRICS], width=0.4,
           label="single-pass baseline", color="#9b9ba3")
    ax.set_xticks(list(x), [m.replace("_", "\n") for m in METRICS], fontsize=9)
    ax.set_ylim(0, 1.05)
    ax.set_title("Multi-agent copilot vs single-pass RAG baseline")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "copilot_metrics.png"))
    plt.close(fig)

    confs = [r[1]["confidence"] for r in agent_results]
    levels = [("L0" if len(r[1]["hops"]) <= 2 and r[1]["citations"]
               else "L1" if r[1]["citations"] else "ESC") for r in agent_results]
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = {"L0": "#2b6cb0", "L1": "#dd6b20", "ESC": "#c53030"}
    ax.bar(range(len(confs)), confs, color=[colors[l] for l in levels])
    ax.axhline(RETRIEVE_THRESHOLD, ls="--", color="black", lw=1,
               label=f"retrieval threshold {RETRIEVE_THRESHOLD}")
    ax.set_xticks(range(len(confs)), [t["ticket_id"] for t in tickets])
    for i, (c, l) in enumerate(zip(confs, levels)):
        ax.text(i, c + 0.01, l, ha="center", fontsize=8)
    ax.set_ylabel("retrieval confidence")
    ax.set_title("Adaptive retrieval: level-0 raw query vs level-1 expanded query")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "adaptive_retrieval.png"))
    plt.close(fig)

    cites_a = [len(r[1]["citations"]) for r in agent_results]
    cites_b = [len(r[1]["citations"]) for r in baseline_results]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(tickets))
    ax.bar([i - 0.2 for i in x], cites_a, width=0.4, label="multi-agent copilot",
           color="#2b6cb0")
    ax.bar([i + 0.2 for i in x], cites_b, width=0.4, label="single-pass baseline",
           color="#9b9ba3")
    ax.set_xticks(list(x), [t["ticket_id"] for t in tickets])
    ax.set_ylabel("policy sections cited")
    ax.set_title("Audit trace: grounded citations per ticket")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "citation_trace.png"))
    plt.close(fig)

    n_esc = sum(1 for r in agent_results if r[1]["status"] == "escalated")
    n_clarify_checks = sum(len(r[1]["checks"]) for r in agent_results)
    n_l1 = sum(1 for l in levels if l == "L1")
    print("\n== observations ==")
    print(f"tickets: {len(tickets)}; agent escalations: {n_esc}; "
          f"level-1 query expansions: {n_l1}; compliance rules fired: "
          f"{n_clarify_checks}")
    for m in METRICS:
        print(f"{m}: agent {m_agent[m]:.2f} vs baseline {m_base[m]:.2f}")


if __name__ == "__main__":
    main()
