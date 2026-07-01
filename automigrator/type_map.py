"""Oracle -> Snowflake type mapping.

The 'easy 90%' of a migration is mostly this table applied consistently.
The comments flag the places that bite people (and where confidence drops).
"""
from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class MappedType:
    snowflake_type: str
    confidence: float      # 1.0 = exact, < 0.8 = send to review queue
    note: str = ""


def map_oracle_type(oracle_type: str) -> MappedType:
    t = oracle_type.strip().upper()

    # NUMBER(p,s) -> NUMBER(p,s); bare NUMBER is the trap (unbounded precision).
    m = re.match(r"NUMBER\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", t)
    if m:
        return MappedType(f"NUMBER({m.group(1)},{m.group(2)})", 1.0)
    m = re.match(r"NUMBER\s*\(\s*(\d+)\s*\)", t)
    if m:
        return MappedType(f"NUMBER({m.group(1)},0)", 1.0)
    if t == "NUMBER":
        # Oracle NUMBER with no precision is effectively float-ish; Snowflake caps at 38.
        return MappedType("NUMBER(38,10)", 0.7, "Bare NUMBER: precision/scale assumed; verify.")

    # Strings: VARCHAR2 byte vs char semantics matters for multibyte data.
    m = re.match(r"VARCHAR2\s*\(\s*(\d+)\s*(BYTE|CHAR)?\s*\)", t)
    if m:
        size, sem = m.group(1), (m.group(2) or "BYTE")
        conf = 1.0 if sem == "CHAR" else 0.85
        note = "" if sem == "CHAR" else "BYTE semantics: multibyte data may need a larger length."
        return MappedType(f"VARCHAR({size})", conf, note)

    if t in ("DATE",):
        # Oracle DATE includes a time component -> TIMESTAMP_NTZ, not DATE.
        return MappedType("TIMESTAMP_NTZ", 0.8, "Oracle DATE carries time; mapped to TIMESTAMP_NTZ.")
    if t.startswith("TIMESTAMP"):
        return MappedType("TIMESTAMP_NTZ", 0.95)
    if t in ("CLOB", "NCLOB"):
        return MappedType("VARCHAR(16777216)", 0.7, "LOB -> max VARCHAR; confirm size/usage.")
    if t in ("BLOB", "RAW", "LONG RAW"):
        return MappedType("BINARY", 0.6, "Binary LOB: confirm handling / staging.")
    if t == "FLOAT" or t.startswith("BINARY_"):
        return MappedType("FLOAT", 0.95)
    if t in ("CHAR", "NCHAR"):
        m = re.match(r"N?CHAR\s*\(\s*(\d+)", t)
        size = m.group(1) if m else "1"
        return MappedType(f"CHAR({size})", 0.95)

    # Unknown -> do NOT guess. Review queue.
    return MappedType("VARCHAR", 0.3, f"Unrecognized Oracle type '{oracle_type}'; manual review required.")


REVIEW_THRESHOLD = 0.8
