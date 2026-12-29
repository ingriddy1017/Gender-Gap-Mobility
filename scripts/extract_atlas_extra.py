"""Extract the extra Opportunity Atlas columns this project uses into small committed files.

    python scripts/extract_atlas_extra.py [path/to/county_outcomes.csv] [path/to/cty_covariates.csv]

The full Atlas county file (Table 5, 193 MB unzipped) is not committed. Without a path, both files are downloaded
from Opportunity Insights into data/raw/_downloads/ (gitignored). Writes:

    data/raw/county_outcomes_extra.csv   individual income rank (kir), employment (working), marriage (married),
                                         spouse's income rank (spouse_rk): {pooled, black, hisp, white} x
                                         {male, female, pooled}, parents at p25, with standard errors
    data/raw/county_covariates.csv       pre-2020 county traits used as regression controls
"""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DL = RAW / "_downloads"
OUTCOMES_URL = "https://opportunityinsights.org/wp-content/uploads/2018/10/county_outcomes.zip"
COVARIATES_URL = "https://opportunityinsights.org/wp-content/uploads/2018/12/cty_covariates.csv"

EXTRA = ["kir", "working", "married", "spouse_rk"]
RACES = ["pooled", "black", "hisp", "white"]
SEXES = ["male", "female", "pooled"]
COVARIATES = {  # Atlas county covariates (cty_covariates.csv), all measured before 2020
    "med_hhinc2016": "Median household income, 2016 ($)",
    "popdensity2010": "Population per square mile, 2010",
    "poor_share2010": "Share below the poverty line, 2010",
    "share_black2010": "Black share of the population, 2010",
    "frac_coll_plus2010": "Share of adults with a college degree, 2010",
    "singleparent_share2010": "Share of single-parent households, 2010",
}


def fetch(url: str, dest: Path) -> Path:
    if not dest.exists():
        DL.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {url} ...")
        urllib.request.urlretrieve(url, dest)
    return dest


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    cov_path = Path(sys.argv[2]) if len(sys.argv) > 2 else fetch(COVARIATES_URL, DL / "cty_covariates.csv")

    cols = ["state", "county"] + [f"{o}_{r}_{s}_p25{e}" for o in EXTRA for r in RACES for s in SEXES
                                  for e in ("", "_se")]
    if out_path is None:
        z = zipfile.ZipFile(fetch(OUTCOMES_URL, DL / "county_outcomes.zip"))
        with z.open("county_outcomes.csv") as f:
            full = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8"), usecols=lambda c: c in cols)
    else:
        full = pd.read_csv(out_path, usecols=lambda c: c in cols)
    missing = sorted(set(cols) - set(full.columns))
    assert not missing, f"columns not in the Atlas file: {missing}"
    assert not full.duplicated(["state", "county"]).any()
    full[cols].to_csv(RAW / "county_outcomes_extra.csv", index=False, float_format="%.6g")

    cov = pd.read_csv(cov_path, usecols=["state", "county", *COVARIATES])
    assert not cov.duplicated(["state", "county"]).any()
    cov.to_csv(RAW / "county_covariates.csv", index=False, float_format="%.6g")
    print(f"county_outcomes_extra.csv: {len(full):,} counties x {len(cols) - 2} columns | "
          f"county_covariates.csv: {len(cov):,} counties")


if __name__ == "__main__":
    main()
