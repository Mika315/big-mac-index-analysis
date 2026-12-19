'''Question 3 - Currency valuation over time.

"Is the local currency over- or undervalued against the US dollar, and how has
this changed over the years?"

For each selected country the chart shows two lines in US dollars:
  solid  = actual Big Mac price (dollar_price)
  dashed = expected ("fair") price implied by the GDP-adjusted Big Mac Index,
           expected = actual / (1 + USD_adjusted)
The shaded area between them is the valuation gap: actual above expected means the
currency is overvalued, actual below expected means it is undervalued.
Hover shows both prices, the GDP-adjusted valuation in percent, and the
median valuation of all countries with data on that date (one value per country).

Reads data/processed/bigmac_clean.csv, writes 3_currency_valuation.html next to this
script and opens it in the browser.
'''
import json
import webbrowser
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'data' / 'processed' / 'bigmac_clean.csv'
OUTPUT = HERE / '3_currency_valuation.html'
DEFAULT_COUNTRIES = ['Switzerland', 'Japan', 'Israel']
PALETTE = px.colors.qualitative.Dark24 + px.colors.qualitative.Alphabet + px.colors.qualitative.Light24

# ---------------------------------------------------------------- data
df = pd.read_csv(SOURCE, parse_dates=['date'])

# Median of the GDP-adjusted valuations for all available countries per date.
# Give each country equal weight, even if a country has duplicate records.
country_date = (df.dropna(subset=['date', 'iso_a3', 'USD_adjusted'])
                  .groupby(['date', 'iso_a3'], as_index=False)['USD_adjusted']
                  .median())
world = country_date.groupby('date')['USD_adjusted'].agg(
    world_median='median', world_count='size')

df = df.dropna(subset=['dollar_price', 'USD_adjusted']).sort_values('date').copy()
df = df.join(world, on='date')
df['expected_price'] = df['dollar_price'] / (1 + df['USD_adjusted'])
df['valuation_pct'] = 100 * df['USD_adjusted']
df['world_median_pct'] = 100 * df['world_median']
countries = sorted(df['name'].unique())

# ---------------------------------------------------------------- figure
def rgba(hex_color, alpha):
    h = hex_color.lstrip('#')
    return 'rgba({},{},{},{})'.format(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)

fig = go.Figure()
meta = []
for i, name in enumerate(countries):
    g = df[df['name'] == name]
    color = PALETTE[i % len(PALETTE)]
    selected = name in DEFAULT_COUNTRIES
    meta.append({'name': name, 'color': color, 'selected': selected})
    hover_data = g[['dollar_price', 'expected_price', 'valuation_pct',
                    'world_median_pct', 'world_count']].to_numpy()
    hover_values = (
        'Actual price: $%{customdata[0]:.2f}<br>'
        'Expected price: $%{customdata[1]:.2f}<br>'
        'Currency valuation: %{customdata[2]:+.1f}%<br>'
        'Median valuation (available countries): %{customdata[3]:+.1f}%<br>'
        'Countries in median: %{customdata[4]:.0f}<extra></extra>')
    fig.add_trace(go.Scatter(
        x=g['date'], y=g['dollar_price'], mode='lines', fill='none', visible=selected,
        name=f'{name} — Actual', legendgroup=name,
        line=dict(color=color, dash='solid', width=4),
        customdata=hover_data,
        hovertemplate=f'{name} | Actual<br>%{{x|%b %Y}}<br>' + hover_values))
    fig.add_trace(go.Scatter(
        x=g['date'], y=g['expected_price'], mode='lines', fill='tonexty',
        fillcolor=rgba(color, 0.16), visible=selected,
        name=f'{name} — Expected', legendgroup=name,
        line=dict(color=color, dash='dash', width=4),
        customdata=hover_data,
        hovertemplate=f'{name} | Expected<br>%{{x|%b %Y}}<br>' + hover_values))
fig.update_layout(
    template='plotly_white', title='Big Mac currency valuation over time', height=460,
    margin=dict(l=60, r=18, t=55, b=50), font=dict(size=14), hovermode='closest',
    showlegend=False, autosize=True,
    xaxis=dict(title='Year', tickformat='%Y'),
    yaxis=dict(title='Price (USD)', rangemode='tozero', tickprefix='$'))
chart = fig.to_html(full_html=False, include_plotlyjs=True, div_id='valuation-chart',
                    config={'responsive': True, 'displaylogo': False})

