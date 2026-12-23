import csv
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from reconcile import FIELDS, Transaction, control_summary, load_transactions, reconcile


def transaction(transaction_id, **overrides):
    values = dict(transaction_id=transaction_id, entity="SYNTHETIC_A",
                  bank_account="SYNTHETIC_ACCOUNT_A", currency="GBP",
                  transaction_date="2026-11-02", reference="SYNTHETIC-REF",
                  amount=Decimal("1200.00"))
    values.update(overrides)
    return Transaction(**values)


class ReconciliationTests(unittest.TestCase):
    def test_unique_exact_pair_is_pending_not_approved(self):
        rows = reconcile([transaction("B")], [transaction("L")])
        self.assertEqual([r["status"] for r in rows], ["exact_match_candidate"] * 2)
        self.assertEqual([r["counterpart_id"] for r in rows], ["L", "B"])
        self.assertEqual({r["review_status"] for r in rows}, {"pending_review"})

    def test_one_to_two_identical_candidates_are_all_ambiguous(self):
        rows = reconcile([transaction("B")], [transaction("L1"), transaction("L2")])
        self.assertEqual([r["status"] for r in rows], ["ambiguous"] * 3)
        self.assertTrue(all(not r["counterpart_id"] for r in rows))

    def test_two_to_one_identical_candidates_are_all_ambiguous(self):
        rows = reconcile([transaction("B1"), transaction("B2")], [transaction("L")])
        self.assertEqual([r["status"] for r in rows], ["ambiguous"] * 3)

    def test_boundaries_are_never_crossed(self):
        changes = {"entity": "SYNTHETIC_B", "bank_account": "SYNTHETIC_ACCOUNT_B",
                   "currency": "EUR", "transaction_date": "2026-11-03",
                   "reference": "OTHER-REF", "amount": Decimal("-1200.00")}
        for field, value in changes.items():
            with self.subTest(field=field):
                rows = reconcile([transaction("B")], [transaction("L", **{field: value})])
                self.assertEqual([r["status"] for r in rows], ["unmatched"] * 2)

    def test_reference_case_and_whitespace_are_normalised(self):
        rows = reconcile([transaction("B", reference="  Demo   Ref ")],
                         [transaction("L", reference="demo ref")])
        self.assertEqual({r["status"] for r in rows}, {"exact_match_candidate"})

    def test_reference_punctuation_is_preserved(self):
        rows = reconcile([transaction("B", reference="REF-1")], [transaction("L", reference="REF1")])
        self.assertEqual({r["status"] for r in rows}, {"unmatched"})

    def test_minor_amount_difference_is_not_tolerated(self):
        rows = reconcile([transaction("B")], [transaction("L", amount=Decimal("1200.01"))])
        self.assertEqual({r["status"] for r in rows}, {"unmatched"})

    def test_split_payments_are_not_automatically_combined(self):
        rows = reconcile([transaction("B")], [transaction("L1", amount=Decimal("400.00")),
                                             transaction("L2", amount=Decimal("800.00"))])
        self.assertEqual([r["status"] for r in rows], ["unmatched"] * 3)

    def test_duplicate_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            reconcile([transaction("B"), transaction("B")], [])

    def test_invalid_records_are_rejected(self):
        for overrides in ({"reference": " "}, {"currency": "JPY"}, {"transaction_date": "2026-11-31"},
                          {"amount": Decimal("1.001")}, {"amount": Decimal("NaN")}, {"amount": 1.2}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                reconcile([transaction("B", **overrides)], [])

    def test_empty_sources(self):
        self.assertEqual(reconcile([], []), [])
        self.assertEqual(control_summary([], [], [])["candidate_pairs"], 0)

    def test_bank_only_and_ledger_only_rows_are_retained(self):
        bank, ledger = [transaction("B")], [transaction("L", reference="OTHER")]
        rows = reconcile(bank, ledger)
        self.assertEqual(len(rows), 2)
        self.assertEqual(control_summary(bank, ledger, rows)["candidate_pairs"], 0)

    def test_decimal_arithmetic_is_exact(self):
        bank = [transaction("B1", amount=Decimal("0.10")), transaction("B2", amount=Decimal("0.20"))]
        summary = control_summary(bank, [], reconcile(bank, []))
        self.assertEqual(summary["partitions"][0]["bank"]["input_signed_amount"], "0.30")

    def test_summary_rejects_dropped_or_duplicated_records(self):
        bank, ledger = [transaction("B")], [transaction("L")]
        rows = reconcile(bank, ledger)
        for invalid in (rows[:-1], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                control_summary(bank, ledger, invalid)

    def test_summary_rejects_changed_amount_or_approval(self):
        bank, ledger = [transaction("B")], [transaction("L")]
        for field, value in (("amount", "1200.01"), ("review_status", "approved"), ("counterpart_id", "OTHER")):
            rows = reconcile(bank, ledger)
            rows[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                control_summary(bank, ledger, rows)

    def test_csv_loader_rejects_invalid_data(self):
        invalid = [({**{f: str(getattr(transaction("B"), f)) for f in FIELDS}, "reference": ""},),
                   ({**{f: str(getattr(transaction("B"), f)) for f in FIELDS}, "amount": "1.001"},),
                   ({**{f: str(getattr(transaction("B"), f)) for f in FIELDS}, "transaction_date": "20261102"},)]
        duplicate = {f: str(getattr(transaction("B"), f)) for f in FIELDS}
        invalid.append((duplicate, duplicate))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.csv"
            for example in invalid:
                with path.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows(example)
                with self.subTest(example=example), self.assertRaises(ValueError):
                    load_transactions(path)
            path.write_text("transaction_id,amount\nB,1.00\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_transactions(path)

    def test_bundled_fixture_counts_and_control_totals(self):
        base = Path(__file__).resolve().parent
        bank = load_transactions(base / "data" / "bank_statement.csv")
        ledger = load_transactions(base / "data" / "general_ledger.csv")
        rows = reconcile(bank, ledger)
        summary = control_summary(bank, ledger, rows)
        self.assertEqual(summary["input_records"], {"bank": 12, "ledger": 14})
        self.assertEqual(summary["candidate_pairs"], 4)
        self.assertEqual(summary["output_records"], 26)
        self.assertEqual(summary["records_by_status"], {
            "bank": {"exact_match_candidate": 4, "ambiguous": 1, "unmatched": 7},
            "ledger": {"exact_match_candidate": 4, "ambiguous": 2, "unmatched": 8}})
        self.assertEqual(len(summary["partitions"]), 4)
        for partition in summary["partitions"]:
            for source in ("bank", "ledger"):
                control = partition[source]
                self.assertEqual(control["input_records"], sum(control["status_records"].values()))
                self.assertEqual(Decimal(control["input_signed_amount"]),
                                 sum(map(Decimal, control["status_signed_amounts"].values())))

    def test_checked_in_outputs_are_reproducible(self):
        base = Path(__file__).resolve().parent
        bank = load_transactions(base / "data" / "bank_statement.csv")
        ledger = load_transactions(base / "data" / "general_ledger.csv")
        rows = reconcile(bank, ledger)
        with (base / "outputs" / "reconciliation.csv").open(newline="", encoding="utf-8") as handle:
            self.assertEqual(list(csv.DictReader(handle)), rows)
        saved = json.loads((base / "outputs" / "control_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, control_summary(bank, ledger, rows))


if __name__ == "__main__":
    unittest.main()
