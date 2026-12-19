"""
Task 1 - Work time to afford one Big Mac (interactive).

* Bar chart: minutes of work at the average wage needed for one Big Mac, burger at the end of each bar.
* Choose countries from a popup menu grouped by region (search / select all / clear),
  year slider + Play to run through the years.
* "How many Big Macs can my work buy?" - enter the minutes you worked, pick a country,
  and see how many burgers that work time buys there (and in the other selected countries).

Reads bigmac_clean.csv (same folder), writes 1_work_time_cost.html next to it.
"""
import base64
import json
import webbrowser
from pathlib import Path

import pandas as pd
from plotly.offline import get_plotlyjs

from country_picker import PICKER_CSS, PICKER_JS
from viz_common import VIZ_CSS, VIZ_JS

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "data" / "processed" / "bigmac_clean.csv"
OUTPUT = HERE / "1_work_time_cost.html"
MIN_COUNTRIES_PER_YEAR = 5
DEFAULT_YEAR = 2020
DEFAULT_COUNTRIES = ["Denmark", "Ireland", "Qatar", "Germany", "Lithuania", "Latvia",
                     "Chile", "Mexico", "China", "Jordan", "Vietnam", "Pakistan"]

# ---------------------------------------------------------------- data
df = pd.read_csv(SOURCE, parse_dates=["date"])

# South Africa 2016-2017: wrong hourly wage in the source (ILO) -> missing
bad_sa = (df["name"] == "South Africa") & df["date"].between("2016-01-01", "2017-07-01")
df.loc[bad_sa, ["hourly_wage", "minutes_work_avg_wage"]] = pd.NA

# one reading per country per year (last of the year) - dates are not aligned across countries
panel = (df.sort_values("date")
           .groupby(["iso_a3", "year"], as_index=False)
           .last()
           .dropna(subset=["minutes_work_avg_wage"]))

counts = panel.groupby("year")["name"].nunique()
years = sorted(int(y) for y in counts[counts >= MIN_COUNTRIES_PER_YEAR].index)
panel = panel[panel["year"].isin(years)]

data = {int(y): {r["name"]: round(float(r["minutes_work_avg_wage"]), 2) for _, r in g.iterrows()}
        for y, g in panel.groupby("year")}
countries = sorted(panel["name"].unique())
region_of = panel.groupby("name")["region"].last().to_dict()
country_list = [{"name": c, "region": str(region_of.get(c, "Other"))} for c in countries]
defaults = [c for c in DEFAULT_COUNTRIES if c in countries] or countries[:10]
# Big Mac countries that never have wage data, so they never appear in this chart
never = sorted(set(df["name"].dropna()) - set(countries))
default_year = DEFAULT_YEAR if DEFAULT_YEAR in years else years[-1]

