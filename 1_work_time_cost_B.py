"""
Work time to afford one Big Mac - Interactive World Map.

Features:
* Interactive choropleth world map.
* Automatic zoom by geographical region.
* Linked horizontal country ranking chart.
* Work minutes range filtering with opacity changes.
* Year slider and Play/Pause animation.
* Detailed country information on hover.
* Historical sparkline inside tooltip.
* Consistent data preprocessing with Question 1.

Reads:
    data/processed/bigmac_clean.csv

Writes:
    work_time_map.html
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

ASSETS.mkdir(parents=True, exist_ok=True)

MIN_COUNTRIES_PER_YEAR = 5

DEFAULT_YEAR = 2024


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
# Wrong hourly wage in the source (ILO) -> missing.
# Same cleaning process as Question 1.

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
# 4. ONE READING PER COUNTRY PER YEAR
# ============================================================

# Last available observation of each year.
# Consistent with the other visualization.

panel = (
    df.sort_values("date")
      .groupby(["iso_a3", "year"], as_index=False)
      .last()
      .dropna(subset=["minutes_work_avg_wage"])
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
# 6. PREPARE DATA FOR THE MAP
# ============================================================

yearly = panel.rename(columns={

    "minutes_work_avg_wage": "minutes",

    "dollar_price": "price_usd",

    "currency_code": "currency",

    "gdp_per_capita": "gdp",

    "cpi_inflation_pct": "inflation"

}).copy()


yearly = yearly[[

    "iso_a3",
    "year",
    "name",
    "region",
    "sub_region",
    "minutes",
    "price_usd",
    "local_price",
    "currency",
    "hourly_wage",
    "gdp",
    "inflation",
    "population",
    "wage_source",
    "wage_interpolated"

]].copy()


yearly["year"] = yearly["year"].astype(int)

yearly["minutes"] = yearly["minutes"].map(
    lambda value: round(float(value), 2)
)

yearly = yearly.sort_values(
    ["year", "minutes", "name"]
)

data_json = yearly.to_json(
    orient="records",
    force_ascii=False
).replace("</", "<\\/")


# ============================================================
# 7. DOWNLOAD AND CACHE MAP ASSETS
# ============================================================

D3_URL = (
    "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"
)

MAP_URL = (
    "https://raw.githubusercontent.com/"
    "nvkelso/natural-earth-vector/master/"
    "geojson/ne_50m_admin_0_countries.geojson"
)

LICENSE_URL = (
    "https://cdn.jsdelivr.net/npm/d3@7.9.0/LICENSE"
)

D3_FILE = ASSETS / "d3.min.js"

MAP_FILE = ASSETS / "world.geojson"

LICENSE_FILE = ASSETS / "d3-license.txt"


def load_asset(url, file_path):

    if not file_path.exists():

        print(f"Downloading {file_path.name}...")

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

    return file_path.read_text(encoding="utf-8")


d3_js = load_asset(D3_URL, D3_FILE)

d3_license = load_asset(
    LICENSE_URL,
    LICENSE_FILE
)

world_geojson = json.loads(
    load_asset(MAP_URL, MAP_FILE)
)


# Remove Antarctica and unnecessary geographical attributes.

world_features = []

for feature in world_geojson["features"]:

    properties = feature["properties"]

    country_code = properties["ADM0_A3"]

    if country_code == "ATA":
        continue

    world_features.append({

        "type": "Feature",

        "id": country_code,

        "name": properties["NAME"],

        "geometry": feature["geometry"]

    })


world_json = json.dumps(
    world_features,
    ensure_ascii=False,
    separators=(",", ":")
).replace("</", "<\\/")


# ============================================================
# 8. HTML DASHBOARD
# ============================================================

html = r"""
<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>
    Work Time to Afford a Big Mac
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
    max-width: 1450px;
    margin: 20px auto;
    padding: 0 20px;
}

h1 {
    font-size: 27px;
    color: #1b5e20;
    text-align: center;
    margin: 10px 0;
}

h2 {
    font-size: 18px;
    color: #243448;
    margin: 0;
}

.subtitle {
    text-align: center;
    color: #596779;
    font-size: 14px;
    margin-bottom: 24px;
}

button {
    background: white;
    border: 1px solid #cbd4df;
    color: #243448;
    padding: 9px 16px;
    border-radius: 7px;
    font: inherit;
    cursor: pointer;
    transition: all 0.2s;
}

