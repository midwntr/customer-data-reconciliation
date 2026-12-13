from __future__ import annotations

import csv
import json
from pathlib import Path

from .matcher import CustomerMatcher
from .models import (
    ReconciliationResult,
    SourceRecord,
    result_to_dict,
)
from .normalize import normalize_record
from .resolve import ConflictResolver

ROOT = Path(__file__).resolve().parent.parent


def _float_or_none(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    return float(value)


def load_source(path: str | Path, source: str) -> list[SourceRecord]:
    records: list[SourceRecord] = []
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if source == "crm":
                record = SourceRecord(
                    record_id=row["customer_id"].strip(),
                    source="crm",
                    name=row["company_name"].strip(),
                    email=row.get("email") or None,
                    domain=row.get("domain") or None,
                    phone=row.get("phone") or None,
                    segment=row.get("segment") or None,
                    updated_at=row.get("updated_at") or None,
                )
            elif source == "billing":
                record = SourceRecord(
                    record_id=row["account_id"].strip(),
                    source="billing",
                    name=row["account_name"].strip(),
                    email=row.get("billing_email") or None,
                    domain=row.get("website") or None,
                    plan=row.get("plan") or None,
                    mrr=_float_or_none(row.get("mrr")),
                    status=row.get("status") or None,
                    updated_at=row.get("updated_at") or None,
                )
            else:
                raise ValueError(f"unknown source {source!r}")
            records.append(record)
    return records


class ReconciliationPipeline:
    def __init__(
        self,
        matcher: CustomerMatcher | None = None,
        resolver: ConflictResolver | None = None,
    ):
        self.matcher = matcher or CustomerMatcher()
        self.resolver = resolver or ConflictResolver()

    def run(self, crm_path: str | Path, billing_path: str | Path) -> ReconciliationResult:
        crm_records = load_source(crm_path, "crm")
        billing_records = load_source(billing_path, "billing")
        crm_normalized = [normalize_record(record) for record in crm_records]
        billing_normalized = [normalize_record(record) for record in billing_records]

        matches = self.matcher.match(crm_normalized, billing_normalized)
        matched_crm = {match.crm.record.record_id for match in matches}
        matched_billing = {match.billing.record.record_id for match in matches}

        unified = [self.resolver.merge_match(match) for match in matches]
        unmatched_crm = tuple(
            record
            for record in crm_records
            if record.record_id not in matched_crm
        )
        unmatched_billing = tuple(
            record
            for record in billing_records
            if record.record_id not in matched_billing
        )
        unified.extend(self.resolver.merge_unmatched(record) for record in unmatched_crm)
        unified.extend(
            self.resolver.merge_unmatched(record) for record in unmatched_billing
        )
        unified.sort(key=lambda customer: customer.company_id)

        return ReconciliationResult(
            unified=tuple(unified),
            matches=tuple(matches),
            unmatched_crm=unmatched_crm,
            unmatched_billing=unmatched_billing,
        )


def write_outputs(result: ReconciliationResult, out_dir: str | Path) -> tuple[Path, Path]:
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "unified_customers.csv"
    json_path = output / "reconciliation_report.json"

    fieldnames = [
        "company_id",
        "name",
        "domain",
        "emails",
        "phone",
        "segment",
        "plan",
        "mrr",
        "status",
        "sources",
        "match_confidence",
        "match_reasons",
        "conflicts",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for customer in result.unified:
            writer.writerow(
                {
                    "company_id": customer.company_id,
                    "name": customer.name,
                    "domain": customer.domain,
                    "emails": ";".join(customer.emails),
                    "phone": customer.phone,
                    "segment": customer.segment,
                    "plan": customer.plan,
                    "mrr": customer.mrr,
                    "status": customer.status,
                    "sources": ";".join(customer.sources),
                    "match_confidence": customer.match_confidence,
                    "match_reasons": ";".join(customer.match_reasons),
                    "conflicts": ";".join(
                        f"{conflict.field}:{conflict.chosen_source}"
                        for conflict in customer.conflicts
                    ),
                }
            )
    json_path.write_text(
        json.dumps(result_to_dict(result), indent=2),
        encoding="utf-8",
    )
    return csv_path, json_path
