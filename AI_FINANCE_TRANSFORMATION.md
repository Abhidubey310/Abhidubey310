# How I Use AI in Finance Transformation

AI is most useful to me when it helps turn a finance problem into a working, controlled solution faster.

I am on full-time secondment to OneAdvanced's AI Finance Squad, following transformation work at Genpact and enterprise SaaS implementation at HighRadius. I use **Claude, Claude Code and Claude Cowork** for solution design, rapid prototyping, rule development, testing and documentation. They are delivery tools, not a substitute for finance judgement.

## What that looks like in practice

| Work area | Current description | What is public here |
| --- | --- | --- |
| Bank reconciliation | Delivered automation to match transactions to ledger records and flag unmatched items | An independently recreated [synthetic matching demonstration](case-studies/bank-reconciliation/README.md), not workplace code |
| GL and month-end close | Building and testing workflows with Finance review | Approach and controls only; no internal workflows or data |
| Billing controls | Built a tool to identify invoice blockers and guide release checks | A separate [synthetic billing-controls case study](https://github.com/Abhidubey310/billing-and-revenue-hold-management-platform) |
| Finance operations reporting | FinOps platform in development for collections, cash application, billing and disputes | An [in-progress design summary](case-studies/finops-platform/README.md), not a released product |
| Finance exceptions | AI-assisted investigation around deterministic controls | A [synthetic cross-finance demonstration](https://github.com/Abhidubey310/ai-finance-exception-management) with an offline assistant stub |

Public demo outputs are not evidence of workplace ROI, model performance or production acceptance.

## My delivery approach

**Finance problem → current process → control requirements → AI-assisted design/build → validation → UAT → adoption → benefits tracking**

### 1. Start with the finance problem

Define the issue, process owner, expected outcome, source data, control requirements and where human judgement remains necessary.

### 2. Translate requirements into structured logic

Specify business rules, exception scenarios, ownership, required evidence, approval points and reconciliation checks before building the solution.

### 3. Use AI to accelerate the build

Use Claude Code and Claude Cowork to help turn those requirements into prototypes, scripts, validation rules, tests and documentation. AI-generated logic still needs to be checked against the agreed finance rules.

### 4. Validate and reconcile the outputs

Check completeness, totals, unmatched items, duplicates and edge cases. Keep cash received separate from cash applied and do not hide missing data behind an aggregate KPI.

### 5. Test with Finance users

Use UAT to check the business rules, controls, exception ownership and whether the output is actually usable. Passing a synthetic test suite is not the same as passing business UAT.

### 6. Prepare for controlled delivery

A production implementation needs appropriate access, logging, change control, approvals and segregation of duties. A public prototype does not establish that these controls are deployed.

### 7. Measure the outcome honestly

Track manual effort, cycle time, control quality, data quality and decision usefulness. Distinguish measured results from expected benefits, and label illustrative demo values clearly.

## What stays human-controlled

AI may prepare, summarise, classify and suggest. It must not independently approve material journals, release payments, recognise revenue, change contractual terms or critical master data, override approval limits, or close material finance exceptions.

The authorised Finance owner remains accountable for the decision.

## Portfolio boundary

The public examples use fictional entities, synthetic data and generic rules. No employer data, customer information, proprietary code, internal prompts or confidential financial figures are published. Professional delivery, public demonstration and work in progress are labelled separately.

> ***AI is the capability. Transformation is the purpose.***
