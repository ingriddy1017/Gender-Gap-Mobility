# Where do boys from low-income families fall behind girls?

*County gender gaps in economic mobility, whether they reflect earnings or marriage, how precisely they are known,
and what 2020 private-sector data can and cannot tell a policymaker.*

## Summary

Among children from low-income families born 1978–83, girls reach a higher adult **household** income rank than boys
from the same county in **81% of U.S. counties**. The gap is 1.8 percentile points in the average county and
**2.9 for the average child** (95% CI −3.09 to −2.75), because it is widest in large urban counties.

Household income includes a spouse's earnings, and that matters. On their **own** earnings, boys out-rank girls in
**98% of counties**, by 4.9 points per child. Girls' household lead comes through marriage: they are married more
often (36% vs. 32%), and their spouses rank at the 66th percentile of own income against the 48th for boys'
spouses. **Black children are the exception.** Black boys trail Black girls on their own earnings (−2.5 points per
child) and their employment rate is 11 points lower, while Black boys are incarcerated 10 points more often. The same
holds in Prince George's County and Baltimore City, MD.

Raw county gaps mix signal and noise. In the smallest fifth of counties, 95% of the spread is sampling error. After
a reliability (empirical Bayes) adjustment toward the mean for counties of the same size, the largest precise gaps
are in Washington DC, San Francisco, Prince George's County MD, Richmond and Baltimore.

In April 2020, card spending fell 30.4% in the third of counties most in girls' favour and 23.2% in the least. That
link is entirely explained by what those places were already like: holding fixed county income, density, poverty
and education, the slope falls from 0.027 to 0.003 (p = 0.60), and it is not significant under any weighting. The
outcomes predate 2020 by decades, so the 2020 shock is not a cause and is a poor targeting tool.

Many children are invisible to both kinds of data. Black boys' outcome is withheld for privacy in 47% of counties
(93% of the smallest), and card data cover only 52% of counties.

---

## 1. Data and sample

| Source | What it measures | Unit |
|---|---|---|
| *Opportunity Atlas* (Chetty, Friedman, Hendren, Jones & Porter 2018), county outcomes | Adult outcomes of children born 1978–83, by childhood county, race and sex, for parents at the 25th income percentile | County |
| *Opportunity Atlas*, county covariates | Pre-2020 county traits: median income (2016), density, poverty and college shares (2010) | County |
| *Economic Tracker*, Affinity Solutions | Consumer card spending, % change vs. January 2020, by cardholder's county | County × day |
| *Economic Tracker*, Womply | Small-business revenue and open merchants, % change vs. January 2020, by business location | County × week |
| *Economic Tracker*, GeoIDs | County names and 2019 population | County |

**Outcomes** (0–100):

| Variable | Definition | Measured |
|---|---|---|
| `kfr` | Household income rank (own plus spouse's earnings) | 2014–15, ages 31–37 |
| `kir` | Individual income rank (own earnings only) | 2014–15, ages 31–37 |
| `working` | Share with any W-2 earnings | 2015 |
| `married` | Share filing taxes as married | 2015 |
| `spouse_rk` | Spouse's own income rank, among the married | 2014–15 |
| `jail` | Share incarcerated | April 1, 2010, ages 27–32 |

**Sample.** Drop Puerto Rico, then keep counties with both a boys' and a girls' household income estimate:
**3,120 counties** (50 states + DC). Withheld estimates stay missing and are never set to zero. Each other outcome is
analysed on the counties where both of its estimates are published.

**Gap.** `gap = boys − girls`, so a negative income gap means girls are ahead. Its standard error is
`√(SE²boys + SE²girls)`.

**Weights.** Per-county statistics count every county once. Per-child statistics weight by the number of children
under 18 in the 2000 Census whose parents' income was below the national median (Opportunity Insights' preferred
weight). 2020 averages weight by 2019 population.

## 2. The gap

| | Per county | Per child |
|---|---|---|
| Mean gap (household income rank, points) | −1.80 (95% CI −1.90 to −1.70) | −2.92 (95% CI −3.09 to −2.75) |
| Median gap | −1.95 | |
| Counties where girls are ahead | 80.6% | |
| Correlation of boys' and girls' outcomes | 0.90 | |

- **The gap is real.** A paired t-test across counties gives t = −35.2.
- **It widens with county size.** The mean gap is −1.4 points in the smallest fifth of counties and −2.6 in the
  largest, where girls are ahead in 96% of counties.

