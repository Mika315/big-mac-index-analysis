# Big Mac Index Analysis

**What can one burger tell us about the global economy?**

An end-to-end data analysis project. It combines *The Economist*'s Big Mac Index with wage, inflation and GDP data for **73 countries (2000–2026)** and turns it into an interactive dashboard that answers three questions about purchasing power.

### 🔗 [Live dashboard: big-mac-index-analysis.streamlit.app](https://big-mac-index-analysis.streamlit.app)

**Tech stack:** Python · Pandas · NumPy · Plotly · D3.js · Streamlit
**Team project by:** Shani Levi, Naama Noyman, Mika Yamin

![Work time needed to buy one Big Mac, 2024](docs/images/1_work_time_cost.png)

---

## Key insights

- **The same burger costs 9 minutes of work in the US and 219 in Egypt.** In 2024 the median across 51 countries was about 21 minutes. Egypt's work time more than doubled in under a decade, from 105 minutes in 2015.
- **In most countries the Big Mac outpaced inflation.** Since each country's first year in the data, its price rose faster than local inflation in 45 of 69 countries (median gap +17%). Uruguay (+111%) and Russia (−70%) are the extremes.
- **Currency valuation can reverse over time.** In July 2026, 30 currencies looked overvalued against the US dollar and 31 undervalued. Japan moved from +26% overvalued in 2000 to −47% undervalued in 2026, while Switzerland stayed strongly overvalued (+49%).

---

## 1. Business questions

| # | Question | Who it is for | Main analysis task |
|---|---|---|---|
| 1 | **Work time cost:** how many minutes of work at the average wage does one Big Mac cost in each country? | Consumers comparing their own purchasing power with other countries | Find the distribution, extremes and outliers, and compare countries |
| 2 | **Price vs. inflation:** did the Big Mac price change in line with cumulative inflation, and do currency moves, GDP per capita or region relate to the gap? | Economists and researchers | Discover dependency and correlation, and spot outliers |
| 3 | **Currency valuation:** is the local currency over- or undervalued against the US dollar, and how has that changed over time? | Economists and policy makers | Find trends, extremes and changes of direction |

A price in dollars alone can mislead: a Big Mac that looks cheap can still be expensive for a worker on a low wage. That is why question 1 measures the price in **minutes of work** instead of dollars.

---

## 2. Data

