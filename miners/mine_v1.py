"""M2 miner v1 — opportunity detectors over play-intel data.
Outputs: reports/opportunities_<date>.md (+ opportunities_latest.md).
Run: ./.venv/Scripts/python.exe miners/mine_v1.py
"""
import datetime, os
import duckdb

DB = 'data/play.duckdb'
today = datetime.date.today().isoformat()
os.makedirs('reports', exist_ok=True)
con = duckdb.connect(DB, read_only=True)

L = []
def p(s=''):
    L.append(s)
    print(s)

def clean(s, n):
    return (str(s) if s is not None else '').replace('|', '/')[:n]

p(f"# Play opportunity report — {today}")
p()
p("Data: chart snapshots (8 countries × 7 categories × free/grossing/paid) + app details (top chart apps, exact installs).")
cov = con.execute("SELECT count(*) FROM app_details").fetchone()[0]
charts = con.execute("SELECT count(*), count(DISTINCT app_id) FROM chart_snapshots").fetchone()
p(f"Coverage: {charts[0]:,} chart rows / {charts[1]:,} distinct apps seen; details for {cov} apps.")
p()

# ── 1. Underserved giants ────────────────────────────────────────────
p("## 1. Underserved giants — huge user bases, unhappy users")
p("_Ranked by installs × pain (score gap). These are markets where the demand is proven and the product is disliked._")
p()
p("| app | developer | genre | installs | score | 1★ share |")
p("|---|---|---|---:|---:|---:|")
for t, dev, g, inst, s, p1 in con.execute("""
    SELECT title, developer, genre, real_installs, score,
           round(100.0*h1/nullif(h1+h2+h3+h4+h5,0),1)
    FROM app_details
    WHERE real_installs >= 5000000 AND score IS NOT NULL AND score < 3.85
    ORDER BY real_installs * (3.85 - score) DESC
    LIMIT 15
""").fetchall():
    p(f"| {clean(t,40)} | {clean(dev,24)} | {g} | {inst:,} | {s:.2f} | {p1}% |")
p()

# ── 2. Anger index by category ──────────────────────────────────────
p("## 2. Anger index by category — where users hate the most")
p("_1★ share across all sampled apps of the category (rating histograms, millions of ratings each)._")
p()
p("| genre | apps | avg score | 1★ share | installs sampled |")
p("|---|---:|---:|---:|---:|")
for g, n, avg, p1, inst in con.execute("""
    SELECT genre, count(*), round(avg(score),2),
           round(sum(h1)*100.0/nullif(sum(h1+h2+h3+h4+h5),0),1),
           sum(real_installs)
    FROM app_details WHERE score IS NOT NULL
    GROUP BY genre HAVING count(*) >= 5
    ORDER BY 4 DESC
""").fetchall():
    p(f"| {g} | {n} | {avg} | {p1}% | {inst:,} |")
p()

# ── 3. Weakest country × category cells ─────────────────────────────
p("## 3. Weak country × category cells — low quality bar = easier entry")
p("_Charted apps (top 100 free) with weak avg scores / many sub-4.0 apps. Small cells filtered out._")
p()
p("| country | category | apps | avg score | share below 4.0 |")
p("|---|---|---:|---:|---:|")
for c, cat, n, avg, weak in con.execute("""
    WITH j AS (
      SELECT c.country, c.category, d.score
      FROM chart_snapshots c JOIN app_details d USING (app_id)
      WHERE c.collection = 'TOP_FREE' AND c.position <= 100 AND d.score IS NOT NULL
    )
    SELECT country, category, count(*), round(avg(score),2),
           round(100.0*sum(CASE WHEN score < 4.0 THEN 1 ELSE 0 END)/count(*),0)
    FROM j GROUP BY 1,2 HAVING count(*) >= 6
    ORDER BY 5 DESC, 4 ASC
    LIMIT 12
""").fetchall():
    p(f"| {c} | {cat} | {n} | {avg} | {weak}% |")
p()

p("---")
p("_Next unlocks: rising niches (needs ≥7 days of chart history — building daily) · pain clusters from review text (reviews collector) · money gaps (grossing history)._")

with open(f"reports/opportunities_{today}.md", 'w', encoding='utf-8') as f:
    f.write("\n".join(L))
with open("reports/opportunities_latest.md", 'w', encoding='utf-8') as f:
    f.write("\n".join(L))
print()
print(f"saved -> reports/opportunities_{today}.md (+ latest)")
