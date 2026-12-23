import unittest

from demo_data import build_demo, ENTRIES
from ledger import LedgerError, Posting, balances, post_entry, trial_balance


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.conn = build_demo()

    def tearDown(self):
        self.conn.close()

    def test_trial_balance_is_zero(self):
        self.assertEqual(trial_balance(self.conn), 0)

    def test_unbalanced_entry_rejected(self):
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "bad", "2026-01-20", "bad", [Posting("1000", 100), Posting("4000", -50)])

    def test_unknown_account_rejected(self):
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "bad", "2026-01-20", "bad", [Posting("9999", 100), Posting("1000", -100)])

    def test_duplicate_retry_is_idempotent(self):
        before = self.conn.execute("SELECT COUNT(*) FROM entry").fetchone()[0]
        self.assertFalse(post_entry(self.conn, *ENTRIES[0]))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM entry").fetchone()[0], before)

    def test_conflicting_retry_rejected(self):
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "demo-001", "2026-01-01", "Changed", [Posting("1000", 100), Posting("2000", -100)])

    def test_failed_entry_rolls_back(self):
        before = self.conn.execute("SELECT COUNT(*) FROM entry").fetchone()[0]
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "bad", "2026-01-20", "bad", [Posting("missing", 100), Posting("1000", -100)])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM entry").fetchone()[0], before)
        self.assertEqual(trial_balance(self.conn), 0)

    def test_account_balances(self):
        result = {row["code"]: row["balance_ore"] for row in balances(self.conn)}
        self.assertEqual(result["1000"], 818000)
        self.assertEqual(result["1100"], 200000)
        self.assertEqual(result["3000"], 1800000)
        self.assertEqual(result["4100"], 780000)

    def test_balance_at_date(self):
        result = {row["code"]: row["balance_ore"] for row in balances(self.conn, "2026-01-04")}
        self.assertEqual(result["1000"], 1900000)
        self.assertEqual(result["4100"], 0)

    def test_fractional_ore_rejected(self):
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "bad", "2026-01-20", "bad", [Posting("1000", 1.5), Posting("4000", -1.5)])

    def test_invalid_date_rejected(self):
        with self.assertRaises(LedgerError):
            post_entry(self.conn, "bad", "2026-02-30", "bad", [Posting("1000", 100), Posting("4000", -100)])


if __name__ == "__main__":
    unittest.main()
