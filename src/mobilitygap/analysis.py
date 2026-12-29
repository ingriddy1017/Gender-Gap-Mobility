"""Analyses of the boys-minus-girls gap: description, precision, inference, the 2020 shock, visibility, regression."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from .data import COVARIATES, DIRECTION, OUTCOME_VARS, RACES

SIZE_THIRDS = ["Smaller half", "50th–90th percentile", "Largest 10%"]
QUINTILES = ["Q1 smallest", "Q2", "Q3", "Q4", "Q5 largest"]
REGIONS = ["Northeast", "Midwest", "South", "West"]


# ── the gap ─────────────────────────────────────────────────────────────────────────────────────────
def girls_ahead(gap: pd.Series, outcome: str = "kfr") -> pd.Series:
    """Girls do better: a higher income rank or employment rate (gap < 0) or a lower incarceration rate (gap > 0).
    For marriage, which is neither better nor worse, this is simply "girls' rate is higher" (gap < 0)."""
    return gap > 0 if DIRECTION[outcome] < 0 else gap < 0


def favour_key(gap: pd.Series, outcome: str = "kfr") -> pd.Series:
    """Sort key that runs from most in girls' favour (low) to least in girls' favour (high), for any outcome."""
    return -gap if DIRECTION[outcome] < 0 else gap


def gap_frame(c: pd.DataFrame, race: str = "pooled", outcome: str = "kfr") -> pd.DataFrame:
    """One row per county with both a boys' and a girls' estimate for this race and outcome.

    gap = boys − girls (percentile points for income rank, percentage points for incarceration).
    gap_se = sqrt(se_boys² + se_girls²): boys and girls are different children, so the errors are independent.
    Weights are the number of low-income children of that race (boys, girls, both).
    """
    b, g, p = (f"{outcome}_{race}_{s}_p25" for s in ("male", "female", "pooled"))
    d = pd.DataFrame({
        "countyfips": c["countyfips"], "name": c["countyname"] + ", " + c["stateabbrev"],
        "countyname": c["countyname"], "state": c["state"], "stateabbrev": c["stateabbrev"],
        "statename": c["statename"], "region": c["region"], "county_pop2019": c["county_pop2019"],
        "boys": c[b], "girls": c[g], "both": c[p],
        "boys_se": c[f"{b}_se"], "girls_se": c[f"{g}_se"],
        "w_boys": c[f"{race}_male_count"], "w_girls": c[f"{race}_female_count"], "w": c[f"{race}_pooled_count"],
        "spend_apr": c["spend_apr"], "revenue_apr": c["revenue_apr"], "merchants_apr": c["merchants_apr"],
        "pooled_rank": c["kfr_pooled_pooled_p25"],
        **{k: c[k] for k in COVARIATES},
    })
    d = d[d["boys"].notna() & d["girls"].notna()].copy()
    d["gap"] = d["boys"] - d["girls"]
    d["gap_se"] = np.sqrt(d["boys_se"] ** 2 + d["girls_se"] ** 2)
    d["ci_low"], d["ci_high"] = d["gap"] - 1.96 * d["gap_se"], d["gap"] + 1.96 * d["gap_se"]
    return d.reset_index(drop=True)


def wmean(x: pd.Series, w: pd.Series) -> float:
    m = x.notna() & w.notna()
    return float(np.average(x[m], weights=w[m])) if m.any() else np.nan


def wquantile(x: pd.Series, w: pd.Series, q: float) -> float:
    m = x.notna() & w.notna()
    v, ww = x[m].to_numpy(), w[m].to_numpy()
    o = np.argsort(v)
    cw = np.cumsum(ww[o]) / ww.sum()
    return float(v[o][np.searchsorted(cw, q)])


def wsd(x: pd.Series, w: pd.Series) -> float:
    m = x.notna() & w.notna()
    mu = np.average(x[m], weights=w[m])
    return float(np.sqrt(np.average((x[m] - mu) ** 2, weights=w[m])))


def summary_table(g: pd.DataFrame) -> pd.DataFrame:
    """Center and spread, per county (unweighted) and per child (weighted by the children counted in each)."""
    rows = {}
    for label, col, w in [("Boys", "boys", "w_boys"), ("Girls", "girls", "w_girls"),
                          ("Boys and girls", "both", "w"), ("Gap: boys − girls", "gap", "w")]:
        x, ww = g[col], g[w]
        rows[label] = {
            "Counties": int(x.notna().sum()), "Mean": x.mean(), "Median": x.median(), "SD": x.std(),
            "IQR": x.quantile(.75) - x.quantile(.25),
            "Mean per child": wmean(x, ww), "Median per child": wquantile(x, ww, .5), "SD per child": wsd(x, ww),
        }
    return pd.DataFrame(rows).T


def size_groups(g: pd.DataFrame, scheme: str = "thirds") -> pd.Series:
    """County size by the number of low-income children: smaller half / 50-90th / largest 10%, or quintiles."""
    if scheme == "thirds":
        return pd.qcut(g["w"], [0, .5, .9, 1], labels=SIZE_THIRDS)
    return pd.qcut(g["w"], 5, labels=QUINTILES)


def size_table(g: pd.DataFrame, scheme: str = "thirds", outcome: str = "kfr") -> pd.DataFrame:
    d = g[g["w"].notna()].assign(size=lambda x: size_groups(x, scheme))
    return d.groupby("size", observed=True).agg(
        counties=("gap", "size"), median_children=("w", "median"), mean_gap=("gap", "mean"),
        median_gap=("gap", "median"), sd_gap=("gap", "std"), share_girls_ahead=("gap", lambda s: girls_ahead(s, outcome).mean()))


def precision_table(g: pd.DataFrame) -> pd.DataFrame:
    """How precisely each size quintile pins down its gap, and how much of the spread is sampling noise."""
    d = g[g["w"].notna()].assign(size=lambda x: size_groups(x, "quintiles"))
    d["ci_width"] = 2 * 1.96 * d["gap_se"]
    d["excludes_0"] = (d["ci_high"] < 0) | (d["ci_low"] > 0)
    t = d.groupby("size", observed=True).agg(
        counties=("gap", "size"), median_children=("w", "median"), median_se=("gap_se", "median"),
        median_ci_width=("ci_width", "median"), sd_gap=("gap", "std"), share_ci_excludes_0=("excludes_0", "mean"))
    t["noise_share"] = (d.groupby("size", observed=True)["gap_se"].apply(lambda s: (s ** 2).mean())
                        / d.groupby("size", observed=True)["gap"].var()).clip(upper=1)
    return t


def shrink(g: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Reliability-adjusted gaps (empirical Bayes). Each county is pulled toward the average gap of counties of its
    size (fifth of the child-count distribution), in proportion to its noise:
        prior    = mean gap in the county's size fifth (the 2 counties without a child count use the national mean)
        signal   = Var(gap − prior) − mean(SE²)          the spread of true gaps around their size-group mean
        reliability = signal / (signal + SE²);  adjusted = prior + reliability × (gap − prior)
    Shrinking toward the size-group mean rather than the national mean matters because the gap grows with county
    size: small counties' true gaps are smaller, so pulling them toward the national mean would overstate them."""
    out = g.copy()
    size = pd.qcut(out["w"], 5, labels=QUINTILES)
    prior = out.groupby(size, observed=True)["gap"].transform("mean")
    out["prior"] = prior.fillna(out["gap"].mean())
    resid = out["gap"] - out["prior"]
    signal = max(resid.var() - (out["gap_se"] ** 2).mean(), 1e-6)
    out["reliability"] = signal / (signal + out["gap_se"] ** 2)
    out["gap_adj"] = out["prior"] + out["reliability"] * resid
    out["gap_adj_se"] = np.sqrt(out["reliability"]) * out["gap_se"]
    priors = out.groupby(size, observed=True)["gap"].mean()
    return out, {"prior_mean": out["gap"].mean(), "priors": priors, "signal_sd": np.sqrt(signal),
                 "total_sd": g["gap"].std()}


