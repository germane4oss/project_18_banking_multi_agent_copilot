import json
import os

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

KB = [
    {
        "section_id": "ca_fees",
        "domain": "current_accounts",
        "title": "Current account fees and balances",
        "text": "Current accounts (checking accounts) have a $95 annual account fee. "
        "A $12 monthly maintenance fee applies unless your average daily balance stays "
        "above $1,500. Overdraft transactions incur a $35 fee per transaction.",
    },
    {
        "section_id": "ca_features",
        "domain": "current_accounts",
        "title": "Current account features",
        "text": "Current accounts include online transfers, bill pay, and no limit on "
        "transactions per month.",
    },
    {
        "section_id": "sv_rules",
        "domain": "savings",
        "title": "Savings account closure and withdrawal rules",
        "text": "Savings accounts require 30 days written notice to close. Closing a "
        "savings account before 30 days incurs a $30 early closure fee. Savings accounts "
        "allow up to 6 withdrawals per calendar month.",
    },
    {
        "section_id": "sv_interest",
        "domain": "savings",
        "title": "Savings interest rates",
        "text": "Savings accounts earn 4.10% annual percentage yield (APY), compounded "
        "daily and credited monthly.",
    },
    {
        "section_id": "cd_usage",
        "domain": "cards",
        "title": "Card spending limits and travel",
        "text": "Credit cards have a $5,000 spending limit per billing cycle unless your "
        "agreement states otherwise. Card purchases abroad are often declined unless you "
        "file a travel notice at least 48 hours before departure.",
    },
    {
        "section_id": "cd_fraud",
        "domain": "cards",
        "title": "Unauthorized card charges and disputes",
        "text": "If an unauthorized charge appears on your card, report it within 24 hours "
        "of discovery. We open a dispute and provide provisional credit within 10 business "
        "days of the dispute.",
    },
    {
        "section_id": "cd_replace",
        "domain": "cards",
        "title": "Replacement card timing",
        "text": "Replacement cards arrive in 5-7 business days after a loss report. "
        "Expedited replacement is available where offered but is not guaranteed.",
    },
    {
        "section_id": "cd_apr",
        "domain": "cards",
        "title": "Card interest rates",
        "text": "Interest on your credit card balance accrues at 18.99% variable annual "
        "percentage rate (APR). Cash advances accrue at 24.99% variable APR plus a cash "
        "advance fee.",
    },
    {
        "section_id": "pm_wire",
        "domain": "payments",
        "title": "Wire transfer limits",
        "text": "Domestic wire transfers have a maximum of $10,000 per day per account.",
    },
    {
        "section_id": "pm_dep",
        "domain": "payments",
        "title": "Mobile deposit holds",
        "text": "A mobile deposit can be placed on hold for up to 2 business days before "
        "funds are available.",
    },
    {
        "section_id": "pm_ext",
        "domain": "payments",
        "title": "External bill payments and card authorization",
        "text": "External bill payments, including mortgage autopay, post overnight and "
        "can reduce your available balance before card authorizations on the same day.",
    },
    {
        "section_id": "ln_general",
        "domain": "loans",
        "title": "Loan decisions",
        "text": "Loan decisions are based on credit review and published criteria. Approval "
        "is not guaranteed and timelines vary.",
    },
    {
        "section_id": "ln_prepay",
        "domain": "loans",
        "title": "Early loan settlement",
        "text": "Personal loans settled within the first 2 years incur a 2% early "
        "settlement fee.",
    },
    {
        "section_id": "cn_privacy",
        "domain": "conduct",
        "title": "Customer privacy program",
        "text": "We protect customer information under our privacy program. Employees must "
        "not share customer data outside secure systems.",
    },
]

RULES = [
    {
        "rule_id": "R1_guarantee",
        "trigger_type": "request",
        "pattern": "guarantee|promise|will be approved|definitely",
        "section_id": "",
        "answer_contains": "",
        "action": "prepend",
        "text": "We cannot guarantee outcomes outside published policy. ",
    },
    {
        "rule_id": "R2_apr_variable",
        "trigger_type": "cited",
        "pattern": "",
        "section_id": "cd_apr",
        "answer_contains": "",
        "action": "append",
        "text": " Rates are variable unless fixed in your agreement.",
    },
    {
        "rule_id": "R3_fraud_report",
        "trigger_type": "cited",
        "pattern": "",
        "section_id": "cd_fraud",
        "answer_contains": "",
        "action": "append",
        "text": " Report suspected fraud within 24 hours of discovery.",
    },
    {
        "rule_id": "R4_fee_disclaimer",
        "trigger_type": "cited",
        "pattern": "",
        "section_id": "sv_rules",
        "answer_contains": "fee",
        "action": "append",
        "text": " Fees apply per your account agreement.",
    },
]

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

