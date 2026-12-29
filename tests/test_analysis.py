"""The committed data reproduce the headline numbers quoted in the README, report and app."""
import numpy as np
import pytest

import mobilitygap as mg

PRINCE_GEORGES, MONTGOMERY_MD, WINKLER_TX = 24033, 24031, 48495


@pytest.fixture(scope="module")
def counties():
    return mg.load_counties()


@pytest.fixture(scope="module")
def g(counties):
    return mg.gap_frame(counties)


def test_sample(counties, g):
    assert len(counties) == len(g) == 3120
    assert counties["countyfips"].is_unique
    assert not (counties["state"] == 72).any()          # Puerto Rico is excluded
    assert np.allclose(g["gap"], g["boys"] - g["girls"])
    assert (g["gap_se"] > 0).all()


def test_mean_gap(g):
    t = mg.mean_gap_tests(g)
    assert t["mean_gap"] == pytest.approx(-1.80, abs=.01)
    assert t["wmean_gap"] == pytest.approx(-2.92, abs=.01)
    assert (t["wgap_lo"], t["wgap_hi"]) == pytest.approx((-3.09, -2.75), abs=.01)
    assert t["share_girls_ahead"] == pytest.approx(.806, abs=.001)
    assert t["corr"] == pytest.approx(.90, abs=.005)
    assert t["paired_p"] < 1e-10


def test_shock_by_gap_tercile(g):
    sh, _ = mg.shrink(g)
    gg = mg.add_groups(sh)                                 # default: terciles of the reliability-adjusted gap
    tab = mg.shock_table(gg)["Card spending (%)"]
    assert tab.iloc[:3].tolist() == pytest.approx([-30.4, -25.7, -23.2], abs=.05)
    assert mg.anova(gg)["F"] == pytest.approx(22.2, abs=.1)
    raw = mg.shock_table(mg.add_groups(sh, adjusted=False))["Card spending (%)"]
    assert raw.iloc[:3].tolist() == pytest.approx([-31.6, -26.0, -23.0], abs=.05)


def test_terciles_run_from_most_to_least_in_girls_favour(counties):
    # Income: girls' favour = most negative gap. Incarceration: girls' favour = most positive gap.
    for outcome in ("kfr", "jail"):
        gg = mg.add_groups(mg.shrink(mg.gap_frame(counties, "pooled", outcome))[0], outcome=outcome)
        means = gg.groupby("group", observed=True)["gap_adj"].mean()
        key = mg.favour_key(means, outcome).tolist()
        assert key == sorted(key)


def test_coverage(g):
    assert g["spend_apr"].notna().sum() == 1612
    assert g["revenue_apr"].notna().sum() == 752


def test_suppression(counties):
    s = mg.suppression(counties)
    assert s["n"] == 3120 and s["suppressed"] == 1454
    assert s["by_size_chi2"]["chi2"] == pytest.approx(1306, abs=1)


def test_county_comparison(g):
    r = mg.compare(g, PRINCE_GEORGES, MONTGOMERY_MD)
    assert r["z"] == pytest.approx(-2.43, abs=.01)
    assert r["p"] == pytest.approx(.015, abs=.001)


def test_regression_slopes(g):
    d = mg.regression_sample(g)
    slopes = [mg.coef_row(mg.regress(d, ctl))["Slope"] for ctl in [(), mg.BASE_CONTROLS, mg.FULL_CONTROLS]]
    assert slopes == pytest.approx([.0268, .0146, .0029], abs=.0001)
    assert len(d) == 1612


def test_pre2020_controls_remove_the_2020_link(g):
    rt = mg.robustness_table(mg.regression_sample(g))
    raw = rt[rt["Controls"] == "No controls"]
    full = rt[rt["Controls"] != "No controls"].iloc[1::3]       # "+ income, density, poverty, college" per weighting
    assert len(raw) == 3 and (raw["p-value"] < .001).all()
    assert (full["Controls"] == "+ income, density, poverty, college").all() and (full["p-value"] > .05).all()


def test_shrinkage(g):
    sh, info = mg.shrink(g)
    assert sh["reliability"].between(0, 1).all()
    assert sh["gap_adj"].var() < sh["gap"].var()
    assert sh.loc[sh["countyfips"] == WINKLER_TX, "gap_adj"].item() == pytest.approx(1.33, abs=.01)
    assert info["priors"].round(2).tolist() == [-1.41, -1.57, -1.58, -1.78, -2.65]   # shrink toward size-group means
    top = sh.nsmallest(5, "gap_adj")["name"].tolist()
    assert top[:3] == ["District of Columbia, DC", "San Francisco, CA", "Prince George's, MD"]


def test_race_gaps(counties):
    r = mg.race_gaps(counties)["Mean gap (per child)"]
    assert r.loc["Black"] == pytest.approx(-4.37, abs=.01)
    assert r.loc["Hispanic"] == pytest.approx(-1.88, abs=.01)
    assert r.loc["White"] == pytest.approx(-2.26, abs=.01)


def test_weekly_series():
    w = mg.load_weekly()
    assert w["week"].dt.day_of_week.eq(0).all()             # weeks start on Monday
    assert {"spend", "revenue", "merchants"} <= set(w.columns)


def test_girls_ahead_follows_the_outcome(counties):
    # Lower incarceration is better, so girls are "ahead" when boys' rate is higher (gap > 0).
    jail = mg.race_gaps(counties, "jail")["Share where girls are ahead"]
    assert (jail > .8).all()
    assert mg.race_gaps(counties)["Share where girls are ahead"].loc["All races"] == pytest.approx(.806, abs=.001)


def test_own_income_and_marriage(counties):
    prof = mg.outcome_profile(counties)
    assert 1 - prof.loc["Individual income rank", "Share where girls are ahead or higher"] == pytest.approx(.976, abs=.001)
    assert prof.loc["Individual income rank", "Gap per child"] == pytest.approx(4.86, abs=.01)
    assert prof.loc["Marriage rate", "Gap per child"] == pytest.approx(-4.15, abs=.01)
    hvo = mg.household_vs_own(counties)
    assert hvo.loc["Girls", "Spouse's own income rank (if married)"] == pytest.approx(66.2, abs=.1)
    assert hvo.loc["Boys", "Spouse's own income rank (if married)"] == pytest.approx(48.4, abs=.1)
    black = mg.outcome_profile(counties, "black")
    assert black.loc["Individual income rank", "Gap per child"] == pytest.approx(-2.48, abs=.01)
    assert black.loc["Employment rate", "Gap per child"] == pytest.approx(-11.28, abs=.01)


def test_county_names_keep_apostrophes(counties):
    names = counties.set_index("countyfips")["countyname"]
    assert names[PRINCE_GEORGES] == "Prince George's" and names[11001] == "District of Columbia"


def test_weights_are_low_income_children(counties):
    # The Atlas count is children under 18 in 2000 with below-median-income parents (kid_pooled_pooled_blw_p50_n).
    la = counties.set_index("countyfips").loc[6037]
    assert la["pooled_pooled_count"] == pytest.approx(1_576_718, abs=10)          # stored to 6 significant digits
