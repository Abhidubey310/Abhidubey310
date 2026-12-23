"""Offline, synthetic-only transaction-matching demonstration; no approval or posting."""

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


FIELDS = (
    "transaction_id", "entity", "bank_account", "currency",
    "transaction_date", "reference", "amount",
)
OUTPUT_FIELDS = FIELDS + ("source", "status", "counterpart_id", "reason", "review_status")
CURRENCIES = {"GBP", "EUR", "USD", "INR"}
STATUSES = ("exact_match_candidate", "ambiguous", "unmatched")


@dataclass(frozen=True)
class Transaction:
    transaction_id: str
    entity: str
    bank_account: str
    currency: str
    transaction_date: str
    reference: str
    amount: Decimal

    @property
    def partition(self):
        return self.entity, self.bank_account, self.currency

    @property
    def match_key(self):
        reference = " ".join(self.reference.upper().split())
        return (*self.partition, self.transaction_date, reference, self.amount)


def load_transactions(path):
    transactions, seen = [], set()
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"{Path(path).name}: unexpected CSV headers")
        for row_number, row in enumerate(reader, start=2):
            if None in row or any(not isinstance(row[f], str) or not row[f].strip() for f in FIELDS):
                raise ValueError(f"{Path(path).name}:{row_number}: missing or extra data")
            row = {key: value.strip() for key, value in row.items()}
            if row["transaction_id"] in seen:
                raise ValueError(f"{Path(path).name}:{row_number}: duplicate transaction ID")
            seen.add(row["transaction_id"])
            if row["currency"] not in CURRENCIES:
                raise ValueError(f"{Path(path).name}:{row_number}: unsupported currency")
            try:
                parsed_date = date.fromisoformat(row["transaction_date"])
                if parsed_date.isoformat() != row["transaction_date"]:
                    raise ValueError("Use YYYY-MM-DD")
                if not re.fullmatch(r"-?\d+(?:\.\d{1,2})?", row["amount"]):
                    raise ValueError("Use a signed plain decimal with at most two decimal places")
                amount = Decimal(row["amount"])
            except (ValueError, InvalidOperation) as error:
                raise ValueError(f"{Path(path).name}:{row_number}: invalid date or amount") from error
            row["amount"] = amount
            transactions.append(Transaction(**row))
    return transactions


def _validate_records(records):
    """Also protect the matching function when tests or callers construct records."""
    if len({t.transaction_id for t in records}) != len(records):
        raise ValueError("Duplicate transaction ID within source")
    for t in records:
        if not all(isinstance(getattr(t, f), str) and getattr(t, f).strip() for f in FIELDS[:-1]):
            raise ValueError("Every identifier, reference and date must be non-empty")
        if t.currency not in CURRENCIES:
            raise ValueError("Unsupported currency")
        if date.fromisoformat(t.transaction_date).isoformat() != t.transaction_date:
            raise ValueError("Use YYYY-MM-DD")
        if not isinstance(t.amount, Decimal) or not t.amount.is_finite():
            raise ValueError("Amount must be a finite Decimal")
        if t.amount.as_tuple().exponent < -2:
            raise ValueError("Amounts must have at most two decimal places")


def reconcile(bank, ledger):
    _validate_records(bank)
    _validate_records(ledger)
    bank_groups, ledger_groups = defaultdict(list), defaultdict(list)
    for t in bank:
        bank_groups[t.match_key].append(t)
    for t in ledger:
        ledger_groups[t.match_key].append(t)
    rows = []
    for source, records in (("bank", bank), ("ledger", ledger)):
        for t in records:
            bank_candidates = bank_groups[t.match_key]
            ledger_candidates = ledger_groups[t.match_key]
            counterpart_id = ""
            if len(bank_candidates) == len(ledger_candidates) == 1:
                status = "exact_match_candidate"
                other = ledger_candidates if source == "bank" else bank_candidates
                counterpart_id = other[0].transaction_id
                reason = "Unique exact key on both sources; not approved"
            elif bank_candidates and ledger_candidates:
                status = "ambiguous"
                reason = "Multiple exact candidates; no candidate selected"
            else:
                status = "unmatched"
                reason = "No exact counterpart; investigate without forcing a match"
            row = {field: getattr(t, field) for field in FIELDS}
            row["amount"] = f"{t.amount:.2f}"
            row.update(source=source, status=status, counterpart_id=counterpart_id,
                       reason=reason, review_status="pending_review")
            rows.append(row)
    return rows