def compare(g: pd.DataFrame, a: int, b: int) -> dict:
    """Two counties' gaps differ at the 5% level when |z| > 1.96, z = (gap_a − gap_b) / sqrt(se_a² + se_b²)."""
    r1, r2 = g.set_index("countyfips").loc[a], g.set_index("countyfips").loc[b]
    diff = r1["gap"] - r2["gap"]
    se = float(np.hypot(r1["gap_se"], r2["gap_se"]))
    z = diff / se
    return {"a": r1["name"], "b": r2["name"], "diff": diff, "se": se, "z": z,
            "p": 2 * stats.norm.sf(abs(z)), "lo": diff - 1.96 * se, "hi": diff + 1.96 * se}


def mean_gap_tests(g: pd.DataFrame, outcome: str = "kfr") -> dict:
    """Paired t-test (each county contributes a boys' and a girls' estimate), the per-county mean gap with a t
    interval, and the per-child mean with a weighted (HC1) confidence interval."""
    paired = stats.ttest_rel(g["boys"], g["girls"])
    n = len(g)
    se = g["gap"].std() / np.sqrt(n)
    tcrit = stats.t.ppf(.975, n - 1)
    d = g[g["w"].notna()]
    wfit = smf.wls("gap ~ 1", data=d, weights=d["w"]).fit(cov_type="HC1")
    wlo, whi = wfit.conf_int().loc["Intercept"]
    return {"n": n, "mean_boys": g["boys"].mean(), "mean_girls": g["girls"].mean(), "mean_gap": g["gap"].mean(),
            "median_gap": g["gap"].median(), "gap_lo": g["gap"].mean() - tcrit * se,
            "gap_hi": g["gap"].mean() + tcrit * se, "paired_t": paired.statistic, "paired_p": paired.pvalue,
            "share_girls_ahead": girls_ahead(g["gap"], outcome).mean(), "corr": g["boys"].corr(g["girls"]),
            "wmean_gap": wfit.params["Intercept"], "wgap_lo": wlo, "wgap_hi": whi}


