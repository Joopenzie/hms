"""Generate a Mermaid ER diagram from a SQLite database file.

The diagram reflects the schema that is actually stored in the database
(tables, columns, primary keys and *declared* foreign keys), not what the
ORM models claim. Opened read-only, so the database is never modified.

Usage:
    python scripts/er_from_sqlite.py HMS.db > docs/evidence/baseline/er_diagram.mmd
    python scripts/er_from_sqlite.py HMS.db --stats   # row counts + FK summary
"""
import argparse
import sqlite3
import sys


def mermaid_type(sql_type: str) -> str:
    base = (sql_type or "ANY").split("(")[0].strip().upper()
    return base.replace(" ", "_") or "ANY"


def connect(path: str) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def tables(conn: sqlite3.Connection) -> list:
    rows = conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [name for (name,) in rows]


def render(conn: sqlite3.Connection) -> str:
    lines = ["erDiagram"]
    relations = []
    for table in tables(conn):
        fks = conn.execute(f'PRAGMA foreign_key_list("{table}")').fetchall()
        fk_cols = {fk[3] for fk in fks}
        for fk in fks:
            # (id, seq, ref_table, from_col, to_col, ...)
            relations.append(f'    {fk[2]} ||--o{{ {table} : "{fk[3]} -> {fk[4]}"')
        lines.append(f"    {table} {{")
        for _cid, col, col_type, _notnull, _default, pk in conn.execute(
            f'PRAGMA table_info("{table}")'
        ):
            keys = []
            if pk:
                keys.append("PK")
            if col in fk_cols:
                keys.append("FK")
            suffix = f" {','.join(keys)}" if keys else ""
            lines.append(f"        {mermaid_type(col_type)} {col}{suffix}")
        lines.append("    }")
    lines.extend(relations)
    return "\n".join(lines) + "\n"


def stats(conn: sqlite3.Connection) -> str:
    out = []
    for table in tables(conn):
        count = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        fks = conn.execute(f'PRAGMA foreign_key_list("{table}")').fetchall()
        out.append(f"{table}: rows={count}, declared_foreign_keys={len(fks)}")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("database")
    parser.add_argument("--stats", action="store_true", help="print row counts instead")
    args = parser.parse_args()
    with connect(args.database) as conn:
        sys.stdout.write(stats(conn) if args.stats else render(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
