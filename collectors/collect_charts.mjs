// Google Play top-charts collector (Node). Gentle defaults, resumable.
// Output: data/charts/charts_<date>.jsonl — skips (country|collection|category) combos already in today's file.
// Usage: node collectors/collect_charts.mjs [--countries=us,tr] [--categories=SOCIAL] [--collections=TOP_FREE] [--num=200] [--conc=1] [--slmin=800] [--slmax=1600]
import gplay from 'google-play-scraper';
import fs from 'node:fs';

const ARGS = Object.fromEntries(
  process.argv.slice(2).map(s => { const [k, v] = s.replace(/^--/, '').split('='); return [k, v ?? true]; })
);

const DEFAULT_COUNTRIES = ('us,ca,mx,br,ar,cl,co,pe,gt,do,gb,ie,fr,de,es,it,pt,nl,be,at,ch,se,no,dk,fi,pl,cz,ro,gr,hu,ua,tr,ru,kz,il,sa,ae,qa,kw,eg,ma,dz,tn,za,ng,ke,gh,in,pk,bd,lk,id,my,sg,th,vn,ph,kr,jp,tw,hk,au,nz').split(',');
const DEFAULT_CATEGORIES = ('APPLICATION,ART_AND_DESIGN,AUTO_AND_VEHICLES,BEAUTY,BOOKS_AND_REFERENCE,BUSINESS,COMICS,COMMUNICATION,DATING,EDUCATION,ENTERTAINMENT,EVENTS,FINANCE,FOOD_AND_DRINK,HEALTH_AND_FITNESS,HOUSE_AND_HOME,LIBRARIES_AND_DEMO,LIFESTYLE,MAPS_AND_NAVIGATION,MEDICAL,MUSIC_AND_AUDIO,NEWS_AND_MAGAZINES,PARENTING,PERSONALIZATION,PHOTOGRAPHY,PRODUCTIVITY,SHOPPING,SOCIAL,SPORTS,TOOLS,TRAVEL_AND_LOCAL,VIDEO_PLAYERS,WEATHER,GAME,FAMILY').split(',');

const COUNTRIES = (ARGS.countries || DEFAULT_COUNTRIES.join(',')).split(',');
const WANT_CATS = (ARGS.categories || DEFAULT_CATEGORIES.join(',')).split(',')
  .filter(k => gplay.category[k] !== undefined);
const WANT_COLLS = (ARGS.collections || 'TOP_FREE,TOP_PAID,GROSSING').split(',')
  .filter(k => gplay.collection[k] !== undefined);
const NUM = parseInt(ARGS.num || '200', 10);
const CONC = parseInt(ARGS.conc || '1', 10);
const SLMIN = parseInt(ARGS.slmin || '800', 10);
const SLMAX = parseInt(ARGS.slmax || '1600', 10);
const sleep = ms => new Promise(r => setTimeout(r, ms));

const today = new Date().toISOString().slice(0, 10);
fs.mkdirSync('data/charts', { recursive: true });
const outFile = `data/charts/charts_${today}.jsonl`;
const failsFile = `data/charts/fails_${today}.log`;
const out = fs.createWriteStream(outFile, { flags: 'a' });
const fails = fs.createWriteStream(failsFile, { flags: 'a' });

// Resume-skip: parse today's existing file, skip completed combos.
const done = new Set();
if (fs.existsSync(outFile)) {
  for (const line of fs.readFileSync(outFile, 'utf8').split('\n')) {
    if (!line.trim()) continue;
    try { const d = JSON.parse(line); done.add(`${d.country}|${d.collection}|${d.category}`); } catch { }
  }
}
console.log(`resume: ${done.size} combos already collected today`);

const TASKS = [];
for (const country of COUNTRIES) for (const coll of WANT_COLLS) for (const cat of WANT_CATS) {
  if (!done.has(`${country}|${coll}|${cat}`)) TASKS.push({ country, coll, cat });
}
console.log(`tasks: ${TASKS.length} remaining (of ${COUNTRIES.length * WANT_COLLS.length * WANT_CATS.length})`);

async function withRetry(fn, tries = 3) {
  for (let i = 1; i <= tries; i++) {
    try { return await fn(); } catch (e) { if (i === tries) throw e; await sleep(5000 * i * i); }
  }
}

let idx = 0, okCalls = 0, rows = 0, failCount = 0, consecFails = 0;
const failReasons = {};

async function worker(id) {
  while (true) {
    const i = idx++;
    if (i >= TASKS.length) return;
    const { country, coll, cat } = TASKS[i];
    try {
      const res = await withRetry(() => gplay.list({
        collection: gplay.collection[coll], category: gplay.category[cat],
        country, num: NUM, lang: 'en'
      }));
      res.forEach((x, j) => {
        out.write(JSON.stringify({
          snapshot_date: today, country, collection: coll, category: cat,
          position: j + 1, app_id: x.appId, title: x.title, score: x.score ?? null
        }) + '\n');
        rows++;
      });
      okCalls++; consecFails = 0;
      if (okCalls % 50 === 0)
        console.log(`progress: ${okCalls}/${TASKS.length} calls ok | ${rows} rows | ${failCount} fails`);
    } catch (e) {
      failCount++; consecFails++;
      const key = String(e.message || e).slice(0, 60);
      failReasons[key] = (failReasons[key] || 0) + 1;
      fails.write(`${country}/${coll}/${cat}: ${key}\n`);
      if (consecFails >= 5) {
        console.log(`worker ${id}: ${consecFails} consecutive fails, cooling down 180s`);
        await sleep(180000);
        consecFails = 0;
      }
    }
    await sleep(SLMIN + Math.random() * (SLMAX - SLMIN));
  }
}

await Promise.all(Array.from({ length: CONC }, (_, i) => worker(i)));
out.end();
fails.end();
console.log(JSON.stringify({
  file: outFile, remainingTasks: TASKS.length, okCalls, rows, failCount,
  topFailReasons: Object.entries(failReasons).sort((a, b) => b[1] - a[1]).slice(0, 5)
}, null, 1));
