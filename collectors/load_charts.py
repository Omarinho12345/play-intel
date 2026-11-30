"""Load chart JSONL snapshots into DuckDB incrementally (byte-offset aware, idempotent).
Re-loads only newly appended bytes each run; safe to run while a sweep is still appending.
"""
import glob, json, os
from datetime import datetime, timezone
import duckdb

DB = 'data/play.duckdb'
os.makedirs('data', exist_ok=True)

con = duckdb.connect(DB)
con.execute("""CREATE TABLE IF NOT EXISTS loaded_files (
  fname VARCHAR PRIMARY KEY, loaded_at TIMESTAMP, loaded_bytes BIGINT DEFAULT 0
)""")
try:
    con.execute("ALTER TABLE loaded_files ADD COLUMN IF NOT EXISTS loaded_bytes BIGINT DEFAULT 0")
except Exception:
    pass
con.execute("""CREATE TABLE IF NOT EXISTS chart_snapshots (
  snapshot_date VARCHAR, country VARCHAR, collection VARCHAR, category VARCHAR,
  position INTEGER, app_id VARCHAR, title VARCHAR, score DOUBLE,
  PRIMARY KEY (snapshot_date, country, collection, category, position)
)""")

n_total = 0
for f in sorted(glob.glob('data/charts/*.jsonl')):
    row = con.execute("SELECT loaded_bytes FROM loaded_files WHERE fname = ?", [f]).fetchone()
    start = int(row[0]) if row and row[0] else 0
    size = os.path.getsize(f)
    if start >= size:
        continue
    with open(f, 'rb') as fh:
        fh.seek(start)
        data = fh.read()
    cut = data.rfind(b'\n')
    if cut < 0:
        continue
    complete = data[:cut + 1]
    rows = []
    for line in complete.split(b'\n'):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            rows.append((d['snapshot_date'], d['country'], d['collection'], d['category'],
                         d['position'], d['app_id'], d['title'], d.get('score')))
        except Exception:
            continue
    if rows:
        con.executemany("INSERT OR REPLACE INTO chart_snapshots VALUES (?,?,?,?,?,?,?,?)", rows)
    con.execute("INSERT OR REPLACE INTO loaded_files VALUES (?,?,?)",
                [f, datetime.now(timezone.utc), start + len(complete)])
    n_total += len(rows)
    print(f"loaded {f}: +{len(rows)} rows (from byte {start})")

total = con.execute("SELECT count(*) FROM chart_snapshots").fetchone()[0]
print(f"done. new rows this run: {n_total}. total chart rows in DB: {total}")
