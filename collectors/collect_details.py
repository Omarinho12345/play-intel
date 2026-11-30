"""Fetch Google Play app details for apps seen in charts but missing/stale in DB.
Usage: ./.venv/Scripts/python.exe collectors/collect_details.py [--limit 250] [--max-age-days 7] [--sleep 0.7]
"""
import argparse, os, time
from datetime import datetime, timezone
import duckdb
from google_play_scraper import app as gp_app

DB = 'data/play.duckdb'
os.makedirs('data', exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument('--limit', type=int, default=250)
ap.add_argument('--max-age-days', type=int, default=7)
ap.add_argument('--sleep', type=float, default=0.7)
args = ap.parse_args()

con = duckdb.connect(DB)
con.execute("""CREATE TABLE IF NOT EXISTS app_details (
  app_id VARCHAR PRIMARY KEY, fetched_at TIMESTAMP, title VARCHAR, developer VARCHAR, genre VARCHAR,
  installs_bucket VARCHAR, real_installs BIGINT, score DOUBLE, ratings_count BIGINT, reviews_count BIGINT,
  h1 BIGINT, h2 BIGINT, h3 BIGINT, h4 BIGINT, h5 BIGINT,
  free BOOLEAN, price DOUBLE, offers_iap BOOLEAN, iap_range VARCHAR,
  content_rating VARCHAR, ad_supported BOOLEAN, last_updated VARCHAR, version VARCHAR
)""")

cands = con.execute(f"""
  SELECT c.app_id, MIN(c.position) AS best_pos
  FROM chart_snapshots c
  LEFT JOIN app_details d ON d.app_id = c.app_id
  WHERE d.app_id IS NULL OR d.fetched_at < now() - INTERVAL '{args.max_age_days} days'
  GROUP BY c.app_id
  ORDER BY best_pos
  LIMIT {args.limit}
""").fetchall()
print(f"candidates: {len(cands)}")

ok = fail = 0
for i, (app_id, _) in enumerate(cands, 1):
    d = None
    for attempt in range(3):
        try:
            d = gp_app(app_id, lang='en', country='us')
            break
        except Exception:
            time.sleep(3 * (attempt + 1))
    if not d:
        fail += 1
        print(f"  FAIL {app_id}")
        time.sleep(args.sleep)
        continue
    hi = (list(d.get('histogram') or []) + [None] * 5)[:5]
    row = (app_id, datetime.now(timezone.utc), d.get('title'), d.get('developer'), d.get('genre'),
           d.get('installs'), d.get('realInstalls'), d.get('score'), d.get('ratings'), d.get('reviews'),
           *hi, d.get('free'), d.get('price'), d.get('offersIAP'), d.get('inAppProductPrice'),
           d.get('contentRating'), d.get('adSupported'), str(d.get('lastUpdatedOn')), d.get('version'))
    con.execute("INSERT OR REPLACE INTO app_details VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", row)
    ok += 1
    if i % 25 == 0:
        print(f"  {i}/{len(cands)} ({ok} ok, {fail} fail)")
    time.sleep(args.sleep)

total = con.execute("SELECT count(*) FROM app_details").fetchone()[0]
print(f"finished: {ok} ok, {fail} fail. total apps in DB: {total}")
