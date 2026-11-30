import json
from google_play_scraper import app, search, reviews, Sort
import google_play_scraper as g

print("=== API SURFACE ===")
print([x for x in dir(g) if not x.startswith('_')])
print()

print("=== 1. APP DETAILS: Azar Android, US ===")
try:
    a = app('com.azarlive.android', lang='en', country='us')
    for k in ['title','installs','realInstalls','score','ratings','reviews','histogram',
              'price','free','offersIAP','inAppProductPrice','genre','developer',
              'lastUpdatedOn','version','adSupported','contentRating']:
        print(f"  {k}: {a.get(k)}")
except Exception as e:
    print("  FAILED:", e)
print()

print("=== 2. SEARCH: 'random video chat' (US) ===")
try:
    try:
        res = search('random video chat', lang='en', country='us', n_hits=6)
    except TypeError:
        res = search('random video chat', lang='en', country='us', count=6)
    for r in res:
        print(f"  - {r['title'][:40]:42} {r.get('installs','?'):10} {r.get('score')} star ({r.get('ratings','?')} ratings)")
except Exception as e:
    print("  FAILED:", e)
print()

print("=== 3. REVIEWS: Azar US newest (sample 5 of 15) ===")
try:
    rv, tok = reviews('com.azarlive.android', lang='en', country='us', sort=Sort.NEWEST, count=15)
    for r in rv[:5]:
        c = (r['content'] or '').replace(chr(10), ' ')[:100]
        print(f"  [{r['score']} star] {c}")
    print(f"  ... total pulled: {len(rv)}")
except Exception as e:
    rv = []
    print("  FAILED:", e)

with open('sample_azar.json', 'w', encoding='utf-8') as f:
    json.dump({'app': a if 'a' in dir() else {}, 'reviews': rv}, f, ensure_ascii=False, indent=1, default=str)
print()
print("saved -> sample_azar.json")
