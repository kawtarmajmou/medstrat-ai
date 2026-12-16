"""Fetch REAL public data for MedStrat AI v0.2.

Sources (all open, with attribution recorded in reports/DATA_DICTIONARY.md):
  1. World Bank World Development Indicators API (CC BY 4.0) — Morocco series.
  2. OpenStreetMap via Overpass API (ODbL, © OpenStreetMap contributors) —
     mapped healthcare facilities counted inside each region boundary.
  3. HCP RGPH 2024 commune census table (CC BY 4.0) — copied from the
     author's AMANAH project, which processed the official HCP indicators.

Run:  python -m src.fetch_real_data
Raw outputs land in data/raw/ with a fetch timestamp; nothing is invented —
if a source is unreachable the script fails loudly instead of substituting
demo values.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = {"User-Agent": "MedStratAI/0.2 (portfolio research; contact via GitHub kawtarmajmou)"}

WORLD_BANK_INDICATORS = {
    "SP.POP.TOTL": "Population, total",
    "SP.POP.GROW": "Population growth (annual %)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total)",
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "SH.XPD.CHEX.GD.ZS": "Current health expenditure (% of GDP)",
    "SH.XPD.CHEX.PC.CD": "Current health expenditure per capita (current US$)",
    "SH.XPD.OOPC.CH.ZS": "Out-of-pocket expenditure (% of current health expenditure)",
    "SH.MED.PHYS.ZS": "Physicians (per 1,000 people)",
    "SH.MED.BEDS.ZS": "Hospital beds (per 1,000 people)",
    "SH.MED.NUMW.P3": "Nurses and midwives (per 1,000 people)",
    "SH.UHC.SRVS.CV.XD": "UHC service coverage index",
    "SP.DYN.LE00.IN": "Life expectancy at birth (years)",
}


def _get_json(url: str, data: bytes | None = None, timeout: int = 120):
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_world_bank() -> pd.DataFrame:
    rows = []
    for code, name in WORLD_BANK_INDICATORS.items():
        url = (f"https://api.worldbank.org/v2/country/MAR/indicator/{code}"
               f"?format=json&per_page=200&date=2000:2026")
        payload = _get_json(url)
        series = payload[1] or []
        for obs in series:
            if obs.get("value") is not None:
                rows.append(dict(indicator_code=code, indicator_name=name,
                                 year=int(obs["date"]), value=float(obs["value"]),
                                 source="World Bank WDI API", licence="CC BY 4.0"))
        print(f"World Bank {code}: {sum(1 for r in rows if r['indicator_code']==code)} obs")
    return pd.DataFrame(rows).sort_values(["indicator_code", "year"])


def _overpass(query: str):
    return _get_json("https://overpass-api.de/api/interpreter",
                     data=urllib.parse.urlencode({"data": query}).encode())


def fetch_osm_facilities() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Count mapped healthcare facilities per Moroccan region (OSM, ODbL).

    Caveat: OSM completeness varies by place and facility type; counts are
    'mapped facilities', a lower bound and a competition proxy — not an
    official registry.
    """
    regions_q = ('[out:json][timeout:90];'
                 'area["ISO3166-1"="MA"][admin_level=2]->.ma;'
                 'rel(area.ma)["boundary"="administrative"]["admin_level"="4"];'
                 'out tags;')
    rels = _overpass(regions_q)["elements"]
    print(f"OSM admin_level=4 regions in Morocco: {len(rels)}")
    summary, detail = [], []
    for rel in rels:
        tags = rel.get("tags", {})
        name = tags.get("name:fr") or tags.get("name") or str(rel["id"])
        area_id = 3600000000 + rel["id"]
        q = (f'[out:json][timeout:120];area({area_id})->.a;'
             '(nwr(area.a)["amenity"~"^(hospital|clinic|pharmacy|doctors|dentist)$"];'
             'nwr(area.a)["healthcare"];);out tags;')
        elements = _overpass(q)["elements"]
        counts: dict[str, int] = {}
        for el in elements:
            t = el.get("tags", {})
            kind = t.get("amenity") or t.get("healthcare") or "other"
            counts[kind] = counts.get(kind, 0) + 1
            detail.append(dict(region_osm_name=name, osm_type=el["type"],
                               osm_id=el["id"], facility_kind=kind,
                               facility_name=t.get("name", "")))
        summary.append(dict(region_osm_name=name, osm_relation_id=rel["id"],
                            mapped_facilities_total=len(elements),
                            **{f"mapped_{k}": v for k, v in sorted(counts.items())}))
        print(f"  {name}: {len(elements)} mapped facilities {counts}")
        time.sleep(2)  # be polite to the shared Overpass service
    return pd.DataFrame(summary), pd.DataFrame(detail)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    wb = fetch_world_bank()
    wb.to_csv(RAW / "worldbank_morocco_indicators.csv", index=False)
    summary, detail = fetch_osm_facilities()
    summary.to_csv(RAW / "osm_health_facilities_by_region.csv", index=False)
    detail.to_csv(RAW / "osm_health_facilities_detail.csv", index=False)
    meta = {"fetched_at_utc": stamp,
            "world_bank_rows": int(len(wb)),
            "osm_regions": int(len(summary)),
            "osm_mapped_facilities": int(summary.mapped_facilities_total.sum())}
    (RAW / "fetch_metadata.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
