"""Shared look and helpers for the team's visualizations.

Every chart page uses the same frame (like Our World in Data):
    one white card = green title + subtitle + Chart / Table tabs + controls + chart + footer
    footer = missing-data note + "Data source: ..." line.

VIZ_CSS  - styles for the frame, tabs, table, footer and the red question-mark help bubble.
VIZ_JS   - small helpers:
    vzTabs(onShow)                      Chart / Table tabs; onShow('chart'|'table') is called on switch
    vzTable(el, columns, rows)          sortable HTML table (click a header to sort)
    help bubbles (<details class="help">) and popups close when you click anywhere else or press Esc
"""

VIZ_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f5f7fa;color:#243448;font:15px Arial,sans-serif}
main{max-width:1500px;margin:6px auto;padding:0 8px}
.vz-card{background:#fff;border:1px solid #dce2e8;border-radius:12px;padding:12px 18px 10px;text-align:left}
.vz-head{display:flex;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:10px}
.vz-head .txt{flex:1 1 420px;min-width:0}
.vz-title{font-size:23px;line-height:1.25;margin:0 0 4px;color:#1B5E20;text-align:left}
.vz-sub{margin:0;color:#596779;line-height:1.45;text-align:left;max-width:900px}
.vz-tabs{display:inline-flex;border:1px solid #cbd4df;border-radius:8px;overflow:hidden}
.vz-tabs button{border:0;border-radius:0;margin:0;padding:6px 14px;background:#fff;font:inherit;cursor:pointer;color:#465567}
.vz-tabs button+button{border-left:1px solid #cbd4df}
.vz-tabs button.on{background:#e8f3e9;color:#1B5E20;font-weight:bold}
.vz-controls{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px;padding:8px 0 10px;border-bottom:1px solid #edf0f3;margin-bottom:8px}
.vz-controls .sep{width:1px;height:22px;background:#dce2e8}
[data-pane][hidden]{display:none}
.vz-table{max-height:620px;overflow:auto;border:1px solid #edf0f3;border-radius:8px}
.vz-table table{border-collapse:collapse;width:100%;font-size:14px}
.vz-table th,.vz-table td{padding:6px 10px;border-bottom:1px solid #edf0f3;text-align:right;white-space:nowrap}
.vz-table th:first-child,.vz-table td:first-child{text-align:left}
.vz-table th{position:sticky;top:0;background:#f5f7fa;cursor:pointer;user-select:none;color:#243448}
.vz-table th:hover{background:#e8f3e9}
.vz-table th .ar{color:#2E7D32;margin-left:4px}
.vz-table tr:hover td{background:#fafcfa}
.vz-table td.na{color:#9aa5b1;font-style:italic}
.vz-foot{display:flex;align-items:flex-end;gap:14px;border-top:1px solid #edf0f3;margin-top:8px;padding-top:8px}
.vz-foot .txt{flex:1;min-width:0;font-size:13px;color:#596779;line-height:1.5}
.vz-foot p{margin:2px 0}
.vz-missing{color:#7b8794;font-style:italic}
/* "Who is missing?" - the list of countries without data opens only on request */
details.vz-miss{position:relative;display:inline-block}
details.vz-miss:has(#missing:empty){display:none}
details.vz-miss>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;padding:3px 11px;border:1px solid #cbd4df;border-radius:999px;color:#5b6876;font-size:12px;background:#fff}
details.vz-miss>summary::-webkit-details-marker{display:none}
details.vz-miss>summary::before{content:"ⓘ";font-size:13px}
details.vz-miss>summary:hover,details.vz-miss[open]>summary{border-color:#2E5E3A;color:#2E5E3A}
details.vz-miss .mh{display:block;font-weight:700;color:#2E5E3A;margin-bottom:2px}
details.vz-miss .mt{display:block}
details.vz-miss .mg{color:#7b8794}
details.vz-miss .msep{display:block;border-top:1px solid #e3e8ee;margin:8px 0}
details.vz-miss>.vz-missing{position:absolute;left:0;bottom:calc(100% + 6px);z-index:40;width:max-content;max-width:min(520px,80vw);margin:0;padding:9px 12px;background:#fff;border:1px solid #d5dce4;border-radius:10px;box-shadow:0 6px 20px rgba(0,0,0,.12);font-style:normal;color:#3d4954;line-height:1.45}
:focus-visible{outline:3px solid #FFC72C;outline-offset:2px}
/* red question mark + help bubble */
.help{position:relative;display:inline-block}
.help summary{list-style:none;cursor:pointer;width:30px;height:30px;border-radius:50%;background:#DA291C;color:#fff;font-weight:900;
  display:flex;align-items:center;justify-content:center;box-shadow:0 2px 6px rgba(218,41,28,.35);user-select:none}
.help summary::-webkit-details-marker{display:none}
.help[open] summary{background:#B81F15}
.help .bubble{position:absolute;right:0;top:40px;width:320px;background:#fff;border:1px solid #e6dccb;border-radius:12px;padding:10px 14px;
  box-shadow:0 8px 24px rgba(0,0,0,.16);font-size:14px;line-height:1.5;z-index:60;color:#243448}
.vz-qhelp{margin-left:auto;align-self:center}
.vz-qhelp summary{width:26px;height:26px;font-size:14px}
.help .bubble ul{margin:0;padding-left:18px}.help .bubble li{margin:3px 0}.help .bubble b{color:#1B5E20}
"""

VIZ_JS = r"""
// "Who is missing?" box in two parts: countries that are never in the chart, and a general note with a count
// for the current year/date (no list of names). Leaves the box empty (and so hidden) when there is nothing to say.
function vzMissing(el, o){
  const esc=t=>String(t).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  let h='';
  if(o.never&&o.never.length)h+='<span class="mh">Never in this chart</span><span class="mt">'+o.never.map(esc).join(', ')+' <span class="mg">· '+esc(o.neverWhy)+'</span></span>';
  if(o.count){
    if(h)h+='<span class="msep"></span>';
    h+='<span class="mh">'+esc(o.title)+'</span><span class="mt">'+esc(o.text)+'</span><span class="mt mg">'+esc(o.count)+'</span>';
  }
  el.innerHTML=h;
}
function vzTabs(onShow){
  const btns=[...document.querySelectorAll('.vz-tabs button')];
  btns.forEach(b=>b.onclick=()=>{btns.forEach(x=>x.classList.toggle('on',x===b));
    document.querySelectorAll('[data-pane]').forEach(p=>p.hidden=p.dataset.pane!==b.dataset.tab);
    onShow&&onShow(b.dataset.tab)});
}
const vzCurrent=()=>{const b=document.querySelector('.vz-tabs button.on');return b?b.dataset.tab:'chart'};
function vzTable(el,cols,rows){
  // cols: [{key,label,fmt?}] ; rows: [{key:value}] ; click a header to sort
  let sortKey=el._sortKey||cols[0].key, dir=el._dir||1;
  const val=v=>v===null||v===undefined||Number.isNaN(v)?null:v;
  function render(){
    const r=[...rows].sort((a,b)=>{const x=val(a[sortKey]),y=val(b[sortKey]);if(x===null)return 1;if(y===null)return -1;
      return (typeof x==='string'?x.localeCompare(y):x-y)*dir});
    el.innerHTML='<table><thead><tr>'+cols.map(c=>'<th scope="col" data-k="'+c.key+'">'+c.label+
      (c.key===sortKey?'<span class="ar">'+(dir>0?'▲':'▼')+'</span>':'')+'</th>').join('')+'</tr></thead><tbody>'+
      r.map(o=>'<tr>'+cols.map(c=>{const v=val(o[c.key]);return v===null?'<td class="na">no data</td>':'<td>'+(c.fmt?c.fmt(v):v)+'</td>'}).join('')+'</tr>').join('')+
      '</tbody></table>';
    el.querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;dir=k===sortKey?-dir:1;sortKey=k;el._sortKey=k;el._dir=dir;render()});
  }
  if(!rows.length){el.innerHTML='<p style="padding:12px;color:#7b8794">Select countries from the Countries menu.</p>';return}
  render();
}
// help bubbles close when clicking anywhere else, or with Esc
document.addEventListener('click',e=>{document.querySelectorAll('details.help[open],details.vz-miss[open]').forEach(d=>{if(!d.contains(e.target))d.open=false})});
document.addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelectorAll('details.help[open],details.vz-miss[open]').forEach(d=>d.open=false)});
"""

# "How to use" text for the red ? next to each chart's Chart/Table tabs
HELP = {
    "t1": """<ul>
      <li><b>Countries</b>: choose countries or whole regions.</li>
      <li><b>Year</b> slider or <b>▶ Play</b>: move through the years.</li>
      <li><b>Table</b> tab: the same numbers as a table.</li>
      <li><b>How many Big Macs?</b> opens the calculator.</li>
      </ul>""",
    "t3a": """<ul>
      <li><b>Countries</b>: choose countries or whole regions.</li>
      <li><b>Year</b> slider or <b>▶ Play</b>: move through the years.</li>
      <li><b>Colour by</b>: currency or region.</li>
      <li><b>Main group / Show all</b>: zoom level. Hover a circle for details.</li>
      <li><b>Table</b> tab: the same numbers as a table.</li>
      </ul>""",
    "t4": """<ul>
      <li><b>Countries</b>: choose countries or whole regions; <b>Sort by</b> orders the charts.</li>
      <li>Tick <b>World median</b> or <b>Middle 50% band</b> to compare with the world.</li>
      <li><b>Click a chart</b> to enlarge it; <b>← Back</b> returns.</li>
      <li><b>Side by side</b>: compare all countries at one date.</li>
      <li><b>Table</b> tab: the same numbers as a table.</li>
      </ul>""",
    "rank": """<ul>
      <li><b>Leaderboard</b>: choose your country and a year to see its place.</li>
      <li>Click any row to jump to that country.</li>
      <li><b>Higher or Lower</b>: click the flag with the more expensive Big Mac.</li>
      </ul>""",
}


def help_html(key):
    """Red question mark with a short how-to bubble, placed next to the chart's tabs."""
    return ('<details class="help vz-qhelp"><summary aria-label="How to use this chart">?</summary>'
            f'<div class="bubble">{HELP[key]}</div></details>')


DATA_SOURCES = ("The Economist Big Mac Index; World Bank (inflation, GDP per capita); "
                "OECD and ILO (wages).")