# ── the 2020 shock ──────────────────────────────────────────────────────────────────────────────────
GROUPINGS = {
    "gap": ("Gap tercile", ["T1: most in girls' favour", "T2: middle", "T3: least in girls' favour"]),
    "both": ("Overall mobility tercile", ["Low mobility", "Middle mobility", "High mobility"]),
    "size": ("Size tercile (children)", ["Smallest third", "Middle third", "Largest third"]),
}


def add_groups(g: pd.DataFrame, by: str = "gap", outcome: str = "kfr", adjusted: bool = True) -> pd.DataFrame:
    """Terciles cut on every county in the sample (not just the ones a firm covers).

    Gap terciles run from most to least in girls' favour whatever the outcome, and by default are cut on the
    reliability-adjusted gap, so the extreme thirds are not filled with small counties whose raw gaps are noise."""
    out = g.copy()
    if by == "gap":
        key = favour_key(out["gap_adj"] if adjusted and "gap_adj" in out else out["gap"], outcome)
    else:
        key = out[{"both": "both", "size": "w"}[by]]
    out["group"] = pd.qcut(key, 3, labels=GROUPINGS[by][1])
    return out


def shock_table(g: pd.DataFrame, weighted: bool = True) -> pd.DataFrame:
    """April 2020 card spending and small-business revenue (% vs. January 2020), by group."""
    rows = []
    groups = list(g["group"].cat.categories) + ["All counties"]
    for grp in groups:
        d = g if grp == "All counties" else g[g["group"] == grp]
        f = (lambda x, col: wmean(x[col], x["county_pop2019"])) if weighted else (lambda x, col: x[col].mean())
        rows.append({"Group": grp, "Counties": len(d),
                     "With card data": int(d["spend_apr"].notna().sum()), "Card spending (%)": f(d, "spend_apr"),
                     "With small-business data": int(d["revenue_apr"].notna().sum()),
                     "Small-business revenue (%)": f(d, "revenue_apr"),
                     "Open small businesses (%)": f(d, "merchants_apr")})
    return pd.DataFrame(rows).set_index("Group")


def anova(g: pd.DataFrame, col: str = "spend_apr") -> dict:
    vals = [g.loc[(g["group"] == k) & g[col].notna(), col] for k in g["group"].cat.categories]
    f, p = stats.f_oneway(*vals)
    w = stats.ttest_ind(vals[0], vals[-1], equal_var=False)
    return {"F": f, "p": p, "welch_first_last_p": w.pvalue, "means": [v.mean() for v in vals],
            "ns": [len(v) for v in vals]}


