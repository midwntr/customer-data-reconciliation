from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SourceRecord:
    record_id: str
    source: str
    name: str
    email: str | None = None
    domain: str | None = None
    phone: str | None = None
    segment: str | None = None
    plan: str | None = None
    mrr: float | None = None
    status: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class NormalizedRecord:
    record: SourceRecord
    name_key: str
    email_key: str | None
    domain_key: str | None
    phone_key: str | None


@dataclass(frozen=True)
class Match:
    crm: NormalizedRecord
    billing: NormalizedRecord
    confidence: float
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class FieldConflict:
    field: str
    crm_value: Any
    billing_value: Any
    chosen_value: Any
    chosen_source: str
    reason: str


@dataclass(frozen=True)
class UnifiedCustomer:
    company_id: str
    name: str
    domain: str | None
    emails: tuple[str, ...]
    phone: str | None
    segment: str | None
    plan: str | None
    mrr: float | None
    status: str | None
    sources: tuple[str, ...]
    match_confidence: float
    match_reasons: tuple[str, ...]
    conflicts: tuple[FieldConflict, ...]


@dataclass(frozen=True)
class ReconciliationResult:
    unified: tuple[UnifiedCustomer, ...]
    matches: tuple[Match, ...]
    unmatched_crm: tuple[SourceRecord, ...]
    unmatched_billing: tuple[SourceRecord, ...]


def result_to_dict(result: ReconciliationResult) -> dict:
    return {
        "summary": {
            "unified": len(result.unified),
            "matched_pairs": len(result.matches),
            "unmatched_crm": len(result.unmatched_crm),
            "unmatched_billing": len(result.unmatched_billing),
            "conflicts": sum(len(customer.conflicts) for customer in result.unified),
        },
        "matches": [
            {
                "crm_id": match.crm.record.record_id,
                "billing_id": match.billing.record.record_id,
                "confidence": match.confidence,
                "reasons": list(match.reasons),
            }
            for match in result.matches
        ],
        "unmatched_crm": [record.record_id for record in result.unmatched_crm],
        "unmatched_billing": [record.record_id for record in result.unmatched_billing],
        "customers": [
            {
                "company_id": customer.company_id,
                "name": customer.name,
                "domain": customer.domain,
                "emails": list(customer.emails),
                "phone": customer.phone,
                "segment": customer.segment,
                "plan": customer.plan,
                "mrr": customer.mrr,
                "status": customer.status,
                "sources": list(customer.sources),
                "match_confidence": customer.match_confidence,
                "match_reasons": list(customer.match_reasons),
                "conflicts": [
                    {
                        "field": conflict.field,
                        "crm_value": conflict.crm_value,
                        "billing_value": conflict.billing_value,
                        "chosen_value": conflict.chosen_value,
                        "chosen_source": conflict.chosen_source,
                        "reason": conflict.reason,
                    }
                    for conflict in customer.conflicts
                ],
            }
            for customer in result.unified
        ],
    }
