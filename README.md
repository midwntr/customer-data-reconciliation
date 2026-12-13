# Customer Data Reconciliation

A forward-deployed engineering pipeline that reconciles two customer sources with different schemas: a CRM export and a billing export. It normalizes records, matches them one-to-one, resolves field conflicts with source priority, and writes a unified customer table plus an audit-friendly JSON report.

This is the kind of work that shows up in customer-facing deployments: the data is messy, the IDs do not line up, and someone needs a defensible answer for every merge.

## What it does

- Loads CRM and billing CSVs with different column names.
- Normalizes company names, emails, domains, and phone numbers.
- Matches records by exact email, exact domain plus name similarity, or fuzzy name.
- Enforces one-to-one matching with a greedy confidence-ordered assignment.
- Resolves field conflicts using source priority and timestamps.
- Produces:
  - `unified_customers.csv`
  - `reconciliation_report.json`
- Reports matched pairs, unmatched records, and every conflict with the chosen value and source.

## Architecture

```text
crm.csv                          billing.csv
    |                                 |
    v                                 v
normalize names/emails/domains/phones
    |                                 |
    +----------> candidate scoring <--+
                     |
                     v
            one-to-one greedy matching
                     |
                     v
            field-level conflict resolver
                     |
                     v
        unified_customers.csv + report.json
```

## Quickstart

No third-party packages are required.

```bash
python3 -m unittest discover -s tests -v
python3 -m customer_recon.cli demo
```

Run against your own files:

```bash
python3 -m customer_recon.cli run \
  --crm data/crm.csv \
  --billing data/billing.csv \
  --out out
```

Sample output summary:

```json
{
  "unified": 7,
  "matched_pairs": 5,
  "unmatched_crm": 1,
  "unmatched_billing": 1,
  "conflicts": 6
}
```

## Matching rules

| Signal | Confidence | Reason |
| --- | --- | --- |
| Exact normalized email | 1.00 | `email_exact` |
| Exact domain + strong name similarity | 0.75–0.95 | `domain_exact`, `name_similarity` |
| Exact domain only | 0.72 | `domain_exact` |
| Fuzzy name only | 0.85+ | `name_similarity` |

The matcher sorts all candidate pairs by confidence and assigns greedily, so one CRM record cannot consume two billing records.

Name normalization removes legal suffixes such as `Inc`, `LLC`, `Ltd`, `Pvt`, `Corp`, and `GmbH`, so `Beta Labs, Inc.` and `Beta Labs` compare as the same name.

## Conflict resolution

The default source priority is:

```text
CRM (2) > billing (1)
```

When both sources have a meaningful value and the normalized values differ, the resolver:

1. Chooses the higher-priority source.
2. If priorities tie, chooses the record with the newer `updated_at`.
3. Records a conflict with both values, the chosen value, and the reason.

The sample data produces six conflicts:

- five email conflicts where CRM and billing use different contact addresses
- one company-name conflict for `Northwind Traders` vs `Northwind Logistics`, matched by domain

Both email addresses are preserved in the unified record; the CRM address is the chosen primary.

## Output

`unified_customers.csv` includes:

```text
company_id, name, domain, emails, phone, segment, plan, mrr,
status, sources, match_confidence, match_reasons, conflicts
```

`reconciliation_report.json` includes the summary, match pairs, unmatched IDs, unified customers, and conflict details. The report is deliberately verbose so an operator can explain or reverse every decision.

## Tests

```text
Ran 12 tests ... OK
```

Coverage includes normalization, similarity scoring, exact-email matching, domain/name matching, one-to-one matching, source-priority conflict resolution, unmatched records, output writing, and the end-to-end sample run.

## Limitations and next steps

- Add configurable field-level mappings and a YAML source contract.
- Add blocking/indexing for larger datasets instead of all-pairs scoring.
- Add a learned matcher and calibrate confidence thresholds against labeled pairs.
- Add idempotent reruns and stable company IDs.
- Add a review queue for low-confidence matches and unresolved conflicts.
- Load outputs into a warehouse with dbt tests.

## Sources

- [Python difflib](https://docs.python.org/3/library/difflib.html)
- [Python csv](https://docs.python.org/3/library/csv.html)
