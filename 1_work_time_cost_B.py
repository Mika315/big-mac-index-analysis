"""Run next to data/processed/bigmac_clean.csv to build an offline map."""
from pathlib import Path
import json, urllib.request, webbrowser
import pandas as pd

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "data/processed/bigmac_clean.csv"
OUTPUT = HERE / "work_time_map.html"
ASSETS = HERE / "data/map_assets"
ASSETS.mkdir(exist_ok=True, parents=True)
DEFAULT_YEAR = 2024
MIN_COUNTRIES_PER_YEAR = 5

df = pd.read_csv(SOURCE, parse_dates=["date"])
bad_sa = df.name.eq("South Africa") & df.date.between("2016-01-01", "2017-07-01")
df.loc[bad_sa, ["hourly_wage", "minutes_work_avg_wage"]] = pd.NA
panel = (df.sort_values("date").groupby(["iso_a3","year"], as_index=False)
         .last().dropna(subset=["minutes_work_avg_wage"]))
counts = panel.groupby("year").name.nunique()
years = [int(y) for y in counts[counts >= MIN_COUNTRIES_PER_YEAR].index]
if not years:
    raise ValueError("No years with sufficient coverage")
panel = panel[panel.year.isin(years)].copy()
fields = dict(iso_a3="id",year="y",name="name",region="region",sub_region="sub",
              currency_code="currency",dollar_price="usd",local_price="price",
              hourly_wage="wage",minutes_work_avg_wage="m",gdp_per_capita="gdp",
              cpi_inflation_pct="infl",population="pop",wage_source="source",
              wage_interpolated="estimated")
panel = panel[list(fields)].rename(columns=fields)
panel["m"] = panel.m.map(lambda n: round(float(n),2))

def asset(name,url):
    file = ASSETS / name
    if not file.exists():
        with urllib.request.urlopen(url,timeout=60) as response:
            file.write_bytes(response.read())
    return file.read_text(encoding="utf-8")

cdn = "https://cdn.jsdelivr.net/npm/d3@7.9.0/"
d3 = asset("d3.min.js",cdn+"dist/d3.min.js")
license_text = asset("d3-license.txt",cdn+"LICENSE")
geo = json.loads(asset("world.geojson","https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"))
world = []
for f in geo["features"]:
    p = f["properties"]
    if p["ADM0_A3"] != "ATA":
        world.append(dict(type="Feature",id=p["ADM0_A3"],name=p["NAME"],
                          region=p["REGION_UN"],point=[p["LABEL_X"],p["LABEL_Y"]],
                          geometry=f["geometry"]))
html = r"""
<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Big Mac • Work minutes atlas</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f3;color:#123b35;font:14px Arial,sans-serif}main{max-width:1450px;margin:auto;padding:2vw}h1{font: bold clamp(27px,3vw,46px) Georgia;margin:10px 0}small,p,footer{color:#556d69;line-height:1.5}small{font-size:13px}header{font-weight:bold;letter-spacing:2px;font-size:12px;color:#087965}nav,.line{display:flex;gap:8px;align-items:center;flex-wrap:wrap}nav{margin:22px 0 14px}button,select{border:1px solid #d6e1dc;color:inherit;background:white;font:inherit;padding:9px 14px;border-radius:20px;cursor:pointer}button:hover,.hot{background:#fff0c7}button.active,#play{color:white;background:#105448}section{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:16px}article,aside,.time{background:white;border:1px solid #dde6df;border-radius:18px;padding:18px;min-width:0}article{display:flex;flex-direction:column;justify-content:space-between}h2{font-size:18px;margin:0 0 6px}.spread{justify-content:space-between}#map{width:100%;display:block
@media(max-width:900px){section{grid-template-columns:1fr}#rows{height:300px}.time{gap:6px;padding:10px}article,aside{padding:12px}nav button{padding:7px 10px}}

#bands{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
#bands button{border-radius:7px;padding:10px 9px;font-weight:600}
#bands i,.grey{display:inline-block;width:14px;height:14px;border-radius:4px;vertical-align:middle;margin-right:6px;border:1px solid #0001}
.grey{background:#d7deda}
.names text{font:600 14px Arial;text-anchor:middle;fill:#193e32;stroke:white;stroke-width:3px;paint-order:stroke;cursor:pointer}
.names text.hot{fill:#8c4200;stroke:#ffeaa3!important;stroke-width:4px!important}
.names line,.names circle{pointer-events:none}
#search{padding:10px;border-radius:7px;border:1px solid #bfcfc7;width:100%;font:inherit;margin:9px 0}
#rows{height:405px}.row{font-size:14px;min-height:36px}
.row.dim{opacity:1;color:#61756c}.row.dim i{opacity:.17}
.row.hot i{opacity:1}.row.hot{color:#123b35}
#map{overflow:hidden}#tip{font-size:13px}
@media(max-width:750px){.viewport{overflow:auto}#map.regional{min-width:850px}}

#tip.locked{pointer-events:auto;max-height:90vh;overflow:auto;border:2px solid #ffda88}
#closePin{padding:4px 10px;background:transparent;color:white;border-color:#ffffff80}
#tip .pinHead{color:#ffda88;margin-bottom:10px}
#toggleNames{padding:7px 14px}
#map [data-code]{cursor:pointer}
</style>
<main><header>BIG MAC INDEX &nbsp; / &nbsp; PURCHASING POWER</header>
<h1>How long does it take to earn a Big Mac?</h1>
<small>Minutes of work at the local average wage · Hover for details. Click a country or ranking row to pin its information.</small>
<div class="line spread"><nav id="regions"></nav><button id="toggleNames"></button></div>
<section><article>
<div class="line spread"><h2 id="title"></h2><small id="count"></small></div>

<div class="viewport"><svg id="map" viewBox="0 0 900 450" aria-label="Work minutes by country"><g></g></svg>
</div>
<div><div class="line spread"><b>Highlight by work time</b><small><i class="grey"></i>No data</small></div>
<div id="bands"></div><small>Choose a time range to highlight countries. Select All times to reset.</small></div>
</article><aside><div class="line spread"><h2>Country ranking</h2><select id="sort" aria-label="Sort countries"><option>Shortest first</option><option>Longest first</option><option>Name A–Z</option><option>Name Z–A</option></select></div>
<input id="search" type="search" placeholder="Find a country in this list" aria-label="Search ranking">
<small id="ranknote"></small><div id="rows"></div></aside></section>

<div class="time"><button id="play">▶ Play</button><strong id="year"></strong><small id="first"></small><input id="timeline" type="range" min="0" aria-label="Year"><small id="last"></small></div>
<footer>Last available work time by year. Each interval includes its lower bound only. Ranking uses all countries with data in the current view. Small locations use dots.<br>Sources: The Economist · OECD · ILO · World Bank · Natural Earth · D3.js</footer>
</main><div id="tip" hidden></div>
<script>/*D3*/</script>
<script>
