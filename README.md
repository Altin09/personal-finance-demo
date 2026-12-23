# Personal finance ledger demo

A portfolio-friendly, standalone demonstration of double-entry bookkeeping, based on the architecture and core ideas of my private personal-finance project. This demo uses a small, synthetic ledger in SQLite and an optional Streamlit dashboard.

**Privacy:** All transactions are fictional. No real accounts, bank API integrations, secrets or private data are included.

## What it demonstrates

- Double-entry accounting: every journal entry must balance.
- Integer monetary amounts (�re) to avoid binary floating-point rounding.
- SQLite constraints and atomic writes.
- Idempotent import references, with rejection of conflicting retries.
- Balance calculations and a trial-balance check.
- Automated tests for normal operations and rejected writes.

## Run locally

Python 3.12 or later is recommended. The core tests use only the standard library.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For core tests, no third-party packages are needed:

```bash
python -m unittest discover -s tests -v
```

The demo was checked locally with 10 passing unit tests, and the Streamlit dashboard was smoke-tested with its AppTest framework.

## Architecture

```mermaid
flowchart LR
    A[Synthetic entries] --> B[Ledger validation]
    B --> C[SQLite journal and postings]
    C --> D[Balance queries]
    D --> E[Streamlit dashboard]
```

| File | Responsibility |
| --- | --- |
| `ledger.py` | Accounting constraints, writes, queries |
| `demo_data.py` | Fictional chart of accounts and journal entries |
| `app.py` | Read-only dashboard |
| `tests/test_ledger.py` | Unit tests |
| `.github/workflows/tests.yml` | Automated core tests |

## Scope and authorship

My original personal-finance application includes a bank integration, periodisation, reconciliation and a dashboard. Its source and data are private. This deliberately smaller public demo was prepared with AI assistance from the original project's bookkeeping concepts and is not a copy of its production database or banking integration.

The demo is educational, not production accounting software.

