# Big Mac Index Analysis

**What can one burger tell us about the global economy?**

An interactive data analysis of purchasing power across 73 countries (2000–2026). It extends *The Economist*'s Big Mac Index with wage, inflation and GDP data. The project asks how many minutes of work a Big Mac costs, whether its price kept pace with inflation, and which currencies are over- or undervalued against the US dollar.

### 🔗 [Live dashboard: big-mac-index-analysis.streamlit.app](https://big-mac-index-analysis.streamlit.app)

**Tech stack:** Python · Pandas · NumPy · Plotly · Streamlit

**Team project by:** Shani Levi, Naama Noyman, Mika Yamin

---

## Research questions

| # | Question | Visualization |
|---|---|---|
| 1 | **Work time cost:** How many minutes of work at the average wage does it take to buy a Big Mac in each country? | Sorted horizontal bar chart with country filter, year slider and a "how many Big Macs can my work buy?" calculator |
| 2 | **Price vs. inflation:** Did the Big Mac price change in line with cumulative inflation, and which economic factors (currency movement, GDP per capita, region) relate to the deviations? | **2a** Log-log scatter (price growth vs. inflation, colour = currency change vs. USD, size = GDP per capita) · **2b** Country × year heatmap of the cumulative price-inflation gap with a linked detail chart |
| 3 | **Currency valuation:** Is the local currency over- or undervalued against the US dollar, and how has this changed over time? | Actual vs. GDP-adjusted "fair" Big Mac price in USD, per country, with the US price as a benchmark |

## Key findings

- **Work time varies more than 40-fold:** in 2024, a Big Mac cost about **8.5 minutes** of work at the average wage in the United States, but **187 minutes** in Egypt and **393 minutes** in Sri Lanka.
- **Currency valuation (GDP-adjusted, July 2026):** the most overvalued currencies against the US dollar were the Uruguayan peso (+77%), the Colombian peso (+64%) and the Swiss franc (+49%). The most undervalued were the Taiwan dollar (−62%), the Indonesian rupiah (−52%) and the Hong Kong dollar (−50%).

## Data

| Source | Data |
|---|---|
| [The Economist – Big Mac Index](https://github.com/TheEconomist/big-mac-data) | Local prices, exchange rates, raw and GDP-adjusted valuation |
| [World Bank](https://data.worldbank.org/) | CPI inflation, GDP, population |
| [ILO](https://ilostat.ilo.org/) | Average and median hourly earnings, average monthly earnings, monthly minimum wage |
| [OECD](https://data.oecd.org/) | Average annual wages |

The cleaned dataset (`data/processed/bigmac_clean.csv`) has **2,461 records** from **73 countries**, with about two measurements per year.

### Data preparation (`data.py`)

- Merges 11 raw files on country code and year.
- Rebuilds euro-area member countries from *The Economist*'s source file. It re-estimates *The Economist*'s GDP regression for each date so that these countries also get a GDP-adjusted valuation.
- Corrects the 2005 Turkish lira redenomination so prices before and after it are comparable.
- Chooses one wage source per country: OECD average annual wages for OECD countries, and ILO earnings for the rest. Annual and monthly wages are converted to an hourly rate. Gaps of up to two measurements are filled by interpolation and flagged in `wage_interpolated`.
- Computes the minutes of work needed to buy one Big Mac at the average, median and minimum wage.

## Project structure

```
├── dashboard.py                          # Streamlit app: home page + one page per question
├── data.py                               # Data cleaning and merging -> data/processed/bigmac_clean.csv
├── 1_work_time_cost.py                   # Question 1 chart
├── 2a_price_vs_inflation_scatter.py      # Question 2 chart, scatter view
├── 2b_price_vs_inflation_heatmap.py      # Question 2 chart, heatmap view
├── 3_currency_valuation.py               # Question 3 chart
├── *.html                                # Generated interactive charts (self-contained, work offline)
├── data/
│   ├── raw/                              # Original source files
│   └── processed/bigmac_clean.csv        # Analysis-ready dataset
└── requirements.txt
```

## Run locally

```bash
pip install -r requirements.txt
python data.py                            # optional: rebuild the clean dataset
python -m streamlit run dashboard.py
```

Each chart script can also be run on its own (for example `python 1_work_time_cost.py`). It writes its HTML file and opens it in the browser.

## Method notes

- **Work time** = Big Mac local price ÷ hourly wage × 60.
- **Price vs. inflation gap** = (price<sub>t</sub> / price<sub>first year</sub>) ÷ ∏(1 + inflation) − 1, measured from each country's first year in the data.
- **Expected (fair) price** = actual USD price ÷ (1 + GDP-adjusted valuation). It follows *The Economist*'s GDP-adjusted index, which accounts for prices being naturally lower in poorer countries.
- The Big Mac Index is a simplified illustration of purchasing power parity (PPP), not a precise exchange-rate model.
