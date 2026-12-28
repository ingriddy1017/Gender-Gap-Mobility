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
    gg = mg.add_groups(g)
    tab = mg.shock_table(gg)["Card spending (%)"]
    assert tab.iloc[:3].tolist() == pytest.approx([-31.6, -26.0, -23.0], abs=.05)
    assert mg.anova(gg)["F"] == pytest.approx(23.0, abs=.1)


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
    slopes = [mg.coef_row(mg.regress(d, ctl))["Slope"]
              for ctl in [(), ("log_pop", "region"), ("log_pop", "region", "pooled_rank", "jail_boys")]]
    assert slopes == pytest.approx([.0268, .0130, .0136], abs=.0001)
    assert len(d) == 1612


def test_shrinkage(g):
    sh, info = mg.shrink(g)
    assert sh["reliability"].between(0, 1).all()
    assert sh["gap_adj"].var() < sh["gap"].var()
    assert sh.loc[sh["countyfips"] == WINKLER_TX, "gap_adj"].item() == pytest.approx(1.43, abs=.01)
    top = sh.nsmallest(5, "gap_adj")["name"].tolist()
    assert top[:2] == ["District Of Columbia, DC", "Prince Georges, MD"]


def test_race_gaps(counties):
    r = mg.race_gaps(counties)["Mean gap (per child)"]
    assert r.loc["Black"] == pytest.approx(-4.37, abs=.01)
    assert r.loc["Hispanic"] == pytest.approx(-1.88, abs=.01)
    assert r.loc["White"] == pytest.approx(-2.26, abs=.01)


def test_weekly_series():
    w = mg.load_weekly()
    assert w["week"].dt.dayofweek.eq(0).all()             # weeks start on Monday
    assert {"spend", "revenue", "merchants"} <= set(w.columns)


def test_girls_ahead_follows_the_outcome(counties):
    # Lower incarceration is better, so girls are "ahead" when boys' rate is higher (gap > 0).
    jail = mg.race_gaps(counties, "jail")["Share where girls are ahead"]
    assert (jail > .8).all()
    assert mg.race_gaps(counties)["Share where girls are ahead"].loc["All races"] == pytest.approx(.806, abs=.001)
