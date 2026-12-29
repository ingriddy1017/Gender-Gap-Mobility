# Data

All inputs are public. Everything in `processed/` is rebuilt from `raw/` by `scripts/build_data.py` and
`scripts/build_geo.py`; `scripts/extract_atlas_extra.py` builds the two extra Atlas files in `raw/`.

## Raw files

| File | Source | Used for |
|---|---|---|
| `raw/county_outcomes_simple.csv` | Opportunity Insights, *The Opportunity Atlas*, county outcomes (simple file). Chetty, Friedman, Hendren, Jones & Porter (2018), "The Opportunity Atlas: Mapping the Childhood Roots of Social Mobility." <https://opportunityinsights.org/data/> | Adult outcomes by county, race and sex, with standard errors and child counts |
| `raw/county_outcomes_extra.csv` | Extracted from the full Atlas county file, *All Outcomes by County, Race, Gender and Parental Income Percentile* (Table 5, `county_outcomes.zip`, 193 MB unzipped, not committed). Codebook: <https://opportunityinsights.org/wp-content/uploads/2019/07/Codebook-for-Table-5.pdf> | Own income rank, employment, marriage and spouse's income rank by county, race and sex, with standard errors |
| `raw/county_covariates.csv` | Extracted from the Atlas county covariates (`cty_covariates.csv`, *Neighborhood Characteristics by County*) | Pre-2020 county traits for the regression controls |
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
| `kfr_{race}_{sex}_p25` | Mean **household** income rank (own plus spouse's earnings), mean of 2014–15, ages 31–37 |
| `kir_{race}_{sex}_p25` | Mean **individual** income rank (own earnings only), 2014–15 |
| `working_{race}_{sex}_p25` | Share with any W-2 earnings in 2015 (**employment**) |
| `married_{race}_{sex}_p25` | Share filing their 2015 tax return as **married** |
| `spouse_rk_{race}_{sex}_p25` | The spouse's own income rank, 2014–15, among those married in 2015 |
| `jail_{race}_{sex}_p25` | Share **incarcerated** on April 1, 2010 (ages 27–32) |
| `…_se` | Standard error of the estimate (sampling error plus the small privacy noise the Census Bureau adds) |
| `{race}_{sex}_count` | Children under 18 in the 2000 Census whose parents' income was below the national median (the full file's `kid_{race}_{sex}_blw_p50_n`, Opportunity Insights' preferred weight); used as weights |

Ranks and shares are 0–1 in the raw files and ×100 here.

## Covariates used from `cty_covariates.csv`

`med_hhinc2016` (median household income, 2016), `popdensity2010` (people per square mile), `poor_share2010`
(share below the poverty line), `frac_coll_plus2010` (share of adults with a college degree), `share_black2010` and
`singleparent_share2010`. All are measured before 2020.

`race` ∈ {pooled, black, hisp, white}; `sex` ∈ {male, female, pooled}.

## Cleaning steps

1. **Sample.** Drop Puerto Rico (state 72), then keep counties with both a boys' and a girls' pooled income
   estimate: **3,120 counties** (50 states + DC). Missing estimates are withheld for privacy, never zero, and are
   left missing.
2. **Gap.** `gap = boys − girls`, with `gap_se = √(se_boys² + se_girls²)`. The extra outcomes and covariates are
   merged on state and county FIPS, one-to-one, with the row count checked. Other outcomes are analysed on the
   counties where both their estimates are published.
3. **April 2020.** Affinity: mean of the daily series for April 1–30, 2020. Womply: mean of the weeks ending in
   April 2020 (weeks end on Sunday: April 5, 12, 19 and 26). Merged on `countyfips = state × 1000 + county` with a one-to-one check.
4. **Weekly series.** Affinity daily values averaged to Monday-starting weeks; Womply weeks re-dated to their
   Monday. January 13, 2020 to December 31, 2021.
5. **Names.** The tracker's county names drop apostrophes and periods; they are restored (Prince George's,
   O'Brien, Doña Ana, St. Louis, Ste. Genevieve, District of Columbia).
6. **Shapes.** Two counties renamed in 2015 are re-coded to match the Atlas: Wade Hampton → Kusilvak, AK
   (02270 → 02158), and Shannon → Oglala Lakota, SD (46113 → 46102). Coordinates are rounded to 3 decimals
   (about 100 m).

## Processed files

| File | Rows | Contents |
|---|---|---|
| `processed/counties.csv` | 3,120 | Atlas outcomes and standard errors (×100), counts, covariates, region, 2019 population, April 2020 spending, revenue and merchants |
| `processed/tracker_weekly.csv.gz` | 175,791 | `countyfips`, `week`, `spend`, `revenue`, `merchants` |
| `processed/counties_geo.json` | 3,120 shapes | Shapes for the sample counties only |
