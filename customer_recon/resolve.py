from __future__ import annotations

from typing import Any, Callable

from .models import (
    FieldConflict,
    Match,
    SourceRecord,
    UnifiedCustomer,
)
from .normalize import (
    normalize_domain,
    normalize_email,
    normalize_name,
    normalize_phone,
)


class ConflictResolver:
    def __init__(self, source_priority: dict[str, int] | None = None):
        self.source_priority = source_priority or {"crm": 2, "billing": 1}

    def merge_match(self, match: Match) -> UnifiedCustomer:
        crm = match.crm.record
        billing = match.billing.record
        conflicts: list[FieldConflict] = []

        name, conflict = self._choose(
            "name",
            crm.name,
            billing.name,
            crm,
            billing,
            normalize_name,
        )
        if conflict:
            conflicts.append(conflict)
        domain, conflict = self._choose(
            "domain",
            crm.domain,
            billing.domain,
            crm,
            billing,
            normalize_domain,
        )
        if conflict:
            conflicts.append(conflict)
        email, conflict = self._choose(
            "email",
            crm.email,
            billing.email,
            crm,
            billing,
            normalize_email,
        )
        if conflict:
            conflicts.append(conflict)
        phone, conflict = self._choose(
            "phone",
            crm.phone,
            billing.phone,
            crm,
            billing,
            normalize_phone,
        )
        if conflict:
            conflicts.append(conflict)

        emails = tuple(
            dict.fromkeys(
                email_value
                for email_value in (crm.email, billing.email)
                if email_value
            )
        )
        return UnifiedCustomer(
            company_id=crm.record_id,
            name=name or crm.name,
            domain=domain,
            emails=emails,
            phone=phone,
            segment=crm.segment,
            plan=billing.plan,
            mrr=billing.mrr,
            status=billing.status,
            sources=(f"crm:{crm.record_id}", f"billing:{billing.record_id}"),
            match_confidence=match.confidence,
            match_reasons=match.reasons,
            conflicts=tuple(conflicts),
        )

    def merge_unmatched(self, record: SourceRecord) -> UnifiedCustomer:
        return UnifiedCustomer(
            company_id=record.record_id,
            name=record.name,
            domain=normalize_domain(record.domain, record.email),
            emails=(record.email,) if record.email else (),
            phone=record.phone,
            segment=record.segment,
            plan=record.plan,
            mrr=record.mrr,
            status=record.status,
            sources=(f"{record.source}:{record.record_id}",),
            match_confidence=0.0,
            match_reasons=("unmatched",),
            conflicts=(),
        )

    def _choose(
        self,
        field: str,
        crm_value: Any,
        billing_value: Any,
        crm: SourceRecord,
        billing: SourceRecord,
        normalize: Callable[[Any], Any],
    ) -> tuple[Any, FieldConflict | None]:
        if crm_value in (None, "") and billing_value in (None, ""):
            return None, None
        if crm_value in (None, ""):
            return billing_value, None
        if billing_value in (None, ""):
            return crm_value, None

        crm_key = normalize(crm_value)
        billing_key = normalize(billing_value)
        if crm_key == billing_key:
            return crm_value, None

        crm_priority = self.source_priority.get(crm.source, 0)
        billing_priority = self.source_priority.get(billing.source, 0)
        if crm_priority == billing_priority:
            crm_updated = crm.updated_at or ""
            billing_updated = billing.updated_at or ""
            chosen_source = "billing" if billing_updated > crm_updated else "crm"
        else:
            chosen_source = "crm" if crm_priority > billing_priority else "billing"

        chosen_value = crm_value if chosen_source == "crm" else billing_value
        return chosen_value, FieldConflict(
            field=field,
            crm_value=crm_value,
            billing_value=billing_value,
            chosen_value=chosen_value,
            chosen_source=chosen_source,
            reason="source_priority"
            if crm_priority != billing_priority
            else "latest_updated_at",
        )
