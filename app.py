"""Interactive, read-only dashboard over a synthetic in-memory database."""
import streamlit as st

from demo_data import build_demo
from ledger import balances, journal, trial_balance

st.set_page_config(page_title="Finance ledger demo", layout="wide")
st.title("Personal finance ledger")
st.caption("Portfolio demo � all transactions are fictional � no bank connection")
with build_demo() as conn:
    rows = balances(conn)
    total = lambda kind: sum(row["balance_ore"] for row in rows if row["kind"] == kind)
    cash, income, expenses = total("asset"), total("income"), total("expense")
    columns = st.columns(3)
    for col, label, value in zip(columns, ("Assets", "Income", "Expenses"), (cash, income, expenses)):
        col.metric(label, f"{value / 100:,.2f} NOK")
    if trial_balance(conn) == 0:
        st.success("Trial balance: all journal postings sum to zero.")
    else:
        st.error("Trial balance is inconsistent.")
    st.subheader("Account balances")
    st.dataframe([{"Account": row["name"], "Type": row["kind"], "NOK": row["balance_ore"] / 100} for row in rows], width="stretch", hide_index=True)
    st.subheader("Journal")
    st.dataframe([{"Date": row["booked_on"], "Reference": row["external_id"], "Description": row["description"], "Account": row["account"], "Debit / credit (NOK)": row["amount_ore"] / 100} for row in journal(conn)], width="stretch", hide_index=True)
conn.close()

