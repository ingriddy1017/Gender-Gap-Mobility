# Where do boys from low-income families fall behind girls?

[![tests](https://github.com/ingriddy1017/Gender-Gap-Mobility/actions/workflows/ci.yml/badge.svg)](https://github.com/ingriddy1017/Gender-Gap-Mobility/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-6a1fb0.svg)](LICENSE)

**Live app:** https://gender-gap-mobility.streamlit.app/

A county-level analysis of the gender gap in economic mobility across the United States, with eight interactive
dashboards. It follows children from low-income families (parents at the 25th income percentile) born 1978–83 and
asks five questions:

1. **How far apart do boys and girls from the same county end up?** And how precisely is each county's gap known?
2. **Is girls' lead about earnings or marriage?** How household income, own earnings, work and marriage compare.
3. **What did 2020 look like there?** Did counties most in girls' favour see different drops in card spending and
   small-business revenue, and does that survive controls for what those places were already like?
4. **Who is invisible?** Where are subgroup outcomes withheld for privacy?
5. **What can a policymaker conclude?** And what would a credible next step be?

## Key findings

| | |
|---|---|
| **Girls reach higher-income households in 81% of counties** | By 1.8 household-income-rank points in the average county and 2.9 for the average child (95% CI −3.09 to −2.75). The gap is widest in large urban counties. |
| **…but on their own earnings, boys out-rank girls in 98% of counties** | By 4.9 points per child. Girls' household lead comes through marriage: they are married more often (36% vs. 32%) and their spouses rank far higher (66th vs. 48th percentile). |
| **Black boys fall behind on their own terms** | Black boys trail Black girls on own earnings (−2.5 points per child) and employment (−11 percentage points), and are incarcerated 10 points more often. The same holds in Prince George's County and Baltimore City, MD. |
| **Small-county gaps are mostly noise** | In the smallest fifth of counties, 95% of the spread in gaps is sampling error. After a reliability (empirical Bayes) adjustment toward the mean for counties of the same size, the largest gaps are in Washington DC, San Francisco, Prince George's County MD, Richmond and Baltimore. |
| **2020 hit counties most in girls' favour harder…** | April 2020 card spending fell 30.4% in the third of counties most in girls' favour versus 23.2% in the least (population-weighted, terciles of the adjusted gap). |
| **…but pre-2020 county traits explain all of it** | Holding fixed county income, density, poverty and education, the slope falls from 0.027 to 0.003 (p = 0.60), and it is not significant under any weighting. Those counties were already bigger, richer and more educated. The outcomes predate 2020 by decades, so the link is not causal. |
| **Many children are invisible** | Black boys' outcome is withheld in 47% of counties, and in 93% of the smallest. Card data cover only 1,612 of 3,120 counties; small-business data cover 752. |

![Grouped bar chart, per child: boys rank 46 on own income against girls' 41, but 39 on household income against girls' 42. Girls are married more often (36% vs 32%) and their spouses rank 66 against boys' spouses' 48.](reports/figures/household_vs_own.png)

![Histogram of the county gap between boys' and girls' adult income rank. Most of the 3,120 counties lie below zero, meaning girls are ahead; the median is −2.0 points. Bars for counties where boys are ahead are green and hatched.](reports/figures/gap_distribution.png)

![Two panels by county-size quintile. Left: the mean gap grows from −1.4 points in the smallest counties to −2.6 in the largest. Right: the share of the spread in gaps that is sampling noise falls from 95% in the smallest counties to 23% in the largest.](reports/figures/size_and_precision.png)

![Weekly card spending, percent change versus January 2020, for three terciles of the adjusted gap. All three fall sharply in April 2020. The tercile most in girls' favour, a solid line with circles, falls deepest and stays below the other two through 2021.](reports/figures/spending_by_tercile.png)

![Slope of the gap on the April 2020 spending change, with 95% confidence intervals: 0.27 with no controls, 0.15 with size, region and mobility, 0.03 with income, density, poverty and college education, and −0.03 with state fixed effects. The last two intervals include zero.](reports/figures/regression_slopes.png)

The full write-up, including methods, a policy memo and limitations, is in **[REPORT.md](REPORT.md)**.

## The dashboards

| Page | What you can do |
|---|---|
| **Overview** | A county map of the gap (raw or reliability-adjusted, against zero or the national average), zoom to any state, headline findings |
| **The gap** | Distribution, own vs. household income, boys vs. girls, the gap by county size and race, and significance tests |
| **Precision** | Compare counties' confidence intervals, test whether two counties really differ, raw vs. adjusted rankings |
| **The 2020 shock** | Weekly spending, revenue and open businesses by gap, mobility or size tercile; what the firms' data cover |
| **Who's invisible** | Map and tables of withheld estimates for any race × sex × outcome |
| **Regression lab** | Build your own model: pre-2020 controls, state fixed effects, robust or clustered errors, three weightings; a robustness grid and balance table |
| **County explorer** | Everything about one county: its rank, where it sits in the distribution, similar-sized counties, every outcome, pre-2020 traits and its 2020–21 spending |
| **Policy memo & methods** | The memo, the methods, limitations and CSV downloads |

A sidebar switches every page among five outcomes (**household income rank, own income rank, employment, marriage and
incarceration**) and among **all races, Black, Hispanic and white children**. Each page opens with a one-sentence
bottom line. The settings are stored in the URL, so any view can be shared.

### Accessibility

The app is built to WCAG 2.2 AA and the POUR principles. An automated axe scan of all eight pages reports no
violations. Text contrast is at least 4.5:1, and controls and chart marks are at least 3:1. Groups are told apart by
shape, line style or hatching as well as colour. Every chart has a heading and a "Show the numbers" table. All
controls work by keyboard with a visible focus ring, targets are at least 24 px, and pages reflow without
side-scrolling down to 320 px wide (400% zoom). Motion is reduced when the system asks for it.

## Reproduce

```bash
pip install -r requirements-dev.txt
pytest -q                          # 67 tests: the headline numbers and every dashboard page
streamlit run app/streamlit_app.py # the dashboards
python scripts/make_figures.py     # reports/figures and reports/tables
```

`data/processed/` is committed, so the app and tests run immediately. To rebuild it from the raw files, run
`python scripts/extract_atlas_extra.py` (it downloads the full Atlas county file and covariates and keeps only the
columns used), then `python scripts/build_data.py` (it downloads the 41 MB Affinity file from the Economic Tracker
repository if it is missing), then `python scripts/build_geo.py`.

```
├── app/                 Streamlit dashboards (streamlit_app.py, ui.py, style.css)
├── data/raw/            Opportunity Atlas and Economic Tracker files, county shapes (see data/README.md)
├── data/processed/      counties.csv, tracker_weekly.csv.gz, counties_geo.json
├── notebooks/           analysis.ipynb: every number in the report, executed
├── reports/             figures/ and tables/
├── scripts/             extract_atlas_extra.py, build_data.py, build_geo.py, make_figures.py
├── src/mobilitygap/     data.py (loading and merging), analysis.py (every statistic)
└── tests/               test_analysis.py, test_app.py
```

## Data

Opportunity Insights, **The Opportunity Atlas** (Chetty, Friedman, Hendren, Jones & Porter, 2018), its county
outcomes (simple and full files) and county covariates, and the
**Economic Tracker** (Chetty, Friedman, Stepner & the Opportunity Insights Team, 2020), which includes card
spending from Affinity Solutions and small-business revenue from Womply. Sources, variables and cleaning steps are
in [data/README.md](data/README.md).

## License

Code: MIT. The data belong to their providers; see [data/README.md](data/README.md).
