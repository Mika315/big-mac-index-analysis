"""World Big Mac ranking - where does a country rank by the price of a Big Mac in US dollars?

Two parts, each in its own tab:
  * Leaderboard  - pick a country and a year: its flag slides to its place, a big scoreboard shows the rank
                   (#1 = most expensive), medals for the top 3, and a small line of its rank over the years.
  * Higher or Lower - a guessing game: two flags, which Big Mac costs more in dollars? Score, streak and best score.

Reads data/processed/bigmac_clean.csv, writes world_ranking.html next to this file.
Flags: flags.py (flag-icons, MIT licence).
"""
import json
from pathlib import Path

import pandas as pd

from flags import FLAGS
from viz_common import VIZ_CSS, VIZ_JS

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "data" / "processed" / "bigmac_clean.csv"
OUTPUT = HERE / "world_ranking.html"
MIN_COUNTRIES = 25          # only years with at least this many countries
DEFAULT_COUNTRY = "Israel"

df = pd.read_csv(SOURCE, parse_dates=["date"]).dropna(subset=["dollar_price"])
# one price per country and year: the last reading of the year
last = (df.sort_values("date").groupby(["iso_a3", "year"], as_index=False).last())
counts = last.groupby("year")["iso_a3"].nunique()
years = sorted(int(y) for y in counts[counts >= MIN_COUNTRIES].index)
last = last[last["year"].isin(years)]

prices = {int(y): {r.iso_a3: round(float(r.dollar_price), 2) for r in g.itertuples()} for y, g in last.groupby("year")}
info = (last.sort_values("date").groupby("iso_a3").last()[["name", "region"]])
countries = {iso: {"name": r["name"], "region": r["region"]} for iso, r in info.iterrows()}
flags = {iso: FLAGS[iso] for iso in countries if iso in FLAGS}
default_iso = next((i for i, c in countries.items() if c["name"] == DEFAULT_COUNTRY), next(iter(countries)))

html = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>World Big Mac ranking</title>
<style>
__VIZ_CSS__
button{font:inherit;cursor:pointer}
select{font:inherit;padding:6px 8px;border:1px solid #cbd4df;border-radius:6px;background:#fff}
input[type=range]{flex:1 1 200px;min-width:140px;accent-color:#2E7D32}
.flag{display:inline-block;width:30px;height:22px;border-radius:3px;overflow:hidden;box-shadow:0 0 0 1px rgba(0,0,0,.12);vertical-align:middle;flex:none}
.flag svg{width:100%;height:100%;display:block}
/* scoreboard */
.board{display:grid;grid-template-columns:minmax(280px,380px) 1fr;gap:18px;align-items:start}
.score{position:sticky;top:8px;background:linear-gradient(160deg,#1B5E20,#2E7D32);color:#fff;border-radius:16px;padding:18px 20px;
  box-shadow:0 10px 24px rgba(27,94,32,.25);text-align:center}
.score .bigflag{width:150px;height:112px;margin:4px auto 10px;border-radius:8px;overflow:hidden;box-shadow:0 6px 18px rgba(0,0,0,.3);
  animation:pop .5s ease}
.score .bigflag svg{width:100%;height:100%;display:block}
.score .nm{font-size:25px;font-weight:bold}
.score .rank{font-family:"Courier New",monospace;font-size:64px;font-weight:900;line-height:1;margin:8px 0 2px;color:#FFC72C;
  text-shadow:0 3px 0 rgba(0,0,0,.25)}
.score .of{font-size:19px;opacity:.9}
.score .price{font-size:25px;margin-top:8px}
.score .medal{font-size:40px;height:44px}
.score .say{font-size:16px;opacity:.9;margin-top:8px;line-height:1.5}
.score svg.spark{display:block;margin:10px auto 0;background:rgba(255,255,255,.08);border-radius:8px}
.score .sparklbl{font-size:14px;opacity:.8;margin-top:3px}
@keyframes pop{0%{transform:scale(.6) rotate(-6deg);opacity:0}70%{transform:scale(1.06) rotate(1deg)}100%{transform:none;opacity:1}}
.list{max-height:640px;overflow:auto;border:1px solid #edf0f3;border-radius:10px;scroll-behavior:smooth}
.row{display:grid;grid-template-columns:52px 34px minmax(110px,180px) 1fr 70px;gap:10px;align-items:center;padding:6px 12px;border-bottom:1px solid #f1f3f5;
  cursor:pointer;transition:background .2s}
.row:hover{background:#f6faf6}
.row .rk{font-family:"Courier New",monospace;font-weight:900;font-size:20px;color:#596779;text-align:right}
.row .bar{height:12px;border-radius:6px;background:#C8E6C9;position:relative;overflow:hidden}
.row .bar i{position:absolute;inset:0 auto 0 0;background:#66BB6A;border-radius:6px;transition:width .6s ease}
.row .pr{text-align:right;font-weight:bold}
.row.me{background:#FFF8E1;box-shadow:inset 4px 0 0 #FFC72C;animation:glow 1.2s ease 2}
.row.me .rk{color:#B8860B}
.row.me .bar i{background:#FFC72C}
@keyframes glow{50%{background:#FFECB3}}
.row.us .nm::after{content:"  · reference";color:#9aa5b1;font-size:14px}
/* game */
.game{text-align:center}
.q{font-size:22px;margin:6px 0 14px}
.cards{display:grid;grid-template-columns:1fr auto 1fr;gap:16px;align-items:center;max-width:860px;margin:0 auto}
.gc{border:3px solid #dce2e8;border-radius:18px;padding:16px;background:#fff;transition:transform .15s,border-color .2s,box-shadow .2s;cursor:pointer}
.gc:hover{transform:translateY(-4px);box-shadow:0 10px 24px rgba(36,52,72,.12);border-color:#66BB6A}
.gc .gf{width:100%;max-width:220px;aspect-ratio:4/3;margin:0 auto 10px;border-radius:10px;overflow:hidden;box-shadow:0 4px 14px rgba(0,0,0,.18)}
.gc .gf svg{width:100%;height:100%;display:block}
.gc .gn{font-size:25px;font-weight:bold}
.gc .gp{font-family:"Courier New",monospace;font-size:34px;font-weight:900;height:40px;margin-top:6px;color:#1B5E20}
.gc.right{border-color:#2E7D32;box-shadow:0 0 0 6px rgba(46,125,50,.15)}
.gc.wrong{border-color:#DA291C;animation:shake .4s}
.gc.done{cursor:default;transform:none}
@keyframes shake{25%{transform:translateX(-8px)}75%{transform:translateX(8px)}}
.vs{font-weight:900;font-size:30px;color:#DA291C}
.hud{display:flex;justify-content:center;gap:12px;margin:16px 0 4px;flex-wrap:wrap}
.hud div{background:#f5f7fa;border-radius:12px;padding:8px 16px;min-width:110px}
.hud b{display:block;font-family:"Courier New",monospace;font-size:32px;color:#1B5E20}
.hud span{font-size:15px;color:#596779}
#msg{min-height:28px;font-size:21px;font-weight:bold;margin:10px 0}
#next{background:#1B5E20;color:#fff;border:0;border-radius:10px;padding:10px 22px;font-size:20px}
#next[hidden]{display:none}
@media(max-width:760px){.board{grid-template-columns:1fr}.score{position:static}.cards{grid-template-columns:1fr}.vs{display:none}}
</style></head><body><main>
<article class="vz-card">
<header class="vz-head"><div class="txt">
 <h1 class="vz-title">World Big Mac ranking</h1>
 <p class="vz-sub">Where does a country rank by the price of a Big Mac in US dollars? #1 is the most expensive.</p></div>
 <div class="vz-tabs" role="tablist"><button data-tab="board" class="on" type="button">&#127942; Leaderboard</button><button data-tab="game" type="button">&#127918; Higher or Lower</button></div>
</header>

<section data-pane="board">
 <div class="vz-controls">
  <label>Your country <select id="country" aria-label="Your country"></select></label>
  <span class="sep"></span>
  <span>Year</span><input type="range" id="year" aria-label="Year"><b id="yearLbl"></b>
 </div>
 <div class="board">
  <div class="score" aria-live="polite">
   <div class="medal" id="medal"></div>
   <div class="bigflag" id="bigflag"></div>
   <div class="nm" id="nm"></div>
   <div class="rank" id="rank"></div>
   <div class="of" id="of"></div>
   <div class="price" id="price"></div>
   <div class="say" id="say"></div>
   <svg class="spark" id="spark" width="300" height="80" role="img" aria-label="Rank over the years"></svg>
   <div class="sparklbl">Rank over the years (higher = more expensive)</div>
  </div>
  <div class="list" id="list" role="list"></div>
 </div>
</section>

<section data-pane="game" hidden class="game">
 <div class="vz-controls" style="justify-content:center">
  <label>Year <select id="gYear"><option value="random">Random year</option></select></label>
 </div>
 <p class="q" id="q">Which Big Mac costs more in US dollars?</p>
 <div class="cards">
  <div class="gc" id="gA" tabindex="0" role="button"><div class="gf"></div><div class="gn"></div><div class="gp"></div></div>
  <div class="vs">VS</div>
  <div class="gc" id="gB" tabindex="0" role="button"><div class="gf"></div><div class="gn"></div><div class="gp"></div></div>
 </div>
 <div id="msg" aria-live="polite"></div>
 <button id="next" type="button" hidden>Next round &rarr;</button>
 <div class="hud"><div><b id="sc">0</b><span>Score</span></div><div><b id="st">0</b><span>Streak</span></div><div><b id="best">0</b><span>Best streak</span></div></div>
</section>

<footer class="vz-foot"><div class="txt">
 <p class="vz-missing" id="missing"></p>
 <p><b>Data source:</b> The Economist Big Mac Index (price of a Big Mac converted to US dollars at market exchange rates, last
 measurement of each year). Flags: flag-icons (MIT licence).</p></div>
 <button class="vz-dl" id="dl" type="button">&#11015; Download CSV</button>
</footer>
</article>
</main>
<script>
__VIZ_JS__
const PRICES=__PRICES__, C=__COUNTRIES__, FLAGS=__FLAGS__, YEARS=__YEARS__;
const $=id=>document.getElementById(id);
const flag=iso=>FLAGS[iso]||'';
let year=YEARS[YEARS.length-1], me='__DEFAULT__';

// ---------- leaderboard
const sel=$('country');
Object.keys(C).sort((a,b)=>C[a].name.localeCompare(C[b].name)).forEach(i=>sel.add(new Option(C[i].name,i)));
sel.value=me;
const slider=$('year');slider.min=0;slider.max=YEARS.length-1;slider.value=YEARS.length-1;
const ranked=y=>Object.entries(PRICES[y]).sort((a,b)=>b[1]-a[1]).map(([iso,p],i)=>({iso,p,r:i+1}));
function countUp(el,to,pre){const from=+el.dataset.v||to+10,t0=performance.now();el.dataset.v=to;
  (function f(t){const k=Math.min(1,(t-t0)/600),v=Math.round(from+(to-from)*(1-Math.pow(1-k,3)));el.textContent=pre+v;if(k<1)requestAnimationFrame(f)})(t0)}
function spark(){
  const pts=YEARS.map(y=>{const r=ranked(y),f=r.find(o=>o.iso===me);return f?{y,r:f.r,n:r.length}:null}).filter(Boolean);
  const W=300,H=80,P=8,svg=$('spark');if(pts.length<2){svg.innerHTML='';return}
  const X=y=>P+(y-YEARS[0])/(YEARS[YEARS.length-1]-YEARS[0])*(W-2*P), Y=o=>P+(o.r-1)/(Math.max(...pts.map(p=>p.n))-1)*(H-2*P);
  svg.innerHTML='<polyline fill="none" stroke="#FFC72C" stroke-width="2.5" points="'+pts.map(o=>X(o.y)+','+Y(o)).join(' ')+'"/>'+
    pts.filter(o=>o.y===year).map(o=>'<circle cx="'+X(o.y)+'" cy="'+Y(o)+'" r="5" fill="#fff" stroke="#FFC72C" stroke-width="2"/>').join('')+
    '<text x="'+P+'" y="'+(H-2)+'" fill="#fff" opacity=".7" font-size="10">'+pts[0].y+'</text>'+
    '<text x="'+(W-P)+'" y="'+(H-2)+'" fill="#fff" opacity=".7" font-size="10" text-anchor="end">'+pts[pts.length-1].y+'</text>';
}
function drawBoard(){
  $('yearLbl').textContent=year;
  const r=ranked(year), max=r[0].p, mine=r.find(o=>o.iso===me);
  $('list').innerHTML=r.map(o=>'<div class="row'+(o.iso===me?' me':'')+(o.iso==='USA'?' us':'')+'" role="listitem" data-iso="'+o.iso+'">'+
    '<span class="rk">'+(o.r<=3?['🥇','🥈','🥉'][o.r-1]:'#'+o.r)+'</span><span class="flag">'+flag(o.iso)+'</span>'+
    '<span class="nm">'+C[o.iso].name+'</span><span class="bar"><i style="width:'+(o.p/max*100).toFixed(1)+'%"></i></span>'+
    '<span class="pr">$'+o.p.toFixed(2)+'</span></div>').join('');
  $('list').querySelectorAll('.row').forEach(el=>el.onclick=()=>{me=el.dataset.iso;sel.value=me;drawBoard()});
  $('bigflag').innerHTML=flag(me); $('bigflag').style.animation='none'; void $('bigflag').offsetWidth; $('bigflag').style.animation='';
  $('nm').textContent=C[me].name;
  if(mine){
    countUp($('rank'),mine.r,'#'); $('of').textContent='of '+r.length+' countries in '+year;
    $('price').textContent='$'+mine.p.toFixed(2)+' per Big Mac';
    $('medal').textContent=mine.r<=3?['🥇','🥈','🥉'][mine.r-1]:'';
    const cheaper=r.length-mine.r, dearer=mine.r-1;
    $('say').textContent=mine.r===1?'The most expensive Big Mac in the world!':mine.r===r.length?'The cheapest Big Mac in the world!':
      'More expensive than '+cheaper+' countries, cheaper than '+dearer+'.';
    const row=$('list').querySelector('.row.me'), L=$('list'); if(row) L.scrollTop=row.offsetTop-L.clientHeight/2+row.clientHeight/2;   // scroll only the list, not the page
  } else {
    $('rank').textContent='–';$('rank').dataset.v='';$('of').textContent='No Big Mac price in '+year;$('price').textContent='';$('medal').textContent='';$('say').textContent='';
  }
  spark();
  const miss=Object.keys(C).filter(i=>PRICES[year][i]==null).map(i=>C[i].name).sort();
  $('missing').textContent=miss.length?'No Big Mac price in '+year+' for: '+miss.join(', ')+'.':'';
}
sel.onchange=()=>{me=sel.value;drawBoard()};
slider.oninput=()=>{year=YEARS[+slider.value];drawBoard()};
$('dl').onclick=()=>vzDownload('big_mac_world_ranking.csv',
  [{key:'year',label:'Year'},{key:'rank',label:'Rank (1 = most expensive)'},{key:'country',label:'Country'},{key:'price',label:'Big Mac price (US$)'}],
  YEARS.flatMap(y=>ranked(y).map(o=>({year:y,rank:o.r,country:C[o.iso].name,price:o.p}))));

// ---------- Higher or Lower
const gy=$('gYear'); [...YEARS].reverse().forEach(y=>gy.add(new Option(y,y)));
let score=0,streak=0,best=0,round=null;
try{best=+localStorage.getItem('bigmac_best')||0}catch(e){}
$('best').textContent=best;
function newRound(){
  const y=gy.value==='random'?YEARS[Math.floor(Math.random()*YEARS.length)]:+gy.value, isos=Object.keys(PRICES[y]);
  let a,b; do{a=isos[Math.floor(Math.random()*isos.length)];b=isos[Math.floor(Math.random()*isos.length)]}
  while(a===b||Math.abs(PRICES[y][a]-PRICES[y][b])/Math.max(PRICES[y][a],PRICES[y][b])<0.03);
  round={y,a,b,done:false};
  $('q').innerHTML='Which Big Mac costs more in US dollars in <b>'+y+'</b>?';
  for(const [id,iso] of [['gA',a],['gB',b]]){const c=$(id);c.className='gc';c.querySelector('.gf').innerHTML=flag(iso);
    c.querySelector('.gn').textContent=C[iso].name;c.querySelector('.gp').textContent='?'}
  $('msg').textContent='';$('next').hidden=true;
}
function guess(pick){
  if(!round||round.done)return; round.done=true;
  const {y,a,b}=round, win=PRICES[y][a]>PRICES[y][b]?'gA':'gB', ok=pick===win;
  for(const [id,iso] of [['gA',a],['gB',b]]){const c=$(id),p=c.querySelector('.gp');c.classList.add('done');
    const to=PRICES[y][iso],t0=performance.now();(function f(t){const k=Math.min(1,(t-t0)/700);p.textContent='$'+(to*k).toFixed(2);if(k<1)requestAnimationFrame(f)})(t0)}
  $(win).classList.add('right'); if(!ok)$(pick).classList.add('wrong');
  if(ok){score++;streak++;if(streak>best){best=streak;try{localStorage.setItem('bigmac_best',best)}catch(e){}}}else streak=0;
  $('sc').textContent=score;$('st').textContent=streak;$('best').textContent=best;
  $('msg').textContent=ok?(streak>=3?'🔥 '+streak+' in a row!':'✅ Correct!'):'❌ Not this time';
  $('next').hidden=false;$('next').focus();
}
['gA','gB'].forEach(id=>{$(id).onclick=()=>guess(id);$(id).onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();guess(id)}}});
$('next').onclick=newRound; gy.onchange=newRound;

vzTabs(t=>{if(t==='game'&&!round)newRound()});
drawBoard();
</script></body></html>"""

html = (html.replace("__VIZ_CSS__", VIZ_CSS).replace("__VIZ_JS__", VIZ_JS)
            .replace("__PRICES__", json.dumps(prices)).replace("__COUNTRIES__", json.dumps(countries))
            .replace("__FLAGS__", json.dumps(flags)).replace("__YEARS__", json.dumps(years))
            .replace("__DEFAULT__", default_iso))
OUTPUT.write_text(html, encoding="utf-8")
print(f"Created {OUTPUT.name}: {len(countries)} countries, years {years[0]}-{years[-1]}")
