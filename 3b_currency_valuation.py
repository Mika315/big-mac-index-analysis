"""Currency valuation over time - comparison version.

Upgrade of the earlier diverging-area chart:
  * Snapshot bar chart on top: the selected countries side by side at one date
    (year slider), sorted, against the world median.
  * Small multiples below share the same time axis and the same y scale, so
    heights are directly comparable between countries.
  * Every panel carries a grey band of the middle 50% of all countries and a
    dashed world-median line, so each country is read against the world.
  * A vertical marker shows the snapshot date in every panel.
"""
from pathlib import Path
import json
import pandas as pd
from plotly.offline import get_plotlyjs

from country_picker import PICKER_CSS, PICKER_JS
from viz_common import VIZ_CSS, VIZ_JS

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'data' / 'processed' / 'bigmac_clean.csv'
if not SOURCE.exists():
    SOURCE = HERE / 'bigmac_clean.csv'
OUTPUT = HERE / '3b_currency_valuation.html'

raw = pd.read_csv(SOURCE)
raw['date'] = pd.to_datetime(raw['date'], errors='coerce')
raw['USD_adjusted'] = pd.to_numeric(raw['USD_adjusted'], errors='coerce') * 100
all_names = set(raw['name'].dropna())
raw = raw.dropna(subset=['name', 'date', 'USD_adjusted'])

# per-country series
data = {}
for name, g in raw.sort_values('date').groupby('name'):
    g = g[['date', 'USD_adjusted', 'region']].drop_duplicates('date')
    if len(g) < 2:
        continue
    data[name] = {
        'dates': [d.strftime('%Y-%m-%d') for d in g['date']],
        'values': [round(float(v), 2) for v in g['USD_adjusted']],
        'region': str(g['region'].iloc[-1]),
    }

# world reference per date: median and middle 50% of all countries
ref = (raw[raw['name'].isin(data)]
       .groupby('date')['USD_adjusted']
       .agg(n='size', q25=lambda s: s.quantile(.25), med='median', q75=lambda s: s.quantile(.75))
       .reset_index())
ref = ref[ref['n'] >= 10]
world = {
    'dates': [d.strftime('%Y-%m-%d') for d in ref['date']],
    'q25': [round(float(v), 2) for v in ref['q25']],
    'med': [round(float(v), 2) for v in ref['med']],
    'q75': [round(float(v), 2) for v in ref['q75']],
}

# Big Mac countries with no GDP-adjusted valuation at all
never = sorted(all_names - set(data))

html = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Currency valuation over time - comparison</title>
<style>
__VIZ_CSS__
__PICKER_CSS__
button{background:white;border:1px solid #cbd4df;border-radius:5px;padding:5px 9px;cursor:pointer;font:inherit;color:inherit}
button:hover{background:#edf2f7}
input[type=checkbox]{accent-color:#2E7D32}
.vz-controls label{display:flex;align-items:center;gap:5px;font-size:16px;color:#465567;cursor:pointer;white-space:nowrap}
.vz-controls select{padding:5px 6px;border:1px solid #cbd4df;border-radius:5px;font:inherit;background:white}
.panel{background:white;border:1px solid #dce2e8;border-radius:9px;margin-bottom:10px;min-width:0}
/* collapsible side-by-side tab */
details.panel{padding:0}
/* the closed tab looks like a green call-to-action bar, so it is clear there is more to open */
details.panel{border:1.5px solid #81C784 !important;background:#F1F8F1;border-radius:12px}
details.panel[open]{background:#fff}
details.panel>summary{list-style:none;cursor:pointer;padding:12px 16px;font-weight:bold;font-size:19px;display:flex;align-items:center;gap:10px;border-radius:12px}
details.panel>summary:hover{background:#E3F2E4}
details.panel>summary .sub{font-weight:normal;font-size:15px;color:#4f6b52}
details.panel>summary .open-btn{margin-left:auto;background:#2E7D32;color:#fff;border-radius:999px;padding:6px 16px;font-size:15px;white-space:nowrap}
details.panel>summary .open-btn::after{content:"Open ▾"}
details.panel[open]>summary .open-btn{background:#fff;color:#2E7D32;border:1.5px solid #2E7D32}
details.panel[open]>summary .open-btn::after{content:"Close ▴"}
details.panel>summary::-webkit-details-marker{display:none}
details.panel>summary::before{content:"📊";font-size:20px}
details.panel[open]>summary .sub{display:none}
.snap-body{padding:0 14px 12px}
.slider{display:flex;align-items:center;gap:8px;margin-bottom:4px}
.slider input{flex:0 1 320px;accent-color:#2E7D32}
#dateLabel{font-weight:bold;min-width:70px}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:15px;margin:2px 0 8px;color:#465567}
.sw{display:inline-block;width:13px;height:11px;margin-right:5px;vertical-align:middle;border-radius:2px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:6px}
.card{position:relative;min-width:0;border-radius:7px;cursor:zoom-in;transition:box-shadow .15s}
.card:hover{box-shadow:0 0 0 1px #cbd4df,0 4px 12px rgba(36,52,72,.08)}
.card .expand{position:absolute;right:6px;top:4px;z-index:3;font-size:15px;padding:2px 7px;opacity:0;transition:opacity .15s}
.card:hover .expand{opacity:1}
.country-chart{height:210px;min-width:0}
.grid.focus{grid-template-columns:1fr}
.grid.focus .card{cursor:default}
.grid.focus .card:hover{box-shadow:none}
.grid.focus .country-chart{height:480px}
#back{display:none;margin-bottom:8px}
#back.on{display:inline-block}
</style><script>__PLOTLY__</script></head><body><main>
<article class="vz-card">
<header class="vz-head"><div class="txt">
 <h1 class="vz-title">Currency valuation over time</h1>
 <p class="vz-sub">How far each currency is above (orange) or below (blue) its Big Mac fair value against the US dollar, adjusted for GDP per capita.</p></div>
 <div class="vz-tabs" role="tablist"><button data-tab="chart" class="on" type="button">&#128202; Chart</button><button data-tab="table" type="button">&#9638; Table</button></div>
</header>
<div class="vz-controls">
 <span id="picker"></span>
 <span class="sep"></span>
 <label>Sort by <select id="sort">
   <option value="added">Order added</option>
   <option value="mean">Average valuation (high → low)</option>
   <option value="abc">Name (A → Z)</option></select></label>
 <span class="sep"></span>
 <label><input type="checkbox" id="shared" checked> Same scale</label>
 <label><input type="checkbox" id="showMed" checked> World median</label>
 <label><input type="checkbox" id="showBand"> Middle 50% band</label>
</div>

<details class="panel" id="snap">
 <summary>Compare side by side at <span id="dateTitle"></span> <span class="sub">· all selected countries on one date</span><span class="open-btn" aria-hidden="true"></span></summary>
 <div class="snap-body">
  <div class="slider"><span>Date</span><input id="date" type="range" min="0" step="1" aria-label="Date"><span id="dateLabel"></span></div>
  <div id="snapshot"></div>
 </div>
</details>

<section data-pane="chart">
 <div class="legend" id="legend"></div>
 <button id="back" type="button">← Back to all countries</button>
 <div id="chart" class="grid"></div>
</section>
<section data-pane="table" hidden><div class="vz-table" id="tbl"></div></section>
<footer class="vz-foot"><div class="txt">
 <p class="vz-missing" id="missing"></p>
 <p><b>Data source:</b> The Economist Big Mac Index (GDP-adjusted). Lines connect the measurements; periods of more than three years without a
 measurement are shaded grey. The world median and middle 50% are taken over all countries measured on each date.</p></div>
 <button class="vz-dl" id="dl" type="button">&#11015; Download CSV</button>
</footer>
</article>
</main>
<script>
__VIZ_JS__
const data=__DATA__, world=__WORLD__, NEVER=__NEVER__;
// why a country has a long gap, shown in the gap's hover box
const GAP_NOTE={'Israel':'Israel was not included in The Economist\'s<br>Big Mac Index between 2002 and 2009.'};
const POS='rgba(211,138,103,0.78)', NEG='rgba(121,175,211,0.78)';
const names=Object.keys(data);
const defaults=['Israel','China','Argentina','Switzerland','Brazil'].filter(n=>names.includes(n));
const dates=world.dates;
let di=dates.length-1;
const order=[...defaults];                       // selection order = default sort
const selected=new Set(defaults);
const $=id=>document.getElementById(id);
const mean=Object.fromEntries(names.map(n=>[n,data[n].values.reduce((a,b)=>a+b,0)/data[n].values.length]));
__PICKER_JS__
const picker=countryPicker({mount:$('picker'),countries:names.map(n=>({name:n,region:data[n].region})),
  selected,order,defaults,onChange:()=>drawAll()});
// ---- other controls
const slider=$('date');slider.max=dates.length-1;slider.value=di;
slider.oninput=()=>{di=+slider.value;drawSnapshot();moveMarkers()};
$('snap').addEventListener('toggle',()=>{drawSnapshot();moveMarkers()});
for(const id of ['shared','showBand','sort'])$(id).onchange=drawPanels;
$('showMed').onchange=()=>{drawSnapshot();drawPanels()};   // the median switch also controls the side-by-side tab, for every date
const pct=v=>{const r=Math.round(v);return (r>0?'+':'')+(r===0?0:r)+'%'};
const fmt=d=>new Date(d).toLocaleDateString('en-GB',{month:'short',year:'numeric'});

function valueAt(n,d){const s=data[n];let v=null,when=null;const t=Date.parse(d);
 for(let i=0;i<s.dates.length;i++){if(Date.parse(s.dates[i])<=t){v=s.values[i];when=s.dates[i]}else break}
 if(when&&t-Date.parse(when)>370*86400000)return null;return v===null?null:{v,when}}

// ---- side-by-side snapshot (inside the collapsible tab)
function drawSnapshot(){
 const d=dates[di];$('dateLabel').textContent=fmt(d);$('dateTitle').textContent=fmt(d);
 if(!$('snap').open)return;
 const rows=order.map(n=>({n,r:valueAt(n,d)})).filter(o=>o.r).sort((a,b)=>a.r.v-b.r.v);
 const missing=order.filter(n=>!valueAt(n,d));
 const med=world.med[di], x=rows.map(o=>o.r.v);
 const bound=Math.max(25,Math.ceil(Math.max(...x.map(Math.abs),Math.abs(med),1)*1.15/10)*10);
 const h=Math.max(170,66+rows.length*26);
 Plotly.react('snapshot',[{type:'bar',orientation:'h',y:rows.map(o=>o.n),x,marker:{color:x.map(v=>v>=0?POS:NEG)},
   text:x.map(pct),textposition:'outside',cliponaxis:false,hovertemplate:'<b>%{y}</b><br>%{x:+.1f}%<extra></extra>'}],
  {height:h,margin:{l:110,r:40,t:26,b:30},paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'Arial',size:15,color:'#243448'},showlegend:false,bargap:.35,
   xaxis:{range:[-bound,bound],ticksuffix:'%',zeroline:true,zerolinecolor:'#596779',zerolinewidth:1.3,gridcolor:'#edf0f3',fixedrange:true},
   yaxis:{fixedrange:true,automargin:true},
   shapes:$('showMed').checked?[{type:'line',x0:med,x1:med,yref:'paper',y0:0,y1:1,line:{color:'#243448',width:1.5,dash:'dash'}}]:[],
   annotations:($('showMed').checked?[{x:med,y:1,yref:'paper',yanchor:'bottom',text:'World median '+pct(med),showarrow:false,font:{size:14,color:'#465567'}}]:[]).concat(
     missing.length?[{x:0,y:0,xref:'paper',yref:'paper',xanchor:'left',yanchor:'top',yshift:-18,showarrow:false,
       text:'No data at this date: '+missing.join(', '),font:{size:14,color:'#8a96a3'}}]:[])
  },{displaylogo:false,responsive:true});
}

// ---- small multiples
function withGaps(xs,ys){const x=[],y=[];for(let i=0;i<xs.length;i++){
 if(i>0&&Date.parse(xs[i])-Date.parse(xs[i-1])>3*365.25*86400000){x.push(xs[i-1]);y.push(null)}
 x.push(xs[i]);y.push(ys[i])}return [x,y]}
function splitZero(xs,ys){let x=[],y=[];for(let i=0;i<ys.length;i++){const v=ys[i];
 if(i>0&&ys[i-1]*v<0){const a=Date.parse(xs[i-1]),b=Date.parse(xs[i]);x.push(new Date(a+(b-a)*(-ys[i-1])/(v-ys[i-1])).toISOString());y.push(0)}
 x.push(xs[i]);y.push(v)}return [x,y]}
const xRange=[dates[0],dates[dates.length-1]];
let focus=null;   // country shown alone and large, or null for the grid
$('back').onclick=()=>{focus=null;drawPanels();$('chart').scrollIntoView({block:'start',behavior:'smooth'})};
function sortedOrder(){const how=$('sort').value;
 if(how==='mean')return [...order].sort((a,b)=>mean[b]-mean[a]);
 if(how==='abc')return [...order].sort((a,b)=>a.localeCompare(b));
 return order}
function legend(){
 $('legend').innerHTML='<span><i class="sw" style="background:#d38a67"></i>Overvalued (+)</span><span><i class="sw" style="background:#79afd3"></i>Undervalued (−)</span>'
  +($('showBand').checked?'<span><i class="sw" style="background:rgba(126,87,194,0.35);outline:1px dotted #6a4caa"></i>Middle 50% of all countries</span>':'')
  +($('showMed').checked?'<span>- - World median</span>':'')
  +($('snap').open?'<span style="color:#c0392b">│ Selected date</span>':'')}
function drawPanels(){
 legend();
 const chart=$('chart');chart.querySelectorAll('.country-chart').forEach(e=>Plotly.purge(e));chart.innerHTML='';
 if(focus&&!order.includes(focus))focus=null;
 chart.classList.toggle('focus',!!focus);$('back').classList.toggle('on',!!focus);
 const chosen=focus?[focus]:sortedOrder();
 if(!chosen.length){chart.innerHTML='<p>Select at least one country from the Countries menu.</p>';return}
 const shared=$('shared').checked, med=$('showMed').checked, band=$('showBand').checked;
 const sharedBound=Math.max(25,Math.ceil(Math.max(...chosen.flatMap(n=>data[n].values.map(Math.abs)))*1.1/10)*10);
 for(const n of chosen){
  const big=!!focus;
  const s=data[n],card=document.createElement('div'),el=document.createElement('div');
  card.className='card';el.className='country-chart';
  if(!focus){const b=document.createElement('button');b.type='button';b.className='expand';b.textContent='⤢ Expand';card.append(b);
   card.onclick=()=>{focus=n;drawPanels();$('chart').scrollIntoView({block:'start',behavior:'smooth'})}}
  card.append(el);chart.append(card);
  // enlarged view: fit this country plus whatever reference layers are shown, so nothing is clipped
  const refVals=(band?world.q25.concat(world.q75):[]).concat(med?world.med:[]);
  const bound=big?Math.max(10,Math.ceil(Math.max(...s.values.map(Math.abs),...refVals.map(Math.abs))*1.1/10)*10)
             :shared?sharedBound:Math.max(10,Math.ceil(Math.max(...s.values.map(Math.abs))*1.15/5)*5);
  const [xg,yg]=withGaps(s.dates,s.values);
  const xz=[],yz=[];for(let i=0;i<xg.length;i++){if(yg[i]===null){xz.push(xg[i],xg[i+1]);yz.push(0,0)}else{xz.push(xg[i]);yz.push(yg[i])}}
  const [xf,yf]=splitZero(xz,yz);
  const gaps=[];for(let i=1;i<s.dates.length;i++)if(Date.parse(s.dates[i])-Date.parse(s.dates[i-1])>3*365.25*86400000)gaps.push([s.dates[i-1],s.dates[i]]);
  el._gaps=gaps.map(g=>({type:'rect',x0:g[0],x1:g[1],yref:'paper',y0:0,y1:1,fillcolor:'rgba(150,160,172,0.16)',line:{width:0},layer:'below',label:{text:'no data',textposition:'top center',font:{size:13,color:'#8a96a5'}}}));
  const tr=[];
  // the middle-50% band is purple with dotted edges, so it is never mistaken for a grey "no data" period
  if(band)tr.push({x:world.dates,y:world.q75,type:'scatter',mode:'lines',line:{width:1.2,color:'rgba(106,76,170,0.75)',dash:'dot'},hoverinfo:'skip'},
                  {x:world.dates,y:world.q25,type:'scatter',mode:'lines',line:{width:1.2,color:'rgba(106,76,170,0.75)',dash:'dot'},fill:'tonexty',fillcolor:'rgba(126,87,194,0.20)',hoverinfo:'skip'});
  tr.push({x:xf,y:yf.map(v=>Math.max(0,v)),type:'scatter',mode:'lines',line:{width:0},fill:'tozeroy',fillcolor:POS,hoverinfo:'skip'},
          {x:xf,y:yf.map(v=>Math.min(0,v)),type:'scatter',mode:'lines',line:{width:0},fill:'tozeroy',fillcolor:NEG,hoverinfo:'skip'});
  if(med)tr.push({x:world.dates,y:world.med,type:'scatter',mode:'lines',line:{color:'#243448',width:1.2,dash:'dash'},hovertemplate:'World median %{y:+.1f}%<extra></extra>'});
  tr.push({x:xg,y:yg,type:'scatter',mode:'lines',connectgaps:false,line:{color:'#34495e',width:2.5},hovertemplate:'<b>'+n+'</b><br>%{x|%b %Y}<br>%{y:+.1f}%<extra></extra>'});
  for(const g of gaps){                  // hover anywhere in a gap shows "Missing value"
   const a=Date.parse(g[0]),b=Date.parse(g[1]),xs=[];for(let t=a+182*86400000;t<b;t+=182*86400000)xs.push(new Date(t).toISOString().slice(0,10));
   const txt='<b>'+n+'</b><br>Missing value: no measurement<br>between '+fmt(g[0])+' and '+fmt(g[1])+(GAP_NOTE[n]?'<br><i>'+GAP_NOTE[n]+'</i>':'')+'<extra></extra>';
   tr.push({x:xs,y:xs.map(()=>0),type:'scatter',mode:'markers',marker:{size:14,opacity:0},hovertemplate:txt,showlegend:false});
  }
  const title=n+' <span style="font-size:14px;color:#8a96a3">· '+s.region+' · avg '+pct(mean[n])+'</span>';
  Plotly.newPlot(el,tr,{height:big?480:210,margin:big?{l:60,r:20,t:40,b:40}:{l:48,r:10,t:28,b:28},title:{text:title,x:0.03,font:{size:big?20:16}},
   paper_bgcolor:'white',plot_bgcolor:'white',showlegend:false,hovermode:'x unified',font:{family:'Arial',size:14,color:'#243448'},
   xaxis:{type:'date',range:xRange,tickformat:'%Y',dtick:big?'M24':'M60',gridcolor:'#edf0f3',fixedrange:!big},
   yaxis:{range:[-bound,bound],ticksuffix:'%',nticks:big?9:5,gridcolor:'#e9edf1',zeroline:true,zerolinecolor:'#596779',zerolinewidth:1.2,fixedrange:true},
   shapes:(el._gaps||[]).concat(markerShapes())},{displaylogo:false,responsive:true});
 }
}
function markerShapes(){return $('snap').open?[{type:'line',x0:dates[di],x1:dates[di],yref:'paper',y0:0,y1:1,line:{color:'#c0392b',width:1.2}}]:[]}
function moveMarkers(){legend();document.querySelectorAll('.country-chart').forEach(el=>Plotly.relayout(el,{shapes:(el._gaps||[]).concat(markerShapes())}));
 if(vzCurrent()==='table')drawTable();setMissing()}
function setMissing(){
 const d=dates[di], none=order.filter(n=>!valueAt(n,d)).sort(), gappy=order.filter(n=>{const t=data[n].dates;
   for(let i=1;i<t.length;i++)if(Date.parse(t[i])-Date.parse(t[i-1])>3*365.25*86400000)return true;return false}).sort();
 const parts=[];
 if(none.length)parts.push('No measurement around '+fmt(d)+' for: '+none.join(', ')+'.');
 if(gappy.length)parts.push('Periods without measurements (grey): '+gappy.join(', ')+'.');
 if(NEVER.length)parts.push('Not in this chart (no GDP-adjusted value): '+NEVER.join(', ')+'.');
 $('missing').textContent=parts.join(' ');
}
// ---- table view + CSV
const TCOLS=[{key:'country',label:'Country'},{key:'region',label:'Region'},
 {key:'v',label:'Valuation at selected date (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)},{key:'when',label:'Measured on'},
 {key:'avg',label:'Average, all years (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)},
 {key:'min',label:'Lowest (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)},{key:'max',label:'Highest (%)',fmt:v=>(v>0?'+':'')+v.toFixed(1)}];
function drawTable(){
 const d=dates[di];
 vzTable($('tbl'),TCOLS,order.map(n=>{const r=valueAt(n,d),vs=data[n].values;return {country:n,region:data[n].region,
   v:r?r.v:null,when:r?fmt(r.when):null,avg:mean[n],min:Math.min(...vs),max:Math.max(...vs)}}));
}
vzTabs(t=>{if(t==='table')drawTable();else document.querySelectorAll('.country-chart').forEach(el=>Plotly.Plots.resize(el))});
$('dl').onclick=()=>vzDownload('big_mac_currency_valuation.csv',
 [{key:'country',label:'Country'},{key:'region',label:'Region'},{key:'date',label:'Date'},{key:'v',label:'Valuation vs. US dollar (%)'}],
 [...order].sort().flatMap(n=>data[n].dates.map((d,i)=>({country:n,region:data[n].region,date:d,v:data[n].values[i]}))));
function drawAll(){drawSnapshot();drawPanels();setMissing();if(vzCurrent()==='table')drawTable()}
drawAll();
</script></body></html>'''

html = (html.replace('__VIZ_CSS__', VIZ_CSS).replace('__VIZ_JS__', VIZ_JS)
            .replace('__PICKER_CSS__', PICKER_CSS).replace('__PICKER_JS__', PICKER_JS)
            .replace('__NEVER__', json.dumps(never))
            .replace('__PLOTLY__', get_plotlyjs())
            .replace('__DATA__', json.dumps(data, ensure_ascii=True, allow_nan=False))
            .replace('__WORLD__', json.dumps(world, ensure_ascii=True, allow_nan=False)))
OUTPUT.write_text(html, encoding='utf-8')
print(f'Created {OUTPUT.name}: {len(data)} countries, {len(world["dates"])} reference dates')
