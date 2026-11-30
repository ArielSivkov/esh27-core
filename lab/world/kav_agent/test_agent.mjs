import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import W, { initState, tick, likut, MAX_CHILDREN } from './worker.js';
const T = JSON.parse(readFileSync(new URL('./targets.json', import.meta.url)));
let t0 = Date.parse('2026-11-30T03:17:00Z'), st = initState(T, new Date(t0).toISOString());
for (let h = 1; h <= 24 * 14; h++) { tick(st, T, new Date(t0 + h * 3.6e6).toISOString()); st = JSON.parse(JSON.stringify(st)); }
assert.equal(st.ticks, 336);
assert.ok(st.open_jobs.length > 20, 'Kav opens measurement jobs');
assert.ok(st.children.length >= 1 && st.children.length <= MAX_CHILDREN);
const ids = st.open_jobs.map(j => j.b); assert.equal(new Set(ids).size, ids.length, 'no building opened twice');
const R = new Set(T.t.map(r => r[0])); assert.ok(ids.every(i => R.has(i)), 'jobs only on buildings without a height source');
assert.ok(st.log.length <= 200 && JSON.stringify(st).length < 120000, 'state stays small for KV');
likut(st, { updated: '2026-11-22T14:53:33', version: 18 }, '2026-11-30T04:17:00Z');
assert.ok(st.contradictions.at(-1).msg.includes('לא התעדכן'));
// read-only: no write endpoints
const env = { KAV: { get: async () => JSON.stringify(st) }, ENABLED: '1' };
assert.equal((await W.fetch(new Request('https://x/state', { method: 'POST' }), env)).status, 405);
const s = await (await W.fetch(new Request('https://x/state'), env)).json();
assert.ok(s.ok && !('visited' in s));
// kill switch
let wrote = false; await W.scheduled({}, { ENABLED: '0', KAV: { get: async () => null, put: async () => { wrote = true; } } });
assert.equal(wrote, false);
console.log('ok', { jobs: st.open_jobs.length, children: st.children.map(c => c.name), last: st.log.at(-1).msg });