![Histogram of county gaps. Most counties lie below zero (girls ahead); the median is −2.0 points.](reports/figures/gap_distribution.png)

![Scatter of boys' against girls' adult income rank by county. Most points sit below the 45-degree line, meaning girls are ahead.](reports/figures/boys_vs_girls.png)

**By race** (household income rank, per child):

| | Counties | Mean gap | Girls ahead |
|---|---|---|---|
| All races | 3,120 | −2.92 | 81% |
| Black | 1,615 | −4.37 | 80% |
| Hispanic | 1,737 | −1.88 | 60% |
| White | 3,093 | −2.26 | 78% |

**Incarceration** shows the same pattern more starkly: boys are incarcerated 4.3 points more often than girls per
child, and **10.4 points more often among Black children**.

## 3. Own earnings or marriage?

A household income rank credits each person with their spouse's earnings. Comparing outcomes separates earnings from
marriage (per child; each outcome on the counties where it is published):

| Gap, boys − girls | All races | Black | Hispanic | White |
|---|---|---|---|---|
| Household income rank | −2.92 | −4.37 | −1.88 | −2.26 |
| **Own income rank** | **+4.86** | **−2.48** | +6.96 | +8.74 |
| Employment rate (pp) | −0.83 | **−11.28** | +0.80 | +4.10 |
| Marriage rate (pp) | −4.15 | +0.92 | −4.32 | −6.35 |
| Incarceration rate (pp) | +4.28 | +10.36 | +3.02 | +2.64 |

Boys out-rank girls on own earnings in **97.6% of counties**. Girls' household lead is a marriage effect:

| Per child, all races | Own income rank | Household income rank | Married in 2015 | Spouse's own income rank |
|---|---|---|---|---|
| Boys | 45.6 | 39.3 | 31.7% | 48.4 |
| Girls | 40.8 | 42.3 | 35.9% | 66.2 |

*3,074 counties with every estimate for both sexes.*

- **Black children are different.** Black boys trail Black girls on their own earnings and, by a wide margin, on
  employment, and marriage rates are low and similar for both. Their household gap is not a marriage effect: Black
  boys are behind on their own terms.
- **Size matters here too.** Boys' own-earnings lead shrinks from +10.7 points in the smallest fifth of counties to
  +5.5 in the largest, and their employment edge disappears (+2.4 to −0.3). That is why girls' household lead is
  largest in big counties.

![Grouped bars, per child: boys rank 46 on own income against girls' 41, but 39 on household income against girls' 42. Girls are married more often and their spouses rank 66 against 48.](reports/figures/household_vs_own.png)

## 4. How precisely is each county's gap known?

| County size quintile | Median children | Median SE of gap | CI excludes 0 | Share of spread that is noise |
|---|---|---|---|---|
| Q1 smallest | 775 | 3.70 | 10% | 95% |
| Q2 | 1,894 | 2.16 | 19% | 71% |
| Q3 | 3,325 | 1.58 | 22% | 62% |
| Q4 | 6,051 | 1.15 | 39% | 56% |
| Q5 largest | 18,346 | 0.66 | 82% | 23% |

The noise share is the average squared standard error divided by the variance of gaps within the quintile. The
extreme raw gaps are almost all in small counties. For example, Niobrara County, WY has a gap of +21.1 with a
standard error of 8.9.

**Reliability adjustment.** Because the gap grows with county size, each county is shrunk toward the mean gap of
counties of its size (−1.41, −1.57, −1.58, −1.78 and −2.65 from the smallest fifth to the largest) rather than toward
one national mean, which would overstate small counties' gaps. The variance of true gaps around those means is
estimated as Var(gap − size mean) − mean(SE²), giving a signal SD of 1.23 against a total SD of 2.85. Each county's
reliability is signal ÷ (signal + SE²), and its adjusted gap is `size mean + reliability × (gap − size mean)`. Precise
counties keep their estimate, while noisy ones move toward their size group's mean: Winkler County, TX goes from
+11.1 to +1.3, and Niobrara from +21.1 to −1.0.

