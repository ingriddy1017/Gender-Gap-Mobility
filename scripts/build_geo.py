"""Shrink the county GeoJSON for the app: keep the sample's counties and round coordinates to ~100 m."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mobilitygap.data import load_counties  # noqa: E402

keep = {f"{f:05d}" for f in load_counties()["countyfips"]}
gj = json.loads((ROOT / "data/raw/geo/counties.json").read_text(encoding="latin-1"))


def rnd(x):
    return [rnd(v) for v in x] if isinstance(x, list) and x and isinstance(x[0], list) else [round(v, 3) for v in x]


RENAMED = {"02270": "02158", "46113": "46102"}   # Wade Hampton -> Kusilvak, AK (2015); Shannon -> Oglala Lakota, SD (2015)
for f in gj["features"]:
    f["id"] = RENAMED.get(f["id"], f["id"])

feats = [{"type": "Feature", "id": f["id"], "geometry": {"type": f["geometry"]["type"],
                                                        "coordinates": rnd(f["geometry"]["coordinates"])}}
         for f in gj["features"] if f["id"] in keep]
out = ROOT / "data/processed/counties_geo.json"
out.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
print(f"{len(feats)} of {len(keep)} sample counties have a shape; {out.stat().st_size / 1e6:.1f} MB")