| Source | What it adds | Raw size |
|---|---|---|
| [The Economist – Big Mac Index](https://github.com/TheEconomist/big-mac-data) (full index + source data) | Local prices, exchange rates, raw and GDP-adjusted valuation | 2,056 rows, 56 entities |
| [World Bank](https://data.worldbank.org/) | CPI inflation, GDP, population | ~45,000 rows |
| [ILO](https://ilostat.ilo.org/) | Average and median hourly earnings, monthly earnings, minimum wage | ~19,000 rows |
| [OECD](https://data.oecd.org/) | Average annual wages | 3,103 rows |
| UN country codes | Region, sub-region, currency names | 249 rows |

### Before and after cleaning

| | Before (Big Mac Index) | After (`bigmac_clean.csv`) |
|---|---|---|
| Rows | 2,056 | **2,461** |
| Countries | 55 + "Euro area" aggregate | **73** |
| Columns | 19 | **27** (wages, inflation, GDP, population, region, work minutes) |
| Source files | 1 | **11 merged** |

### Data quality issues and how they were handled

| Issue found | Why it matters | Decision |
|---|---|---|
| The euro area appears as **one aggregate row**. | Wages and inflation exist per country, not for "Euro area". | Rebuilt **18 member countries** from *The Economist*'s source file. Re-estimated *The Economist*'s GDP regression (`np.polyfit`) for every date to compute their GDP-adjusted valuation. |
| **Turkey redenominated** its lira in 2005 (1,000,000 old = 1 new). | Prices before 2005 are a million times too high. | Divided pre-2005 prices and exchange rates by 1,000,000. |
| **Venezuela** went through several redenominations and hyperinflation. | Work time and inflation comparisons stop meaning anything. | Set its work-time values to missing and excluded it from the inflation charts. |
| **Saudi Arabia 2004:** price of 2.4 SAR ($0.64), against 9 SAR in every following year. | A single bad value would distort the inflation comparison. | Excluded that observation from question 2. |
| **South Africa 2016–2017:** implausible hourly wage in the ILO data. | Produced unrealistic work-time values. | Set those values to missing. |
| **Wage data comes in different units and sources** (OECD annual, ILO monthly or hourly). Some ILO rows are in a different currency from the Big Mac price. | Mixing sources or currencies gives wrong ratios. | One source per country (OECD for OECD members, ILO for the rest). ILO rows kept only when their currency matches. Converted to hourly: annual ÷ (weekly hours × 52), monthly ÷ 173.3. Israel uses its legal 42–43 hour week. |
| **Small gaps** in wage time series. | Breaks the year-by-year animation. | Linear interpolation for gaps of up to 2 measurements only. The 14 filled rows are flagged in `wage_interpolated`. |
| **Country names differ** between sources ("Britain" vs. "United Kingdom of Great Britain and Northern Ireland", "Turkey" vs. "Türkiye"). | Silent join failures. | Explicit name mapping before merging. |
| **Measurement dates are not aligned** across countries (January / July). | Comparing a January and a July reading is misleading. | Question 1 uses the last reading of each year. Years with fewer than 5 countries are hidden. |

**Coverage after cleaning.** Wage data exists for 66 of the 73 countries, so the work-time chart lists 66. Missing values that remain: hourly wage 32%, inflation 19%, GDP per capita 19%, GDP-adjusted valuation 10%. Each chart shows only the countries with data for that question, and the gaps are shown as "no data" instead of being filled in.

---

## 3. Visualization design

For each question we designed **two alternatives**. We compared them using Munzner's *What–Why–How* framework: which visual channel encodes the most important attribute, and how accurately people can read it. Then we picked the stronger one.

### Question 1: Work time cost

![Work time chart](docs/images/1_work_time_cost.png)

| | Alternative A: Choropleth world map | **Chosen: Sorted horizontal bar chart** |
|---|---|---|
| Main encoding | Colour lightness (low accuracy) | **Length on a common, aligned scale (highest accuracy)** |
| Ranking | Not possible without hovering | Countries are sorted, so rank is read directly |
| Small countries | Singapore, Hong Kong and Israel are almost invisible | Every country gets an equal-width bar |
| Geography | ✔ shows regional patterns | ✘ no geographic context |

**Why the bar chart:** the key value (minutes of work) is encoded with the most accurate channel, length. Close values can be compared, and there is no area bias toward large countries.
**Interaction:** country search and filter, a year slider with Play, a fixed or per-year scale, and a *"How many Big Macs can my work buy?"* calculator.

### Question 2: Price vs. inflation

![Price vs. inflation scatter](docs/images/2a_price_vs_inflation_scatter.png)

| | **Chosen: Log–log scatter plot** | Alternative B (also in the dashboard): Heatmap |
|---|---|---|
| Encoding | x = cumulative inflation, y = Big Mac price growth, both **position**. A dashed line y = x marks "exactly like inflation". | Rows = countries, columns = years, colour = cumulative gap |
| Extra variables | Colour = currency change vs. USD (diverging), size = GDP per capita, both on the same mark | GDP as a separate bar, currency moves as ▲▼ markers |
| Best for | **Dependency and correlation:** "is the gap related to currency or wealth?" | Trends over time and *when* a gap opened |

**Why the scatter plot is primary:** the question asks about a *relationship*. Position on both axes, plus a reference line, makes the deviation from inflation readable at a glance. Colour and size on the same circle show economic factors together. The heatmap is kept as a second view for time trends.

![Price vs. inflation heatmap](docs/images/2b_price_vs_inflation_heatmap.png)

### Question 3: Currency valuation

![Currency valuation chart](docs/images/3_currency_valuation.png)

| | **Chosen: Actual vs. expected price (line chart)** | Alternative B: Small multiples of % valuation |
|---|---|---|
| Encoding | Solid line = actual USD price, dashed line = GDP-adjusted expected price, shaded area = valuation gap | One panel per country, orange or blue area above or below zero |
| Comparison across countries | ✔ common time axis and scale | ✘ each panel has its own axes |
| Information kept | Both prices in USD, so you can see *why* the gap changed | Only the percentage |

**Why the line chart:** a shared scale allows comparison between countries and periods. Keeping both prices shows whether a gap came from the local price or from the exchange rate. A US benchmark line and a log-scale toggle help with reading the chart.

---

## 4. Limitations and next steps

- **Average wage ≠ typical worker.** Median wage data exists for only 31 countries, so the average is used. It is skewed upward in unequal economies.
- **Different base years.** Question 2 measures each country from its own first year in the data, so countries are compared over different periods.
- **The Big Mac Index is a simplified PPP illustration**, not a precise exchange-rate model.
- Next steps: a "Where does my country rank?" view, a colour-blind-safe palette option, and usability testing with first-time viewers.

---

## Project structure

```
├── dashboard.py                          # Streamlit app: home page + one page per question
├── data.py                               # Cleaning and merging pipeline -> data/processed/bigmac_clean.csv
├── 1_work_time_cost.py                   # Question 1 chart (Plotly)
├── 2a_price_vs_inflation_scatter.py      # Question 2 chart, scatter view (Plotly)
├── 2b_price_vs_inflation_heatmap.py      # Question 2 chart, heatmap view (D3.js)
├── 3_currency_valuation.py               # Question 3 chart (Plotly)
├── *.html                                # Generated interactive charts
├── data/
│   ├── raw/                              # 11 original source files
│   └── processed/bigmac_clean.csv        # Analysis-ready dataset
├── docs/images/                          # Screenshots used in this README
└── requirements.txt
```

## Run locally

```bash
pip install -r requirements.txt
python data.py                            # optional: rebuild the clean dataset from data/raw
python -m streamlit run dashboard.py
```

Each chart script can also be run on its own (for example `python 1_work_time_cost.py`). It regenerates its HTML file and opens it in the browser.

## Method notes

- **Work time** = Big Mac local price ÷ hourly wage × 60.
- **Price vs. inflation gap** = (price<sub>t</sub> / price<sub>first year</sub>) ÷ ∏(1 + inflation) − 1.
- **Expected (fair) price** = actual USD price ÷ (1 + GDP-adjusted valuation). This follows *The Economist*'s GDP-adjusted index, which accounts for prices being naturally lower in poorer countries.