![Raw against reliability-adjusted gaps. Precise counties such as Prince George's stay on the 45-degree line; noisy ones such as Winkler TX and Niobrara WY are pulled toward the mean for counties their size.](reports/figures/shrinkage.png)

**Largest reliability-adjusted gaps** (counties with at least 1,000 low-income children):

| County | Raw gap | SE | Reliability | Adjusted |
|---|---|---|---|---|
| District of Columbia | −6.95 | 0.27 | 0.95 | −6.75 |
| San Francisco, CA | −6.70 | 0.38 | 0.91 | −6.33 |
| Prince George's, MD | −6.51 | 0.28 | 0.95 | −6.32 |
| Richmond City, VA | −6.44 | 0.40 | 0.91 | −6.09 |
| Baltimore City, MD | −5.52 | 0.21 | 0.97 | −5.44 |

**Comparing two counties.** Two counties differ significantly when `z = (gap_a − gap_b) / √(SE_a² + SE_b²)`
exceeds 1.96 in absolute value. Prince George's gap is 1.13 points wider than Montgomery County's (z = −2.43,
p = 0.015), even though the two are neighbours.

![Mean gap and noise share by county-size quintile.](reports/figures/size_and_precision.png)

## 5. The 2020 shock

Counties are split into terciles of the **reliability-adjusted** gap, cut on all 3,120 counties and running from
most to least in girls' favour. Cutting on the raw gap would fill the extreme thirds with small counties whose gaps
are mostly noise.

| Gap tercile | Counties | With card data | Card spending, April 2020 | With small-business data | Small-business revenue |
|---|---|---|---|---|---|
| T1: most in girls' favour | 1,040 | 718 | −30.4% | 510 | −44.9% |
| T2: middle | 1,040 | 472 | −25.7% | 147 | −37.3% |
| T3: least in girls' favour | 1,040 | 422 | −23.2% | 95 | −38.0% |
| All | 3,120 | 1,612 | −29.3% | 752 | −43.9% |

*The percentages are population-weighted averages.*

- **Unweighted, the ordering is the same** (−25.8%, −22.7%, −21.9%; ANOVA F = 22.2, p < 0.001).
- **Raw-gap terciles give a similar split** (−31.6% vs. −23.0%), so the pattern is not an artefact of noisy
  counties.
- **The difference persisted.** By late December 2021, spending was 8.4% above January 2020 in T1, against 14.2%
  in T3.

![Weekly card spending by tercile of the adjusted gap, 2020–21. All terciles fall sharply in April 2020; the tercile most in girls' favour falls deepest and stays lowest.](reports/figures/spending_by_tercile.png)

**What the data can see.** Both firms mask small counties. Card data cover 1,612 counties (52%), which hold 80% of
low-income children; small-business data cover only 752. Covered counties are larger (median population 54,000,
against 13,000) and have wider gaps (−2.04 against −1.54). Cash-paying and unbanked households are invisible in
both datasets.

## 6. Who is invisible?

The Atlas withholds an estimate when too few children of a group live in a county. **Black boys' income rank is
withheld in 1,454 of 3,120 counties (46.6%)**, where 7.9% of the U.S. population lives.

| County size quintile | Withheld |
|---|---|
| Q1 smallest | 93% |
| Q2 | 69% |
| Q3 | 47% |
| Q4 | 22% |
| Q5 largest | 2% |

Withholding depends strongly on size (χ² = 1,306) and on region (χ² = 600). Rates are 70% in the Midwest and
West, against 25% in the South. Programs targeted on published estimates would therefore miss Black boys in small
and rural places.

![Share of counties where Black boys' outcome is withheld, by county size quintile: 93% in the smallest, 2% in the largest.](reports/figures/suppression_by_size.png)

## 7. Is the 2020 link anything more than what places were already like?

Regression of the gap on the April 2020 card-spending change, on the same 1,612 counties in every model, with
standard errors clustered by state:

| Model | Slope | 95% CI | p | R² |
|---|---|---|---|---|
| (1) No controls | 0.0268 | 0.0152 to 0.0383 | <0.001 | 0.019 |
| (2) + log population, region, overall mobility | 0.0146 | 0.0046 to 0.0246 | 0.004 | 0.108 |
| (3) + log median income, log density, poverty, college share | 0.0029 | −0.0077 to 0.0135 | 0.60 | 0.164 |
| (4) + state fixed effects | −0.0029 | −0.0137 to 0.0080 | 0.60 | 0.240 |

**Robustness to weighting.** How strong the raw link looks depends on the weighting, but the conclusion does not:

| Slope (p) | No controls | + size, region, mobility | + income, density, poverty, college | + state FE |
|---|---|---|---|---|
| Unweighted | 0.027 (<0.001) | 0.015 (0.004) | 0.003 (0.60) | −0.003 (0.60) |
| Population-weighted | 0.067 (<0.001) | 0.034 (0.001) | 0.009 (0.19) | −0.000 (0.96) |
| Precision-weighted (1/SE²) | 0.058 (<0.001) | 0.026 (0.006) | 0.004 (0.51) | −0.001 (0.95) |

- **The two groups were not comparable before 2020.** Split at the median drop, counties with bigger drops were
  larger (0.64 SD in log population), richer (0.64 SD in log median income), denser (0.45 SD) and more
  college-educated (0.79 SD).
- **Income is the clearest confounder:** the spending change correlates −0.36 with log median income.
- **Revenue gives the same answer:** small-business revenue predicts the gap without controls (slope 0.022, 752
  counties), but not with the full controls and state fixed effects (0.006, p = 0.16).

![Slope of the gap on the April 2020 spending change, with 95% CIs, for the four models. The last two intervals include zero.](reports/figures/regression_slopes.png)

**Why this is not causal:**
1. **Timing.** The outcomes were measured in 2010–15 for people born 1978–83, so 2020 cannot have caused them.
2. **Confounding.** Both the drop and the gap scale with income, density and education, and holding those fixed
   removes the link.
3. **Measurement.** The spending data describe card users in 2020, not the low-income cohort.

## 8. Policy memo

**To:** Maryland Governor's Office for Children and the Prince George's County Council
**Re:** Low-income boys are falling behind girls in Maryland: what the data can and cannot tell you

**Recommendation.** Fund a boys-focused mentoring and summer-jobs program for low-income teens in Prince George's
County and Baltimore City. Allocate its slots by lottery and roll it out in phases, so its effect can be measured.

**What the evidence shows** *(descriptive)*:
- Girls from low-income families reach higher-income households than boys in 81% of U.S. counties, but nationally
  that is mostly marriage: on their own earnings boys out-rank girls in 98% of counties.
- Prince George's and Baltimore City are different. Girls lead on household income there (−6.5 and −5.5 against a
  −2.0 national median) **and on their own earnings** (−4.5 and −3.9), while boys' employment rate is 9 and 12
  points lower and their incarceration rate 6.5 and 10.7 points higher. The estimates are precise.
- Next door in Montgomery, the household gap (−5.4) is almost all marriage: boys and girls earn about the same on
  their own (+0.5).
- Nationally the pattern is sharpest for Black children, whose boys trail girls on own earnings (−2.5 points per
  child) and employment (−11.3 points).

**What it does not show:**
- **No cause.** No county feature is shown to cause the gap.
- **2020 data are not a targeting tool.** The 2020 spending data predict the gap only because they track what
  places were already like; with pre-2020 controls the link vanishes.

**Who is invisible.** Black boys' outcome is withheld in 47% of counties and 93% of the smallest. Small counties' raw
gaps are mostly noise, so they should be ranked on reliability-adjusted gaps.

**What we would need next:**
1. **A causal design:** lottery-allocated program slots and a phased rollout across school districts.
2. **Current outcomes by gender:** from linked school, arrest and wage records.
3. **Privacy-protected access:** for example a secure data enclave, so that small groups are counted rather than
   withheld.

## 9. Limitations

- **Descriptive.** Every comparison is between county averages; nothing identifies a causal effect.
- **Cohorts.** The outcomes describe adults born 1978–83, and today's children may differ.
- **Household income and marriage.** A household rank includes a partner's income; read it alongside own income
  and the marriage rate.
- **Employment** counts W-2 wages only, so self-employment and informal work are missed.
- **Coverage.** Card data cover about half of counties and small-business data about a quarter. Both miss the
  smallest counties and cash-paying households.
- **Privacy.** Withheld subgroup estimates hide the small populations a policy might target.
- **Revisions.** Economic Tracker files can be revised; the committed snapshot fixes these numbers.

## Reproducibility

- **Where the numbers come from:** every number above is computed in `src/mobilitygap` and reproduced in
  `notebooks/analysis.ipynb`.
- **Tests:** `tests/test_analysis.py` checks the headline values; `tests/test_app.py` renders every dashboard under
  several outcome and race settings.
- **Figures and tables:** `scripts/make_figures.py` writes `reports/figures` and `reports/tables`.
