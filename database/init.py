import os
import secrets
import sys
from pathlib import Path

import psycopg
from psycopg import sql

os.umask(0o077)
for name in [
    "bootstrap",
    "migrator",
    "analyst_app",
    "reviewer",
    "audit_writer",
    "operator",
]:
    file = Path("runtime") / name
    if not file.exists():
        with file.open("x") as out:
            out.write(secrets.token_urlsafe(32))
if "--roles" in sys.argv:
    with psycopg.connect(
        host="127.0.0.1",
        port=int(os.getenv("DB_PORT", "5433")),
        user="postgres",
        dbname="televox",
        password=Path("runtime/bootstrap").read_text(),
        connect_timeout=5,
    ) as db:
        for role in ["migrator", "analyst_app", "reviewer", "audit_writer"]:
            if not db.execute(
                "select 1 from pg_roles where rolname=%s", (role,)
            ).fetchone():
                db.execute(
                    sql.SQL("create role {} login password {}").format(
                        sql.Identifier(role),
                        sql.Literal(Path("runtime", role).read_text()),
                    )
                )
        db.execute("revoke create on schema public from public")
        db.execute("grant create on schema public to migrator")
