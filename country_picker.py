"""Shared country picker used by the team's visualizations.

A "Countries (n of N)" button that opens a popup menu: search box, Select all /
Clear all / Reset, and the countries grouped by region (A-Z inside each region),
with a checkbox per region that adds or removes the whole region.

Usage inside a generated HTML page:
    <style> ... PICKER_CSS ... </style>
    <div id="picker"></div>
    <script> PICKER_JS
      const picker = countryPicker({mount: document.getElementById('picker'),
          countries: [{name: 'Israel', region: 'Asia'}, ...],
          selected: mySet, defaults: ['Israel', ...], onChange: draw});
    </script>
Countries may also be given as {id, name, region}; `selected` then holds the ids.
Call picker.sync() after changing `selected` from outside the menu.
"""

PICKER_CSS = """
.cp{position:relative;display:inline-block}
.cp-btn{font:inherit;font-weight:bold;background:#fff;border:1px solid #cbd4df;border-radius:5px;padding:5px 10px;cursor:pointer;color:inherit;margin:0}
.cp-btn::after{content:" \\25BE";font-size:14px}
.cp-btn:hover{background:#edf2f7}
.cp-menu{display:none;position:absolute;left:0;top:calc(100% + 6px);z-index:50;width:300px;background:#fff;border:1px solid #dce2e8;
  border-radius:9px;box-shadow:0 10px 28px rgba(36,52,72,.18);padding:12px;text-align:left;font-weight:normal}
.cp.open .cp-menu{display:block}
.cp-menu input[type=search]{width:100%;padding:7px;border:1px solid #cbd4df;border-radius:5px;margin:0 0 8px;font:inherit}
.cp-actions{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:6px}
.cp-actions button{font:inherit;font-size:16px;background:#fff;border:1px solid #cbd4df;border-radius:5px;padding:4px 8px;cursor:pointer;margin:0}
.cp-actions button:hover{background:#edf2f7}
.cp-list{max-height:330px;overflow:auto}
.cp-region{display:flex;align-items:center;gap:6px;margin:10px 0 2px;padding:3px 4px;border-radius:5px;cursor:pointer;
  font-size:15px;font-weight:bold;letter-spacing:.05em;text-transform:uppercase;color:#465567;background:#f1f4f7}
.cp-region:hover{background:#e6ecf2}
.cp-region .cnt{margin-left:auto;font-weight:normal;letter-spacing:0;text-transform:none;color:#7b8794}
.cp-list label{display:block;padding:3px 0 3px 18px;cursor:pointer;font-size:18px}
.cp-list label.cp-region{display:flex;padding:4px 6px}
.cp-list input[type=checkbox]{accent-color:#2E7D32}
.cp-list [hidden]{display:none}
"""

PICKER_JS = r"""
function countryPicker(o){
  // each country: {name, region} or {id, name, region}; `selected` holds the id (or the name when there is no id)
  const keyOf=c=>c.id!==undefined?c.id:c.name;
  const all=o.countries.map(keyOf);
  const regionOf=Object.fromEntries(o.countries.map(c=>[keyOf(c),c.region||'Other']));
  const nameOf=Object.fromEntries(o.countries.map(c=>[keyOf(c),c.name]));
  const regions=[...new Set(all.map(n=>regionOf[n]))].sort();
  const byRegion=r=>all.filter(n=>regionOf[n]===r).sort((a,b)=>nameOf[a].localeCompare(nameOf[b]));
  const add=n=>{if(o.order){if(!o.order.includes(n))o.order.push(n)}o.selected.add(n)};
  const root=document.createElement('div');root.className='cp';
  root.innerHTML='<button type="button" class="cp-btn"></button><div class="cp-menu">'
    +'<input type="search" placeholder="Search countries" aria-label="Search countries">'
    +'<div class="cp-actions"><button type="button" data-a="all">Select all</button><button type="button" data-a="clear">Clear all</button><button type="button" data-a="reset">Reset</button></div>'
    +'<div class="cp-list"></div></div>';
  o.mount.append(root);
  const btn=root.querySelector('.cp-btn'), list=root.querySelector('.cp-list');
  const drop=n=>{o.selected.delete(n);if(o.order){const i=o.order.indexOf(n);if(i>=0)o.order.splice(i,1)}};
  for(const r of regions){
    // region row: one click adds the whole region, a second click removes it (partly selected = "-")
    const h=document.createElement('label');h.className='cp-region';h.dataset.region=r;
    const rc=document.createElement('input');rc.type='checkbox';rc.className='cp-rc';rc.dataset.region=r;
    rc.setAttribute('aria-label','Select or remove all of '+r);
    const t=document.createElement('span');t.textContent=r;
    const cnt=document.createElement('span');cnt.className='cnt';
    rc.onchange=()=>{const all=byRegion(r).every(n=>o.selected.has(n));byRegion(r).forEach(all?drop:add);sync()};
    h.append(rc,t,cnt);list.append(h);
    for(const n of byRegion(r)){
      const l=document.createElement('label'),cb=document.createElement('input');
      cb.type='checkbox';cb.dataset.country=n;l.dataset.region=r;
      cb.onchange=()=>{if(cb.checked)add(n);else drop(n);label();o.onChange()};
      l.append(cb,document.createTextNode(' '+nameOf[n]));list.append(l);
    }
  }
  function label(){btn.textContent=(o.label||'Countries')+' ('+o.selected.size+' of '+all.length+')';
    for(const rc of list.querySelectorAll('.cp-rc')){const ns=byRegion(rc.dataset.region),k=ns.filter(n=>o.selected.has(n)).length;
      rc.checked=k===ns.length;rc.indeterminate=k>0&&k<ns.length;rc.parentNode.querySelector('.cnt').textContent=k+' / '+ns.length}}
  function sync(){for(const cb of list.querySelectorAll('input[data-country]'))cb.checked=o.selected.has(cb.dataset.country);label();o.onChange()}
  root.querySelector('input[type=search]').oninput=e=>{const q=e.target.value.toLowerCase();
    list.querySelectorAll('label').forEach(l=>l.hidden=!l.textContent.toLowerCase().includes(q));
    list.querySelectorAll('.cp-region').forEach(h=>h.hidden=![...list.querySelectorAll('label[data-region="'+h.dataset.region+'"]')].some(l=>!l.hidden))};
  root.querySelector('[data-a=all]').onclick=()=>{regions.forEach(r=>byRegion(r).forEach(add));sync()};
  root.querySelector('[data-a=clear]').onclick=()=>{o.selected.clear();if(o.order)o.order.length=0;sync()};
  root.querySelector('[data-a=reset]').onclick=()=>{o.selected.clear();if(o.order)o.order.length=0;(o.defaults||[]).forEach(add);sync()};
  btn.onclick=e=>{e.stopPropagation();root.classList.toggle('open')};
  btn.setAttribute('aria-haspopup','true');
  document.addEventListener('click',e=>{if(!root.contains(e.target))root.classList.remove('open')});   // click anywhere else closes
  document.addEventListener('keydown',e=>{if(e.key==='Escape')root.classList.remove('open')});
  for(const cb of list.querySelectorAll('input[data-country]'))cb.checked=o.selected.has(cb.dataset.country);label();
  return {sync,label};
}
"""
