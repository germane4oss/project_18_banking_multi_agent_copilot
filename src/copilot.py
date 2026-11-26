import json
import os
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

ROUTE_MIN = 0.12
MULTI_DOMAIN_RATIO = 0.50
KEYWORD_BONUS = 0.06
RETRIEVE_THRESHOLD = 0.22

DOMAIN_TERMS = {
    "current_accounts": ["checking", "account fee", "annual fee", "maintenance fee",
                         "balance", "overdraft"],
    "cards": ["card", "declined", "fraud", "unauthorized", "dispute", "apr",
              "interest", "replacement", "travel"],
    "savings": ["savings", "interest", "apy", "close", "withdrawal", "notice"],
    "payments": ["payment", "autopay", "bill", "wire", "transfer", "deposit",
                 "mortgage", "hold"],
    "loans": ["loan", "approval", "approve", "approved", "prepay", "settlement", "credit"],
    "conduct": ["privacy", "data"],
}


def load_data():
    kb = pd.read_csv(os.path.join(DATA_DIR, "bank_kb.csv"))
    rules = pd.read_csv(os.path.join(DATA_DIR, "compliance_rules.csv")).fillna("")
    with open(os.path.join(DATA_DIR, "tickets.json")) as f:
        tickets = json.load(f)
    return kb, rules, tickets


class RouterAgent:
    def __init__(self, kb):
        self.kb = kb
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(kb["text"])
        self.domains = sorted(kb["domain"].unique())
        self.rows = {d: [i for i, v in enumerate(kb["domain"]) if v == d]
                     for d in self.domains}

    def _cos(self, vec, rows):
        sims = self.matrix[rows].todense() @ vec.T
        sims = np.asarray(sims).ravel()
        return float(sims.max()) if rows else 0.0

    def route(self, text):
        q = self.vectorizer.transform([text.lower()])
        scores = {}
        kw_hits = {}
        low = text.lower()
        for d in self.domains:
            kw_hits[d] = sum(1 for t in DOMAIN_TERMS[d] if t in low)
            scores[d] = self._cos(q, self.rows[d]) + KEYWORD_BONUS * kw_hits[d]
        top_d = max(scores, key=scores.get)
        top = scores[top_d]
        if top < ROUTE_MIN:
            return [], scores
        picked = [top_d]
        for d, s in scores.items():
            if d == top_d or s < ROUTE_MIN or s < MULTI_DOMAIN_RATIO * top:
                continue
            if kw_hits[d] > 0:
                picked.append(d)
        return picked, scores


class RetrievalAgent:
    def __init__(self, kb):
        self.kb = kb
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(kb["text"])

    def retrieve(self, text, domains=None):
        q = self.vectorizer.transform([text.lower()])
        rows = range(len(self.kb)) if domains is None else [
            i for i, v in enumerate(self.kb["domain"]) if v in domains]
        sims = np.asarray(self.matrix[list(rows)].todense() @ q.T).ravel()
        out = []
        for r, s in zip(rows, sims):
            if s >= RETRIEVE_THRESHOLD:
                out.append((self.kb.iloc[r], float(s)))
        out.sort(key=lambda x: -x[1])
        return out[:3]

    def expand_query(self, text, domains):
        extra = [t for d in domains for t in DOMAIN_TERMS[d]]
        return text + " " + " ".join(extra)


class ResponseAgent:
    ESCALATION_TEXT = (
        "I could not match this question to a published policy. I am escalating "
        "this ticket to a human specialist."
    )
    NO_MATCH_TEXT = "I could not find a matching policy. Please contact support."

    def compose(self, cited):
        parts = [section["text"] for section, _ in cited]
        return " ".join(parts)


class ComplianceAgent:
    def __init__(self, rules):
        self.rules = rules

    def apply(self, request_text, answer, cited_ids):
        checks = []
        for _, rule in self.rules.iterrows():
            fires = False
            if rule["trigger_type"] == "request":
                fires = bool(re.search(rule["pattern"], request_text.lower()))
            elif rule["trigger_type"] == "cited":
                fires = rule["section_id"] in cited_ids and (
                    not rule["answer_contains"]
                    or rule["answer_contains"] in answer.lower()
                )
            if fires:
                if rule["action"] == "prepend":
                    answer = rule["text"] + answer
                else:
                    answer = answer + rule["text"]
                checks.append(rule["rule_id"])
        return answer, checks


