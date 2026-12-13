"""
Question 1B - Interactive Big Mac Work Time Map.

Features:
- Equal Earth world map
- Smooth animated regional zoom
- Interactive country ranking
- Alphabetical sorting
- Country search
- Work time range filtering
- Historical timeline
- Play / Pause animation
- Detailed hover information
- Click to pin country information
- Historical sparkline
"""

import json
import webbrowser
import urllib.request

from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

HERE = Path(__file__).resolve().parent

SOURCE = HERE / "data" / "processed" / "bigmac_clean.csv"

OUTPUT = HERE / "work_time_map.html"

ASSETS = HERE / "data" / "map_assets"

ASSETS.mkdir(
    parents=True,
    exist_ok=True
)

DEFAULT_YEAR = 2024

MIN_COUNTRIES_PER_YEAR = 5


# ============================================================
# 2. LOAD DATA
# ============================================================

df = pd.read_csv(
    SOURCE,
    parse_dates=["date"]
)


# ============================================================
# 3. DATA CLEANING
# ============================================================

# South Africa 2016-2017:
# Wrong hourly wage in the source (ILO).

bad_sa = (
    (df["name"] == "South Africa") &
    df["date"].between(
        "2016-01-01",
        "2017-07-01"
    )
)

df.loc[
    bad_sa,
    ["hourly_wage", "minutes_work_avg_wage"]
] = pd.NA


# ============================================================
# 4. ONE OBSERVATION PER COUNTRY PER YEAR
# ============================================================

# Same preprocessing as Question 1.

panel = (
    df.sort_values("date")
      .groupby(
          ["iso_a3", "year"],
          as_index=False
      )
      .last()
      .dropna(
          subset=["minutes_work_avg_wage"]
      )
)


# ============================================================
# 5. FILTER YEARS
# ============================================================

counts = panel.groupby("year")["name"].nunique()

years = sorted(
    int(y)
    for y in counts[
        counts >= MIN_COUNTRIES_PER_YEAR
    ].index
)

if not years:
    raise ValueError(
        "No years contain enough countries."
    )

panel = panel[
    panel["year"].isin(years)
].copy()

default_year = (
    DEFAULT_YEAR
    if DEFAULT_YEAR in years
    else years[-1]
)


# ============================================================
# 6. PREPARE DATA
# ============================================================

fields = {

    "iso_a3": "id",

    "year": "year",

    "name": "name",

    "region": "region",

    "sub_region": "subRegion",

    "currency_code": "currency",

    "dollar_price": "priceUSD",

    "local_price": "localPrice",

    "hourly_wage": "hourlyWage",

    "minutes_work_avg_wage": "minutes",

    "gdp_per_capita": "gdp",

    "cpi_inflation_pct": "inflation",

    "population": "population",

    "wage_source": "wageSource",

    "wage_interpolated": "interpolated"

}

panel = panel[
    list(fields)
].rename(columns=fields)

panel["year"] = panel["year"].astype(int)

panel["minutes"] = panel["minutes"].map(
    lambda value: round(float(value), 2)
)

panel = panel.sort_values(
    ["year", "minutes", "name"]
)

data_json = panel.to_json(
    orient="records",
    force_ascii=False
).replace("</", "<\\/")


# ============================================================
# 7. LOAD MAP ASSETS
# ============================================================

def load_asset(filename, url):

    file_path = ASSETS / filename

    if not file_path.exists():

        print(f"Downloading {filename}...")

        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "BigMacVisualization/1.0"
            }
        )

        with urllib.request.urlopen(
            request,
            timeout=60
        ) as response:

            content = response.read()

        file_path.write_bytes(content)

    return file_path.read_text(
        encoding="utf-8"
    )


D3_URL = (
    "https://cdn.jsdelivr.net/npm/"
    "d3@7.9.0/dist/d3.min.js"
)

MAP_URL = (
    "https://raw.githubusercontent.com/"
    "nvkelso/natural-earth-vector/master/"
    "geojson/ne_50m_admin_0_countries.geojson"
)

LICENSE_URL = (
    "https://cdn.jsdelivr.net/npm/"
    "d3@7.9.0/LICENSE"
)


d3_js = load_asset(
    "d3.min.js",
    D3_URL
)

d3_license = load_asset(
    "d3-license.txt",
    LICENSE_URL
)

geo = json.loads(
    load_asset(
        "world.geojson",
        MAP_URL
    )
)


# ============================================================
# 8. PREPARE GEOGRAPHICAL DATA
# ============================================================

world = []

for feature in geo["features"]:

    properties = feature["properties"]

    country_code = properties["ADM0_A3"]

    # Remove Antarctica.

    if country_code == "ATA":
        continue

    world.append({

        "type": "Feature",

        "id": country_code,

        "name": properties["NAME"],

        "point": [

            properties["LABEL_X"],

            properties["LABEL_Y"]

        ],

        "geometry": feature["geometry"]

    })


world_json = json.dumps(
    world,
    ensure_ascii=False,
    separators=(",", ":")
).replace("</", "<\\/")


# ============================================================
# 9. HTML DASHBOARD
# ============================================================