button:hover {
    background: #e8f5e9;
}

button.active {
    background: #2e7d32;
    color: white;
    border-color: #2e7d32;
}

input[type="range"] {
    accent-color: #2e7d32;
    cursor: pointer;
}


/* ========================================================= */
/* REGION BUTTONS                                            */
/* ========================================================= */

.region-controls {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 9px;
    margin-bottom: 18px;
}


/* ========================================================= */
/* DASHBOARD LAYOUT                                          */
/* ========================================================= */

.layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 350px;
    gap: 16px;
}

.panel {
    background: white;
    border: 1px solid #dce2e8;
    border-radius: 12px;
    padding: 18px;
    min-width: 0;
}

.panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
}

.map-panel {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

#countryCount {
    font-size: 13px;
    color: #607568;
}


/* ========================================================= */
/* WORLD MAP                                                 */
/* ========================================================= */

#map {
    width: 100%;
    display: block;
    overflow: hidden;
    background: white;
}

.country {
    stroke: #ffffff;
    stroke-width: 0.7px;
    vector-effect: non-scaling-stroke;
    cursor: pointer;
    transition: opacity 0.25s;
}

.country.highlight {
    stroke: #f39c12;
    stroke-width: 2.5px;
    opacity: 1 !important;
}

.country-marker {
    stroke: #ffffff;
    stroke-width: 0.8px;
    vector-effect: non-scaling-stroke;
    cursor: pointer;
}

.country-marker.highlight {
    stroke: #f39c12;
    stroke-width: 2.5px;
    opacity: 1 !important;
}


/* ========================================================= */
/* COLOR LEGEND                                              */
/* ========================================================= */

.legend {
    margin-top: 12px;
}

.legend-title {
    font-size: 14px;
    font-weight: bold;
    margin-bottom: 9px;
}

.legend-gradient {
    height: 14px;
    width: 100%;
    border-radius: 5px;
    background: linear-gradient(
        to right,
        #e5f5e0,
        #c7e9c0,
        #74c476,
        #31a354,
        #006d2c,
        #00441b
    );
}

.legend-labels {
    display: flex;
    justify-content: space-between;
    margin-top: 6px;
    color: #53665b;
    font-size: 12px;
}

.legend-extra {
    display: flex;
    gap: 20px;
    flex-wrap: wrap;
    margin-top: 12px;
    font-size: 12px;
    color: #65756b;
}

.legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
}

.legend-box {
    width: 15px;
    height: 15px;
    border-radius: 3px;
}

.no-data-box {
    background: #d7dcd9;
}

.faded-box {
    background: #2e7d32;
    opacity: 0.2;
}

.outside-box {
    background: #f0f3f1;
    border: 1px solid #dce2e8;
}


/* ========================================================= */
/* WORK MINUTES FILTER                                       */
/* ========================================================= */

.range-section {
    border-top: 1px solid #e4e9e6;
    margin-top: 20px;
    padding-top: 16px;
}

.range-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}

#rangeText {
    font-size: 15px;
    font-weight: bold;
    color: #2e7d32;
}

.range-controls {
    display: flex;
    gap: 20px;
    align-items: center;
    flex-wrap: wrap;
    margin-top: 15px;
}

.range-group {
    display: flex;
    align-items: center;
    gap: 8px;
    flex: 1;
    min-width: 150px;
}

.range-group input {
    flex: 1;
    min-width: 70px;
    width: 100%;
}

.range-value {
    min-width: 40px;
    font-weight: bold;
    color: #2e7d32;
}

.quick-ranges {
    display: flex;
    gap: 7px;
    flex-wrap: wrap;
    margin-top: 15px;
}

.quick-ranges button {
    font-size: 12px;
    padding: 6px 12px;
}

.note {
    color: #64748b;
    font-size: 12px;
    margin-top: 10px;
    line-height: 1.5;
}


/* ========================================================= */
/* COUNTRY RANKING                                           */
/* ========================================================= */

#ranking {
    max-height: 545px;
    overflow-y: auto;
    padding-right: 5px;
    margin-top: 12px;
}

#ranking::-webkit-scrollbar {
    width: 6px;
}

#ranking::-webkit-scrollbar-thumb {
    background: #cad6ce;
    border-radius: 5px;
}

.rank-row {
    display: grid;
    grid-template-columns: 24px 105px 1fr 52px;
    align-items: center;
    gap: 5px;
    padding: 7px 4px;
    border-radius: 5px;
    min-height: 36px;
    cursor: pointer;
    transition: opacity 0.2s;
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
}