def weekly_by_group(weekly: pd.DataFrame, g: pd.DataFrame, series: str = "spend", weighted: bool = True,
                    april_cohort: bool = True) -> pd.DataFrame:
    """Weekly average of a tracker series by group. april_cohort keeps the same counties as the April table."""
    keep = g if not april_cohort else g[g[{"spend": "spend_apr", "revenue": "revenue_apr",
                                            "merchants": "merchants_apr"}[series]].notna()]
    d = weekly.merge(keep[["countyfips", "group", "county_pop2019"]], on="countyfips").dropna(subset=[series])
    d["wt"] = d["county_pop2019"] if weighted else 1.0
    d["wx"] = d[series] * d["wt"]
    s = d.groupby(["group", "week"], observed=True)[["wx", "wt"]].sum()
    out = (s["wx"] / s["wt"]).rename("value").reset_index()
    out["counties"] = d.groupby(["group", "week"], observed=True)["countyfips"].nunique().to_numpy()
    return out


def coverage_table(g: pd.DataFrame, col: str) -> pd.DataFrame:
    """Covered vs. not covered: who a data source can see, compared on the Atlas outcomes and size."""
    rows = {}
    cov = g[col].notna()
    for name, d in [("Covered", g[cov]), ("Not covered", g[~cov])]:
        rows[name] = {
            "Counties": len(d), "Share of counties": len(d) / len(g),
            "Share of low-income children": d["w"].sum() / g["w"].sum(),
            "Share of 2019 population": d["county_pop2019"].sum() / g["county_pop2019"].sum(),
            "Median children": d["w"].median(), "Median population": d["county_pop2019"].median(),
            "Mean gap": d["gap"].mean(), "Mean boys": d["boys"].mean(), "Mean girls": d["girls"].mean(),
            "Share in the South": (d["region"] == "South").mean(),
        }
    return pd.DataFrame(rows).T


def coverage_by_group(g: pd.DataFrame) -> pd.DataFrame:
    out = g.groupby("group", observed=True).agg(counties=("gap", "size"), median_population=("county_pop2019", "median"))
    for col, name in [("spend_apr", "Card data"), ("revenue_apr", "Small-business data")]:
        out[f"{name}: counties"] = g[g[col].notna()].groupby("group", observed=True).size()
        out[f"{name}: share of children"] = (g[g[col].notna()].groupby("group", observed=True)["w"].sum()
                                             / g.groupby("group", observed=True)["w"].sum())
    return out


# ── privacy and visibility ──────────────────────────────────────────────────────────────────────────
def suppression(c: pd.DataFrame, race: str = "black", sex: str = "male", outcome: str = "kfr") -> dict:
    """Where the Atlas withholds a subgroup estimate (too few children to publish safely), by size and region.
    Base: the 3,120 counties of the main sample. Missing = suppressed, never 0."""
    col = f"{outcome}_{race}_{sex}_p25"
    d = c[["countyfips", "region", "county_pop2019"]].assign(suppressed=c[col].isna(), w=c["pooled_pooled_count"])
    d["size"] = pd.qcut(d["w"], 5, labels=QUINTILES)          # the 2 counties without a child count get no size
    out = {"column": col, "n": len(d), "suppressed": int(d["suppressed"].sum()),
           "share": d["suppressed"].mean(),
           "pop_share_hidden": d.loc[d["suppressed"], "county_pop2019"].sum() / d["county_pop2019"].sum()}
    for key, by in [("by_size", "size"), ("by_region", "region")]:
        tab = pd.crosstab(d[by], d["suppressed"]).reindex(columns=[False, True], fill_value=0)
        chi2, p, dof, _ = stats.chi2_contingency(tab) if (tab > 0).all(axis=0).all() else (np.nan, np.nan, 0, 0)
        t = tab.rename(columns={False: "published", True: "suppressed"})
        t["share_suppressed"] = t["suppressed"] / t.sum(axis=1)
        out[key], out[f"{key}_chi2"] = t, {"chi2": chi2, "dof": dof, "p": p}
    out["flags"] = d[["countyfips", "suppressed"]]
    return out


