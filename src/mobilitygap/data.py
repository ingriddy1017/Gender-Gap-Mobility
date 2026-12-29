"""Build the county file: Opportunity Atlas outcomes and covariates + Economic Tracker 2020 shock + county names.

One row = one U.S. county (50 states + DC) with both a boys' and a girls' estimate for children whose parents
were at the 25th percentile of the national income distribution (3,120 counties).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

ATLAS_URL = "https://opportunityinsights.org/wp-content/uploads/2018/10/county_outcomes_simple.csv"
TRACKER_URL = "https://raw.githubusercontent.com/OpportunityInsights/EconomicTracker/main/data/"

RACES = {"pooled": "All races", "black": "Black", "hisp": "Hispanic", "white": "White"}
SEXES = {"male": "Boys", "female": "Girls", "pooled": "Boys and girls"}
OUTCOME_VARS = {"kfr": "Household income rank", "kir": "Individual income rank", "working": "Employment rate",
                "married": "Marriage rate", "jail": "Incarceration rate"}
# +1: higher is better for the child; -1: lower is better; 0: neither (marriage is described, not ranked)
DIRECTION = {"kfr": 1, "kir": 1, "working": 1, "married": 0, "jail": -1}
EXTRA_VARS = ["spouse_rk"]                       # loaded for the marriage decomposition, not offered as an outcome
COVARIATES = ["med_hhinc2016", "popdensity2010", "poor_share2010", "share_black2010", "frac_coll_plus2010",
              "singleparent_share2010"]
# The tracker's GeoIDs file drops apostrophes and accents
NAME_FIXES = {11001: "District of Columbia", 24033: "Prince George's", 19141: "O'Brien", 35013: "Doña Ana"}

REGION = {}
for _f in [9, 23, 25, 33, 34, 36, 42, 44, 50]:
    REGION[_f] = "Northeast"
for _f in [17, 18, 19, 20, 26, 27, 29, 31, 38, 39, 46, 55]:
    REGION[_f] = "Midwest"
for _f in [1, 5, 10, 11, 12, 13, 21, 22, 24, 28, 37, 40, 45, 47, 48, 51, 54]:
    REGION[_f] = "South"
for _f in [2, 4, 6, 8, 15, 16, 30, 32, 35, 41, 49, 53, 56]:
    REGION[_f] = "West"

APRIL_2020 = ("2020-04-01", "2020-04-30")
SERIES_WINDOW = ("2020-01-13", "2021-12-31")


def outcome_columns() -> list[str]:
    """Every Atlas estimate and standard error used: {kfr, kir, working, married, jail, spouse_rk}
    x {pooled, black, hisp, white} x {male, female, pooled}, parents at the 25th percentile."""
    cols = []
    for v in [*OUTCOME_VARS, *EXTRA_VARS]:
        for r in RACES:
            for s in SEXES:
                cols += [f"{v}_{r}_{s}_p25", f"{v}_{r}_{s}_p25_se"]
    return cols


def count_columns() -> list[str]:
    return [f"{r}_{s}_count" for r in RACES for s in SEXES]


# ── Opportunity Atlas ───────────────────────────────────────────────────────────────────────────────
def load_atlas(path: Path = RAW / "county_outcomes_simple.csv",
               extra: Path = RAW / "county_outcomes_extra.csv",
               covariates: Path = RAW / "county_covariates.csv") -> pd.DataFrame:
    """Apply the sample rules: drop Puerto Rico (no child counts), keep counties with both a boys' and a girls'
    household-income estimate. Missing (suppressed) values stay missing; nothing is filled with 0. Ranks and rates
    move to 0-100. Adds individual income, employment, marriage and spouse's rank from the full Atlas county file,
    and pre-2020 county covariates."""
    atlas = pd.read_csv(path)
    assert not atlas.duplicated(["state", "county"]).any()
    n = len(atlas)
    atlas = (atlas.merge(pd.read_csv(extra), on=["state", "county"], how="left", validate="one_to_one")
                  .merge(pd.read_csv(covariates), on=["state", "county"], how="left", validate="one_to_one"))
    assert len(atlas) == n
    us = atlas[atlas["state"] != 72]
    keep = us["kfr_pooled_male_p25"].notna() & us["kfr_pooled_female_p25"].notna()
    a = us[keep].copy()
    a["countyfips"] = a["state"] * 1000 + a["county"]
    est = [c for c in outcome_columns() if c in a.columns]
    a = a.copy()
    a[est] = a[est] * 100
    a["region"] = a["state"].map(REGION)
    assert a["countyfips"].is_unique and a["region"].notna().all()
    return a


# ── Economic Tracker ────────────────────────────────────────────────────────────────────────────────
def _week_start(d: pd.Series) -> pd.Series:
    return d - pd.to_timedelta(d.dt.weekday, unit="D")


def collapse_affinity(path: Path = RAW / "tracker" / "Affinity - County - Daily.csv"):
    """Card spending (% change vs. Jan 2020, seasonally adjusted, 7-day average).
    Returns (April 2020 mean per county, weekly mean per county for 2020-21). Daily rows only."""
    s = pd.read_csv(path, na_values=".", low_memory=False)
    s["date"] = pd.to_datetime(s[["year", "month", "day"]])
    assert not s.duplicated(["countyfips", "date"]).any()
    s = s[s["freq"] == "d"]
    apr = (s[s["date"].between(*APRIL_2020)].groupby("countyfips")
           .agg(spend_apr=("spend_all", "mean"), spend_days=("spend_all", "count")).reset_index())
    apr.loc[apr["spend_days"] == 0, "spend_apr"] = np.nan
    win = s[s["date"].between(*SERIES_WINDOW)].dropna(subset=["spend_all"]).copy()
    win["week"] = _week_start(win["date"])
    wk = win.groupby(["countyfips", "week"])["spend_all"].mean().rename("spend").reset_index()
    return apr, wk


def collapse_womply(path: Path = RAW / "tracker" / "Womply - County - Weekly.csv"):
    """Small-business revenue and open merchants (% change vs. Jan 2020). Weeks are dated by their last day."""
    w = pd.read_csv(path, na_values=".", low_memory=False)
    w["date"] = pd.to_datetime(dict(year=w["year"], month=w["month"], day=w["day_endofweek"]))
    assert not w.duplicated(["countyfips", "date"]).any()
    apr = (w[w["date"].between(*APRIL_2020)].groupby("countyfips")
           .agg(revenue_apr=("revenue_all", "mean"), merchants_apr=("merchants_all", "mean"),
                revenue_weeks=("revenue_all", "count")).reset_index())
    apr.loc[apr["revenue_weeks"] == 0, ["revenue_apr", "merchants_apr"]] = np.nan
    win = w[w["date"].between(*SERIES_WINDOW)].copy()
    win["week"] = _week_start(win["date"] - pd.Timedelta(days=6))
    wk = win.rename(columns={"revenue_all": "revenue", "merchants_all": "merchants"})[
        ["countyfips", "week", "revenue", "merchants"]]
    return apr, wk


# ── Merge ───────────────────────────────────────────────────────────────────────────────────────────
def build(raw: Path = RAW) -> tuple[pd.DataFrame, pd.DataFrame]:
    a = load_atlas(raw / "county_outcomes_simple.csv", raw / "county_outcomes_extra.csv", raw / "county_covariates.csv")
    geo = pd.read_csv(raw / "tracker" / "GeoIDs - County.csv")
    s_apr, s_wk = collapse_affinity(raw / "tracker" / "Affinity - County - Daily.csv")
    r_apr, r_wk = collapse_womply(raw / "tracker" / "Womply - County - Weekly.csv")

    n = len(a)
    c = (a.merge(geo[["countyfips", "countyname", "statename", "stateabbrev", "county_pop2019"]],
                 on="countyfips", how="left", validate="one_to_one")
          .merge(s_apr, on="countyfips", how="left", validate="one_to_one")
          .merge(r_apr, on="countyfips", how="left", validate="one_to_one"))
    assert len(c) == n and c["countyfips"].is_unique
    c["countyname"] = (c["countyfips"].map(NAME_FIXES).fillna(c["countyname"])
                       .str.replace(r"^(Ste?) ", r"\1. ", regex=True)          # St Louis -> St. Louis, as Census writes it
                       .str.replace(" The ", " the "))                          # St. John the Baptist
    for col in ["spend_apr", "revenue_apr", "merchants_apr"]:
        c[col] = c[col] * 100                                  # % change vs. the county's own Jan 2020

    keep = (["countyfips", "state", "county", "countyname", "statename", "stateabbrev", "region", "cz", "czname",
             "county_pop2019"] + [x for x in count_columns() if x in c.columns]
            + [x for x in outcome_columns() if x in c.columns] + COVARIATES
            + ["spend_apr", "spend_days", "revenue_apr", "merchants_apr", "revenue_weeks"])
    counties = c[keep].sort_values("countyfips").reset_index(drop=True)

    wk = (s_wk.merge(r_wk, on=["countyfips", "week"], how="outer")
              .loc[lambda d: d["countyfips"].isin(counties["countyfips"])]
              .sort_values(["countyfips", "week"]).reset_index(drop=True))
    for col in ["spend", "revenue", "merchants"]:
        wk[col] = (wk[col] * 100).round(3)
    return counties, wk


def load_counties(path: Path = PROCESSED / "counties.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def load_weekly(path: Path = PROCESSED / "tracker_weekly.csv.gz") -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["week"])