def control_summary(bank, ledger, rows):
    """Check source identity and conservation separately by account and currency."""
    expected = {(source, t.transaction_id): t
                for source, records in (("bank", bank), ("ledger", ledger)) for t in records}
    actual = {(row["source"], row["transaction_id"]): row for row in rows}
    if len(actual) != len(rows) or set(actual) != set(expected):
        raise ValueError("Every input must appear exactly once in the output")
    for identity, t in expected.items():
        row = actual[identity]
        if any(str(row[f]) != str(getattr(t, f)) for f in FIELDS[:-1]):
            raise ValueError("A source record was changed")
        if Decimal(row["amount"]) != t.amount or row["status"] not in STATUSES:
            raise ValueError("An amount or classification is invalid")
        if row["review_status"] != "pending_review":
            raise ValueError("This demonstration cannot approve a record")
        if row["status"] == "exact_match_candidate":
            other_source = "ledger" if row["source"] == "bank" else "bank"
            other_id = (other_source, row["counterpart_id"])
            other = actual.get(other_id)
            if (other is None or other["status"] != "exact_match_candidate"
                    or other["counterpart_id"] != row["transaction_id"]
                    or expected[other_id].match_key != t.match_key):
                raise ValueError("Invalid or non-reciprocal match")
        elif row["counterpart_id"]:
            raise ValueError("An exception must not have a selected counterpart")

    partitions = []
    for partition in sorted({t.partition for t in expected.values()}):
        group = dict(zip(("entity", "bank_account", "currency"), partition))
        for source in ("bank", "ledger"):
            inputs = [t for (s, _), t in expected.items() if s == source and t.partition == partition]
            outputs = [r for r in rows if r["source"] == source
                       and (r["entity"], r["bank_account"], r["currency"]) == partition]
            input_amount = sum((t.amount for t in inputs), Decimal("0"))
            output_amount = sum((Decimal(r["amount"]) for r in outputs), Decimal("0"))
            if len(inputs) != len(outputs) or input_amount != output_amount:
                raise ValueError("Partition control totals do not reconcile")
            group[source] = {
                "input_records": len(inputs), "output_records": len(outputs),
                "input_signed_amount": f"{input_amount:.2f}",
                "output_signed_amount": f"{output_amount:.2f}",
                "status_records": {status: sum(r["status"] == status for r in outputs) for status in STATUSES},
                "status_signed_amounts": {
                    status: f"{sum((Decimal(r['amount']) for r in outputs if r['status'] == status), Decimal('0')):.2f}"
                    for status in STATUSES
                },
            }
        partitions.append(group)
    bank_counts = Counter(r["status"] for r in rows if r["source"] == "bank")
    return {
        "data_basis": "bundled synthetic demonstration only",
        "production_ready": False,
        "human_review_required": True,
        "input_records": {"bank": len(bank), "ledger": len(ledger)},
        "output_records": len(rows),
        "candidate_pairs": bank_counts["exact_match_candidate"],
        "records_by_status": {source: {s: sum(r["source"] == source and r["status"] == s for r in rows)
                                       for s in STATUSES} for source in ("bank", "ledger")},
        "record_identity_and_amount_checks_passed": True,
        "partitions": partitions,
    }


def run_demo():
    base = Path(__file__).resolve().parent
    bank = load_transactions(base / "data" / "bank_statement.csv")
    ledger = load_transactions(base / "data" / "general_ledger.csv")
    rows = reconcile(bank, ledger)
    summary = control_summary(bank, ledger, rows)
    output = base / "outputs"
    output.mkdir(exist_ok=True)
    with (output / "reconciliation.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    (output / "control_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Synthetic demo: {summary['candidate_pairs']} candidate pairs; {len(rows)} records retained; all pending review.")


if __name__ == "__main__":
    run_demo()
