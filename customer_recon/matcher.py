from __future__ import annotations

from .models import Match, NormalizedRecord
from .normalize import name_similarity


class CustomerMatcher:
    def __init__(self, min_score: float = 0.7):
        self.min_score = min_score

    def match(
        self,
        crm_records: list[NormalizedRecord],
        billing_records: list[NormalizedRecord],
    ) -> list[Match]:
        candidates: list[tuple[float, NormalizedRecord, NormalizedRecord, tuple[str, ...]]] = []
        for crm in crm_records:
            for billing in billing_records:
                score, reasons = self.score_pair(crm, billing)
                if score >= self.min_score:
                    candidates.append((score, crm, billing, reasons))

        candidates.sort(
            key=lambda item: (
                -item[0],
                item[1].record.record_id,
                item[2].record.record_id,
            )
        )
        used_crm: set[str] = set()
        used_billing: set[str] = set()
        matches: list[Match] = []
        for score, crm, billing, reasons in candidates:
            if crm.record.record_id in used_crm or billing.record.record_id in used_billing:
                continue
            used_crm.add(crm.record.record_id)
            used_billing.add(billing.record.record_id)
            matches.append(
                Match(
                    crm=crm,
                    billing=billing,
                    confidence=round(score, 4),
                    reasons=reasons,
                )
            )
        return matches

    @staticmethod
    def score_pair(
        crm: NormalizedRecord,
        billing: NormalizedRecord,
    ) -> tuple[float, tuple[str, ...]]:
        if (
            crm.email_key
            and billing.email_key
            and crm.email_key == billing.email_key
        ):
            return 1.0, ("email_exact",)

        similarity = name_similarity(crm.record.name, billing.record.name)

        if (
            crm.domain_key
            and billing.domain_key
            and crm.domain_key == billing.domain_key
        ):
            if similarity >= 0.55:
                return round(0.75 + 0.2 * similarity, 4), (
                    "domain_exact",
                    f"name_similarity={similarity:.2f}",
                )
            return 0.72, ("domain_exact",)

        if similarity >= 0.9:
            return round(0.85 + 0.1 * similarity, 4), (
                f"name_similarity={similarity:.2f}",
            )
        return 0.0, ()