.rank-value {
    font-size: 12px;
    font-weight: bold;
    text-align: right;
}

#sortButton {
    font-size: 12px;
    padding: 7px 10px;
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
    font-size: 28px;
    color: #1b5e20;
    font-weight: bold;
    min-width: 65px;
}

#playButton {
    background: #2e7d32;
    color: white;
    min-width: 95px;
    border: none;
}

#playButton:hover {
    background: #1b5e20;
}

.year-edge {
    color: #64748b;
    font-size: 13px;
}


/* ========================================================= */
/* TOOLTIP                                                   */
/* ========================================================= */

#tooltip {
    display: none;
    position: fixed;
    pointer-events: none;
    background: #143d31;
    color: white;
    border-radius: 14px;
    padding: 17px;
    width: min(315px, 95vw);
    box-shadow: 0 8px 28px rgba(0,0,0,0.25);
    z-index: 9999;
    font-size: 13px;
}

.tooltip-title {
    font-size: 20px;
    font-weight: bold;
    margin-bottom: 4px;
}

.tooltip-region {
    font-size: 12px;
    color: #b9dacc;
    margin-bottom: 10px;
}

.tooltip-main {
    font-size: 29px;
    font-weight: bold;
    color: #ffda83;
}

.tooltip-description {
    font-size: 12px;
    color: #c6dfd4;
    margin-top: 3px;
}

.tooltip-row {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    margin: 7px 0;
}

.tooltip-row strong {
    text-align: right;
}

.tooltip-divider {
    border-top: 1px solid #466d5e;
    margin: 11px 0;
}

.tooltip-small {
    font-size: 11px;
    color: #b9dacc;
    margin-top: 7px;
}

#sparkline {
    margin-top: 5px;
}

.source {
    font-size: 12px;
    color: #69798a;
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
        padding: 0 12px;
    }

    h1 {
        font-size: 23px;
    }

    .time-panel {
        gap: 9px;
        padding: 12px;
    }

    .panel {
        padding: 14px;
    }

    #playButton {
        min-width: 70px;
        padding: 8px;
    }

    #yearLabel {
        font-size: 22px;
        min-width: 50px;
    }

}

@media (max-height: 600px) {

    #tooltip {
        font-size: 11px;
        padding: 10px;
    }

    .tooltip-row {
        margin: 4px 0;
    }

    .tooltip-divider {
        margin: 6px 0;
    }

    .tooltip-main {
        font-size: 23px;
    }

    #sparkline svg {
        max-height: 55px;
    }

}

</style>

</head>

<body>

