# Bank Reconciliation Automation — Synthetic Case Study

**Finance Transformation | Reconciliation | Financial Controls | Exception Management**

**Status: runnable synthetic transaction-matching demonstration. Not production software or a completed bank reconciliation.**

## The finance problem

Manual transaction matching takes time, but a faster process is not useful if it silently drops transactions or forces uncertain matches. A reviewer needs to see what matched, what did not, and why.

In my professional work I have delivered bank reconciliation automation that matches transactions to ledger records and flags unmatched items. **This public example is a new, independent recreation of that class of problem. It is not the employer's implementation, rules or data.**

## The approach

Validate the inputs, propose only unique exact matches, retain every ambiguous or unmatched transaction, then provide an evidence list for Finance review. Nothing in this demonstration posts a journal, clears a balance or approves a reconciliation.

### Matching rule

A candidate must agree on **entity, bank account, currency, transaction date, reference and signed amount**. References are trimmed, repeated whitespace is collapsed and case is normalised; punctuation is retained. All other identifiers are kept distinct. A match is proposed only when exactly one bank record and one ledger record share the full key.

| Synthetic scenario | Demonstration behaviour |
| --- | --- |
| Unique exact bank/ledger pair | Propose an exact-match candidate; keep review pending |
| One bank row and two identical ledger candidates | Retain all three as ambiguous; do not select one |
| Same reference and amount, different entity or account | Keep unmatched; do not cross boundaries |
| Same reference and amount, different currency | Keep unmatched; do not assume an FX conversion |
| Different transaction dates or opposite amount signs | Keep unmatched; do not apply a hidden tolerance |
| One bank receipt and multiple ledger components | Keep unmatched; no automatic split or aggregation |
| Missing data, duplicate source IDs or invalid amounts | Stop validation; do not silently drop the rows |

## Bundled fictional example

All entities, account labels, references, dates and amounts in [the CSVs](data/) were created for this demonstration.

| Result | Bank records | Ledger records |
| --- | ---: | ---: |
| Input records | 12 | 14 |
| Exact-match candidate records | 4 | 4 |
| Ambiguous candidate records | 1 | 2 |
| Unmatched records | 7 | 8 |

That is **four candidate pairs**, not eight matches. All **26 input records** remain in the output. Every row remains **pending review**. These are synthetic fixture results, not a professional match rate, ROI or accuracy claim.

Inspect [the row-level output](outputs/reconciliation.csv) and [the control summary](outputs/control_summary.json). Control totals are partitioned by entity, account and currency; currencies are never added together. Input counts and signed amounts must equal the classified output counts and amounts for each source and partition.

## Run and test

Python 3.10 or later; standard library only. From this directory:

```bash
python reconcile.py
python -m unittest -v test_reconcile.py
```

The first command regenerates the two sample output files from the bundled synthetic CSVs. The tests check unique matches, ambiguous candidates, partition boundaries, sign/date/reference differences, input validation and conservation of every record and amount.

## Finance controls and the AI boundary

- Deterministic rules, not an LLM, determine candidate matches.
- Currency amounts use decimal arithmetic, not binary floating point.
- No ambiguous match is forced, and no input row disappears.
- All candidates and exceptions require Finance review; the demo does not implement approval authority.
- No API, ERP connection, credentials, bank feed, live AI call or journal-posting capability is included.

In an enterprise design, AI could help summarise unmatched-item facts and suggest an investigation sequence. That layer would remain advisory. **This demo does not generate AI investigation notes**; it demonstrates the control logic that must be trustworthy before such a layer is added.

## Limits and next steps

This is transaction matching, not an end-to-end reconciliation certificate. It does not prove opening/closing balance continuity, cut-off, feed completeness or reviewer sign-off. It deliberately excludes timing tolerances, fuzzy matching, partial matches, settlement batching, FX conversion and automatic adjustment journals. Only two-decimal GBP, EUR, USD and INR amounts are accepted in this demo.

A production design would need approved matching policy, secure source controls, statement/ledger completeness checks, access controls, an exception workflow, audit history, reviewer sign-off and business UAT. No time saving, accuracy percentage or FTE saving is claimed for this public example.

## Portfolio note

All data is synthetic. No employer code, customer records, real bank accounts, proprietary matching logic, internal screens or confidential financial values are included.

[Back to my profile](../../README.md)
