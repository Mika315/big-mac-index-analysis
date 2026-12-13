 const series=d3.range(years[0],years.at(-1)+1).map(y=>history.find(d=>d.y===y));
 const pair=(s,v)=>'<div class="line spread"><span>'+s+'</span><b>'+v+'</b></div>';
 tip.innerHTML+='<strong>'+fmt(a.m)+' min</strong> · '+a.region+
 pair('World rank', (all.indexOf(a)+1)+' / '+all.length)+
 pair('Regional rank', (all.filter(d=>d.region===a.region).indexOf(a)+1)+' / '+all.filter(d=>d.region===a.region).length)+
 pair('Big Mac',fmt(a.price)+' '+a.currency+' · $'+fmt(a.usd))+
 pair('Hourly wage',fmt(a.wage)+' '+a.currency)+pair('GDP per capita',a.gdp?'$'+fmt(Math.round(a.gdp)):'—')+
 pair('Population',a.pop?fmt(a.pop/1e6)+'M':'—')+pair('Inflation',a.infl==null?'—':fmt(a.infl)+'%')+
 pair('Minutes vs. prior year',prev?d3.format('+.1%')(a.m/prev.m-1):'—')+
 '<small>Minutes · '+years[0]+'–'+years.at(-1)+' · peak '+fmt(d3.max(history,d=>d.m))+'</small><svg viewBox="0 0 258 56"><path style="stroke:#83d5bc;stroke-width:2" fill="none" d="'+line(series)+'"/>'+history.map(d=>'<circle cx="'+X(d.y)+'" cy="'+Y(d.m)+'" r="'+(d===a?4:1.4)+'" fill="'+(d===a?'orange':'white')+'"/>').join('')+'</svg><small>'+a.source+' · '+(a.sub||'')+(a.estimated?' · interpolated wage':'')+'</small>'+(a.m>1000?'<br>⚠ Extreme value. Verify wage units.':'');
 }
 if(e?.currentTarget.closest('#map')){
 const row=document.querySelector('.row.hot'),box=$('rows');
 if(row)box.scrollTop+=row.getBoundingClientRect().top-box.getBoundingClientRect().top-box.clientHeight/2;
 }
 tip.hidden=false;
 if(pinned){
  tip.classList.add('locked');
  tip.insertAdjacentHTML('afterbegin','<div class="line spread pinHead"><b>Pinned</b><button id="closePin">Close ×</button></div>');
  $('closePin').onclick=unpin;
  tip.style.left=Math.max(4,Math.min(innerWidth-tip.offsetWidth-5,pinned.x))+'px';
  tip.style.top=Math.max(4,Math.min(innerHeight-tip.offsetHeight-5,pinned.y))+'px';
  return;
 }
 tip.style.left=Math.max(3,e.clientX<innerWidth/2?e.clientX+14:e.clientX-tip.offsetWidth-14)+'px';
 tip.style.top=Math.max(3,Math.min(innerHeight-tip.offsetHeight-5,e.clientY-70))+'px';
}

function unpin(){
 pinned=null;
 $('tip').classList.remove('locked');
 clearHover();
}
function pin(e,d){
 if(pinned?.id===d.id){unpin();return}
 if(!list.some(a=>a.id===d.id)&&all.some(a=>a.id===d.id))return;
 unpin();
 show(e,d.id,d.name);
 const rect=$('tip').getBoundingClientRect();
 pinned={id:d.id,name:d.name,x:rect.x,y:rect.y};
 show(null,d.id,d.name);
}
function bind(s){
 s.attr('data-code',d=>d.id)
  .on('pointerenter',(e,d)=>{if(!pinned)show(e,d.id,d.name)})
  .on('pointerleave',()=>{if(!pinned)clearHover()})
  .on('click',pin);
}
document.addEventListener('keydown',e=>{if(e.key==='Escape')unpin()});
window.addEventListener('resize',()=>{if(pinned)show(null,pinned.id,pinned.name)});
bind(shapes);bind(dots);
function filter(){
 clearHover();

 [...$('bands').children].forEach((b,i)=>{b.classList.toggle('active',i===selected+1);b.setAttribute('aria-pressed',i===selected+1)});
 labels.selectAll('text').style('fill',f=>list.some(d=>d.id===f.id)?null:'#607069');
 $('count').textContent=list.filter(inside).length+' of '+list.length+' in range';
 const lookup=new Map(list.map(a=>[a.id,a]));
 for(const s of [shapes,dots])s.attr('fill',f=>lookup.has(f.id)?color(lookup.get(f.id).m):all.some(a=>a.id===f.id)?'#f3f5f4':'#d7deda').classed('dim',f=>lookup.has(f.id)&&!inside(lookup.get(f.id)));
 dots.style('display',f=>lookup.has(f.id)?null:'none');
 d3.selectAll('.row').classed('dim',d=>!inside(d));
 if(pinned)show(null,pinned.id,pinned.name);
}
function render(){

 year=years[+$('timeline').value];$('year').textContent=year;
 all=data.filter(a=>a.y===year).sort((a,b)=>a.m-b.m);
 list=all.filter(a=>region==='World'||a.region===region);
 $('title').textContent=region+' · '+year;
 for(const b of $('regions').children)b.classList.toggle('active',region===b.textContent);
 const cap=Math.min(500,d3.max(list,d=>d.m)||1);
 $('ranknote').textContent=list.length?'Minutes · #1 = shortest'+(list.some(d=>d.m>500)?' · // capped at 500':''):'No data for this region and year';

 const q=$('search').value.trim().toLowerCase();
 const shown=list.filter(a=>a.name.toLowerCase().includes(q)||a.id.toLowerCase()===q);
 const mode=$('sort').selectedIndex;
 if(mode>=2)shown.sort((a,b)=>a.name.localeCompare(b.name,'en'));
 if(mode%2)shown.reverse();
 if(!shown.length&&list.length)$('ranknote').textContent='No match in '+region+' for '+year;
 const rows=d3.select('#rows').selectAll('.row').data(shown,d=>d.id).join('div').attr('class','row').html(a=>'<small>'+(list.indexOf(a)+1)+'</small><span>'+a.name+'</span><i style="background:'+color(a.m)+';width:'+Math.min(100,100*a.m/cap)+'%"></i><b>'+(a.m>500?'// ':'')+fmt(a.m)+'</b>');
 bind(rows);$('rows').scrollTop=0;filter();
}

$('search').oninput=render;
$('sort').onchange=render;
function stop(){clearInterval(timer);timer=null;$('play').textContent='▶ Play'}
$('timeline').oninput=()=>{stop();render()};
$('play').onclick=()=>{
 if(timer)return stop();

 if(year===years.at(-1)){$('timeline').value=0;render()}
 $('play').textContent='Ⅱ Pause';
 timer=setInterval(()=>{$('timeline').value=years.indexOf(year)+1;render();if(year===years.at(-1))stop()},1500);
};
zoom();render();
</script></html>
"""
html = (html.replace("/*DATA*/",panel.to_json(orient="records"))
        .replace("/*WORLD*/",json.dumps(world,separators=(",",":")))
        .replace("/*YEARS*/",json.dumps(years))
        .replace("/*DEFAULT*/",str(DEFAULT_YEAR if DEFAULT_YEAR in years else years[-1]))
        .replace("/*D3*/",d3))
OUTPUT.write_text(html+"\n<!-- "+license_text+" -->",encoding="utf-8")
print("Created",OUTPUT)
if __name__ == "__main__":
    webbrowser.open(OUTPUT.as_uri())
