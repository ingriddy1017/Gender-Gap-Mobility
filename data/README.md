# Data

All inputs are public. Everything in `processed/` is rebuilt from `raw/` by `scripts/build_data.py` and
`scripts/build_geo.py`.

## Raw files

| File | Source | Used for |
|---|---|---|
| `raw/county_outcomes_simple.csv` | Opportunity Insights, *The Opportunity Atlas*, county outcomes (simple file). Chetty, Friedman, Hendren, Jones & Porter (2018), "The Opportunity Atlas: Mapping the Childhood Roots of Social Mobility." <https://opportunityinsights.org/data/> | Adult outcomes by county, race and sex, with standard errors and child counts |
| `raw/tracker/Affinity - County - Daily.csv` *(not committed, 41 MB; downloaded by `build_data.py`)* | Opportunity Insights *Economic Tracker*, Affinity Solutions card spending. <https://github.com/OpportunityInsights/EconomicTracker> | Daily consumer card spending, % change vs. January 2020 (`spend_all`), by cardholder's county |
| `raw/tracker/Womply - County - Weekly.csv` | Economic Tracker, Womply | Weekly small-business revenue (`revenue_all`) and open merchants (`merchants_all`), % change vs. January 2020, by business location |
| `raw/tracker/GeoIDs - County.csv` | Economic Tracker | County names, state abbreviations and 2019 population (`county_pop2019`) |
| `raw/tracker/oi_tracker_data_dictionary.md` | Economic Tracker | Variable definitions and masking rules |
| `raw/geo/counties.json` | Plotly's public datasets repository (`geojson-counties-fips.json`, U.S. Census county boundaries) | County shapes for the maps |

Cite the Economic Tracker as Chetty, Friedman, Stepner & the Opportunity Insights Team (2020), "The Economic Impacts
of COVID-19: Evidence from a New Public Database Built Using Private Sector Data." Each provider's own terms apply
to its data.

## Variables used from the Atlas

All are for children whose parents were at the **25th percentile** of the national income distribution (`_p25`),
born 1978–83.

| Column pattern | Meaning |
|---|---|
| `kfr_{race}_{sex}_p25` | Mean household income **rank** at ages 31–37 (2014–15), 0–1 in the raw file, ×100 here |
| `jail_{race}_{sex}_p25` | Share **incarcerated** on April 1, 2010, ×100 here |
| `…_se` | Standard error of the estimate |
| `{race}_{sex}_count` | Number of children in the cell; used as weights |

`race` ∈ {pooled, black, hisp, white}; `sex` ∈ {male, female, pooled}.

## Cleaning steps

1. **Sample.** Drop Puerto Rico (state 72), then keep counties with both a boys' and a girls' pooled income
   estimate: **3,120 counties** (50 states + DC). Missing estimates are withheld for privacy, never zero, and are
   left missing.
2. **Gap.** `gap = boys − girls`, with `gap_se = √(se_boys² + se_girls²)`.
3. **April 2020.** Affinity: mean of the daily series for April 1–30, 2020. Womply: mean of the weeks ending in
   April 2020. Merged on `countyfips = state × 1000 + county` with a one-to-one check.
4. **Weekly series.** Affinity daily values averaged to Monday-starting weeks; Womply weeks re-dated to their
   Monday. January 13, 2020 to December 31, 2021.
5. **Shapes.** Two counties renamed in 2015 are re-coded to match the Atlas: Wade Hampton → Kusilvak, AK
   (02270 → 02158), and Shannon → Oglala Lakota, SD (46113 → 46102). Coordinates are rounded to 3 decimals
   (about 100 m).

## Processed files

| File | Rows | Contents |
|---|---|---|
| `processed/counties.csv` | 3,120 | Atlas outcomes, standard errors and counts (×100), region, 2019 population, April 2020 spending, revenue and merchants |
| `processed/tracker_weekly.csv.gz` | 175,791 | `countyfips`, `week`, `spend`, `revenue`, `merchants` |
| `processed/counties_geo.json` | 3,120 shapes | Shapes for the sample counties only |
