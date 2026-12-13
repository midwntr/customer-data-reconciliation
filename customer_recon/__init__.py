from .matcher import CustomerMatcher
from .models import (
    FieldConflict,
    Match,
    NormalizedRecord,
    ReconciliationResult,
    SourceRecord,
    UnifiedCustomer,
    result_to_dict,
)
from .normalize import (
    name_similarity,
    normalize_domain,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_record,
)
from .pipeline import ReconciliationPipeline, load_source, write_outputs
from .resolve import ConflictResolver

__all__ = [
    "ConflictResolver",
    "CustomerMatcher",
    "FieldConflict",
    "Match",
    "NormalizedRecord",
    "ReconciliationPipeline",
    "ReconciliationResult",
    "SourceRecord",
    "UnifiedCustomer",
    "load_source",
    "name_similarity",
    "normalize_domain",
    "normalize_email",
    "normalize_name",
    "normalize_phone",
    "normalize_record",
    "result_to_dict",
    "write_outputs",
]
