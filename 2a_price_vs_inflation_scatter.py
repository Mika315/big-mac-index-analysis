"""
Task 3 - Alternative B (colour = currency vs. USD, size = GDP per capita,
                         + choose which countries to show)
"How did the Big Mac cost change over the years, and does the change match inflation?"

Reads ONLY bigmac_clean.csv (same folder as this file), writes
2a_price_vs_inflation_scatter.html next to it and opens it in the browser.

Encoding
  x      = cumulative inflation since the country's first year (growth factor, log)
  y      = Big Mac local price growth since that year (growth factor, log)
  dashed diagonal y = x  ->  price grew exactly like inflation
  colour = change in the value of the local currency against the US dollar
           (diverging: red = weakened, white = no change, blue = strengthened)
  size   = GDP per capita (circle AREA proportional to GDP per capita)
Controls: country menu (popup, grouped by region, search, select all / clear), year slider + play,
          colour by (currency / region),
          main group / show all, chart toolbar (zoom box, move, reset, download) with explained tooltips.

Currency change: value of local currency in USD = 1 / dollar_ex (yearly average)
  CURRENCY_MODE = 'yoy'        -> change vs. the previous year
  CURRENCY_MODE = 'cumulative' -> change since the country's first year
"""
import os
import sys
import json
import webbrowser
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_picker import PICKER_CSS, PICKER_JS
from viz_common import VIZ_CSS, VIZ_JS
from plotly.offline import get_plotlyjs

CURRENCY_MODE = 'yoy'          # 'yoy' or 'cumulative'
CLIP = 25 if CURRENCY_MODE == 'yoy' else 60
FIRST_YEAR = 2005
MAX_D = 42                     # circle diameter (px) of the richest country

here = os.path.dirname(os.path.abspath(__file__))
csv = next((a for a in sys.argv[1:] if a.endswith('.csv')), os.path.join(here, 'data', 'processed', 'bigmac_clean.csv'))
out_html = os.path.join(here, '2a_price_vs_inflation_scatter.html')          # project folder, next to dashboard.py
df = pd.read_csv(csv)
all_names = set(df['name'].dropna())

# ---------------------------------------------------------------- preparation
df = df[df['iso_a3'] != 'VEN']
df = df[~((df['iso_a3'] == 'SAU') & (df['year'] == 2004))]
yearly = (df.groupby(['iso_a3', 'name', 'region', 'year'], as_index=False)
            .agg(local_price=('local_price', 'mean'),
                 dollar_ex=('dollar_ex', 'mean'),
                 cpi_inflation_pct=('cpi_inflation_pct', 'first'),
                 gdp_per_capita=('gdp_per_capita', 'first')))
yearly = yearly.sort_values(['iso_a3', 'year'])
prev_ex = yearly.groupby('iso_a3')['dollar_ex'].shift()
prev_year = yearly.groupby('iso_a3')['year'].shift()
yearly['cur_yoy'] = np.where(prev_year == yearly['year'] - 1,
                             (prev_ex / yearly['dollar_ex'] - 1) * 100, np.nan)
yearly = yearly[yearly['cpi_inflation_pct'].notna()]

parts = []
for iso, g in yearly.groupby('iso_a3'):
    g = g.copy()
    run_id = (g['year'].diff() != 1).cumsum()
    g = g[run_id == run_id.value_counts().idxmax()]          # longest consecutive run
    if len(g) < 5:
        continue
    g['base_year'] = g['year'].iloc[0]
    g['y'] = g['local_price'] / g['local_price'].iloc[0]
    growth = 1 + g['cpi_inflation_pct'] / 100
    growth.iloc[0] = 1
    g['x'] = growth.cumprod()
    g['cur_cum'] = (g['dollar_ex'].iloc[0] / g['dollar_ex'] - 1) * 100
    parts.append(g)
d = pd.concat(parts, ignore_index=True)
d = d[(d['year'] > d['base_year']) & (d['year'] >= FIRST_YEAR)]
d['cur'] = d['cur_yoy'] if CURRENCY_MODE == 'yoy' else d['cur_cum']
gdp_max = float(d['gdp_per_capita'].max())


def num(v, k=4):
    return None if pd.isna(v) else round(float(v), k)


