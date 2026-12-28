# Where do boys from low-income families fall behind girls?

*County gender gaps in economic mobility, how precisely they are known, and what 2020 private-sector data can and
cannot tell a policymaker.*

## Summary

Among children from low-income families born 1978–83, girls reach a higher adult household income rank than boys
from the same county in **81% of U.S. counties**. The gap is 1.8 percentile points in the average county and
**2.9 for the average child** (95% CI −3.09 to −2.75), because it is widest in large urban counties. It is
largest among Black children (−4.4 points per child), whose boys are also incarcerated at a rate 10 points above
Black girls'.

Raw county gaps mix signal and noise. In the smallest fifth of counties, 95% of the spread is sampling error. After
a reliability (empirical Bayes) adjustment, the largest precise gaps are in Washington DC, Prince George's County MD,
San Francisco, Richmond and Baltimore.

In April 2020, card spending fell 31.6% in the third of counties where girls are furthest ahead and 23.0% where
the gap is smallest. Most of that link reflects county size: with size, region and overall mobility held fixed,
the slope falls by nearly half, and spending explains under 2% of the variation in the gap. The outcomes predate
2020 by decades, so the 2020 shock is at best a weak predictor and not a cause.

Many children are invisible to both kinds of data. Black boys' outcome is withheld for privacy in 47% of counties
(93% of the smallest), and card data cover only 52% of counties.

---

## 1. Data and sample

| Source | What it measures | Unit |
|---|---|---|
| *Opportunity Atlas* (Chetty, Friedman, Hendren, Jones & Porter 2018) | Adult outcomes of children born 1978–83, by childhood county, race and sex, for parents at the 25th income percentile | County |
| *Economic Tracker*, Affinity Solutions | Consumer card spending, % change vs. January 2020, by cardholder's county | County × day |
| *Economic Tracker*, Womply | Small-business revenue and open merchants, % change vs. January 2020, by business location | County × week |
| *Economic Tracker*, GeoIDs | County names and 2019 population | County |

**Outcomes.** `kfr` is the mean household income rank at ages 31–37 (0–100). `jail` is the share incarcerated on
April 1, 2010.

**Sample.** Drop Puerto Rico, then keep counties with both a boys' and a girls' estimate: **3,120 counties**
(50 states + DC). Withheld estimates stay missing and are never set to zero.

**Gap.** `gap = boys − girls`, so a negative income gap means girls are ahead. Its standard error is
`√(SE²boys + SE²girls)`.

**Weights.** Per-county statistics count every county once. Per-child statistics weight by the number of
low-income children, and 2020 averages weight by 2019 population.

## 2. The gap

| | Per county | Per child |
|---|---|---|
| Mean gap (income rank, points) | −1.80 (95% CI −1.90 to −1.70) | −2.92 (95% CI −3.09 to −2.75) |
| Median gap | −1.95 | |
| Counties where girls are ahead | 80.6% | |
| Correlation of boys' and girls' outcomes | 0.90 | |

- **The gap is real.** A paired t-test across counties gives t = −35.2. Boys' and girls' outcomes vary across
  counties by the same amount (F = 1.03, p = 0.38), so the gap is a shift, not a difference in spread.
- **It widens with county size.** The mean gap is −1.4 points in the smallest fifth of counties and −2.6 in the
  largest, where girls are ahead in 96% of counties.

![Histogram of county gaps. Most counties lie below zero (girls ahead); the median is −2.0 points.](reports/figures/gap_distribution.png)

![Scatter of boys' against girls' adult income rank by county. Most points sit below the 45-degree line, meaning girls are ahead.](reports/figures/boys_vs_girls.png)

**By race** (income rank, per child):

| | Counties | Mean gap | Girls ahead |
|---|---|---|---|
| All races | 3,120 | −2.92 | 81% |
| Black | 1,615 | −4.37 | 80% |
| Hispanic | 1,737 | −1.88 | 60% |
| White | 3,093 | −2.26 | 78% |

**Incarceration** shows the same pattern more starkly: boys are incarcerated 4.3 points more often than girls per
child, and **10.4 points more often among Black children**.

## 3. How precisely is each county's gap known?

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

**Reliability adjustment.** The variance of true gaps is estimated as Var(gap) − mean(SE²), which gives a signal SD
of 1.30 against a total SD of 2.85. Each county's reliability is signal ÷ (signal + SE²), and its adjusted gap is
`mean + reliability × (gap − mean)`. Precise counties keep their estimate, while noisy ones move toward the
national mean: Winkler County, TX goes from +11.1 to +1.4.

