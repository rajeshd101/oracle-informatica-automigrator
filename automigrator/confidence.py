"""Per-object confidence scoring.

The design principle: the tool earns trust by REFUSING to guess. Anything below
threshold lands in the review queue with a human-readable reason. ~90% sail
through; the ~10% that need judgment are surfaced, not silently approximated.
"""
from __future__ import annotations
from dataclasses import dataclass, field

# Informatica transforms the emitter handles cleanly vs. those that need a human.
SUPPORTED_TRANSFORMS = {
    "Source Qualifier", "Expression", "Filter", "Aggregator",
    "Joiner", "Lookup", "Sorter", "Router", "Union", "Sequence",
}
NEEDS_REVIEW_TRANSFORMS = {
    "Java", "Custom", "External Procedure", "Transaction Control",
    "Normalizer", "Stored Procedure", "SQL",  # arbitrary embedded SQL: verify dialect
}


@dataclass
class ScoredObject:
    name: str
    kind: str                 # table | mapping | transform | expression
    confidence: float
    reasons: list[str] = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return self.confidence < 0.8


def score_transform(transform_type: str) -> ScoredObject:
    if transform_type in SUPPORTED_TRANSFORMS:
        return ScoredObject(transform_type, "transform", 0.95)
    if transform_type in NEEDS_REVIEW_TRANSFORMS:
        return ScoredObject(
            transform_type, "transform", 0.4,
            [f"'{transform_type}' has no deterministic Snowflake equivalent; manual port required."],
        )
    return ScoredObject(transform_type, "transform", 0.5,
                        [f"Unknown transform '{transform_type}'; review."])


def score_expression(expr: str) -> ScoredObject:
    """Informatica expression -> Snowflake SQL. Flag the non-portable functions."""
    reasons: list[str] = []
    conf = 0.95
    non_portable = {
        "DECODE": "Map to CASE (handled), but verify NULL semantics.",
        "IIF": "Map to IFF/CASE (handled).",
        "TO_CHAR": "Format masks differ between Oracle/Informatica and Snowflake.",
        "ADD_TO_DATE": "Map to DATEADD; verify unit strings.",
        "INSTR": "Snowflake POSITION/CHARINDEX differ on edge cases.",
        "ERROR": "Informatica ERROR() row-reject has no direct Snowflake equivalent.",
    }
    up = expr.upper()
    for fn, why in non_portable.items():
        if fn in up:
            reasons.append(why)
            if fn in ("ERROR", "TO_CHAR"):
                conf = min(conf, 0.7)
    return ScoredObject(expr[:40], "expression", conf, reasons)