html = r"""
<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>
    Big Mac - Work Time Map
</title>

<script>
__D3__
</script>

<style>

/* ========================================================= */
/* GENERAL DESIGN                                            */
/* ========================================================= */

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: #f5f7fa;
    font-family: Arial, sans-serif;
    color: #243448;
    font-size: 14px;
}

main {
    max-width: 1500px;
    margin: auto;
    padding: 25px;
}

h1 {
    font-size: 28px;
    color: #1b5e20;
    text-align: center;
    margin: 8px 0;
}

h2 {
    font-size: 18px;
    margin: 0;
    color: #243448;
}

.subtitle {
    text-align: center;
    color: #596779;
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 22px;
}

button {
    background: white;
    border: 1px solid #cbd4df;
    color: #243448;
    border-radius: 7px;
    padding: 10px 16px;
    font: inherit;
    cursor: pointer;
    transition:
        background 0.2s,
        color 0.2s,
        border-color 0.2s;
}

button:hover {
    background: #e8f5e9;
}

button.active {
    background: #236c43;
    color: white;
    border-color: #236c43;
}

select {
    border: 1px solid #cbd4df;
    background: white;
    border-radius: 7px;
    padding: 8px;
    color: #243448;
    font-size: 13px;
    cursor: pointer;
}

input[type="range"] {
    accent-color: #236c43;
    cursor: pointer;
}


/* ========================================================= */
/* REGION BUTTONS                                            */
/* ========================================================= */

#regionButtons {
    display: flex;
    justify-content: center;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 18px;
}

#regionButtons button {
    min-width: 95px;
}


/* ========================================================= */
/* MAIN DASHBOARD LAYOUT                                     */
/* ========================================================= */

.layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 355px;
    gap: 16px;
}

.panel {
    background: white;
    border: 1px solid #dce2e8;
    border-radius: 12px;
    padding: 18px;
    min-width: 0;
}

.map-panel {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 12px;
}

#countryCount {
    font-size: 13px;
    color: #62736b;
}


/* ========================================================= */
/* WORLD MAP                                                 */
/* ========================================================= */

.map-viewport {
    width: 100%;
    overflow: hidden;
    background: white;
    border-radius: 8px;
}

#map {
    display: block;
    width: 100%;
    height: auto;
    overflow: hidden;
    background: white;
}

.country {
    stroke: #ffffff;
    stroke-width: 0.75px;
    vector-effect: non-scaling-stroke;
    cursor: pointer;
    transition:
        opacity 0.3s ease,
        fill 0.35s ease;
}

.country.highlight {
    stroke: #f39c12;
    stroke-width: 2.5px;
    opacity: 1 !important;
}

.country-marker {
    stroke: white;
    stroke-width: 0.8px;
    vector-effect: non-scaling-stroke;
    cursor: pointer;
    transition:
        opacity 0.3s ease,
        fill 0.35s ease;
}

.country-marker.highlight {
    stroke: #f39c12;
    stroke-width: 2.5px;
    opacity: 1 !important;
}


/* ========================================================= */
/* INTERACTIVE COLOR LEGEND                                  */
/* ========================================================= */

.legend-section {
    margin-top: 15px;
    border-top: 1px solid #e8ede9;
    padding-top: 15px;
}

.legend-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}

.legend-title {
    font-size: 15px;
    font-weight: bold;
}

#rangeButtons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 13px;
    margin-bottom: 12px;
}

#rangeButtons button {
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 10px 12px;
    font-size: 13px;
    font-weight: 600;
}

.color-square {
    display: inline-block;
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid rgba(0,0,0,0.08);
}

.no-data {
    display: flex;
    align-items: center;
    gap: 6px;
    color: #64748b;
    font-size: 12px;
}

.gray {
    background: #d7dcd9;
}

.note {
    font-size: 12px;
    color: #64748b;
    line-height: 1.5;
    margin-top: 8px;
}


/* ========================================================= */
/* COUNTRY RANKING                                           */
/* ========================================================= */

#search {
    width: 100%;
    padding: 11px;
    border: 1px solid #cbd4df;
    border-radius: 7px;
    font-size: 14px;
    margin-bottom: 10px;
}

#search:focus {
    outline: 2px solid #79b890;
}

#ranking {
    max-height: 475px;
    overflow-y: auto;
    margin-top: 12px;
    padding-right: 5px;
}

#ranking::-webkit-scrollbar {
    width: 6px;
}

#ranking::-webkit-scrollbar-thumb {
    background: #c5d5cb;
    border-radius: 5px;
}

.rank-row {
    display: grid;
    grid-template-columns: 23px 108px 1fr 53px;
    gap: 5px;
    align-items: center;
    padding: 7px 4px;
    min-height: 37px;
    cursor: pointer;
    border-radius: 5px;
    transition: background 0.2s;
}

.rank-row.highlight {
    background: #fff0cc;
    opacity: 1 !important;
}

.rank-number {
    color: #87938b;
    font-size: 12px;
}

.rank-name {
    font-size: 13px;
    overflow-wrap: anywhere;
}

.rank-bar {
    height: 13px;
    border-radius: 3px;
    transition:
        opacity 0.25s,
        width 0.4s;
}

.rank-value {
    text-align: right;
    font-size: 12px;
    font-weight: bold;
}

.rank-row.faded .rank-bar {
    opacity: 0.16;
}

.rank-row.faded {
    color: #84918a;
}

.rank-row.highlight .rank-bar {
    opacity: 1;
}

.rank-row.highlight {
    color: #243448;
}


/* ========================================================= */
/* TIME SLIDER                                               */
/* ========================================================= */

.time-panel {
    margin-top: 16px;
    display: flex;
    align-items: center;
    gap: 20px;
}

#yearSlider {
    flex: 1;
    min-width: 60px;
}

#yearLabel {
    font-size: 27px;
    color: #1b5e20;
    font-weight: bold;
}

#playButton {
    background: #236c43;
    border: none;
    color: white;
    min-width: 90px;
}

#playButton:hover {
    background: #174e31;
}

.year-edge {
    color: #64748b;
    font-size: 13px;
}


/* ========================================================= */
/* INFORMATION WINDOW                                        */
/* ========================================================= */

#tooltip {
    display: none;
    position: fixed;
    pointer-events: none;
    background: #143d31;
    color: white;
    border-radius: 15px;
    padding: 18px;
    width: min(315px, 94vw);
    box-shadow: 0 8px 30px rgba(0,0,0,0.25);
    z-index: 9999;
    font-size: 13px;
}

#tooltip.locked {
    pointer-events: auto;
    border: 2px solid #ffda83;
    max-height: 92vh;
    overflow-y: auto;
}

.pin-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    color: #ffda83;
}

#closePin {
    padding: 5px 10px;
    background: transparent;
    color: white;
    border: 1px solid #ffffff80;
    border-radius: 6px;
    cursor: pointer;
}

#closePin:hover {
    background: #34624e;
}

.tooltip-title {
    font-size: 21px;
    font-weight: bold;
    margin-bottom: 5px;
}

.tooltip-region {
    font-size: 12px;
    color: #bddccf;
    margin-bottom: 12px;
}

.tooltip-main {
    color: #ffda83;
    font-size: 30px;
    font-weight: bold;
}

.tooltip-description {
    color: #c5ded1;
    font-size: 12px;
    margin-top: 4px;
}

.tooltip-row {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    margin: 8px 0;
}

.tooltip-row strong {
    text-align: right;
}

.tooltip-divider {
    border-top: 1px solid #416b59;
    margin: 11px 0;
}

.tooltip-small {
    font-size: 11px;
    color: #bad9cd;
    margin-top: 8px;
}

.pin-hint {
    font-size: 12px;
    text-align: center;
    color: #ffda83;
    margin-top: 12px;
}

#sparkline {
    margin-top: 6px;
}


/* ========================================================= */
/* FOOTER                                                    */
/* ========================================================= */

.source {
    color: #69798a;
    font-size: 12px;
    line-height: 1.6;
    margin-top: 16px;
    margin-bottom: 20px;
}


/* ========================================================= */
/* RESPONSIVE DESIGN                                         */
/* ========================================================= */

@media (max-width: 950px) {

    .layout {
        grid-template-columns: 1fr;
    }

    #ranking {
        max-height: 350px;
    }

    main {
        padding: 12px;
    }

    h1 {
        font-size: 23px;
    }

    .panel {
        padding: 12px;
    }

    .time-panel {
        gap: 8px;
    }

    #playButton {
        min-width: 70px;
        padding: 8px;
    }

    #yearLabel {
        font-size: 22px;
    }

    #regionButtons button {
        min-width: auto;
        padding: 8px 12px;
    }

}

@media (prefers-reduced-motion: reduce) {

    * {
        transition: none !important;
    }

}

</style>

</head>

<body>

<main>

    <!-- DASHBOARD TITLE -->

    <h1>

        How Long Does It Take to Earn a Big Mac?

    </h1>

    <div class="subtitle">

        Explore how many minutes of work at the average
        local wage are required to afford one Big Mac.

        <br>

        Hover over a country for details.
        Click a country to pin its information.

    </div>


    <!-- REGION SELECTION -->

    <div id="regionButtons"></div>


    <!-- MAIN DASHBOARD -->

    <div class="layout">


        <!-- WORLD MAP -->

        <section class="panel map-panel">

            <div class="panel-header">

                <h2 id="mapTitle"></h2>

                <span id="countryCount"></span>

            </div>

            <div class="map-viewport">

                <svg
                    id="map"
                    viewBox="0 0 900 450"
                    aria-label="Big Mac work time world map">

                    <g id="mapGroup"></g>

                </svg>

            </div>


            <!-- INTERACTIVE COLOR LEGEND -->

            <div class="legend-section">

                <div class="legend-header">

                    <div class="legend-title">

                        Highlight by work time

                    </div>

                    <div class="no-data">

                        <span class="color-square gray"></span>

                        No data

                    </div>

                </div>

                <div id="rangeButtons"></div>

                <div class="note">

                    Select a time range to highlight countries.
                    Other countries will appear faded.
                    Select All times to reset.

                </div>

            </div>

        </section>


        <!-- COUNTRY RANKING -->

        <aside class="panel">

            <div class="panel-header">

                <h2>Country Ranking</h2>

                <select
                    id="sortSelect"
                    aria-label="Sort countries">

                    <option value="ascending">

                        Shortest first

                    </option>

                    <option value="descending">

                        Longest first

                    </option>

                    <option value="alphabetical">

                        Name A–Z

                    </option>

                    <option value="reverseAlphabetical">

                        Name Z–A

                    </option>

                </select>

            </div>

            <input
                type="search"
                id="search"
                placeholder="Search country..."
                aria-label="Search country"
            >

            <div class="note" id="rankingNote">

                Work minutes · #1 requires the least time.

            </div>

            <div id="ranking"></div>

        </aside>

    </div>


    <!-- TIME SLIDER -->

    <section class="panel time-panel">

        <button id="playButton">

            ▶ Play

        </button>

        <span id="yearLabel"></span>

        <span
            class="year-edge"
            id="firstYear">
        </span>

        <input
            type="range"
            id="yearSlider"
            step="1"
            aria-label="Year"
        >

        <span
            class="year-edge"
            id="lastYear">
        </span>

    </section>


    <!-- DATA SOURCES -->

    <div class="source">

        Sources: The Economist, OECD, ILO,
        World Bank and Natural Earth.

        <br>

        Last available work-time observation per country
        and year. Data coverage varies across years.

        <br>

        Each time range includes its lower bound.
        Rankings include all countries with available
        data in the selected region.

    </div>

</main>


<!-- COUNTRY INFORMATION WINDOW -->

<div id="tooltip"></div>


<script>

// ============================================================
// 10. LOAD DATA
// ============================================================

const data = __DATA__;

const world = __WORLD__;

const years = __YEARS__;

const defaultYear = __DEFAULT_YEAR__;

const minYear = years[0];

const maxYear = years[years.length - 1];


// ============================================================
// 11. GLOBAL VARIABLES
// ============================================================

let selectedYear = defaultYear;

let selectedRegion = "World";

let selectedRange = -1;

let animationTimer = null;

let worldData = [];

let currentData = [];

let globalLookup = new Map();

let regionalLookup = new Map();

let pinnedCountry = null;

let isZooming = false;

const width = 900;

const height = 450;

const tooltip = d3.select("#tooltip");

const mapGroup = d3.select("#mapGroup");

const yearSlider = document.getElementById("yearSlider");

yearSlider.min = 0;

yearSlider.max = years.length - 1;

yearSlider.value = years.indexOf(defaultYear);

document.getElementById("firstYear").textContent = minYear;

document.getElementById("lastYear").textContent = maxYear;


// ============================================================
// 12. COLOR SCALE AND WORK TIME RANGES
// ============================================================

const colors = [

    "#b7e3c0",

    "#6ac48d",

    "#27996a",

    "#116747",

    "#05372d"

];


const timeRanges = [

    {
        label: "Under 15 min",
        min: 0,
        max: 15
    },

    {
        label: "15–30 min",
        min: 15,
        max: 30
    },

    {
        label: "30–60 min",
        min: 30,
        max: 60
    },

    {
        label: "1–2 hours",
        min: 60,
        max: 120
    },

    {
        label: "2+ hours",
        min: 120,
        max: Infinity
    }

];


function getRangeIndex(minutes) {

    return d3.bisectRight(

        [15, 30, 60, 120],

        minutes

    );

}


function getColor(minutes) {

    return colors[getRangeIndex(minutes)];

}


function isInRange(country) {

    if (selectedRange === -1) {

        return true;

    }

    return getRangeIndex(

        country.minutes

    ) === selectedRange;

}


// ============================================================
// 13. CREATE RANGE BUTTONS
// ============================================================

const rangeContainer = document.getElementById(

    "rangeButtons"

);


const allButton = document.createElement("button");

allButton.textContent = "All times";

allButton.dataset.index = "-1";

allButton.classList.add("active");


allButton.addEventListener("click", () => {

    selectedRange = -1;

    updateRangeFilter();

});


rangeContainer.appendChild(allButton);


timeRanges.forEach((range, index) => {

    const button = document.createElement("button");

    button.dataset.index = index;


    button.innerHTML = `

        <span

            class="color-square"

            style="background:${colors[index]}">

        </span>

        ${range.label}

    `;


    button.addEventListener("click", () => {

        if (selectedRange === index) {

            selectedRange = -1;

        } else {

            selectedRange = index;

        }

        updateRangeFilter();

    });


    rangeContainer.appendChild(button);

});


// ============================================================
// 14. EQUAL EARTH WORLD MAP
// ============================================================

// A single projection is used for every region.
// This allows smooth movement between geographical areas.

const projection = d3.geoEqualEarth()

    .fitExtent(

        [

            [12, 12],

            [width - 12, height - 12]

        ],

        {

            type: "FeatureCollection",

            features: world

        }

    );


const geoPath = d3.geoPath(projection);


// ============================================================
// 15. GEOGRAPHICAL REGION SETTINGS
// ============================================================

// [West, South, East, North]

const regionBounds = {

    "World": null,

    "Europe": [

        -13,

        34,

        43,

        72

    ],

    "Asia": [

        23,

        -12,

        151,

        57

    ],

    "Americas": [

        -132,

        -56,

        -32,

        76

    ],

    "Africa": [

        -20,

        -36,

        55,

        38

    ],

    "Oceania": [

        110,

        -49,

        180,

        0

    ]

};


// ============================================================
// 16. DRAW WORLD MAP
// ============================================================

const countryPaths = mapGroup

    .selectAll(".country")

    .data(world)

    .join("path")

    .attr("class", "country")

    .attr("id", d => "country-" + d.id)

    .attr("d", geoPath);


// Small-country markers.

const markerCodes = [

    "ISR",

    "SGP",

    "BHR",

    "QAT",

    "HKG"

];


const markers = mapGroup

    .selectAll(".country-marker")

    .data(

        world.filter(d =>

            markerCodes.includes(d.id)

        )

    )

    .join("circle")

    .attr("class", "country-marker")

    .attr("cx", d => projection(d.point)[0])

    .attr("cy", d => projection(d.point)[1])

    .attr("r", 3.2);


// ============================================================
// 17. SMOOTH ZOOM VARIABLES
// ============================================================

// Camera position is stored as:
// [centerX, centerY, visibleWidth]

let currentView = [

    width / 2,

    height / 2,

    width

];


const ZOOM_DURATION = 1200;


// ============================================================
// 18. CALCULATE REGION CAMERA POSITION
// ============================================================

function calculateRegionView(region) {

    const bounds = regionBounds[region];


    // Return to the original world view.

    if (bounds === null) {

        return [

            width / 2,

            height / 2,

            width

        ];

    }


    const [west, south, east, north] = bounds;

    const points = [];


    // Sample the region boundary to account for projection
    // curvature and calculate accurate zoom bounds.

    const samples = 40;


    for (let i = 0; i <= samples; i++) {

        const fraction = i / samples;

        const longitude =

            west + (east - west) * fraction;

        const latitude =

            south + (north - south) * fraction;


        points.push(

            projection([longitude, south]),

            projection([longitude, north]),

            projection([west, latitude]),

            projection([east, latitude])

        );

    }


    const [x0, x1] = d3.extent(

        points,

        d => d[0]

    );


    const [y0, y1] = d3.extent(

        points,

        d => d[1]

    );


    const centerX = (x0 + x1) / 2;

    const centerY = (y0 + y1) / 2;


    const padding = 30;


    const scale = Math.min(

        (width - padding * 2) / (x1 - x0),

        (height - padding * 2) / (y1 - y0)

    );


    return [

        centerX,

        centerY,

        width / scale

    ];

}


// ============================================================
// 19. APPLY CAMERA POSITION
// ============================================================

function applyView(view) {

    currentView = view;


    const centerX = view[0];

    const centerY = view[1];

    const visibleWidth = view[2];


    const scale = width / visibleWidth;


    const translateX =

        width / 2 - centerX * scale;


    const translateY =

        height / 2 - centerY * scale;


    mapGroup.attr(

        "transform",

        `translate(${translateX},${translateY})
         scale(${scale})`

    );


    // Keep small-country markers at a constant screen size.

    markers.attr(

        "r",

        3.2 / scale

    );

}


// ============================================================
// 20. SMOOTH ANIMATED ZOOM
// ============================================================

function zoomToRegion(region) {

    const targetView = calculateRegionView(region);


    // Stop any unfinished zoom animation.

    mapGroup.interrupt("regionZoom");


    const startView = [...currentView];


    const sameView = startView.every(

        (value, index) =>

            Math.abs(value - targetView[index]) < 0.01

    );


    if (sameView) {

        applyView(targetView);

        isZooming = false;

        return;

    }


    // Respect system accessibility settings.

    const reduceMotion = window.matchMedia(

        "(prefers-reduced-motion: reduce)"

    ).matches;


    if (reduceMotion) {

        applyView(targetView);

        isZooming = false;

        return;

    }


    // D3 zoom interpolation creates a continuous
    // geographical movement between camera positions.

    const interpolateView = d3.interpolateZoom(

        startView,

        targetView

    );


    isZooming = true;


    mapGroup

        .transition("regionZoom")

        .duration(ZOOM_DURATION)

        .ease(d3.easeCubicInOut)

        .tween("camera", function() {

            return function(t) {

                const view = interpolateView(t);

                applyView(view);

            };

        })

        .on("end", function() {

            applyView(targetView);

            isZooming = false;

        })

        .on("interrupt", function() {

            isZooming = false;

        });

}


// ============================================================
// 21. CREATE REGION BUTTONS
// ============================================================

Object.keys(regionBounds).forEach(region => {

    const button = document.createElement("button");

    button.textContent = region;


    if (region === "World") {

        button.classList.add("active");

    }


    button.addEventListener("click", () => {

        if (selectedRegion === region) {

            return;

        }


        unpinCountry();

        selectedRegion = region;


        document.getElementById(

            "search"

        ).value = "";


        document

            .querySelectorAll("#regionButtons button")

            .forEach(btn => {

                btn.classList.remove("active");

            });


        button.classList.add("active");


        zoomToRegion(region);

        updateDashboard();

    });


    document

        .getElementById("regionButtons")

        .appendChild(button);

});


// ============================================================
// 22. NUMBER FORMATTING
// ============================================================

function formatNumber(value, digits = 2) {

    if (

        value === null ||

        value === undefined ||

        !Number.isFinite(value)

    ) {

        return "N/A";

    }


    return value.toLocaleString("en-US", {

        maximumFractionDigits: digits

    });

}


// ============================================================
// 23. LINKED HIGHLIGHTING
// ============================================================

function highlightCountry(code) {

    countryPaths

        .classed(

            "highlight",

            d => d.id === code

        );


    markers

        .classed(

            "highlight",

            d => d.id === code

        );


    d3.selectAll(".rank-row")

        .classed(

            "highlight",

            d => d.id === code

        );

}


function clearHighlight() {

    countryPaths.classed(

        "highlight",

        false

    );


    markers.classed(

        "highlight",

        false

    );


    d3.selectAll(".rank-row")

        .classed("highlight", false);

}


function hideTooltip() {

    if (pinnedCountry !== null) {

        return;

    }


    clearHighlight();

    tooltip.style("display", "none");

}


// ============================================================
// 24. TOOLTIP POSITION
// ============================================================

function positionTooltip(event) {

    const box = tooltip.node();

    let x;

    let y;


    if (pinnedCountry !== null) {

        x = pinnedCountry.x;

        y = pinnedCountry.y;

    } else {

        if (!event) return;


        x = event.clientX + 18;

        y = event.clientY - 80;


        if (

            x + box.offsetWidth >

            window.innerWidth - 10

        ) {

            x = event.clientX - box.offsetWidth - 18;

        }

    }


    x = Math.max(

        5,

        Math.min(

            x,

            window.innerWidth - box.offsetWidth - 5

        )

    );


    y = Math.max(

        5,

        Math.min(

            y,

            window.innerHeight - box.offsetHeight - 5

        )

    );


    tooltip

        .style("left", x + "px")

        .style("top", y + "px");

}


// ============================================================
// 25. PIN / UNPIN COUNTRY INFORMATION
// ============================================================

function pinCountry(event, feature) {

    event.stopPropagation();


    // Clicking the same country closes the information window.

    if (

        pinnedCountry !== null &&

        pinnedCountry.id === feature.id

    ) {

        unpinCountry();

        return;

    }


    // Ignore countries outside the selected region.

    if (

        !regionalLookup.has(feature.id) &&

        globalLookup.has(feature.id)

    ) {

        return;

    }


    unpinCountry();


    showCountryInfo(

        event,

        feature.id,

        feature.name

    );


    const box = tooltip.node().getBoundingClientRect();


    pinnedCountry = {

        id: feature.id,

        name: feature.name,

        x: box.left,

        y: box.top

    };


    tooltip.classed("locked", true);


    showCountryInfo(

        null,

        pinnedCountry.id,

        pinnedCountry.name

    );

}


function unpinCountry() {

    pinnedCountry = null;

    tooltip.classed("locked", false);

    tooltip.style("display", "none");

    clearHighlight();

}


// Close pinned information with Escape.

document.addEventListener("keydown", event => {

    if (event.key === "Escape") {

        unpinCountry();

    }

});


// Keep pinned information inside the screen.

window.addEventListener("resize", () => {

    if (pinnedCountry !== null) {

        positionTooltip(null);

    }

});


// ============================================================
// 26. COUNTRY INFORMATION WINDOW
// ============================================================

function showCountryInfo(event, code, countryName) {

    const country = regionalLookup.get(code);


    clearHighlight();

    highlightCountry(code);


    let content = "";


    // --------------------------------------------------------
    // Pinned information header
    // --------------------------------------------------------

    if (pinnedCountry !== null) {

        content += `

            <div class="pin-header">

                <strong>📌 Pinned</strong>

                <button id="closePin">

                    Close ×

                </button>

            </div>

        `;

    }


    // --------------------------------------------------------
    // Missing data
    // --------------------------------------------------------

    if (!country) {

        content += `

            <div class="tooltip-title">

                ${countryName} · ${selectedYear}

            </div>

            <div class="tooltip-region">

                ${globalLookup.has(code)

                    ? "Outside selected region"

                    : "No work-time data available"}

            </div>

        `;


        tooltip

            .style("display", "block")

            .html(content);


        if (pinnedCountry !== null) {

            document.getElementById(

                "closePin"

            ).onclick = unpinCountry;

        }


        positionTooltip(event);

        return;

    }


    // --------------------------------------------------------
    // Global ranking
    // --------------------------------------------------------

    const globalRanking = worldData.findIndex(

        d => d.id === country.id

    ) + 1;


    // --------------------------------------------------------
    // Regional ranking
    // --------------------------------------------------------

    const regionalData = worldData.filter(

        d => d.region === country.region

    );


    const regionalRanking = regionalData.findIndex(

        d => d.id === country.id

    ) + 1;


    // --------------------------------------------------------
    // Change compared with previous year
    // --------------------------------------------------------

    const previousYear = data.find(d =>

        d.id === country.id &&

        d.year === selectedYear - 1

    );


    let changeText = "N/A";

    let changeColor = "#ffffff";


    if (

        previousYear &&

        previousYear.minutes > 0

    ) {

        const change = (

            (

                country.minutes -

                previousYear.minutes

            ) / previousYear.minutes

        ) * 100;


        changeText =

            (change > 0 ? "+" : "") +

            change.toFixed(1) +

            "%";


        changeColor =

            change > 0

                ? "#ffb4a2"

                : change < 0

                    ? "#9be7b0"

                    : "#ffffff";

    }


    // --------------------------------------------------------
    // Historical information
    // --------------------------------------------------------

    const history = data

        .filter(d =>

            d.id === country.id

        )

        .sort((a, b) =>

            a.year - b.year

        );


    // --------------------------------------------------------
    // Tooltip HTML
    // --------------------------------------------------------

    content += `

        <div class="tooltip-title">

            ${country.name} · ${selectedYear}

        </div>

        <div class="tooltip-region">

            ${country.region}

            ${country.subRegion

                ? " | " + country.subRegion

                : ""}

        </div>

        <div class="tooltip-main">

            ${formatNumber(country.minutes)} min

        </div>

        <div class="tooltip-description">

            Work time required for one Big Mac

        </div>

        <div class="tooltip-divider"></div>

        <div class="tooltip-row">

            <span>Global ranking</span>

            <strong>

                ${globalRanking} / ${worldData.length}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>Regional ranking</span>

            <strong>

                ${regionalRanking} /

                ${regionalData.length}

            </strong>

        </div>

        <div class="tooltip-divider"></div>

        <div class="tooltip-row">

            <span>Big Mac price (USD)</span>

            <strong>

                ${country.priceUSD !== null

                    ? "$" + formatNumber(country.priceUSD)

                    : "N/A"}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>Local price</span>

            <strong>

                ${formatNumber(country.localPrice)}

                ${country.currency || ""}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>Average hourly wage</span>

            <strong>

                ${formatNumber(country.hourlyWage)}

                ${country.currency || ""}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>GDP per capita</span>

            <strong>

                ${country.gdp !== null

                    ? "$" + formatNumber(country.gdp, 0)

                    : "N/A"}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>Inflation</span>

            <strong>

                ${country.inflation !== null

                    ? formatNumber(country.inflation) + "%"

                    : "N/A"}

            </strong>

        </div>

        <div class="tooltip-row">

            <span>Population</span>

            <strong>

                ${country.population !== null

                    ? formatNumber(

                        country.population / 1000000,

                        1

                      ) + "M"

                    : "N/A"}

            </strong>

        </div>

        <div class="tooltip-divider"></div>

        <div class="tooltip-row">

            <span>Minutes vs. previous year</span>

            <strong style="color:${changeColor}">

                ${changeText}

            </strong>

        </div>

        <div class="tooltip-divider"></div>

        <strong>

            Work minutes over time

        </strong>

        <div id="sparkline"></div>

        <div class="tooltip-small">

            Wage source:

            ${country.wageSource || "N/A"}

            ${String(country.interpolated)

                .toLowerCase() === "true"

                ? " · Interpolated wage"

                : ""}

        </div>

    `;


    if (pinnedCountry === null) {

        content += `

            <div class="pin-hint">

                Click to pin this information

            </div>

        `;

    }


    tooltip

        .style("display", "block")

        .html(content);


    if (pinnedCountry !== null) {

        document.getElementById(

            "closePin"

        ).onclick = unpinCountry;

    }


    drawSparkline(history);

    positionTooltip(event);

}


// ============================================================
// 27. HISTORICAL SPARKLINE
// ============================================================

function drawSparkline(history) {

    const w = 275;

    const h = 85;


    const svg = d3.select("#sparkline")

        .append("svg")

        .attr(

            "viewBox",

            `0 0 ${w} ${h}`

        )

        .style("width", "100%");


    const x = d3.scaleLinear()

        .domain([minYear, maxYear])

        .range([10, w - 10]);


    const y = d3.scaleLinear()

        .domain([

            0,

            d3.max(history, d => d.minutes)

        ])

        .range([h - 22, 12]);


    // Missing years appear as gaps in the line.

    const series = d3.range(

        minYear,

        maxYear + 1

    ).map(year =>

        history.find(d => d.year === year)

    );


    const line = d3.line()

        .defined(d => d !== undefined)

        .x(d => x(d.year))

        .y(d => y(d.minutes));


    svg.append("path")

        .datum(series)

        .attr("fill", "none")

        .attr("stroke", "#91dfb7")

        .attr("stroke-width", 2)

        .attr("d", line);


    svg.selectAll("circle")

        .data(history)

        .join("circle")

        .attr("cx", d => x(d.year))

        .attr("cy", d => y(d.minutes))

        .attr("r", d =>

            d.year === selectedYear

                ? 4.5

                : 1.8

        )

        .attr("fill", d =>

            d.year === selectedYear

                ? "#ffda83"

                : "#91dfb7"

        );


    svg.append("text")

        .attr("x", 5)

        .attr("y", h - 3)

        .attr("fill", "#bad9cd")

        .attr("font-size", 11)

        .text(minYear);


    svg.append("text")

        .attr("x", w - 32)

        .attr("y", h - 3)

        .attr("fill", "#bad9cd")

        .attr("font-size", 11)

        .text(maxYear);

}


// ============================================================
// 28. MAP AND RANKING EVENTS
// ============================================================

function bindCountryEvents(selection) {

    selection

        .attr("data-code", d => d.id)


        .on("pointerenter", function(event, d) {

            if (pinnedCountry !== null) {

                return;

            }


            if (isZooming && this.closest("#map")) {

                return;

            }


            showCountryInfo(

                event,

                d.id,

                d.name

            );


            // Scroll ranking to highlighted country.

            if (this.closest("#map")) {

                const row = document.getElementById(

                    "rank-" + d.id

                );


                const container = document.getElementById(

                    "ranking"

                );


                if (row) {

                    const rowRect =

                        row.getBoundingClientRect();

                    const containerRect =

                        container.getBoundingClientRect();


                    const outsideVisibleArea =

                        rowRect.top < containerRect.top ||

                        rowRect.bottom > containerRect.bottom;


                    if (outsideVisibleArea) {

                        container.scrollTop +=

                            rowRect.top -

                            containerRect.top -

                            container.clientHeight / 2 +

                            row.offsetHeight / 2;

                    }

                }

            }

        })


        .on("pointermove", function(event, d) {

            if (

                pinnedCountry === null &&

                !isZooming

            ) {

                if (tooltip.style("display") === "none") {

                    showCountryInfo(

                        event,

                        d.id,

                        d.name

                    );

                }

                positionTooltip(event);

            }

        })


        .on("pointerleave", function() {

            if (pinnedCountry === null) {

                hideTooltip();

            }

        })


        .on("click", function(event, d) {

            if (isZooming && this.closest("#map")) {

                return;

            }

            pinCountry(event, d);

        });

}


bindCountryEvents(countryPaths);

bindCountryEvents(markers);


// ============================================================
// 29. UPDATE MAP COLORS
// ============================================================

function updateMap() {

    countryPaths

        .attr("fill", feature => {

            const country = regionalLookup.get(

                feature.id

            );


            if (country) {

                return getColor(country.minutes);

            }


            if (globalLookup.has(feature.id)) {

                return "#edf2ef";

            }


            return "#d7dcd9";

        });


    markers

        .style("display", feature =>

            regionalLookup.has(feature.id)

                ? null

                : "none"

        )

        .attr("fill", feature => {

            const country = regionalLookup.get(

                feature.id

            );


            return country

                ? getColor(country.minutes)

                : "#d7dcd9";

        });

}


// ============================================================
// 30. COUNTRY RANKING
// ============================================================

function updateRanking() {

    const ranking = d3.select("#ranking");


    ranking.selectAll("*").remove();


    const searchText = document

        .getElementById("search")

        .value

        .trim()

        .toLowerCase();


    const sorting = document

        .getElementById("sortSelect")

        .value;


    let sortedData = currentData.filter(country =>

        country.name

            .toLowerCase()

            .includes(searchText)

        ||

        country.id

            .toLowerCase() === searchText

    );


    // --------------------------------------------------------
    // Sorting options
    // --------------------------------------------------------

    if (sorting === "ascending") {

        sortedData.sort((a, b) =>

            a.minutes - b.minutes

        );

    }


    if (sorting === "descending") {

        sortedData.sort((a, b) =>

            b.minutes - a.minutes

        );

    }


    if (sorting === "alphabetical") {

        sortedData.sort((a, b) =>

            a.name.localeCompare(b.name, "en")

        );

    }


    if (sorting === "reverseAlphabetical") {

        sortedData.sort((a, b) =>

            b.name.localeCompare(a.name, "en")

        );

    }


    // --------------------------------------------------------
    // Empty results
    // --------------------------------------------------------

    if (sortedData.length === 0) {

        document.getElementById(

            "rankingNote"

        ).textContent = currentData.length === 0

            ? "No data for this region and year."

            : "No matching country found.";

        return;

    }


    document.getElementById(

        "rankingNote"

    ).textContent =

        "Work minutes · #1 requires the least time.";


    // Keep the same bar scale when searching.

    const maxValue = d3.max(

        currentData,

        d => d.minutes

    );


    const barScale = d3.scaleLinear()

        .domain([0, maxValue])

        .range([0, 100]);


    // --------------------------------------------------------
    // Create ranking rows
    // --------------------------------------------------------

    const rows = ranking

        .selectAll(".rank-row")

        .data(

            sortedData,

            d => d.id

        )

        .join("div")

        .attr("class", "rank-row")

        .attr(

            "id",

            d => "rank-" + d.id

        );


    // Rank remains based on work minutes.

    rows.append("div")

        .attr("class", "rank-number")

        .text(d =>

            currentData.indexOf(d) + 1

        );


    // Country name.

    rows.append("div")

        .attr("class", "rank-name")

        .text(d => d.name);


    // Horizontal bar.

    rows.append("div")

        .attr("class", "rank-bar")

        .style("background", d =>

            getColor(d.minutes)

        )

        .style("width", d =>

            barScale(d.minutes) + "%"

        );


    // Exact number of minutes.

    rows.append("div")

        .attr("class", "rank-value")

        .text(d =>

            formatNumber(d.minutes)

        );


    bindCountryEvents(rows);


    document.getElementById(

        "ranking"

    ).scrollTop = 0;

}


// ============================================================
// 31. UPDATE RANGE FILTER
// ============================================================

function updateRangeFilter() {

    if (pinnedCountry === null) {

        hideTooltip();

    }


    // Map opacity.

    countryPaths

        .style("opacity", feature => {

            const country = regionalLookup.get(

                feature.id

            );


            if (!country) {

                return 1;

            }


            return isInRange(country)

                ? 1

                : 0.17;

        });


    // Small-country marker opacity.

    markers

        .style("opacity", feature => {

            const country = regionalLookup.get(

                feature.id

            );


            if (!country) {

                return 1;

            }


            return isInRange(country)

                ? 1

                : 0.17;

        });


    // Ranking opacity.

    d3.selectAll(".rank-row")

        .classed(

            "faded",

            d => !isInRange(d)

        );


    // Selected time range button.

    document

        .querySelectorAll("#rangeButtons button")

        .forEach(button => {

            const active =

                Number(button.dataset.index)

                === selectedRange;


            button.classList.toggle(

                "active",

                active

            );


            button.setAttribute(

                "aria-pressed",

                active

            );

        });


    // Number of countries in range.

    const visibleCount = currentData.filter(

        d => isInRange(d)

    ).length;


    document.getElementById(

        "countryCount"

    ).textContent =

        selectedRange === -1

            ? `${currentData.length} countries with data`

            : `${visibleCount} of ${currentData.length}
               countries in range`;


    // Keep pinned information visible.

    if (pinnedCountry !== null) {

        showCountryInfo(

            null,

            pinnedCountry.id,

            pinnedCountry.name

        );

    }

}


// ============================================================
// 32. UPDATE ENTIRE DASHBOARD
// ============================================================

function updateDashboard() {

    if (pinnedCountry === null) {

        hideTooltip();

    }


    // All available countries in selected year.

    worldData = data

        .filter(country =>

            country.year === selectedYear

        )

        .sort((a, b) =>

            a.minutes - b.minutes ||

            a.name.localeCompare(b.name)

        );


    // Selected geographical region.

    currentData = worldData.filter(country =>

        selectedRegion === "World" ||

        country.region === selectedRegion

    );


    // Global lookup.

    globalLookup = new Map(

        worldData.map(country => [

            country.id,

            country

        ])

    );


    // Regional lookup.

    regionalLookup = new Map(

        currentData.map(country => [

            country.id,

            country

        ])

    );


    // Map title.

    document.getElementById(

        "mapTitle"

    ).textContent =

        `${selectedRegion} · ${selectedYear}`;


    // Selected year.

    document.getElementById(

        "yearLabel"

    ).textContent = selectedYear;


    yearSlider.value = years.indexOf(selectedYear);


    // Update linked elements.

    updateMap();

    updateRanking();

    updateRangeFilter();

}


// ============================================================
// 33. COUNTRY SEARCH
// ============================================================

document.getElementById("search")

    .addEventListener("input", () => {

        updateRanking();

        updateRangeFilter();

    });


// ============================================================
// 34. COUNTRY SORTING
// ============================================================

document.getElementById("sortSelect")

    .addEventListener("change", () => {

        updateRanking();

        updateRangeFilter();

    });


// ============================================================
// 35. TIME SLIDER
// ============================================================

yearSlider.addEventListener("input", function() {

    stopAnimation();

    selectedYear = years[Number(this.value)];

    updateDashboard();

});


// ============================================================
// 36. STOP ANIMATION
// ============================================================

function stopAnimation() {

    clearInterval(animationTimer);

    animationTimer = null;


    document.getElementById(

        "playButton"

    ).textContent = "▶ Play";

}


// ============================================================
// 37. PLAY / PAUSE ANIMATION
// ============================================================

document.getElementById("playButton")

    .addEventListener("click", function() {

        if (animationTimer !== null) {

            stopAnimation();

            return;

        }


        // Restart from the first available year.

        if (selectedYear === maxYear) {

            selectedYear = minYear;

            updateDashboard();

        }


        this.textContent = "Ⅱ Pause";


        animationTimer = setInterval(() => {

            const currentIndex = years.indexOf(

                selectedYear

            );


            if (currentIndex >= years.length - 1) {

                stopAnimation();

                return;

            }


            selectedYear = years[currentIndex + 1];

            updateDashboard();


            if (selectedYear === maxYear) {

                stopAnimation();

            }

        }, 1500);

    });


// ============================================================
// 38. INITIALIZE DASHBOARD
// ============================================================

applyView(currentView);

updateDashboard();

</script>

</body>

</html>
"""


# ============================================================
# 39. INSERT DATA INTO HTML
# ============================================================

html = (

    html.replace(
        "__DATA__",
        data_json
    )

    .replace(
        "__WORLD__",
        world_json
    )

    .replace(
        "__YEARS__",
        json.dumps(years)
    )

    .replace(
        "__DEFAULT_YEAR__",
        str(default_year)
    )

    .replace(
        "__D3__",
        d3_js
    )

)


# ============================================================
# 40. INCLUDE D3 LICENSE
# ============================================================

html += (

    "\n<!--\n"

    + d3_license

    + "\n-->\n"

)


# ============================================================
# 41. SAVE HTML FILE
# ============================================================

OUTPUT.write_text(
    html,
    encoding="utf-8"
)

print(

    f"Created {OUTPUT.name}: "

    f"{panel['name'].nunique()} countries, "

    f"years {years[0]}-{years[-1]}"

)

print(f"Default year: {default_year}")

print(f"Output path: {OUTPUT}")


# ============================================================
# 42. OPEN IN BROWSER
# ============================================================

if __name__ == "__main__":

    webbrowser.open(
        OUTPUT.as_uri()
    )
