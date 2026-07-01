# oracle-informatica-automigrator

A migration accelerator that converts **Oracle DDL + Informatica mapping logic** into **Snowflake stored procedures and dbt models** — at roughly **90% accuracy**, with the remaining ~10% flagged for human review rather than silently guessed.

This is the tool behind the resume line:
> *Built an Auto-Migrator in Streamlit that converts Oracle DDL, Informatica business logic, and validation rules into Snowflake stored procedures at ~90% accuracy, flagging the remaining ~10% for human review.*

The point of the tool is leverage: it crushes the repetitive 90% (type mapping, boilerplate, standard transforms) so expensive human attention goes to the 10% that actually needs judgment.

## What it does

```
Oracle DDL  ─┐
             ├─► PARSE ─► IR (intermediate representation) ─► EMIT ─► Snowflake DDL + stored procs
Informatica ─┘                     │                                  + dbt models
  XML export                       └─► CONFIDENCE SCORING ─► review queue (low-confidence items)
```

1. **Parse** Oracle DDL (types, constraints, sequences) and Informatica mapping XML (sources, transforms, expressions, lookups).
2. Build a small **intermediate representation** so emit targets are pluggable (Snowflake today, others later).
3. **Emit** Snowflake-native objects: tables with mapped types, stored procedures for procedural logic, and dbt models for set-based transforms.
4. **Score confidence** per object; anything below threshold (unsupported transform, ambiguous expression) goes to a **review queue** with the reason — never a silent approximation.
5. A **Streamlit** UI to drop files, see the diff, inspect the review queue, and export.

## Why it's honest about ~90%

The 10% is the headline, not the asterisk. Unsupported Informatica transforms (e.g. some Java/Custom transforms), non-deterministic expressions, and anything the parser can't resolve are surfaced explicitly. The accelerator + a parallel-run reconciliation is what made "zero data loss" real on the actual migration — the tool never had the last word.

## Repo layout

```
oracle-informatica-automigrator/
├── README.md
├── app.py                       # Streamlit UI
├── automigrator/
│   ├── parse_oracle_ddl.py      # Oracle DDL → IR
│   ├── parse_informatica.py     # Informatica mapping XML → IR
│   ├── type_map.py              # Oracle → Snowflake type mapping table
│   ├── emit_snowflake.py        # IR → Snowflake DDL + stored procs
│   ├── emit_dbt.py              # IR (set-based) → dbt models
│   └── confidence.py            # per-object scoring + review reasons
├── samples/
│   ├── oracle_schema.sql
│   └── mapping_customer_load.xml
└── tests/
    └── test_type_map.py
```

## The parts worth reading

- **`automigrator/type_map.py`** — the Oracle→Snowflake type mapping with the gotchas called out (NUMBER precision/scale, DATE vs TIMESTAMP, VARCHAR2 byte vs char semantics, CLOB→VARCHAR/limits).
- **`automigrator/confidence.py`** — how an item earns a low-confidence flag and lands in the review queue. This is the design decision that makes the tool trustworthy.
- **`automigrator/emit_snowflake.py`** — turning an Informatica expression tree into a Snowflake stored procedure / SQL.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
# drop samples/oracle_schema.sql and samples/mapping_customer_load.xml, review, export
```

## Interview framing

"The migrations I've done are mostly repetitive — the same type conversions and transform shapes over and over. So I built a parser that turns Oracle DDL and Informatica mappings into an IR and emits Snowflake stored procs and dbt models. It auto-handles ~90%; the other 10% — unsupported transforms, ambiguous expressions — it refuses to guess and routes to a review queue with the reason. That's deliberate: the tool buys speed on the boring part and keeps humans on the risky part, and parallel-run reconciliation is the safety net."
