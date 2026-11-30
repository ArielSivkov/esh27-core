// קַו בעולם (esh27-kav-agent). באישור אריאל, 30.11.2026: "כן, תגשים".
// קַו גר בבניין אמיתי באשדוד שאין לו מקור גובה. פעם בשעה הוא הולך לבניין אחר בלי מקור ופותח לו עבודת מדידה,
// ופעם ביום עושה ליקוט: בודק שהאתר שלו (kav.json) לא התיישן. "ילדיו" יורשים את חוט המשקולת, וכל אחד מתמחה במשהו.
// אפס טוקנים של Claude. אין שום נקודה שכותבת מבחוץ: רק המשימה המתוזמנת משנה מצב, ו-/state לקריאה בלבד.
// כיבוי: משתנה ENABLED שאינו "1", או מפתח off ב-KV. בלי כסף, בלי פריסה ובלי שינוי בכללים.

export const WALK_M_PER_TICK = 4700;          // ~4.7 km/h; קו ישר בקירוב (אין גרף רחובות בוורקר, כדי לשמור על CPU)
export const MAX_CHILDREN = 3;
export const CHILD_NAMES = [["משקולת", "גובה"], ["סרגל", "רחוב"], ["זווית", "צל"]];
export const LOG_CAP = 200, JOBS_CAP = 300;

export function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

export function initState(T, now) {
  const h = T.home;
  return { v: 1, born: now, ticks: 0, home: { i: h.i, x: h.x, y: h.y, f: h.f },
    kav: { x: h.x, y: h.y, target: null, walked_m: 0 }, children: [], open_jobs: [], visited: [h.i],
    log: [{ t: now, who: "קַו", msg: `נכנסתי לבית: בניין #${h.i} (גובה משוער ${h.f} קומות, אין מקור). זה הבניין הראשון שצריך מדידה.` }],
    contradictions: [] };
}

function pickTarget(st, T, x, y, r, quarter) {
  const taken = new Set([...st.visited, ...st.open_jobs.map(j => j.b)]);
  let best = null, bd = Infinity;
  for (const [i, tx, ty, f] of T.t) {
    if (taken.has(i)) continue;
    if (quarter != null && ((tx > 3400) ? 1 : 0) + ((ty > 3400) ? 2 : 0) !== quarter) continue;
    const d = (tx - x) ** 2 + (ty - y) ** 2 + r() * 1e4;   // קצת אקראיות, שלא ילכו תמיד באותו מסלול
    if (d < bd) { bd = d; best = { i, x: tx, y: ty, f }; }
  }
  return best;
}

function step(st, T, w, name, spec, now, r, quarter) {
  if (!w.target) w.target = pickTarget(st, T, w.x, w.y, r, quarter);
  if (!w.target) return;
  const dx = w.target.x - w.x, dy = w.target.y - w.y, d = Math.hypot(dx, dy);
  if (d > WALK_M_PER_TICK) { w.x += dx / d * WALK_M_PER_TICK; w.y += dy / d * WALK_M_PER_TICK; w.walked_m = (w.walked_m || 0) + WALK_M_PER_TICK; return; }
  w.x = w.target.x; w.y = w.target.y; w.walked_m = (w.walked_m || 0) + d;
  const t = w.target; w.target = null;
  st.visited.push(t.i); if (st.visited.length > 5000) st.visited.shift();
  st.open_jobs.push({ b: t.i, x: t.x, y: t.y, est_floors: t.f, need: "2 מדידות עצמאיות (חוזה 0.2)", by: name, spec, t: now });
  if (st.open_jobs.length > JOBS_CAP) st.open_jobs.shift();
  log(st, now, name, `הגעתי לבניין #${t.i}. הגובה שלו משוער (${t.f} קומות) ואין לו מקור, ופתחתי עבודת מדידה${spec ? ` (${spec})` : ""}.`);
}

export function log(st, now, who, msg) { st.log.push({ t: now, who, msg }); if (st.log.length > LOG_CAP) st.log.splice(0, st.log.length - LOG_CAP); }