![Raw against reliability-adjusted gaps. Precise counties such as Prince George's stay on the 45-degree line; noisy ones such as Winkler TX and Niobrara WY are pulled toward the mean.](reports/figures/shrinkage.png)

**Largest reliability-adjusted gaps** (counties with at least 1,000 low-income children):

| County | Raw gap | SE | Reliability | Adjusted |
|---|---|---|---|---|
| District of Columbia | −6.95 | 0.27 | 0.96 | −6.73 |
| Prince George's, MD | −6.51 | 0.28 | 0.96 | −6.31 |
| San Francisco, CA | −6.70 | 0.38 | 0.92 | −6.30 |
| Richmond City, VA | −6.44 | 0.40 | 0.92 | −6.05 |
| Baltimore City, MD | −5.52 | 0.21 | 0.97 | −5.43 |

**Comparing two counties.** Two counties differ significantly when `z = (gap_a − gap_b) / √(SE_a² + SE_b²)`
exceeds 1.96 in absolute value. Prince George's gap is 1.13 points wider than Montgomery County's (z = −2.43,
p = 0.015), even though the two are neighbours.

![Mean gap and noise share by county-size quintile.](reports/figures/size_and_precision.png)

## 4. The 2020 shock

Counties are split into terciles of the gap, cut on all 3,120 counties.

| Gap tercile | Counties | With card data | Card spending, April 2020 | With small-business data | Small-business revenue |
|---|---|---|---|---|---|
| T1: girls far ahead | 1,040 | 555 | −31.6% | 337 | −46.3% |
| T2: middle | 1,040 | 637 | −26.0% | 321 | −39.1% |
| T3: smallest gap | 1,040 | 420 | −23.0% | 94 | −37.6% |
| All | 3,120 | 1,612 | −29.3% | 752 | −43.9% |

*The percentages are population-weighted averages.*

- **Unweighted, the ordering is the same** (−26.2%, −23.1%, −21.9%; ANOVA F = 23.0, p < 0.001).
- **The difference persisted.** By late December 2021, spending was 7.3% above January 2020 in T1, against 14.2%
  in T3.

![Weekly card spending by gap tercile, 2020–21. All terciles fall about 30% in April 2020; the girls-far-ahead tercile falls deepest and stays lowest.](reports/figures/spending_by_tercile.png)

**What the data can see.** Both firms mask small counties. Card data cover 1,612 counties (52%), which hold 80% of
low-income children; small-business data cover only 752. Covered counties are larger (median population 54,000,
against 13,000) and have wider gaps (−2.04 against −1.54). Cash-paying and unbanked households are invisible in
both datasets.

## 5. Who is invisible?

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

## 6. Is the 2020 link anything more than county size?

OLS of the gap on the April 2020 card-spending change, with robust (HC1) standard errors. The sample is the same
1,612 counties in every model.

| Model | Slope | 95% CI | R² |
|---|---|---|---|
| (1) No controls | 0.0268 | 0.0172 to 0.0363 | 0.019 |
| (2) + log population, region, overall mobility | 0.0146 | 0.0042 to 0.0251 | 0.108 |
| (3) + boys' incarceration rate | 0.0136 | 0.0031 to 0.0240 | 0.114 |

- **Clustering by state** barely changes the standard errors.
- **Size confounds both sides:** the spending change correlates −0.29 with log population, and the gap correlates
  −0.30 with it.
- **The two groups are not comparable before 2020.** Splitting at the median drop, counties with bigger drops are
  0.64 standard deviations larger in log population, and they differ in region.
- **Revenue gives a similar answer:** small-business revenue predicts the gap with a slope of 0.022 (R² 0.046,
  752 counties).

![Slope of the gap on the April 2020 spending change, with 95% CIs, for the three models.](reports/figures/regression_slopes.png)

**Why this is not causal:**
1. **Timing.** The outcomes were measured in 2010–15 for people born 1978–83, so 2020 cannot have caused them.
2. **Confounding.** Both the drop and the gap scale with urbanisation.
3. **Measurement.** The spending data describe card users in 2020, not the low-income cohort.

At most, the 2020 data predict which counties have wide gaps, and county size predicts that better.

## 7. Policy memo

**To:** Maryland Governor's Office for Children and the Prince George's County Council
**Re:** Low-income boys are falling behind girls in Maryland: what the data can and cannot tell you

**Recommendation.** Fund a boys-focused mentoring and summer-jobs program for low-income teens in Prince George's
County and Baltimore City. Allocate its slots by lottery and roll it out in phases, so its effect can be measured.

**What the evidence shows** *(descriptive)*:
- Girls from low-income families out-rank boys as adults in 81% of U.S. counties.
- Maryland's large jurisdictions far exceed that: the gap is −6.5 in Prince George's (95% CI −7.1 to −6.0), −5.5 in
  Baltimore City and −5.4 in Montgomery, against a −2.0 national median.
- These estimates are precise, and Prince George's gap is significantly larger than Montgomery's.

**What it does not show:**
- **No cause.** No county feature is shown to cause the gap.
- **2020 data are a poor targeting tool.** The 2020 spending data are only weakly related to the gap once size is
  held fixed (R² under 2% on its own) and should not be used to target programs.
- **Household income.** Because the outcome is household income, part of the gap may reflect marriage and partners'
  earnings rather than boys' own earnings.

**Who is invisible.** Black boys' outcome is withheld in 47% of counties and 93% of the smallest. Small counties'
raw gaps are mostly noise, so they should be ranked on reliability-adjusted gaps.

**What we would need next:**
1. **A causal design:** lottery-allocated program slots and a phased rollout across school districts.
2. **Current outcomes by gender:** from linked school, arrest and wage records, with individual rather than household
   earnings.
3. **Privacy-protected access:** for example a secure data enclave, so that small groups are counted rather than
   withheld.

## 8. Limitations

- **Descriptive.** Every comparison is between county averages; nothing identifies a causal effect.
- **Cohorts.** The outcomes describe adults born 1978–83, and today's children may differ.
- **Household income.** A woman's household rank includes her partner's income.
- **Coverage.** Card data cover about half of counties and small-business data about a quarter. Both miss the
  smallest counties and cash-paying households.
- **Privacy.** Withheld subgroup estimates hide the small populations a policy might target.
- **Revisions.** Economic Tracker files can be revised; the committed snapshot fixes these numbers.

## Reproducibility

- **Where the numbers come from:** every number above is computed in `src/mobilitygap` and reproduced in
  `notebooks/analysis.ipynb`.
- **Tests:** `tests/test_analysis.py` checks the headline values.
- **Figures and tables:** `scripts/make_figures.py` writes `reports/figures` and `reports/tables`.