frames = {}
for yr, f in d.groupby('year'):
    frames[int(yr)] = [dict(iso=r.iso_a3, x=num(r.x), y=num(r.y), cur=num(r.cur, 1),
                            gdp=num(r.gdp_per_capita, 0)) for r in f.itertuples()]
countries = (d.drop_duplicates('iso_a3')[['iso_a3', 'name', 'region', 'base_year']]
               .sort_values(['region', 'name']))
meta = {r.iso_a3: dict(name=r.name, region=r.region, base=int(r.base_year))
        for r in countries.itertuples()}
regions = list(dict.fromkeys(countries['region']))
# Big Mac countries that never appear here (too few consecutive years with prices and inflation)
never = sorted(all_names - {m['name'] for m in meta.values()})
print(f'{len(meta)} countries, years {min(frames)}-{max(frames)}, currency mode = {CURRENCY_MODE}')

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Did the Big Mac price keep up with inflation?</title>
<script>__PLOTLYJS__</script>
<style>
__VIZ_CSS__
 .vz-controls label{display:flex;align-items:center;gap:6px;color:#465567}
 button{font:inherit;font-size:16px;padding:5px 10px;border:1px solid #cbd4df;border-radius:6px;background:#fff;cursor:pointer;color:inherit}
 button:hover{background:#edf2f7}
 button.on{background:#1B5E20;color:#fff;border-color:#1B5E20}
 select{font:inherit;padding:5px 6px;border:1px solid #cbd4df;border-radius:6px;background:#fff}
 input[type=range]{flex:1 1 140px;min-width:110px;accent-color:#2E7D32}
 #yearLbl{font-weight:bold;font-size:20px;min-width:44px}
 #chart{width:100%;height:640px}
 .count{color:#657384;font-size:15px}
__PICKER_CSS__
</style></head><body><main>
<article class="vz-card">
<header class="vz-head"><div class="txt">
 <h1 class="vz-title">Did the Big Mac price keep up with inflation?</h1>
 <p class="vz-sub">Each circle is a country. Right = more inflation, up = bigger Big Mac price rise, measured from the country's first year.
 Above the dashed line = the Big Mac rose faster than inflation. Size = GDP per capita.</p></div>
 <div class="vz-tabs" role="tablist"><button data-tab="chart" class="on" type="button">&#128202; Chart</button><button data-tab="table" type="button">&#9638; Table</button></div>
</header>
<div class="vz-controls">
 <span id="picker"></span>
 <button id="play" type="button">▶ Play</button>
 <span>Year</span><input type="range" id="year" aria-label="Year"><span id="yearLbl"></span>
 <span class="sep"></span>
 <label>Colour by <select id="colorBy">
   <option value="currency">Currency vs. US dollar</option>
   <option value="region">Region</option>
</select></label>
 <span class="sep"></span>
 <button id="zMain" class="on" type="button" title="Zoom in on where most countries are">Main group</button>
 <button id="zAll" type="button" title="Show every country, including the extreme ones">Show all</button>
</div>
<section data-pane="chart"><div id="chart"></div></section>
<section data-pane="table" hidden><div class="vz-table" id="tbl"></div></section>
<footer class="vz-foot"><div class="txt">
 <p class="count" id="count"></p>
 <p class="vz-missing" id="missing"></p>
 <p><b>Data source:</b> The Economist Big Mac Index (local prices, exchange rates); World Bank (inflation, GDP per capita).
 Growth is measured from each country's first year with data; currency change is against the previous year.</p></div>
 <button class="vz-dl" id="dl" type="button">&#11015; Download CSV</button>
</footer>
</article>
</main>
<script>
__VIZ_JS__
const FRAMES = __FRAMES__, META = __META__, REGIONS = __REGIONS__, NEVER = __NEVER__;
const CLIP = __CLIP__, GDP_MAX = __GDPMAX__, MAX_D = __MAXD__, CURTXT = "__CURTXT__";
const SCALE = [[0,'#b2182b'],[0.25,'#ef8a62'],[0.5,'#f7f7f7'],[0.75,'#67a9cf'],[1,'#2166ac']];
const REGION_COLORS = ['#E69F00','#56B4E9','#009E73','#CC79A7','#D55E00','#0072B2','#999999'];  // colour-blind safe
const YEARS = Object.keys(FRAMES).map(Number).sort((a,b)=>a-b);
const selected = new Set(Object.keys(META));
let year = YEARS[YEARS.length-1], zoomAll = false, timer = null, colorBy = 'currency';

// fixed axis ranges (all countries, all years) so circles move smoothly
const allv = Object.values(FRAMES).flat().flatMap(p=>[p.x,p.y]).sort((a,b)=>a-b);
const LO = allv[0]*0.85, HI_ALL = allv[allv.length-1]*1.2, HI_MAIN = allv[Math.floor(allv.length*0.95)]*1.3;
const diam = g => g===null ? 9 : MAX_D*Math.sqrt(g/GDP_MAX);
function ticks(r){
  const c = (r[1]-r[0] > 1.3) ? [0.5,1,2,5,10,20,50,100,200,500,1000] : [0.5,0.7,0.8,0.9,1,1.2,1.5,2,3,5,10,20,50];
  const v = c.filter(x=>Math.log10(x)>=r[0]-0.01 && Math.log10(x)<=r[1]+0.01);
  return {tickvals:v, ticktext:v.map(x=>'×'+x)};
}
const fmtCur = v => v===null ? 'no data' : (v>0?'+':'')+v.toFixed(1)+'% '+(v<0?'(weakened)':v>0?'(strengthened)':'(no change)');
const fmtGdp = v => v===null ? 'no data' : '$'+Math.round(v).toLocaleString('en-US');

// clearer tooltips for the chart's toolbar icons
const TOOL_TIPS = {
  'dragmode:zoom': 'Zoom: drag a box over part of the chart to cut it out and enlarge it',
  'dragmode:pan':  'Move: drag the chart to slide the view around',
  'zoom:reset':    'Reset: go back to the full view (or double-click the chart)',
  'toImage:':      'Download the chart as a PNG image'
};
function relabelTools(){
  document.querySelectorAll('#chart .modebar-btn').forEach(b => {
    const key = (b.getAttribute('data-attr')||'') + ':' + (b.getAttribute('data-val')||'');
    const t = TOOL_TIPS[key] || (b.getAttribute('data-title')||'').startsWith('Download') && TOOL_TIPS['toImage:'];
    if (t) b.setAttribute('data-title', t);
  });
}

function circles(arr, hov, labels, extra){
  return Object.assign({x:arr.map(p=>p.x), y:arr.map(p=>p.y), mode:labels?'markers+text':'markers',
    text:labels?arr.map(p=>META[p.iso].name):[], textposition:'top center', textfont:{size:14,color:'#333'},
    hoverinfo:'text', hovertext:arr.map(hov)}, extra);
}

function draw(){
  let pts = (FRAMES[year]||[]).filter(p=>selected.has(p.iso));
  pts = pts.slice().sort((a,b)=>(b.gdp??0)-(a.gdp??0));          // big circles first, small on top
  const r = [Math.log10(LO), Math.log10(zoomAll?HI_ALL:HI_MAIN)], tk = ticks(r);
  const hov = p => `<b>${META[p.iso].name}</b> (since ${META[p.iso].base}) · ${META[p.iso].region}<br>`+
    `Prices in general: ×${p.x.toFixed(2)}<br>Big Mac price: ×${p.y.toFixed(2)}<br>`+
    `Big Mac vs. inflation: ${((p.y/p.x-1)*100).toFixed(0)}%<br>`+
    `Currency vs. USD (${CURTXT}): ${fmtCur(p.cur)}<br>GDP per capita: ${fmtGdp(p.gdp)}`;
  const ref = [5000,20000,60000];
  const labels = selected.size <= 10;                               // names only when few countries
  const size = arr => arr.map(p=>diam(p.gdp));
  const traces = [{x:[LO,HI_ALL], y:[LO,HI_ALL], mode:'lines', hoverinfo:'skip', name:'Price rose exactly like inflation',
                   line:{color:'#888',dash:'dash',width:1.5}}];
  if (colorBy === 'currency') {
    const w = pts.filter(p=>p.cur!==null), nw = pts.filter(p=>p.cur===null);
    traces.push(circles(w, hov, labels, {showlegend:false,
      marker:{size:size(w), color:w.map(p=>Math.max(-CLIP,Math.min(CLIP,p.cur))), cmin:-CLIP, cmax:CLIP, colorscale:SCALE,
        opacity:0.9, line:{width:1,color:'#555'},
        colorbar:{title:{text:`Local currency<br>vs. US dollar<br><span style="font-size:14px">(${CURTXT})</span>`,side:'top'},
          len:0.45, y:0.76, x:0.8, tickvals:[-CLIP,-CLIP/2,0,CLIP/2,CLIP],
          ticktext:[`≤−${CLIP}% weakened`,`−${CLIP/2}%`,'0',`+${CLIP/2}%`,`≥+${CLIP}% strengthened`]}}}));
    traces.push(circles(nw, hov, labels, {name:'No currency data',
      marker:{size:size(nw), color:'#fff', line:{width:1.5,color:'#aaa'}}}));
  } else {                                                          // region
    REGIONS.forEach((reg,i) => {
      const a = pts.filter(p=>META[p.iso].region===reg);
      traces.push(circles(a, hov, labels, {name:reg, marker:{size:size(a), color:REGION_COLORS[i%REGION_COLORS.length], opacity:0.85, line:{width:1,color:'#555'}}}));
    });
  }
  traces.push({x:[0,0,0], y:[2,1,0], xaxis:'x2', yaxis:'y2', mode:'markers+text', hoverinfo:'skip', showlegend:false,
     text:ref.map(v=>'  $'+v/1000+'K'), textposition:'middle right',
     marker:{size:ref.map(diam), color:'#e6e6e6', line:{width:1,color:'#555'}}});
  const legendY = colorBy==='currency' ? 0.42 : 0.95;
  const layout = {
    margin:{t:20,r:10,b:60,l:70}, plot_bgcolor:'#fcfcfc', paper_bgcolor:'#fff', hovermode:'closest', font:{size:15},
    uirevision: (zoomAll?'all':'main'),                             // keep the user's zoom while playing through the years
    showlegend:true, legend:{x:0.8,y:legendY,yanchor:'top',itemclick:false,itemdoubleclick:false,itemsizing:colorBy==='region'?'constant':'trace'},
    xaxis:{domain:[0,0.74], type:'log', range:r, gridcolor:'#eee', zeroline:false,
           title:'Prices in general rose by (cumulative inflation, log)', ...tk},
    yaxis:{type:'log', range:r, gridcolor:'#eee', zeroline:false, title:'Big Mac price rose by (log)',
           scaleanchor:'x', scaleratio:1, ...tk},
    xaxis2:{domain:[0.83,1], range:[-0.5,2], visible:false, fixedrange:true},
    yaxis2:{domain:[0.02,0.24], range:[-0.6,2.6], visible:false, fixedrange:true},
    annotations:[
      {xref:'paper',yref:'paper',x:0.01,y:0.99,xanchor:'left',showarrow:false,
       text:'↖ Big Mac rose faster than inflation',font:{color:'#666',size:15}},
      {xref:'paper',yref:'paper',x:0.73,y:0.01,xanchor:'right',showarrow:false,
       text:'Big Mac rose slower than inflation ↘',font:{color:'#666',size:15}},
      {xref:'paper',yref:'paper',x:0.83,y:0.27,xanchor:'left',showarrow:false,align:'left',
       text:'<b>Circle size</b><br>GDP per capita'}]
  };
  Plotly.react('chart', traces, layout, {displaylogo:false, responsive:true, displayModeBar:true, showLink:false, showSendToCloud:false, showEditInChartStudio:false,
    modeBarButtonsToRemove:['sendDataToCloud','select2d','lasso2d','zoomIn2d','zoomOut2d','autoScale2d','toggleSpikelines',
                            'hoverClosestCartesian','hoverCompareCartesian'],
    toImageButtonOptions:{filename:'bigmac_price_vs_inflation_'+year, scale:2}}).then(relabelTools);
  const off = pts.filter(p => Math.log10(Math.max(p.x,p.y)) > r[1]).map(p=>META[p.iso].name);
  document.getElementById('count').innerHTML =
    `${selected.size} of ${Object.keys(META).length} countries selected · ${pts.length} have data in ${year}` +
    (off.length ? ` · <span style="color:#b2182b">Outside the view: ${off.join(', ')}. Press “Show all”.</span>` : '');
  const have = new Set(pts.map(p=>p.iso));
  const miss = [...selected].filter(i=>!have.has(i)).map(i=>META[i].name).sort();
  document.getElementById('missing').textContent =
    (miss.length ? `No data in ${year} for: ${miss.join(', ')}. ` : '') +
    (NEVER.length ? `Not in this chart (too few years of prices and inflation): ${NEVER.join(', ')}.` : '');
  if (vzCurrent()==='table') drawTable();
}

// ---------- table view and CSV
const pct0 = v => v===null ? null : Math.round(v*10)/10;
function rowsFor(y){ return (FRAMES[y]||[]).filter(p=>selected.has(p.iso)).map(p=>({
  country:META[p.iso].name, region:META[p.iso].region, year:y, since:META[p.iso].base,
  infl:pct0((p.x-1)*100), price:pct0((p.y-1)*100), gap:pct0((p.y/p.x-1)*100), cur:p.cur, gdp:p.gdp})); }
const TCOLS=[{key:'country',label:'Country'},{key:'region',label:'Region'},{key:'since',label:'Measured since'},
  {key:'infl',label:'Prices in general rose (%)',fmt:v=>v.toFixed(1)},{key:'price',label:'Big Mac price rose (%)',fmt:v=>v.toFixed(1)},
  {key:'gap',label:'Big Mac vs. inflation (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)},
  {key:'cur',label:'Currency vs. USD, 1 year (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)},
  {key:'gdp',label:'GDP per capita (US$)',fmt:v=>Math.round(v).toLocaleString('en-US')}];
function drawTable(){ vzTable(document.getElementById('tbl'), TCOLS, rowsFor(year)); }
vzTabs(t => { if (t==='table') drawTable(); else Plotly.Plots.resize('chart'); });
document.getElementById('dl').onclick = () =>
  vzDownload('big_mac_price_vs_inflation.csv', [{key:'year',label:'Year'}].concat(TCOLS), YEARS.flatMap(rowsFor));

// ---------- country menu (popup, grouped by region)
__PICKER_JS__
const picker = countryPicker({mount: document.getElementById('picker'),
  countries: Object.keys(META).map(i => ({id: i, name: META[i].name, region: META[i].region})),
  selected, defaults: Object.keys(META), onChange: () => draw()});
document.getElementById('colorBy').onchange = e => { colorBy = e.target.value; draw(); };

// ---------- year slider, play, zoom
const slider = document.getElementById('year');
slider.min = YEARS[0]; slider.max = YEARS[YEARS.length-1]; slider.step = 1;
function setYear(y){ year = +y; slider.value = y; document.getElementById('yearLbl').textContent = y; draw(); }
slider.oninput = e => { stop(); setYear(e.target.value); };
function stop(){ clearInterval(timer); timer = null; document.getElementById('play').textContent = '▶ Play'; }
document.getElementById('play').onclick = () => {
  if (timer) return stop();
  let i = year >= YEARS[YEARS.length-1] ? 0 : YEARS.indexOf(year);
  document.getElementById('play').textContent = '❚❚ Pause'; setYear(YEARS[i]);
  timer = setInterval(() => { i++; if (i >= YEARS.length) return stop(); setYear(YEARS[i]); }, 700);
};
function zoom(all){ zoomAll = all; document.getElementById('zMain').className = all?'':'on';
                    document.getElementById('zAll').className = all?'on':''; draw(); }
document.getElementById('zMain').onclick = () => zoom(false);
document.getElementById('zAll').onclick  = () => zoom(true);
setYear(year);
</script></body></html>"""

cur_txt = 'vs. previous year' if CURRENCY_MODE == 'yoy' else 'since first year'
page = (HTML.replace('__FRAMES__', json.dumps(frames))
            .replace('__META__', json.dumps(meta, ensure_ascii=False))
            .replace('__REGIONS__', json.dumps(regions))
            .replace('__CLIP__', str(CLIP)).replace('__GDPMAX__', str(gdp_max))
            .replace('__MAXD__', str(MAX_D)).replace('__CURTXT__', cur_txt)
            .replace('__VIZ_CSS__', VIZ_CSS).replace('__VIZ_JS__', VIZ_JS).replace('__NEVER__', json.dumps(never))
            .replace('__PICKER_CSS__', PICKER_CSS).replace('__PICKER_JS__', PICKER_JS)
            .replace('__PLOTLYJS__', get_plotlyjs()))   # Plotly built in, so the page also works offline
with open(out_html, 'w', encoding='utf-8') as f:
    f.write(page)
print('Saved:', out_html)
if '--no-open' not in sys.argv:
    webbrowser.open('file://' + out_html)