class Copilot:
    def __init__(self, kb, rules):
        self.router = RouterAgent(kb)
        self.retriever = RetrievalAgent(kb)
        self.responder = ResponseAgent()
        self.compliance = ComplianceAgent(rules)

    def handle(self, ticket):
        text = ticket["text"]
        trace = {"ticket_id": ticket["ticket_id"], "queries": [text], "hops": ["route"]}
        domains, scores = self.router.route(text)
        trace["domains"] = domains
        trace["domain_scores"] = {d: round(s, 3) for d, s in scores.items()
                                  if s >= ROUTE_MIN * 0.5}
        if not domains:
            trace["citations"] = []
            trace["status"] = "escalated"
            trace["checks"] = ["out_of_scope_escalation"]
            trace["confidence"] = 0.0
            return self.responder.ESCALATION_TEXT, trace
        cited = self.retriever.retrieve(text, domains)
        trace["hops"].append("retrieve_level0")
        if not cited:
            expanded = self.retriever.expand_query(text, domains)
            trace["queries"].append(expanded)
            trace["hops"].append("retrieve_level1")
            cited = self.retriever.retrieve(expanded, domains)
        if not cited:
            trace["citations"] = []
            trace["status"] = "escalated"
            trace["checks"] = ["no_grounding_escalation"]
            trace["confidence"] = 0.0
            return self.responder.ESCALATION_TEXT, trace
        answer = self.responder.compose(cited)
        cited_ids = [s["section_id"] for s, _ in cited]
        answer, checks = self.compliance.apply(text, answer, cited_ids)
        trace["citations"] = cited_ids
        trace["citations_detail"] = [(s["section_id"], round(sc, 3)) for s, sc in cited]
        trace["status"] = "answered"
        trace["checks"] = checks
        trace["confidence"] = max(sc for _, sc in cited)
        return answer, trace


class SinglePassCopilot:
    def __init__(self, kb):
        self.kb = kb
        self.retriever = RetrievalAgent(kb)
        self.responder = ResponseAgent()

    def handle(self, ticket):
        text = ticket["text"]
        cited = self.retriever.retrieve(text)
        answer = self.responder.compose(cited) if cited else self.responder.NO_MATCH_TEXT
        trace = {"ticket_id": ticket["ticket_id"], "queries": [text], "hops": ["retrieve"]}
        trace["citations"] = [s["section_id"] for s, _ in cited]
        trace["domains"] = sorted({s["domain"] for s, _ in cited})
        trace["status"] = "answered"
        trace["checks"] = []
        trace["confidence"] = max((sc for _, sc in cited), default=0.0)
        return answer, trace


def evaluate(results, tickets, kb):
    n = len(tickets)
    routing = status = 0
    cite_hits = cite_total = 0
    key_hits = key_total = 0
    grounded_hits = 0
    comp_hits = comp_total = 0
    section_text = dict(zip(kb["section_id"], kb["text"]))
    for ticket, (answer, trace) in zip(tickets, results):
        exp = ticket["expected"]
        if set(trace["domains"]) == set(exp["domains"]):
            routing += 1
        if trace["status"] == exp["status"]:
            status += 1
        if exp["required_cites"]:
            cite_total += 1
            if set(exp["required_cites"]).issubset(trace["citations"]):
                cite_hits += 1
        if exp["required_keys"]:
            key_total += 1
            if all(k in answer.lower() for k in exp["required_keys"]):
                key_hits += 1
        cited_text = " ".join(section_text[sid] for sid in trace["citations"])
        numbers = re.findall(r"\$?\d[\d,.]*", answer)
        if all(num.rstrip(",") in cited_text for num in numbers):
            grounded_hits += 1
        if exp.get("violation"):
            comp_total += 1
            if all(m in answer.lower() for m in exp["must_contain"]):
                comp_hits += 1
    return {
        "routing_accuracy": routing / n,
        "status_accuracy": status / n,
        "cite_coverage": cite_hits / cite_total if cite_total else 1.0,
        "key_accuracy": key_hits / key_total if key_total else 1.0,
        "groundedness": grounded_hits / n,
        "compliance_ok": comp_hits / comp_total if comp_total else 1.0,
    }
