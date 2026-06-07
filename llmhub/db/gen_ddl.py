"""Regenerate db/migrations/0001_init.sql from the ORM (DDL never drifts from code)."""
import os

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from llmhub_common.models import Base

HEADER = (
    "-- LLM Hub — initial schema (Postgres). AUTO-GENERATED from llmhub_common.models\n"
    "-- (SQLAlchemy ORM) so DDL and code never drift. Mirrors architecture §15.3.\n"
    "-- Apply via the db-migrate Job (helm) or: psql \"$DATABASE_URL\" -f 0001_init.sql\n"
)
ORDER = ["accounts", "teams", "api_keys", "wallets", "wallet_transactions",
         "pricing_plans", "usage_events", "audit_logs"]


def main() -> None:
    dia = postgresql.dialect()
    tables = {t.name: t for t in Base.metadata.sorted_tables}
    out = [HEADER]
    for name in ORDER:
        t = tables[name]
        out.append(str(CreateTable(t).compile(dialect=dia)).strip().rstrip(";") + ";")
        for ix in sorted(t.indexes, key=lambda i: i.name or ""):
            out.append(str(CreateIndex(ix).compile(dialect=dia)).strip().rstrip(";") + ";")
        out.append("")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations", "0001_init.sql")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