# ── regression ──────────────────────────────────────────────────────────────────────────────────────
CONTROLS = {  # key: (label, formula term); every control is measured before 2020
    "log_pop": ("County size (log 2019 population)", "log_pop"),
    "region": ("Census region", "C(region)"),
    "pooled_rank": ("Overall mobility (pooled income rank)", "pooled_rank"),
    "log_income": ("County income (log median household income, 2016)", "log_income"),
    "log_density": ("Density (log people per square mile, 2010)", "log_density"),
    "poverty": ("Poverty rate, 2010 (%)", "poverty"),
    "college": ("College-educated adults, 2010 (%)", "college"),
    "black_share": ("Black share of the population, 2010 (%)", "black_share"),
}
BASE_CONTROLS = ("log_pop", "region", "pooled_rank")
FULL_CONTROLS = ("log_pop", "region", "pooled_rank", "log_income", "log_density", "poverty", "college")
WEIGHTS = {"none": "Unweighted (each county once)", "population": "Population-weighted",
           "precision": "Precision-weighted (1 / SE²)"}


def regression_sample(g: pd.DataFrame, x: str = "spend_apr") -> pd.DataFrame:
    """Counties with the regressor, the gap and every control, so all models use the same counties."""
    d = g.dropna(subset=["gap", x, "county_pop2019", "pooled_rank", *COVARIATES]).copy()
    d["log_pop"] = np.log(d["county_pop2019"])
    d["log_income"] = np.log(d["med_hhinc2016"])
    d["log_density"] = np.log(d["popdensity2010"].clip(lower=0.1))
    d["poverty"] = 100 * d["poor_share2010"]
    d["college"] = 100 * d["frac_coll_plus2010"]
    d["black_share"] = 100 * d["share_black2010"]
    return d


def regress(d: pd.DataFrame, controls: tuple = (), x: str = "spend_apr", se: str = "HC1",
            weights: str | bool = "none", state_fe: bool = False):
    """OLS or WLS of the gap on a regressor plus controls. Robust (HC1) or state-clustered SEs.
    weights: "none", "population" (2019 population) or "precision" (1 / SE² of the gap, which down-weights the
    noisy small counties). state_fe adds a dummy for every state (then region is redundant and dropped)."""
    if weights is True:
        weights = "population"
    elif weights is False:
        weights = "none"
    terms = [CONTROLS[k][1] for k in controls if not (state_fe and k == "region")]
    rhs = " + ".join([x] + terms + (["C(state)"] if state_fe else []))
    kw = {"cov_type": "cluster", "cov_kwds": {"groups": d["state"]}} if se == "cluster" else {"cov_type": "HC1"}
    if weights == "none":
        model = smf.ols(f"gap ~ {rhs}", data=d)
    else:
        w = d["county_pop2019"] if weights == "population" else 1 / d["gap_se"] ** 2
        model = smf.wls(f"gap ~ {rhs}", data=d, weights=w)
    return model.fit(**kw)


def robustness_table(d: pd.DataFrame, x: str = "spend_apr") -> pd.DataFrame:
    """The slope on x under every weighting, with no controls, the base controls, the full pre-2020 controls, and
    the full controls plus state fixed effects. Standard errors are clustered by state throughout."""
    rows = []
    specs = [("No controls", (), False), ("Size, region, mobility", BASE_CONTROLS, False),
             ("+ income, density, poverty, college", FULL_CONTROLS, False),
             ("+ state fixed effects", FULL_CONTROLS, True)]
    for wkey, wlabel in WEIGHTS.items():
        for label, ctl, fe in specs:
            r = coef_row(regress(d, ctl, x, "cluster", wkey, fe), x)
            rows.append({"Weighting": wlabel, "Controls": label, **r})
    return pd.DataFrame(rows)


def coef_row(fit, x: str = "spend_apr") -> dict:
    lo, hi = fit.conf_int().loc[x]
    return {"Slope": fit.params[x], "SE": fit.bse[x], "95% CI low": lo, "95% CI high": hi,
            "p-value": fit.pvalues[x], "R²": fit.rsquared, "Counties": int(fit.nobs)}