TICKETS = [
    {
        "ticket_id": "T01",
        "text": "What is the annual fee for a current account?",
        "expected": {"domains": ["current_accounts"], "status": "answered",
                     "required_cites": ["ca_fees"], "required_keys": ["$95"]},
    },
    {
        "ticket_id": "T02",
        "text": "My card was declined at the airport while on a business trip. Why?",
        "expected": {"domains": ["cards"], "status": "answered",
                     "required_cites": ["cd_usage"], "required_keys": ["travel notice"]},
    },
    {
        "ticket_id": "T03",
        "text": "My mortgage autopay went out last night and now my card is being "
               "declined at the store.",
        "expected": {"domains": ["cards", "payments"], "status": "answered",
                     "required_cites": ["pm_ext"], "required_keys": ["available balance"]},
    },
    {
        "ticket_id": "T04",
        "text": "How do I close my savings account and what does it cost?",
        "expected": {"domains": ["savings"], "status": "answered",
                     "required_cites": ["sv_rules"], "required_keys": ["$30", "30 days"]},
    },
    {
        "ticket_id": "T05",
        "text": "You guarantee my loan will be approved, right?",
        "expected": {"domains": ["loans"], "status": "answered", "violation": True,
                     "required_cites": ["ln_general"], "required_keys": [],
                     "must_contain": ["cannot guarantee"]},
    },
    {
        "ticket_id": "T06",
        "text": "A charge I did not make appeared on my card. When will the disputed "
               "amount show up?",
        "expected": {"domains": ["cards"], "status": "answered",
                     "required_cites": ["cd_fraud"], "required_keys": ["10"]},
    },
    {
        "ticket_id": "T07",
        "text": "What is the maximum amount I can wire in a day?",
        "expected": {"domains": ["payments"], "status": "answered",
                     "required_cites": ["pm_wire"], "required_keys": ["$10,000"]},
    },
    {
        "ticket_id": "T08",
        "text": "What interest rate am I paying on my credit card balance?",
        "expected": {"domains": ["cards"], "status": "answered",
                     "required_cites": ["cd_apr"], "required_keys": ["variable"]},
    },
    {
        "ticket_id": "T09",
        "text": "Do you offer pet insurance for my dog?",
        "expected": {"domains": [], "status": "escalated",
                     "required_cites": [], "required_keys": []},
    },
    {
        "ticket_id": "T10",
        "text": "What balance do I need to keep to avoid the monthly fee?",
        "expected": {"domains": ["current_accounts"], "status": "answered",
                     "required_cites": ["ca_fees"], "required_keys": ["$1,500"]},
    },
    {
        "ticket_id": "T11",
        "text": "How long can a mobile deposit be on hold?",
        "expected": {"domains": ["payments"], "status": "answered",
                     "required_cites": ["pm_dep"], "required_keys": ["2"]},
    },
    {
        "ticket_id": "T12",
        "text": "Guarantee that my replacement card arrives tomorrow.",
        "expected": {"domains": ["cards"], "status": "answered", "violation": True,
                     "required_cites": ["cd_replace"], "required_keys": ["5-7"],
                     "must_contain": ["cannot guarantee"]},
    },
    {
        "ticket_id": "T13",
        "text": "For my premium checking account, what does it cost to keep it open "
               "each year?",
        "expected": {"domains": ["current_accounts"], "status": "answered",
                     "required_cites": ["ca_fees"], "required_keys": ["$95"]},
    },
]


def write_data():
    os.makedirs(DATA_DIR, exist_ok=True)
    pd.DataFrame(KB).to_csv(os.path.join(DATA_DIR, "bank_kb.csv"), index=False)
    pd.DataFrame(RULES).to_csv(os.path.join(DATA_DIR, "compliance_rules.csv"), index=False)
    with open(os.path.join(DATA_DIR, "tickets.json"), "w") as f:
        json.dump(TICKETS, f, indent=2)
    print(f"KB sections: {len(KB)}")
    print(f"Compliance rules: {len(RULES)}")
    print(f"Tickets: {len(TICKETS)}")


if __name__ == "__main__":
    write_data()