# ---------------------------------------------------------------- burger icon (vector)
BURGER_SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 56'>
<g stroke='#3b2414' stroke-width='2' stroke-linejoin='round'>
<path d='M6 24 C6 6 58 6 58 24 Z' fill='#E8B165'/>
<path d='M4 27 Q10 23 16 27 T28 27 T40 27 T52 27 T60 27 L60 31 L4 31 Z' fill='#6FAE4A'/>
<rect x='5' y='30' width='54' height='5' rx='2' fill='#D94B37'/>
<rect x='4' y='34' width='56' height='9' rx='4' fill='#6B3A1F'/>
<path d='M7 43 H57 Q57 52 48 52 H16 Q7 52 7 43 Z' fill='#D89A54'/>
</g>
<g fill='#FFF6DA'>
<ellipse cx='20' cy='16' rx='1.8' ry='1.1'/><ellipse cx='30' cy='12' rx='1.8' ry='1.1'/>
<ellipse cx='40' cy='14' rx='1.8' ry='1.1'/><ellipse cx='26' cy='20' rx='1.8' ry='1.1'/>
<ellipse cx='36' cy='19' rx='1.8' ry='1.1'/><ellipse cx='47' cy='19' rx='1.8' ry='1.1'/>
<ellipse cx='15' cy='21' rx='1.8' ry='1.1'/>
</g></svg>"""
BURGER_URI = "data:image/svg+xml;base64," + base64.b64encode(BURGER_SVG.encode()).decode()

# ---------------------------------------------------------------- page
html = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Work time to afford one Big Mac</title>
<style>
__VIZ_CSS__
button{background:#fff;border:1px solid #cbd4df;border-radius:5px;padding:5px 9px;cursor:pointer;margin:2px;font:inherit}
button:hover{background:#edf2f7}
input[type=checkbox]{accent-color:#2E7D32}
.stick{position:sticky;top:0;z-index:40;background:#fff;padding-top:4px}
#yearHint{font-size:15px;color:#657384}
#chart{width:100%;min-width:0}
.scale{font-size:16px;color:#596779;display:flex;align-items:center;gap:5px}
.vz-controls input[type=range]{flex:1;min-width:140px;accent-color:#2E7D32}
#yearLabel{font-weight:bold;font-size:20px;min-width:44px}
.note{font-size:15px;color:#657384;margin:6px 0 0}
#count{font-size:15px;color:#657384;margin-top:6px}
.burgerBtn{display:flex;align-items:center;gap:8px;font-weight:bold;color:#1B5E20;padding:4px 12px;border:2px solid #66BB6A;border-radius:10px;margin-left:auto}
.burgerBtn img{width:30px;height:26px}
/* calculator opens in its own window on top of the page, so nothing gets cut off */
.modal{position:fixed;inset:0;z-index:100;background:rgba(36,52,72,.45);display:flex;align-items:flex-start;justify-content:center;padding:24px 12px}
.modal[hidden]{display:none}
.modal-box{background:#fff;border-radius:16px;box-shadow:0 16px 40px rgba(0,0,0,.25);width:min(860px,100%);max-height:calc(100vh - 48px);overflow:auto;padding:16px 20px 18px}
.modal-head{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.modal-head img{width:40px;height:35px}
.modal-head h2{margin:0;font-size:25px;color:#1B5E20;flex:1}
.close{font-size:25px;line-height:1;padding:4px 10px}
.row{display:flex;flex-wrap:wrap;gap:16px;align-items:center;font-size:19px}
.row input,.row select{font:inherit;padding:6px 8px;border:1px solid #cbd4df;border-radius:5px}
.row input{width:100px}
#err{color:#c62828;font-size:16px;min-height:16px;margin-top:4px}
#calcResult{font-size:22px;margin:12px 0 8px}
#calcResult b{font-size:30px;color:#1B5E20}
#burgerRow{display:flex;flex-wrap:wrap;gap:4px;align-items:center;min-height:40px}
#burgerRow img{width:44px;height:38px}
.part{display:inline-block;width:44px;height:38px;overflow:hidden}
.part div{height:38px;overflow:hidden}
#compare{margin-top:14px;display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:6px 18px}
#compare div{display:flex;justify-content:space-between;border-bottom:1px solid #eef1f4;padding:3px 0}
#compare .me{font-weight:bold;color:#1B5E20}
__PICKER_CSS__
</style><script>__PLOTLY__</script></head><body><main>
<article class="vz-card">
<div class="stick">
 <header class="vz-head"><div class="txt">
  <h1 class="vz-title" id="title">Work Time to Afford One Big Mac</h1>
  <p class="vz-sub">Minutes of work at the average hourly wage needed to buy one Big Mac</p></div>
  <div class="vz-tabs" role="tablist"><button data-tab="chart" class="on" type="button">&#128202; Chart</button><button data-tab="table" type="button">&#9638; Table</button></div>
 </header>
 <div class="vz-controls">
  <span id="picker"></span>
  <button id="play" type="button">&#9654; Play</button>
  <span>Year</span><input id="year" type="range" min="0" step="1" aria-label="Year">
  <span id="yearLabel"></span>
  <span id="yearHint"></span>
  <button id="calcToggle" class="burgerBtn" type="button"><img alt="" src="__BURGER__">How many Big Macs?</button>
 </div>
</div>
<section data-pane="chart"><div id="chart"></div></section>
<section data-pane="table" hidden><div class="vz-table" id="tbl"></div></section>
<footer class="vz-foot"><div class="txt">
 <p class="vz-missing" id="missing"></p>
 <p><b>Data source:</b> The Economist Big Mac Index; average wages from the OECD, the ILO and Taiwan's Ministry of Labor. Minutes = Big Mac price &divide; average hourly wage &times; 60.
 The slider only shows years with data for the selected countries, and the scale is the same in every year.</p></div>
 <button class="vz-dl" id="dl" type="button">&#11015; Download CSV</button>
</footer>
</article>
<div class="modal" id="calcModal" hidden>
 <div class="modal-box" role="dialog" aria-label="How many Big Macs can my work buy?">
  <div class="modal-head"><img alt="" src="__BURGER__"><h2>How many Big Macs can my work buy?</h2>
   <details class="help"><summary aria-label="How to use the calculator">?</summary><div class="bubble"><ul>
     <li>Type the <b>minutes</b> you worked.</li>
     <li>Choose a <b>country</b> and a <b>year</b>.</li>
     <li><b>Compare to</b> adds other countries; <b>Same as chart</b> resets it.</li>
    </ul></div></details>
   <button class="close" id="calcClose" type="button" aria-label="Close">×</button></div>
 <div id="calcBody">
  <div class="row">
   <label>I worked <input id="mins" type="number" min="10" step="10" value="200"> minutes</label>
   <label>in <select id="calcCountry"></select></label>
   <label>in <select id="calcYear"></select></label>
  </div>
  <div class="row" style="margin-top:10px">
   <span id="cmpPicker"></span>
   <button id="cmpSync" type="button">Same as chart</button>
   <span class="note" id="cmpNote"></span>
  </div>
  <div id="err"></div>
  <div id="calcResult"></div>
  <div id="burgerRow"></div>
  <div id="compare"></div>
  <p class="note">Based on the average hourly wage in each country and year. By default the year and the comparison countries follow
  the chart above; choose another year or other countries to compare freely, and press "Same as chart" to follow the chart again.</p>
 </div>
 </div>
</div>
</main>
<script>
const NEVER=__NEVER__;
__VIZ_JS__
const DATA=__DATA__, YEARS=__YEARS__, COUNTRIES=__COUNTRIES__, COUNTRY_LIST=__COUNTRY_LIST__, DEFAULTS=__DEFAULTS__, BURGER="__BURGER__";
const selected=new Set(DEFAULTS);
const slider=document.getElementById('year');
let curYear=__DEFAULT_YEAR__, avail=[];
__PICKER_JS__
const picker=countryPicker({mount:document.getElementById('picker'),countries:COUNTRY_LIST,selected,defaults:DEFAULTS,onChange:()=>{setAvail();draw()}});

// the slider only offers years in which at least one selected country has data
function setAvail(){
  avail=YEARS.filter(y=>[...selected].some(c=>DATA[y][c]!=null));
  if(avail.length&&!avail.includes(curYear))
    curYear=avail.reduce((b,y)=>Math.abs(y-curYear)<Math.abs(b-curYear)?y:b,avail[0]);   // nearest year with data
  slider.max=Math.max(0,avail.length-1); slider.value=Math.max(0,avail.indexOf(curYear)); slider.disabled=avail.length<2;
  document.getElementById('yearHint').textContent=avail.length?('('+avail.length+' year'+(avail.length===1?'':'s')+' with data)'):'';
}
const year=()=>curYear;
function xMax(){                         // same scale for every year: longest bar of the selection in any year
  let m=0; for(const y of YEARS)for(const c of selected){const v=DATA[y][c]; if(v!=null&&v>m)m=v}
  return Math.max(10,m*1.22);            // room for the burger + label after the longest bar
}
function setMissing(list,y){
  const parts=[];
  if(list.length)parts.push('No wage data in '+y+' for: '+list.join(', ')+'.');
  if(NEVER.length)parts.push('Not in this chart (no wage data in any year): '+NEVER.join(', ')+'.');
  document.getElementById('missing').textContent=parts.join(' ');
}
const REG=Object.fromEntries(COUNTRY_LIST.map(c=>[c.name,c.region]));
const TCOLS=[{key:'country',label:'Country'},{key:'region',label:'Region'},
  {key:'minutes',label:'Minutes of work for one Big Mac',fmt:v=>v.toFixed(1)},
  {key:'perHour',label:'Big Macs per hour of work',fmt:v=>v.toFixed(1)}];
function drawTable(){
  const y=year();
  vzTable(document.getElementById('tbl'),TCOLS,[...selected].filter(c=>DATA[y]&&DATA[y][c]!=null)
    .map(c=>({country:c,region:REG[c],minutes:DATA[y][c],perHour:60/DATA[y][c]})));
}
vzTabs(t=>{if(t==='table')drawTable();else Plotly.Plots.resize('chart')});
document.getElementById('dl').onclick=()=>{
  const rows=[];for(const y of YEARS)for(const c of [...selected].sort())if(DATA[y][c]!=null)
    rows.push({country:c,region:REG[c],year:y,minutes:Math.round(DATA[y][c]*10)/10});
  vzDownload('big_mac_work_minutes.csv',[{key:'country',label:'Country'},{key:'region',label:'Region'},
    {key:'year',label:'Year'},{key:'minutes',label:'Minutes of work for one Big Mac'}],rows);
};
function draw(){
  const chart=document.getElementById('chart');
  if(!avail.length){Plotly.purge(chart); chart.innerHTML='<p class="note" style="font-size:18px">Choose countries from the Countries menu to see the chart.</p>';
    document.getElementById('yearLabel').textContent=''; setMissing([],null);
    document.getElementById('title').textContent='Work Time to Afford One Big Mac'; updateCalc(); return}
  const y=year(); document.getElementById('yearLabel').textContent=y;
  document.getElementById('title').textContent='Work Time to Afford One Big Mac, by Country ('+y+')';
  const rows=[...selected].filter(c=>DATA[y][c]!=null).map(c=>({c,v:DATA[y][c]})).sort((a,b)=>a.v-b.v);
  const missing=[...selected].filter(c=>DATA[y][c]==null).sort();
  setMissing(missing,y);
  if(chart.querySelector('p'))chart.innerHTML='';
  const X=xMax(), idx=rows.map((r,i)=>i);
  const trace={type:'bar',orientation:'h',x:rows.map(r=>r.v),y:idx,width:0.5,marker:{color:'#66BB6A'},
    customdata:rows.map(r=>r.c),hovertemplate:'<b>%{customdata}</b><br>%{x:.1f} minutes of work<extra></extra>'};
  const layout={
    height:Math.max(260,90+46*rows.length),margin:{l:20,r:20,t:10,b:55},
    paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'Arial',size:15,color:'#243448'},showlegend:false,
    xaxis:{range:[0,X],title:{text:'Work minutes required for one Big Mac'},gridcolor:'#eef1f4',zeroline:false,fixedrange:true},
    yaxis:{tickvals:idx,ticktext:rows.map(r=>'<b>'+r.c+'</b>'),range:[Math.max(rows.length,4)-0.5,-0.5],   // keep bars thin when only a few countries have data
           fixedrange:true,tickfont:{size:16},
           ticks:'outside',ticklen:12,tickcolor:'rgba(0,0,0,0)',automargin:true},
    images:rows.map((r,i)=>({source:BURGER,xref:'x',yref:'y',x:r.v+X*0.004,y:i,sizex:X*0.05,sizey:0.85,
      xanchor:'left',yanchor:'middle',sizing:'contain',layer:'above'})),
    annotations:rows.map((r,i)=>({x:r.v+X*0.062,y:i,xanchor:'left',text:Math.round(r.v)+' min',showarrow:false,font:{color:'#7a7a7a',size:16}}))
  };
  Plotly.react(chart,[trace],layout,{displaylogo:false,responsive:true});
  if(vzCurrent()==='table')drawTable();
  updateCalc();
}
slider.oninput=()=>{curYear=avail[+slider.value];draw()};

let timer=null; const playBtn=document.getElementById('play');
function stop(){clearInterval(timer); timer=null; playBtn.innerHTML='&#9654; Play'}
playBtn.onclick=()=>{
  if(timer){stop(); return}
  if(avail.length<2)return;
  if(+slider.value>=avail.length-1){slider.value=0;curYear=avail[0]}
  playBtn.innerHTML='&#10074;&#10074; Pause'; draw();
  timer=setInterval(()=>{if(+slider.value>=avail.length-1){stop(); return} slider.value=+slider.value+1; curYear=avail[+slider.value]; draw()},1200);
};

// ------------------------------------------------ "How many Big Macs can my work buy?"
// Year and comparison countries follow the chart by default; the user can pick their own.
const calcBody=document.getElementById('calcBody'), sel=document.getElementById('calcCountry'),
      ysel=document.getElementById('calcYear'), minsIn=document.getElementById('mins');
const compare=new Set(selected); let cmpSynced=true;
const REGION_OF=Object.fromEntries(COUNTRY_LIST.map(c=>[c.name,c.region]));
const cmpPicker=countryPicker({mount:document.getElementById('cmpPicker'),countries:COUNTRY_LIST,selected:compare,
  defaults:DEFAULTS,label:'Compare to',onChange:()=>{cmpSynced=false;updateCalc()}});
document.getElementById('cmpSync').onclick=()=>{cmpSynced=true;updateCalc()};
ysel.innerHTML='<option value="">Same as chart</option>'+YEARS.map(y=>'<option value="'+y+'">'+y+'</option>').join('');
const modal=document.getElementById('calcModal');
document.getElementById('calcToggle').onclick=()=>{modal.hidden=false; updateCalc()};
document.getElementById('calcClose').onclick=()=>{modal.hidden=true};
modal.addEventListener('click',e=>{if(e.target===modal)modal.hidden=true});            // click outside closes
document.addEventListener('keydown',e=>{if(e.key==='Escape')modal.hidden=true});
minsIn.oninput=updateCalc; sel.onchange=updateCalc; ysel.onchange=updateCalc;
const MAX_ICONS=30;
function burgerImg(){const i=document.createElement('img'); i.src=BURGER; i.alt=''; return i}
const calcYear=()=>ysel.value?+ysel.value:year();
function fillCountries(y){                 // all countries with data that year, grouped by region
  const prev=sel.value, have=COUNTRIES.filter(c=>DATA[y][c]!=null);
  const regions=[...new Set(have.map(c=>REGION_OF[c]))].sort();
  sel.innerHTML=regions.map(r=>'<optgroup label="'+r+'">'+have.filter(c=>REGION_OF[c]===r).sort()
     .map(c=>'<option>'+c+'</option>').join('')+'</optgroup>').join('');
  const firstSel=[...selected].find(c=>DATA[y][c]!=null);
  sel.value=have.includes(prev)?prev:(firstSel||have[0]||'');
}
function updateCalc(){
  if(modal.hidden)return;
  if(cmpSynced){compare.clear();selected.forEach(c=>compare.add(c));
    for(const cb of document.querySelectorAll('#cmpPicker input[data-country]'))cb.checked=compare.has(cb.dataset.country);cmpPicker.label()}
  document.getElementById('cmpSync').disabled=cmpSynced;
  document.getElementById('cmpNote').textContent=cmpSynced?'(following the chart)':'';
  const y=calcYear(); ysel.options[0].textContent='Same as chart ('+year()+')';
  fillCountries(y);
  const err=document.getElementById('err'), res=document.getElementById('calcResult'), row=document.getElementById('burgerRow'), cmp=document.getElementById('compare');
  const m=parseFloat(minsIn.value);
  row.innerHTML=''; cmp.innerHTML='';
  if(!(m>0)){err.textContent='Enter the number of minutes you worked (more than 0).'; res.innerHTML=''; return}
  err.textContent='';
  if(!sel.value){res.textContent='No wage data for '+y+'.'; return}
  const per=DATA[y][sel.value], n=m/per;
  res.innerHTML=m+' minutes of work in '+sel.value+' ('+y+') buys <b>'+Math.floor(n)+'</b> Big Mac'+(Math.floor(n)===1?'':'s')+
    ' <span class="note">(1 Big Mac = '+per.toFixed(1)+' min)</span>';
  const full=Math.floor(n), shown=Math.min(full,MAX_ICONS);
  for(let i=0;i<shown;i++)row.append(burgerImg());
  if(full>MAX_ICONS){const t=document.createElement('span'); t.className='note'; t.textContent=' + '+(full-MAX_ICONS)+' more'; row.append(t)}
  if(full===0){const t=document.createElement('span'); t.className='note'; t.textContent='Not enough for one Big Mac'; row.append(t)}
  const list=[...new Set([sel.value,...compare])];
  const others=list.filter(c=>DATA[y][c]!=null).map(c=>({c,n:m/DATA[y][c]})).sort((a,b)=>b.n-a.n);
  for(const o of others){const d=document.createElement('div'); if(o.c===sel.value)d.className='me';
    d.innerHTML='<span>'+o.c+'</span><span><b>'+Math.floor(o.n)+'</b> Big Mac'+(Math.floor(o.n)===1?'':'s')+'</span>'; cmp.append(d)}
  const none=list.filter(c=>DATA[y][c]==null);
  if(none.length){const d=document.createElement('p');d.className='note';d.style.gridColumn='1/-1';
    d.textContent='No wage data in '+y+' for: '+none.sort().join(', ');cmp.append(d)}
}
setAvail();
draw();
</script></body></html>"""

html = (html.replace("__VIZ_CSS__", VIZ_CSS)
            .replace("__VIZ_JS__", VIZ_JS)
            .replace("__NEVER__", json.dumps(never))
            .replace("__PICKER_CSS__", PICKER_CSS)
            .replace("__PICKER_JS__", PICKER_JS)
            .replace("__COUNTRY_LIST__", json.dumps(country_list))
            .replace("__PLOTLY__", get_plotlyjs())
            .replace("__BURGER__", BURGER_URI)
            .replace("__DATA__", json.dumps(data))
            .replace("__YEARS__", json.dumps(years))
            .replace("__COUNTRIES__", json.dumps(countries))
            .replace("__DEFAULTS__", json.dumps(defaults))
            .replace("__DEFAULT_YEAR__", str(default_year)))
OUTPUT.write_text(html, encoding="utf-8")
print(f"Created {OUTPUT.name}: {len(countries)} countries, years {years[0]}-{years[-1]}")

if __name__ == "__main__":
    webbrowser.open(OUTPUT.as_uri())