<main>

    <!-- ================================================== -->
    <!-- DASHBOARD TITLE                                    -->
    <!-- ================================================== -->

    <h1>
        How Long Does It Take to Earn a Big Mac?
    </h1>

    <div class="subtitle">

        Explore how many minutes of work at the average
        local wage are required to afford one Big Mac.

        <br>

        Hover over a country or ranking bar to explore
        detailed information.

    </div>


    <!-- ================================================== -->
    <!-- REGION SELECTION                                   -->
    <!-- ================================================== -->

    <div
        class="region-controls"
        id="regionButtons">
    </div>


    <!-- ================================================== -->
    <!-- MAIN DASHBOARD                                     -->
    <!-- ================================================== -->

    <div class="layout">


        <!-- WORLD MAP -->

        <section class="panel map-panel">

            <div class="panel-header">

                <h2 id="mapTitle"></h2>

                <span id="countryCount"></span>

            </div>

            <svg
                id="map"
                viewBox="0 0 900 450"
                aria-label="World map of Big Mac work minutes">

                <g id="mapGroup"></g>

            </svg>


            <!-- COLOR LEGEND -->

            <div class="legend">

                <div class="legend-title">

                    Work minutes required

                </div>

                <div class="legend-gradient"></div>

                <div class="legend-labels">

                    <span>0</span>
                    <span>10</span>
                    <span>20</span>
                    <span>40</span>
                    <span>80</span>
                    <span>180+</span>

                </div>

                <div class="legend-extra">

                    <div class="legend-item">

                        <div class="legend-box no-data-box">
                        </div>

                        No data

                    </div>

                    <div class="legend-item">

                        <div class="legend-box faded-box">
                        </div>

                        Outside selected range

                    </div>

                    <div class="legend-item">

                        <div class="legend-box outside-box">
                        </div>

                        Outside selected region

                    </div>

                </div>

            </div>


            <!-- WORK MINUTES RANGE FILTER -->

            <div class="range-section">

                <div class="range-header">

                    <strong>

                        Filter by work minutes

                    </strong>

                    <span id="rangeText"></span>

                </div>

                <div class="range-controls">

                    <div class="range-group">

                        <label for="minMinutes">

                            Min

                        </label>

                        <input
                            type="range"
                            id="minMinutes"
                            min="0"
                            max="180"
                            value="0"
                            step="1"
                        >

                        <span
                            class="range-value"
                            id="minValue">

                            0

                        </span>

                    </div>

                    <div class="range-group">

                        <label for="maxMinutes">

                            Max

                        </label>

                        <input
                            type="range"
                            id="maxMinutes"
                            min="0"
                            max="180"
                            value="180"
                            step="1"
                        >

                        <span
                            class="range-value"
                            id="maxValue">

                            180+

                        </span>

                    </div>

                    <button id="resetRange">

                        Reset

                    </button>

                </div>


                <!-- QUICK RANGE SELECTION -->

                <div class="quick-ranges">

                    <button data-min="0" data-max="15">

                        0–15 min

                    </button>

                    <button data-min="15" data-max="30">

                        15–30 min

                    </button>

                    <button data-min="30" data-max="60">

                        30–60 min

                    </button>

                    <button data-min="60" data-max="120">

                        1–2 hours

                    </button>

                    <button data-min="120" data-max="180">

                        2+ hours

                    </button>

                </div>

                <div class="note">

                    Countries outside the selected range
                    remain visible with reduced opacity.

                    The upper limit of 180+ includes all
                    higher values.

                </div>

            </div>

        </section>


        <!-- ================================================= -->
        <!-- COUNTRY RANKING                                   -->
        <!-- ================================================= -->

        <aside class="panel">

            <div class="panel-header">

                <h2>Country Ranking</h2>

                <button id="sortButton">

                    Shortest first ↕

                </button>

            </div>

            <div class="note">

                Ranked by work minutes.

                #1 requires the least time.

            </div>

            <div id="ranking"></div>

        </aside>

    </div>


    <!-- ================================================== -->
    <!-- TIME SLIDER                                        -->
    <!-- ================================================== -->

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


    <!-- ================================================== -->
    <!-- DATA SOURCES                                       -->
    <!-- ================================================== -->

    <div class="source">

        Sources: The Economist, OECD, ILO,
        World Bank and Natural Earth.

        <br>

        Last available work-time observation per country
        and year. Data coverage varies across years.

        <br>

        Colors use a fixed scale across all regions and years.
        Rankings include faded countries.

    </div>

</main>


<!-- HOVER INFORMATION WINDOW -->

<div id="tooltip"></div>


<script>

// ============================================================
// 9. DATA
// ============================================================

const data = __DATA__;

const countries = __WORLD__;

const years = __YEARS__;

const defaultYear = __DEFAULT_YEAR__;

const minYear = years[0];

const maxYear = years[years.length - 1];


// ============================================================
// 10. GLOBAL VARIABLES
// ============================================================

let selectedYear = defaultYear;

let selectedRegion = "World";

let minMinutes = 0;

let maxMinutes = 180;

let descending = false;

let animationTimer = null;

let worldData = [];

let currentData = [];

let globalLookup = new Map();

let regionalLookup = new Map();

const width = 900;

const height = 450;

const tooltip = d3.select("#tooltip");

const mapGroup = d3.select("#mapGroup");

const yearSlider = document.getElementById("yearSlider");

yearSlider.min = 0;

yearSlider.max = years.length - 1;

yearSlider.value = years.indexOf(selectedYear);

document.getElementById("firstYear").textContent = minYear;

document.getElementById("lastYear").textContent = maxYear;


// ============================================================
// 11. COLOR SCALE
// ============================================================

// Fixed color scale across all years and regions.

const colorScale = d3.scaleLinear()

    .domain([
        0,
        10,
        20,
        40,
        80,
        180
    ])

    .range([
        "#e5f5e0",
        "#c7e9c0",
        "#74c476",
        "#31a354",
        "#006d2c",
        "#00441b"
    ])

    .clamp(true);


// ============================================================
// 12. MAP PROJECTION
// ============================================================

const projection = d3.geoEqualEarth()

    .scale(163)

    .translate([
        width / 2,
        240
    ]);

