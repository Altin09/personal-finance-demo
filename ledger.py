"""An isolated demo of the double-entry bookkeeping concepts in personlig-bank.

All amounts are integer �re. This module has no bank connectivity or credentials.
"""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

ACCOUNT_TYPES = {"asset", "liability", "equity", "income", "expense"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS account (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('asset','liability','equity','income','expense'))
);
CREATE TABLE IF NOT EXISTS entry (
    id INTEGER PRIMARY KEY,
    external_id TEXT NOT NULL UNIQUE,
    booked_on TEXT NOT NULL,
    description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS posting (
    entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
    account_code TEXT NOT NULL REFERENCES account(code),
    amount_ore INTEGER NOT NULL CHECK(amount_ore <> 0),
    PRIMARY KEY(entry_id, account_code)
);
"""


@dataclass(frozen=True)
class Posting:
    account: str
    amount_ore: int


class LedgerError(ValueError):
    """The proposed entry violates a bookkeeping constraint."""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def add_account(conn: sqlite3.Connection, code: str, name: str, kind: str) -> None:
    if kind not in ACCOUNT_TYPES:
        raise LedgerError(f"Unknown account type: {kind}")
    with conn:
        conn.execute("INSERT INTO account VALUES (?, ?, ?)", (code, name, kind))


def post_entry(
    conn: sqlite3.Connection,
    external_id: str,
    booked_on: str,
    description: str,
    postings: list[Posting],
) -> bool:
    """Post a balanced journal entry atomically. Identical retries return False.

    Debit amounts are positive, credit amounts negative. A retry with a changed
    payload raises instead of silently accepting inconsistent data.
    """
    if not external_id.strip() or not description.strip():
        raise LedgerError("Entry reference and description are required")
    try:
        if date.fromisoformat(booked_on).isoformat() != booked_on:
            raise ValueError("Date must use YYYY-MM-DD format")
    except ValueError as exc:
        raise LedgerError("Invalid booking date") from exc
    merged: dict[str, int] = defaultdict(int)
    for posting in postings:
        if type(posting.amount_ore) is not int or posting.amount_ore == 0:
            raise LedgerError("Posting amount must be a non-zero integer in �re")
        merged[posting.account] += posting.amount_ore
    normalized = {code: amount for code, amount in merged.items() if amount}
    if len(normalized) < 2 or sum(normalized.values()) != 0:
        raise LedgerError("Journal entry must contain at least two accounts and balance to zero")

    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute(
            "SELECT id, booked_on, description FROM entry WHERE external_id = ?",
            (external_id,),
        ).fetchone()
        if existing:
            previous = {
                row["account_code"]: row["amount_ore"]
                for row in conn.execute("SELECT account_code, amount_ore FROM posting WHERE entry_id = ?", (existing["id"],))
            }
            if (existing["booked_on"], existing["description"], previous) != (booked_on, description, normalized):
                raise LedgerError("Entry reference already exists with different data")
            conn.commit()
            return False
        known = {row["code"] for row in conn.execute("SELECT code FROM account")}
        if normalized.keys() - known:
            raise LedgerError(f"Unknown account(s): {sorted(normalized.keys() - known)}")
        result = conn.execute(
            "INSERT INTO entry(external_id, booked_on, description) VALUES (?, ?, ?)",
            (external_id, booked_on, description),
        )
        conn.executemany(
            "INSERT INTO posting VALUES (?, ?, ?)",
            [(result.lastrowid, code, amount) for code, amount in normalized.items()],
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def balances(conn: sqlite3.Connection, through: str = "9999-12-31") -> list[dict]:
    rows = conn.execute(
        """SELECT a.code, a.name, a.kind,
                  COALESCE(SUM(CASE WHEN e.booked_on <= ? THEN p.amount_ore ELSE 0 END),0) AS debit_ore
           FROM account a LEFT JOIN posting p ON a.code = p.account_code
           LEFT JOIN entry e ON e.id = p.entry_id GROUP BY a.code ORDER BY a.code""",
        (through,),
    )
    return [
        {"code": row["code"], "name": row["name"], "kind": row["kind"],
         "balance_ore": row["debit_ore"] if row["kind"] in {"asset", "expense"} else -row["debit_ore"]}
        for row in rows
    ]


def trial_balance(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COALESCE(SUM(amount_ore), 0) FROM posting").fetchone()[0]


def journal(conn: sqlite3.Connection) -> list[dict]:
    return [dict(row) for row in conn.execute(
        """SELECT e.booked_on, e.external_id, e.description, a.name AS account,
                  p.amount_ore
           FROM posting p JOIN entry e ON e.id = p.entry_id
           JOIN account a ON a.code = p.account_code ORDER BY e.booked_on, e.id, a.code"""
    )]

