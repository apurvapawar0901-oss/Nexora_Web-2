"""One-time, transactional import from the preserved SQLite database to Neon."""
import os
import sqlite3
import sys
from pathlib import Path

import psycopg
from psycopg import sql

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "instance" / "nexora.db"
target = os.environ.get("DATABASE_URL")
if not target:
    raise SystemExit("Set DATABASE_URL in the environment; the value is never printed.")
if not source.is_file():
    raise SystemExit(f"SQLite source not found: {source}")
src = sqlite3.connect(f"file:{source.as_posix()}?mode=ro", uri=True)
src.row_factory = sqlite3.Row
con = psycopg.connect(target)
try:
    with con:
        tables = [r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name <> 'sqlite_sequence' ORDER BY name")]
        for table in tables:
            occupied = con.execute(sql.SQL("SELECT EXISTS (SELECT 1 FROM {} LIMIT 1)").format(sql.Identifier(table))).fetchone()[0] if con.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0] else False
            if occupied:
                raise RuntimeError(f"Target table {table} is not empty; import stopped without overwriting data.")
        for (ddl,) in src.execute("SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL ORDER BY name"):
            ddl = ddl.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
            ddl = ddl.replace("REAL", "DOUBLE PRECISION")
            con.execute(ddl)
        indexes = [r[0] for r in src.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL")]
        for ddl in indexes:
            con.execute(ddl)
        con.execute("CREATE TABLE IF NOT EXISTS uploaded_files (filename TEXT PRIMARY KEY, content BYTEA NOT NULL, mime_type TEXT DEFAULT 'application/octet-stream')")
        upload_dir = source.parent.parent / "static" / "uploads"
        if upload_dir.is_dir():
            for image in upload_dir.iterdir():
                if image.is_file() and image.name != ".gitkeep":
                    con.execute("INSERT INTO uploaded_files (filename,content,mime_type) VALUES (%s,%s,%s) ON CONFLICT(filename) DO NOTHING", (image.name, image.read_bytes(), "image/" + image.suffix.lstrip(".")))
        for table in tables:
            cols = [r[1] for r in src.execute(f'PRAGMA table_info("{table}")')]
            rows = src.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows:
                print(f"{table}: 0 rows")
                continue
            stmt = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, cols)),
                sql.SQL(", ").join(sql.Placeholder() for _ in cols))
            con.cursor().executemany(stmt, [tuple(row[c] for c in cols) for row in rows])
            print(f"{table}: {len(rows)} rows")
        for table in tables:
            if "id" in [r[1] for r in src.execute(f'PRAGMA table_info("{table}")')]:
                con.execute("SELECT setval(pg_get_serial_sequence(%s,'id'), COALESCE(MAX(id),1), MAX(id) IS NOT NULL) FROM " + '"' + table.replace('"','""') + '"', (table,))
finally:
    con.close()
    src.close()