const path = d3.geoPath(projection);


// ============================================================
// 13. DRAW WORLD MAP
// ============================================================

const countryPaths = mapGroup

    .selectAll("path.country")

    .data(countries)

    .join("path")

    .attr("class", "country")

    .attr("id", d => "country-" + d.id)

    .attr("d", path);


// ============================================================
// 14. SMALL COUNTRY MARKERS
// ============================================================

// Small countries are difficult to identify on the world map.

const smallCountryCodes = [
    "ISR",
    "SGP",
    "HKG",
    "BHR",
    "QAT"
];

const markers = mapGroup

    .selectAll("circle.country-marker")

    .data(

        countries.filter(d =>

            smallCountryCodes.includes(d.id)

        )

    )

    .join("circle")

    .attr("class", "country-marker")

    .attr("cx", d => path.centroid(d)[0])

    .attr("cy", d => path.centroid(d)[1])

    .attr("r", 3.5);


// ============================================================
// 15. REGION ZOOM SETTINGS
// ============================================================

// Bounding boxes:
// [West, South, East, North]

const regionBounds = {

    "World": null,

    "Europe": [
        -13, 35, 42, 72
    ],

    "Asia": [
        27, -11, 148, 57
    ],

    "Americas": [
        -132, -56, -33, 74
    ],

    "Africa": [
        -19, -36, 53, 38
    ],

    "Oceania": [
        110, -48, 180, 0
    ]

};


// ============================================================
// 16. CREATE REGION BUTTONS
// ============================================================

