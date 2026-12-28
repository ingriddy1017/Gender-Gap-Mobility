"""Rebuild data/processed from data/raw. Downloads the large Affinity file if it is missing.

    python scripts/build_data.py
"""
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mobilitygap.data import PROCESSED, RAW, TRACKER_URL, build  # noqa: E402

affinity = RAW / "tracker" / "Affinity - County - Daily.csv"
if not affinity.exists():
    print("Downloading Affinity - County - Daily.csv (41 MB) ...")
    urllib.request.urlretrieve(TRACKER_URL + "Affinity%20-%20County%20-%20Daily.csv", affinity)

counties, weekly = build()
PROCESSED.mkdir(parents=True, exist_ok=True)
counties.to_csv(PROCESSED / "counties.csv", index=False, float_format="%.6g")
weekly.to_csv(PROCESSED / "tracker_weekly.csv.gz", index=False, date_format="%Y-%m-%d")
print(f"counties.csv: {len(counties):,} counties | tracker_weekly.csv.gz: {len(weekly):,} county-weeks")
