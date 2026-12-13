from __future__ import annotations

import re
from difflib import SequenceMatcher
from urllib.parse import urlparse

from .models import NormalizedRecord, SourceRecord

LEGAL_SUFFIXES = {
    "ag",
    "co",
    "company",
    "corp",
    "corporation",
    "gmbh",
    "inc",
    "limited",
    "llc",
    "llp",
    "lp",
    "ltd",
    "plc",
    "private",
    "pvt",
    "sa",
}


def normalize_name(name: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", name.lower())
    return " ".join(token for token in tokens if token not in LEGAL_SUFFIXES)


def normalize_email(email: str | None) -> str | None:
    if not email:
        return None
    value = email.strip().lower()
    return value or None


def normalize_domain(domain: str | None, email: str | None = None) -> str | None:
    value = (domain or "").strip().lower()
    if not value and email and "@" in email:
        value = email.split("@", 1)[1]
    if not value:
        return None
    if "://" not in value:
        value = f"//{value}"
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host or None


def normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 7:
        return None
    return digits[-10:]


def name_similarity(left: str, right: str) -> float:
    left_key = normalize_name(left)
    right_key = normalize_name(right)
    if not left_key or not right_key:
        return 0.0
    left_tokens = set(left_key.split())
    right_tokens = set(right_key.split())
    union = left_tokens | right_tokens
    jaccard = len(left_tokens & right_tokens) / len(union) if union else 0.0
    sequence = SequenceMatcher(None, left_key, right_key).ratio()
    return round(0.6 * jaccard + 0.4 * sequence, 4)


def normalize_record(record: SourceRecord) -> NormalizedRecord:
    return NormalizedRecord(
        record=record,
        name_key=normalize_name(record.name),
        email_key=normalize_email(record.email),
        domain_key=normalize_domain(record.domain, record.email),
        phone_key=normalize_phone(record.phone),
    )