Object.keys(regionBounds).forEach(region => {

    const button = document.createElement("button");

    button.textContent = region;

    if (region === "World") {

        button.classList.add("active");

    }

    button.addEventListener("click", () => {

        selectedRegion = region;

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
// 17. AUTOMATIC REGION ZOOM
// ============================================================

function zoomToRegion(region) {

    const bounds = regionBounds[region];

    let scale = 1;

    let translateX = 0;

    let translateY = 0;

    if (bounds !== null) {

        const [west, south, east, north] = bounds;

        const middleLatitude = Math.max(

            south,

            Math.min(0, north)

        );

        const points = [

            projection([west, south]),

            projection([west, north]),

            projection([east, south]),

            projection([east, north]),

            projection([west, middleLatitude]),

            projection([east, middleLatitude])

        ];

        const [x0, x1] = d3.extent(

            points,
            d => d[0]

        );

        const [y0, y1] = d3.extent(

            points,
            d => d[1]

        );

        scale = Math.min(

            (width - 30) / (x1 - x0),

            (height - 25) / (y1 - y0)

        );

        translateX =

            width / 2 -

            scale * (x0 + x1) / 2;

        translateY =

            height / 2 -

            scale * (y0 + y1) / 2;

    }

    mapGroup

        .transition()

        .duration(750)

        .ease(d3.easeCubicInOut)

        .attr(

            "transform",

            `translate(${translateX},${translateY})
             scale(${scale})`

        );

    markers

        .transition()

        .duration(750)

        .attr("r", 3.5 / scale);

}


// ============================================================
// 18. RANGE FILTER
// ============================================================

function isInRange(country) {

    return (

        country.minutes >= minMinutes &&

        (

            maxMinutes === 180 ||

            country.minutes <= maxMinutes

        )

    );

}


// ============================================================
// 19. NUMBER FORMATTING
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
// 20. LINKED HIGHLIGHTING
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

            d => d.iso_a3 === code

        );

}


function removeHighlight() {

    countryPaths.classed("highlight", false);

    markers.classed("highlight", false);

    d3.selectAll(".rank-row")

        .classed("highlight", false);

    tooltip.style("display", "none");

}


// ============================================================
// 21. TOOLTIP POSITION
// ============================================================

function moveTooltip(event) {

    const box = tooltip.node();

    let x = event.clientX + 18;

    let y = event.clientY - 90;

    if (

        x + box.offsetWidth >

        window.innerWidth - 10

    ) {

        x = event.clientX - box.offsetWidth - 18;

    }

    if (

        y + box.offsetHeight >

        window.innerHeight - 10

    ) {

        y = window.innerHeight - box.offsetHeight - 10;

    }

    tooltip

        .style("left", Math.max(5, x) + "px")

        .style("top", Math.max(5, y) + "px");

}


// ============================================================
// 22. COUNTRY INFORMATION TOOLTIP
// ============================================================

function showTooltip(event, country) {

    if (!country) return;

    highlightCountry(country.iso_a3);


    // --------------------------------------------------------
    // Global ranking
    // --------------------------------------------------------

    const globalRanking = worldData.findIndex(

        d => d.iso_a3 === country.iso_a3

    ) + 1;


    // --------------------------------------------------------
    // Regional ranking
    // --------------------------------------------------------

    const regionalData = worldData.filter(

        d => d.region === country.region

    );

    const regionalRanking = regionalData.findIndex(

        d => d.iso_a3 === country.iso_a3

    ) + 1;


    // --------------------------------------------------------
    // Change compared with previous calendar year
    // --------------------------------------------------------

    const previousYear = data.find(d =>

        d.iso_a3 === country.iso_a3 &&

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
    // Historical data
    // --------------------------------------------------------

    const history = data

        .filter(d =>

            d.iso_a3 === country.iso_a3

        )

        .sort((a, b) => a.year - b.year);


    // --------------------------------------------------------
    // Display tooltip
    // --------------------------------------------------------

    tooltip

        .style("display", "block")

        .html(`

            <div class="tooltip-title">

                ${country.name} · ${selectedYear}

            </div>

            <div class="tooltip-region">

                ${country.region}

                ${country.sub_region
                    ? " | " + country.sub_region
                    : ""}

            </div>

            <div class="tooltip-main">

                ${country.minutes.toFixed(1)} min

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

                    ${country.price_usd !== null
                        ? "$" + formatNumber(country.price_usd)
                        : "N/A"}

                </strong>

            </div>

            <div class="tooltip-row">

                <span>Local price</span>

                <strong>

                    ${formatNumber(country.local_price)}

                    ${country.currency || ""}

                </strong>

            </div>

            <div class="tooltip-row">

                <span>Average hourly wage</span>

                <strong>

                    ${formatNumber(country.hourly_wage)}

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

                ${country.wage_source || "N/A"}

                ${String(country.wage_interpolated)
                    .toLowerCase() === "true"

                    ? " · Interpolated wage"

                    : ""}

            </div>

        `);

    drawSparkline(history);

    moveTooltip(event);

}


// ============================================================
// 23. HISTORICAL SPARKLINE
// ============================================================

function drawSparkline(history) {

    const w = 275;

    const h = 82;

    const svg = d3.select("#sparkline")

        .append("svg")

        .attr("viewBox", `0 0 ${w} ${h}`)

        .style("width", "100%");


    const x = d3.scaleLinear()

        .domain([minYear, maxYear])

        .range([10, w - 10]);


    const y = d3.scaleLinear()

        .domain([

            0,

            d3.max(history, d => d.minutes)

        ])

        .range([h - 20, 12]);


    // Preserve missing years as gaps in the line.

    const completeHistory = d3.range(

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

        .datum(completeHistory)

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

            d.year === selectedYear ? 4.5 : 1.8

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
// 24. MAP HOVER EVENTS
// ============================================================

function mapMouseEnter(event, feature) {

    const country = regionalLookup.get(feature.id);

    if (country) {

        showTooltip(event, country);


        // Scroll ranking to the corresponding country.

        const row = document.getElementById(

            "rank-" + country.iso_a3

        );

        const container = document.getElementById(

            "ranking"

        );

        if (row) {

            container.scrollTop +=

                row.getBoundingClientRect().top -

                container.getBoundingClientRect().top -

                container.clientHeight / 2 +

                row.offsetHeight / 2;

        }

    } else {

        removeHighlight();

        tooltip

            .style("display", "block")

            .html(`

                <div class="tooltip-title">

                    ${feature.name}

                </div>

                <div class="tooltip-region">

                    ${selectedYear}

                </div>

                <div>

                    ${globalLookup.has(feature.id)

                        ? "Outside selected region"

                        : "No data available"}

                </div>

            `);

        moveTooltip(event);

    }

}


countryPaths

    .on("mouseenter", mapMouseEnter)

    .on("mousemove", moveTooltip)

    .on("mouseleave", removeHighlight);


markers

    .on("mouseenter", mapMouseEnter)

    .on("mousemove", moveTooltip)

    .on("mouseleave", removeHighlight);


// ============================================================
// 25. UPDATE MAP COLORS
// ============================================================

function updateMap() {

    countryPaths

        .attr("fill", d => {

            const country = regionalLookup.get(d.id);

            if (country) {

                return colorScale(country.minutes);

            }

            if (globalLookup.has(d.id)) {

                return "#f0f3f1";

            }

            return "#d7dcd9";

        });


    markers

        .style("display", d =>

            regionalLookup.has(d.id)

                ? null

                : "none"

        )

        .attr("fill", d => {

            const country = regionalLookup.get(d.id);

            return country

                ? colorScale(country.minutes)

                : "#d7dcd9";

        });

}


// ============================================================
// 26. COUNTRY RANKING BAR CHART
// ============================================================

function updateRanking() {

    const ranking = d3.select("#ranking");

    ranking.selectAll("*").remove();

    let sortedData = [...currentData];

    if (descending) {

        sortedData.reverse();

    }

    if (sortedData.length === 0) {

        ranking.append("div")

            .attr("class", "note")

            .text(

                "No data available for this region and year."

            );

        return;

    }


    // Linear scale for accurate comparison of bar lengths.

    const maxValue = d3.max(

        sortedData,

        d => d.minutes

    );


    const barScale = d3.scaleLinear()

        .domain([0, maxValue])

        .range([0, 100]);


    const rows = ranking

        .selectAll(".rank-row")

        .data(

            sortedData,

            d => d.iso_a3

        )

        .join("div")

        .attr("class", "rank-row")

        .attr(

            "id",

            d => "rank-" + d.iso_a3

        )

        .on("mouseenter", function(event, d) {

            showTooltip(event, d);

        })

        .on("mousemove", moveTooltip)

        .on("mouseleave", removeHighlight);


    // Rank number

    rows.append("div")

        .attr("class", "rank-number")

        .text(d =>

            currentData.indexOf(d) + 1

        );


    // Country name

    rows.append("div")

        .attr("class", "rank-name")

        .text(d => d.name);


    // Horizontal bar

    rows.append("div")

        .attr("class", "rank-bar")

        .style("background", d =>

            colorScale(d.minutes)

        )

        .style("width", d =>

            barScale(d.minutes) + "%"

        );


    // Exact number of minutes

    rows.append("div")

        .attr("class", "rank-value")

        .text(d =>

            d.minutes.toFixed(1)

        );


    document.getElementById("ranking").scrollTop = 0;

}


// ============================================================
// 27. UPDATE RANGE FILTER AND OPACITY
// ============================================================

function updateRangeFilter() {

    removeHighlight();


    // Fade map countries outside the selected range.

    countryPaths.style("opacity", d => {

        const country = regionalLookup.get(d.id);

        if (!country) return 1;

        return isInRange(country)

            ? 1

            : 0.18;

    });


    // Fade small-country markers.

    markers.style("opacity", d => {

        const country = regionalLookup.get(d.id);

        if (!country) return 1;

        return isInRange(country)

            ? 1

            : 0.18;

    });


    // Fade ranking bars using the same filter.

    d3.selectAll(".rank-row")

        .style("opacity", d =>

            isInRange(d)

                ? 1

                : 0.23

        );


    // Update range values.

    document.getElementById("minValue").textContent =

        minMinutes;

    document.getElementById("maxValue").textContent =

        maxMinutes === 180

            ? "180+"

            : maxMinutes;


    document.getElementById("rangeText").textContent =

        maxMinutes === 180

            ? `${minMinutes}+ minutes`

            : `${minMinutes}–${maxMinutes} minutes`;


    if (minMinutes === 0 && maxMinutes === 180) {

        document.getElementById("rangeText").textContent =

            "All work minutes";

    }


    // Update number of countries within the selected range.

    const visibleCountries = currentData.filter(

        d => isInRange(d)

    ).length;


    document.getElementById("countryCount").textContent =

        `${visibleCountries} of ${currentData.length}
         countries in range`;


    // Highlight active quick-range button.

    document

        .querySelectorAll(".quick-ranges button")

        .forEach(button => {

            const active =

                Number(button.dataset.min) === minMinutes &&

                Number(button.dataset.max) === maxMinutes;

            button.classList.toggle("active", active);

        });

}


// ============================================================
// 28. UPDATE ENTIRE DASHBOARD
// ============================================================

function updateDashboard() {

    removeHighlight();


    // All countries with available data for the selected year.

    worldData = data

        .filter(d =>

            d.year === selectedYear

        )

        .sort((a, b) =>

            a.minutes - b.minutes ||

            a.name.localeCompare(b.name)

        );


    // Countries belonging to the selected region.

    currentData = worldData.filter(d =>

        selectedRegion === "World" ||

        d.region === selectedRegion

    );


    // Fast country lookup.

    globalLookup = new Map(

        worldData.map(d => [

            d.iso_a3,

            d

        ])

    );


    regionalLookup = new Map(

        currentData.map(d => [

            d.iso_a3,

            d

        ])

    );


    // Update map title.

    document.getElementById("mapTitle").textContent =

        `${selectedRegion} · ${selectedYear}`;


    // Update year display.

    document.getElementById("yearLabel").textContent =

        selectedYear;


    yearSlider.value = years.indexOf(selectedYear);


    // Update linked visualizations.

    updateMap();

    updateRanking();

    updateRangeFilter();

}


// ============================================================
// 29. MINIMUM RANGE SLIDER
// ============================================================

document.getElementById("minMinutes")

    .addEventListener("input", function() {

        minMinutes = Number(this.value);

        if (minMinutes > maxMinutes) {

            maxMinutes = minMinutes;

            document.getElementById(

                "maxMinutes"

            ).value = maxMinutes;

        }

        updateRangeFilter();

    });


// ============================================================
// 30. MAXIMUM RANGE SLIDER
// ============================================================

document.getElementById("maxMinutes")

    .addEventListener("input", function() {

        maxMinutes = Number(this.value);

        if (maxMinutes < minMinutes) {

            minMinutes = maxMinutes;

            document.getElementById(

                "minMinutes"

            ).value = minMinutes;

        }

        updateRangeFilter();

    });


// ============================================================
// 31. QUICK RANGE BUTTONS
// ============================================================

document

    .querySelectorAll(".quick-ranges button")

    .forEach(button => {

        button.addEventListener("click", function() {

            minMinutes = Number(this.dataset.min);

            maxMinutes = Number(this.dataset.max);

            document.getElementById(

                "minMinutes"

            ).value = minMinutes;

            document.getElementById(

                "maxMinutes"

            ).value = maxMinutes;

            updateRangeFilter();

        });

    });


// ============================================================
// 32. RESET RANGE
// ============================================================

document.getElementById("resetRange")

    .addEventListener("click", function() {

        minMinutes = 0;

        maxMinutes = 180;

        document.getElementById(

            "minMinutes"

        ).value = 0;

        document.getElementById(

            "maxMinutes"

        ).value = 180;

        updateRangeFilter();

    });


// ============================================================
// 33. SORT COUNTRY RANKING
// ============================================================

document.getElementById("sortButton")

    .addEventListener("click", function() {

        descending = !descending;

        this.textContent = descending

            ? "Longest first ↕"

            : "Shortest first ↕";

        updateRanking();

        updateRangeFilter();

    });


// ============================================================
// 34. TIME SLIDER
// ============================================================

yearSlider.addEventListener("input", function() {

    stopAnimation();

    selectedYear = years[Number(this.value)];

    updateDashboard();

});


// ============================================================
// 35. STOP ANIMATION
// ============================================================

function stopAnimation() {

    clearInterval(animationTimer);

    animationTimer = null;

    document.getElementById(

        "playButton"

    ).textContent = "▶ Play";

}


// ============================================================
// 36. PLAY / PAUSE ANIMATION
// ============================================================

document.getElementById("playButton")

    .addEventListener("click", function() {

        if (animationTimer !== null) {

            stopAnimation();

            return;

        }


        // Restart from the first available year.

        if (selectedYear >= maxYear) {

            selectedYear = years[0];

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
// 37. INITIALIZE DASHBOARD
// ============================================================

zoomToRegion("World");

updateDashboard();

</script>

</body>

</html>
"""


# ============================================================
# 38. INSERT DATA INTO HTML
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


# Include D3 license.

html += (
    "\n<!--\n"
    + d3_license
    + "\n-->\n"
)


# ============================================================
# 39. SAVE HTML FILE
# ============================================================

OUTPUT.write_text(
    html,
    encoding="utf-8"
)

print(
    f"Created {OUTPUT.name}: "
    f"{yearly['name'].nunique()} countries, "
    f"years {years[0]}-{years[-1]}"
)

print(f"Default year: {default_year}")

print(f"Output path: {OUTPUT}")


# ============================================================
# 40. OPEN IN BROWSER
# ============================================================

if __name__ == "__main__":

    webbrowser.open(
        OUTPUT.as_uri()
    )