# ---------------------------------------------------------------- page
CSS = '''
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;font:15px Arial,sans-serif;color:#203040}.layout{display:grid;grid-template-columns:195px minmax(0,1fr);gap:10px;padding:10px;max-width:1080px;margin:0 auto}.panel,.main{background:white;border:1px solid #dce2e7;border-radius:12px;padding:12px;min-width:0}h2{font-size:19px;margin:0 0 12px}input[type=search]{width:100%;padding:10px;border:1px solid #adb7c0;border-radius:6px;margin-bottom:10px}button{background:white;border:1px solid #adb7c0;border-radius:5px;padding:7px;cursor:pointer}button:hover{background:#eef2f5}.buttons{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}#countries{max-height:400px;overflow:auto}label{display:flex;align-items:center;gap:9px;padding:7px 3px;cursor:pointer}label[hidden]{display:none}label:hover{background:#f3f5f7}input[type=checkbox]{width:17px;height:17px;accent-color:#345e84}.dot{width:11px;height:11px;border-radius:50%;flex:none}.legend{display:flex;gap:12px;flex-wrap:wrap;padding:4px 6px}.sample{display:inline-block;width:36px;border-top:4px solid #455463;vertical-align:middle;margin-right:7px}.dashed{border-top-style:dashed}.options{display:flex;flex-wrap:wrap;gap:4px 18px;padding:4px 6px;border-bottom:1px solid #e4e8eb}.options label{font-size:13px}#selected{display:flex;gap:8px;flex-wrap:wrap;padding:10px 12px}.chip{display:flex;align-items:center;gap:6px;border:1px solid #dce2e7;border-radius:20px;padding:5px 10px}.muted{color:#64717c;font-size:13px;line-height:1.5}#count{margin:8px 0}.empty{padding:10px;color:#64717c}@media(max-width:750px){.layout{grid-template-columns:1fr;padding:8px}#countries{max-height:210px}}
'''

SCRIPT = '''
const list=document.getElementById('countries'), search=document.getElementById('search'), graph=document.getElementById('valuation-chart');
const boxes=[]; const chips=document.getElementById('selected');
countries.forEach((c,i)=>{const row=document.createElement('label');const cb=document.createElement('input');cb.type='checkbox';cb.checked=c.selected;cb.setAttribute('aria-label',c.name);const dot=document.createElement('span');dot.className='dot';dot.style.background=c.color;row.append(cb,dot,document.createTextNode(c.name));list.append(row);boxes.push({cb,row});cb.addEventListener('change',()=>{c.selected=cb.checked;update();});});
function update(){let visible=countries.flatMap(c=>[c.selected,c.selected]);Plotly.restyle(graph,{visible:visible});chips.replaceChildren();countries.filter(c=>c.selected).forEach(c=>{const chip=document.createElement('span');chip.className='chip';const dot=document.createElement('span');dot.className='dot';dot.style.background=c.color;chip.append(dot,document.createTextNode(c.name));chips.append(chip);});const n=countries.filter(c=>c.selected).length;document.getElementById('count').textContent=n+' of '+countries.length+' selected';if(!n)chips.textContent='Select countries to display their prices.';}
search.addEventListener('input',()=>boxes.forEach((b,i)=>b.row.hidden=!countries[i].name.toLowerCase().includes(search.value.toLowerCase())));
function setAll(fn){countries.forEach((c,i)=>{c.selected=fn(c);boxes[i].cb.checked=c.selected;});update();}
document.getElementById('log-scale').onchange=function(){Plotly.relayout(graph,{'yaxis.type':this.checked?'log':'linear','yaxis.autorange':true,'yaxis.rangemode':this.checked?'normal':'tozero','yaxis.title.text':this.checked?'Price (USD, log scale)':'Price (USD)'});};
document.getElementById('all').onclick=()=>setAll(()=>true);document.getElementById('clear').onclick=()=>setAll(()=>false);document.getElementById('reset').onclick=()=>{document.getElementById('log-scale').checked=false;document.getElementById('log-scale').onchange();setAll(c=>['Switzerland','Japan','Israel'].includes(c.name));};update();
'''

html = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>Big Mac currency valuation</title><style>' + CSS + '</style></head><body>'
    '<div class="layout"><aside class="panel"><h2>Select countries</h2>'
    '<input id="search" type="search" placeholder="Search countries" aria-label="Search countries">'
    '<div class="buttons"><button id="all">Select all</button><button id="clear">Clear all</button>'
    '<button id="reset">Reset</button></div><div id="count" class="muted"></div><div id="countries"></div></aside>'
    '<main class="main"><div class="options">'
    '<label><input type="checkbox" id="log-scale"> Logarithmic USD axis</label></div>'
    '<div class="legend"><span><i class="sample"></i>Actual price</span>'
    '<span><i class="sample dashed"></i>Expected price</span></div>'
    '<div id="selected"></div>' + chart +
    '<p class="muted">Expected price = actual price / (1 + GDP-adjusted USD valuation). '
    'Hover to see the valuation (%) and the median of all countries with data on that date. '
    'Log scale emphasizes relative differences, not absolute dollar gaps. '
    'The translucent area between each country’s two lines highlights the price gap. '
    'Each country has its own color. Source: bigmac_clean.csv.</p></main></div>'
    '<script>\nconst countries = ' + json.dumps(meta) + ';' + SCRIPT + '</script></body></html>'
)

OUTPUT.write_text(html, encoding='utf-8')
print(f'Created {OUTPUT.name}: {len(countries)} countries')

if __name__ == '__main__':
    webbrowser.open(OUTPUT.as_uri())