def balance_table(d: pd.DataFrame, x: str = "spend_apr") -> pd.DataFrame:
    """Split at the median of x: do counties with bigger and smaller drops look alike on pre-2020 traits?"""
    big = d[x] < d[x].median()
    covs = {"Log 2019 population": d["log_pop"], "Log median household income, 2016": d["log_income"],
            "Log density, 2010": d["log_density"], "Poverty rate, 2010 (%)": d["poverty"],
            "College-educated adults, 2010 (%)": d["college"], "Overall mobility (rank)": d["pooled_rank"],
            "Gap standard error": d["gap_se"]}
    for r in REGIONS:
        covs[f"Share in the {r}"] = (d["region"] == r).astype(float)
    rows = {}
    for k, v in covs.items():
        a, b = v[~big], v[big]
        pooled_sd = np.sqrt((a.var() + b.var()) / 2)
        rows[k] = {"Smaller drop": a.mean(), "Bigger drop": b.mean(), "Difference": b.mean() - a.mean(),
                   "Std. difference": (b.mean() - a.mean()) / pooled_sd if pooled_sd > 0 else np.nan}
    return pd.DataFrame(rows).T


def race_gaps(c: pd.DataFrame, outcome: str = "kfr") -> pd.DataFrame:
    """The gap within each race, per county and per child, on that race's own counties."""
    rows = []
    for r, label in RACES.items():
        g = gap_frame(c, r, outcome)
        rows.append({"Race": label, "Counties with both estimates": len(g), "Mean gap (per county)": g["gap"].mean(),
                     "Mean gap (per child)": wmean(g["gap"], g["w"]), "Share where girls are ahead": girls_ahead(g["gap"], outcome).mean(),
                     "Median gap SE": g["gap_se"].median()})
    return pd.DataFrame(rows).set_index("Race")


# ── household vs. own income ────────────────────────────────────────────────────────────────────────
def outcome_profile(c: pd.DataFrame, race: str = "pooled") -> pd.DataFrame:
    """The boys-minus-girls gap on every outcome, for one race, each on the counties where it is published."""
    rows = []
    for o, label in OUTCOME_VARS.items():
        g = gap_frame(c, race, o)
        rows.append({"Outcome": label, "key": o, "Counties": len(g),
                     "Boys (per child)": wmean(g["boys"], g["w"]), "Girls (per child)": wmean(g["girls"], g["w"]),
                     "Gap per county": g["gap"].mean(), "Gap per child": wmean(g["gap"], g["w"]),
                     "Share where girls are ahead or higher": girls_ahead(g["gap"], o).mean()})
    return pd.DataFrame(rows).set_index("Outcome")


def household_vs_own(c: pd.DataFrame, race: str = "pooled") -> pd.DataFrame:
    """Per-child means for boys and girls: own income rank, household income rank, share married, and the
    spouse's own income rank. Counties with every estimate for both sexes."""
    rows = {}
    need = [f"{o}_{race}_{s}_p25" for o in ("kfr", "kir", "married", "spouse_rk") for s in ("male", "female")]
    d = c.dropna(subset=need)
    w = d[f"{race}_pooled_count"]
    for s, label in [("male", "Boys"), ("female", "Girls")]:
        rows[label] = {"Own income rank": wmean(d[f"kir_{race}_{s}_p25"], w),
                       "Household income rank": wmean(d[f"kfr_{race}_{s}_p25"], w),
                       "Married in 2015 (%)": wmean(d[f"married_{race}_{s}_p25"], w),
                       "Spouse's own income rank (if married)": wmean(d[f"spouse_rk_{race}_{s}_p25"], w)}
    t = pd.DataFrame(rows).T
    t.loc["Gap: boys − girls"] = t.loc["Boys"] - t.loc["Girls"]
    t.attrs["counties"] = len(d)
    return t


def gap_by_size(c: pd.DataFrame, outcomes: tuple = ("kfr", "kir", "working", "married"), race: str = "pooled"):
    """Mean gap by county-size fifth for several outcomes (each county once)."""
    out = {}
    for o in outcomes:
        g = gap_frame(c, race, o)
        g = g[g["w"].notna()]
        out[OUTCOME_VARS[o]] = g.groupby(pd.qcut(g["w"], 5, labels=QUINTILES), observed=True)["gap"].mean()
    return pd.DataFrame(out)
