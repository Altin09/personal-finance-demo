"""Synthetic data generator. No real transactions, balances, names or accounts."""
from ledger import Posting, add_account, connect, post_entry

ACCOUNTS = [
    ("1000", "Demo checking", "asset"),
    ("1100", "Demo savings", "asset"),
    ("2000", "Opening equity", "equity"),
    ("3000", "Salary", "income"),
    ("4000", "Groceries", "expense"),
    ("4100", "Housing", "expense"),
    ("4200", "Transport", "expense"),
]

ENTRIES = [
    ("demo-001", "2026-01-01", "Opening balance", [Posting("1000", 100000), Posting("2000", -100000)]),
    ("demo-002", "2026-01-04", "Synthetic salary", [Posting("1000", 1800000), Posting("3000", -1800000)]),
    ("demo-003", "2026-01-05", "Housing", [Posting("4100", 780000), Posting("1000", -780000)]),
    ("demo-004", "2026-01-08", "Groceries", [Posting("4000", 64000), Posting("1000", -64000)]),
    ("demo-005", "2026-01-12", "Savings transfer", [Posting("1100", 200000), Posting("1000", -200000)]),
    ("demo-006", "2026-01-17", "Transport", [Posting("4200", 38000), Posting("1000", -38000)]),
]


def build_demo():
    conn = connect()
    for account in ACCOUNTS:
        add_account(conn, *account)
    for entry in ENTRIES:
        post_entry(conn, *entry)
    return conn
