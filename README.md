# play-intel — Google Play market intelligence (local, free)

Living dataset of Google Play apps + opportunity mining. No signups, no paid APIs.

## Layout
- `collectors/collect_charts.mjs` — Node: daily top charts (TOP_FREE / TOP_GROSSING / TOP_PAID × categories × countries)
- `collectors/load_charts.py` — loads chart JSONL into `data/play.duckdb` (idempotent)
- `collectors/collect_details.py` — Python: full app details for chart apps (exact installs, rating histogram, IAP range, genre, update date)
- `data/play.duckdb` — the warehouse (DuckDB, single file)
- `run_snapshot.sh` — run everything once = the daily job

## Run
    ./run_snapshot.sh

## Defaults (editable in the scripts)
- countries: us, tr, in, id, br, mx, de, gb
- categories: SOCIAL, COMMUNICATION, ENTERTAINMENT, DATING, PHOTOGRAPHY, VIDEO_PLAYERS, TOOLS
- details: 0.7s throttle, 250 apps/run, refresh after 7 days

## Tables
- `chart_snapshots` — one row per (date, country, collection, category, position)
- `app_details` — one row per app: real_installs (exact!), score, ratings, histogram (h1..h5), IAP range, genre...
- `loaded_files` — bookkeeping

## Roadmap
- M2: miner — opportunity detectors (underserved categories, pain clusters, rising niches, money gaps, geo arbitrage)
- M3: reviews collector (1-star mining at scale)
- M4: weekly opportunity report
