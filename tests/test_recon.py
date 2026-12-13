from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from customer_recon import (
    ConflictResolver,
    CustomerMatcher,
    Match,
    ReconciliationPipeline,
    SourceRecord,
    load_source,
    name_similarity,
    normalize_domain,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_record,
    write_outputs,
)

ROOT = Path(__file__).resolve().parent.parent


class NormalizationTests(unittest.TestCase):
    def test_name_normalization_removes_legal_suffixes(self) -> None:
        self.assertEqual(normalize_name("Acme Corp"), "acme")
        self.assertEqual(normalize_name("Acme Corporation"), "acme")
        self.assertEqual(normalize_name("Gamma Systems Pvt Ltd"), "gamma systems")

    def test_domain_normalization(self) -> None:
        self.assertEqual(normalize_domain("https://www.acme.com/path"), "acme.com")
        self.assertEqual(normalize_domain("www.gammasys.in"), "gammasys.in")
        self.assertEqual(normalize_domain(None, "ops@betalabs.io"), "betalabs.io")

    def test_email_and_phone_normalization(self) -> None:
        self.assertEqual(normalize_email(" Ops@Acme.COM "), "ops@acme.com")
        self.assertEqual(normalize_phone("+1-415-555-0101"), "4155550101")

    def test_name_similarity(self) -> None:
        self.assertGreater(name_similarity("Beta Labs, Inc.", "Beta Labs"), 0.9)
        self.assertLess(name_similarity("Northwind Traders", "Northwind Logistics"), 0.8)


class MatchingTests(unittest.TestCase):
    def test_exact_email_beats_fuzzy_name(self) -> None:
        crm = normalize_record(
            SourceRecord("CRM-1", "crm", "Acme Corp", email="ops@acme.com")
        )
        billing = normalize_record(
            SourceRecord("BIL-1", "billing", "Different Name", email="ops@acme.com")
        )
        match = CustomerMatcher().match([crm], [billing])[0]
        self.assertEqual(match.confidence, 1.0)
        self.assertEqual(match.reasons, ("email_exact",))

    def test_domain_and_name_match(self) -> None:
        crm = normalize_record(
            SourceRecord("CRM-1", "crm", "Beta Labs, Inc.", domain="betalabs.io")
        )
        billing = normalize_record(
            SourceRecord("BIL-1", "billing", "Beta Labs", domain="betalabs.io")
        )
        match = CustomerMatcher().match([crm], [billing])[0]
        self.assertGreater(match.confidence, 0.9)
        self.assertIn("domain_exact", match.reasons)

    def test_conflict_resolver_prefers_crm(self) -> None:
        crm = normalize_record(
            SourceRecord("CRM-1", "crm", "Northwind Traders", email="info@northwind.com", domain="northwind.com")
        )
        billing = normalize_record(
            SourceRecord("BIL-1", "billing", "Northwind Logistics", email="ap@northwind.com", domain="northwind.com", mrr=7500.0)
        )
        match = Match(crm, billing, 0.72, ("domain_exact",))
        unified = ConflictResolver().merge_match(match)
        self.assertEqual(unified.name, "Northwind Traders")
        self.assertEqual(unified.emails, ("info@northwind.com", "ap@northwind.com"))
        self.assertEqual([conflict.field for conflict in unified.conflicts], ["name", "email"])


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = ReconciliationPipeline()

    def test_end_to_end_sample(self) -> None:
        result = self.pipeline.run(ROOT / "data" / "crm.csv", ROOT / "data" / "billing.csv")
        self.assertEqual(len(result.unified), 7)
        self.assertEqual(len(result.matches), 5)
        self.assertEqual(len(result.unmatched_crm), 1)
        self.assertEqual(len(result.unmatched_billing), 1)
        self.assertEqual(
            sum(len(customer.conflicts) for customer in result.unified),
            6,
        )

    def test_unmatched_crm_record(self) -> None:
        result = self.pipeline.run(ROOT / "data" / "crm.csv", ROOT / "data" / "billing.csv")
        self.assertEqual(result.unmatched_crm[0].record_id, "CRM-005")
        self.assertEqual(result.unmatched_billing[0].record_id, "BIL-005")

    def test_acme_uses_crm_email(self) -> None:
        result = self.pipeline.run(ROOT / "data" / "crm.csv", ROOT / "data" / "billing.csv")
        acme = next(customer for customer in result.unified if customer.company_id == "CRM-001")
        self.assertEqual(acme.name, "Acme Corp")
        self.assertEqual(acme.emails, ("ops@acme.com", "billing@acme.com"))
        self.assertEqual(acme.conflicts[0].chosen_source, "crm")

    def test_write_outputs(self) -> None:
        result = self.pipeline.run(ROOT / "data" / "crm.csv", ROOT / "data" / "billing.csv")
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path, json_path = write_outputs(result, temp_dir)
            self.assertTrue(csv_path.exists())
            self.assertTrue(json_path.exists())
            report = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(report["summary"]["matched_pairs"], 5)
        self.assertEqual(report["summary"]["conflicts"], 6)

    def test_load_source_counts(self) -> None:
        self.assertEqual(len(load_source(ROOT / "data" / "crm.csv", "crm")), 6)
        self.assertEqual(len(load_source(ROOT / "data" / "billing.csv", "billing")), 6)


if __name__ == "__main__":
    unittest.main()
