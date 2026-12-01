import json, base64, sys, html
L=sys.argv[1]; out=sys.argv[2]
lab=json.load(open(L+"/lab.json")); e2e=json.load(open(L+"/e2e.json"))
def au(name): return "data:audio/mpeg;base64,"+base64.b64encode(open(f"{L}/{name}.mp3","rb").read()).decode()
def player(name): return f'<audio controls preload="none" src="{au(name)}"></audio>'
def card(v):
    n=v["voice"]
    return f'''<li class="voice" data-v="{n}"><div class="vhead"><span class="vname">{n}</span><span class="vmeta">נוצר ב-{v["gen_s"]} שנ׳</span></div>{player("voice_"+n)}
<div class="rate" role="group" aria-label="דירוג {n}"><button type="button" data-r="כן">כן</button><button type="button" data-r="בערך">בערך</button><button type="button" data-r="לא">לא</button></div></li>'''
men="".join(card(v) for v in lab["voices"] if v["gender"]=="m"); women="".join(card(v) for v in lab["voices"] if v["gender"]=="f")
fill="".join(f'<li class="row"><p class="say">«{html.escape(t)}»</p>{player("filler_"+k)}</li>' for k,t in lab["fillers"].items())
rounds="".join(f'<li class="row"><p class="q">שאלה: {html.escape(r["q"])}</p><p class="say">«{html.escape(r["answer"])}»</p>{player("e2e_%d"%i)}<p class="times">אוזניים {r["stt"]} · מוח {r["llm"]} · פה {r["tts"]} · <b>סה״כ {r["total"]} שנ׳</b></p></li>' for i,r in enumerate(e2e,1))
page=f'''<title>מעבדת הקולות של אליעזר</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700&family=Secular+One&display=swap">
<style>
/* Layout: one narrow RTL column for a phone; each section is a list of playable rows, rating buttons under each voice. */
:root{{--bg:#f3f6f5;--surface:#ffffff;--ink:#12292b;--muted:#5a6e70;--line:#d5dfde;--accent:#0f6b70;--accent-ink:#ffffff;--warm:#b4541a;
--display:"Secular One","Heebo","Arial Hebrew",Arial,sans-serif;--body:"Heebo","Arial Hebrew",Arial,sans-serif}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#0e1b1c;--surface:#16282a;--ink:#e6efee;--muted:#9bb0b1;--line:#28403f;--accent:#5fc3c0;--accent-ink:#06201f;--warm:#f0a36a;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#0e1b1c;--surface:#16282a;--ink:#e6efee;--muted:#9bb0b1;--line:#28403f;--accent:#5fc3c0;--accent-ink:#06201f;--warm:#f0a36a;color-scheme:dark}}
body{{background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.55;direction:rtl;padding-block:20px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:560px;margin-inline:auto;display:flex;flex-direction:column;gap:28px}}
h1{{font-family:var(--display);font-weight:400;font-size:1.9rem;line-height:1.2;margin:0;text-wrap:balance}}
h2{{font-family:var(--display);font-weight:400;font-size:1.25rem;margin:0}}
p{{margin:0}} .lead{{color:var(--muted)}} .sentence{{border-inline-start:3px solid var(--warm);padding-inline-start:12px;font-weight:500}}
section{{display:flex;flex-direction:column;gap:12px}}
ul{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}}
.voice,.row{{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:8px;min-width:0}}
.vhead{{display:flex;justify-content:space-between;align-items:baseline;gap:8px}}
.vname{{font-weight:700;font-size:1.05rem;direction:ltr}} .vmeta,.times,.q,.note{{color:var(--muted);font-size:.85rem;font-variant-numeric:tabular-nums}}
audio{{width:100%;height:40px}}
.rate{{display:flex;gap:8px}} .rate button{{flex:1;font:inherit;font-weight:500;padding:8px 0;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}}
.rate button[aria-pressed="true"]{{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}}
button:focus-visible{{outline:2px solid var(--warm);outline-offset:2px}}
#copy{{font:inherit;font-weight:700;padding:12px;border-radius:10px;border:0;background:var(--accent);color:var(--accent-ink);cursor:pointer}}
#picks{{width:100%;box-sizing:border-box;min-height:64px;font:inherit;font-size:.9rem;padding:10px;border-radius:8px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}}
</style>
<main>
<header><h1>מעבדת הקולות של אליעזר</h1><p class="lead">15 קולות אומרים אותו משפט. תקשיב, ותסמן לכל קול: היית מוכן לקבל שיחה בקול הזה?</p></header>
<p class="sentence">«{html.escape(lab["sentence"])}»</p>
<section><h2>קולות גבר</h2><ul>{men}</ul></section>
<section><h2>קולות אישה</h2><ul>{women}</ul></section>
<section><h2>מהירות דיבור</h2><p class="note">אותו משפט בקול daniel, לאט ומהר.</p><ul><li class="row"><p class="say">לאט (0.85)</p>{player("speed_daniel_0.85")}</li><li class="row"><p class="say">מהר (1.15)</p>{player("speed_daniel_1.15")}</li></ul></section>
<section><h2>משפטי «רגע, אני בודק»</h2><p class="note">אלה מוקלטים מראש, ולכן נשמעים מיד בזמן שהמוח בודק.</p><ul>{fill}</ul></section>
<section><h2>סיבוב מלא: שאלה, מוח, תשובה</h2><p class="note">נתוני בדיקה מומצאים. הזמנים נמדדו על 4 ליבות בלי כרטיס גרפי, ריצה אחת.</p><ul>{rounds}</ul></section>
<section><h2>הבחירות שלך</h2><p class="note">הסימונים נשמרים רק בטלפון הזה. העתק והדבק לי אותם בצ׳אט.</p><textarea id="picks" readonly aria-label="הבחירות שלך"></textarea><button type="button" id="copy">העתק את הבחירות</button></section>
<p class="note">הקולות הם קולות הדוגמה של BlueV3 (דוברי LibriTTS-R, רישיון CC BY 4.0). הקול שלך יתווסף אחרי שתקליט 10 שניות.</p>
</main>
<script>
const KEY="eliezer-voice-picks";let picks={{}};try{{picks=JSON.parse(localStorage.getItem(KEY)||"{{}}")}}catch(e){{}}
const box=document.getElementById("picks");
function render(){{document.querySelectorAll(".voice").forEach(li=>{{li.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(picks[li.dataset.v]===b.dataset.r)))}});
const t=Object.entries(picks).map(([v,r])=>v+": "+r).join(" · ");box.value=t||"עוד לא סימנת קולות.";}}
document.querySelectorAll(".rate button").forEach(b=>b.addEventListener("click",()=>{{const v=b.closest(".voice").dataset.v;if(picks[v]===b.dataset.r)delete picks[v];else picks[v]=b.dataset.r;try{{localStorage.setItem(KEY,JSON.stringify(picks))}}catch(e){{}}render();}}));
document.getElementById("copy").addEventListener("click",e=>{{const done=()=>{{e.target.textContent="הועתק";setTimeout(()=>e.target.textContent="העתק את הבחירות",1500)}};
navigator.clipboard.writeText(box.value).then(done).catch(()=>{{box.focus();box.select()}});}});
document.addEventListener("play",ev=>{{document.querySelectorAll("audio").forEach(a=>{{if(a!==ev.target)a.pause()}})}},true);
render();
</script>'''
open(out,"w").write(page); print(len(page)//1024,"KB")