export function tick(st, T, now) {
  st.ticks++;
  const r = rng(st.ticks * 2654435761 + 27);
  step(st, T, st.kav, "קַו", null, now, r, null);
  st.children.forEach((c, k) => step(st, T, c, c.name, c.spec, now, r, k + 1));
  // "לידה": פעם ביום, אם נפתחו מספיק עבודות. ילד יורש את הכללים ומתמחה ברבע אחד של העיר
  if (st.ticks % 24 === 0 && st.children.length < MAX_CHILDREN && st.open_jobs.length >= 10 * (st.children.length + 1)) {
    const [name, spec] = CHILD_NAMES[st.children.length];
    st.children.push({ id: `kav-${st.children.length + 1}`, name, spec, x: st.home.x, y: st.home.y, target: null, walked_m: 0, born: now });
    log(st, now, "קַו", `נולד ${name}. הוא יורש את חוט המשקולת והכללים, ומתמחה ב${spec}.`);
  }
  return st;
}

export function likut(st, kav, now) {
  // ליקוט בתוך העולם: האתר של קַו לא אמור להתיישן יותר מ-36 שעות
  if (!kav || !kav.updated) { st.contradictions.push({ t: now, msg: "kav.json לא נקרא" }); return; }
  const age_h = (Date.parse(now) - Date.parse(kav.updated)) / 3.6e6;
  if (age_h > 36) { st.contradictions.push({ t: now, msg: `kav.json לא התעדכן ${Math.round(age_h)} שעות (updated ${kav.updated})` }); }
  if (st.contradictions.length > 50) st.contradictions.splice(0, st.contradictions.length - 50);
  log(st, now, "קַו", `ליקוט: kav.json בגרסה ${kav.version ?? "?"}, התעדכן לפני ${Math.round(age_h)} שעות${age_h > 36 ? ". זו סתירה, ורשמתי אותה" : ""}.`);
}

const TARGETS_URL = "https://raw.githubusercontent.com/ArielSivkov/esh27-core/__COMMIT__/lab/world/kav_agent/targets.json";
const CORS = { "access-control-allow-origin": "*", "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=60" };

export default {
  async scheduled(ev, env, ctx) {
    try { if (env.ENABLED !== "1" || (await env.KAV.get("off"))) return; }
    catch (e) { return; }   // מכסת ה-KV היומית של החשבון נגמרה: מדלגים על השעה הזו בלי לקרוס
    const T = await (await fetch(TARGETS_URL, { cf: { cacheTtl: 86400, cacheEverything: true } })).json();
    const now = new Date(ev.scheduledTime || Date.now()).toISOString();
    let raw; try { raw = await env.KAV.get("state"); } catch (e) { return; }   // בלי קריאה לא כותבים, כדי לא לדרוס את המצב
    let st = JSON.parse(raw || "null") || initState(T, now);
    tick(st, T, now);
    if (st.ticks % 24 === 1) { try { likut(st, await (await fetch("https://kav.esh27.com/kav.json")).json(), now); } catch (e) { likut(st, null, now); } }
    try { await env.KAV.put("state", JSON.stringify(st)); } catch (e) { /* מכסה: השעה הזו לא נשמרת */ }
  },
  async fetch(req, env) {
    const u = new URL(req.url);
    if (req.method !== "GET") return new Response("read only", { status: 405 });
    if (u.pathname === "/state") {
      let s; try { s = await env.KAV.get("state"); }
      catch (e) { return new Response(JSON.stringify({ ok: false, msg: "האחסון לא זמין כרגע (מכסה יומית). קַו ימשיך כשהמכסה תתחדש." }), { headers: CORS }); }
      if (!s) return new Response(JSON.stringify({ ok: false, msg: "עוד לא עברה שעה ראשונה" }), { headers: CORS });
      const st = JSON.parse(s); delete st.visited;
      return new Response(JSON.stringify({ ok: true, enabled: env.ENABLED === "1", ...st, log: st.log.slice(-40) }), { headers: CORS });
    }
    return new Response("קַו בעולם. /state לקריאה. ראו esh27-core/lab/world/kav_agent.", { headers: { "content-type": "text/plain; charset=utf-8" } });
  },
};
