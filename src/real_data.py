"""MedStrat AI v0.2 — REAL data layer.

Regional market intelligence computed from official HCP RGPH 2024 census
indicators (1,503 communes, CC BY 4.0), aggregated to Morocco's 12 regions,
plus 2014 census regional populations for intercensal growth, and — when
available — mapped healthcare facilities per region (OpenStreetMap ODbL or
data.gov.ma). National health-system indicators are a sourced snapshot
(World Bank WDI / WHO, each value with its year).

What remains an assumption: private business inputs (rent, salaries,
prices). No open dataset publishes those reliably, so they stay editable
scenario assumptions and are never presented as market facts.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# HCP RGPH 2014 legal population by region (official census results).
POPULATION_2014 = {
    "Tanger-Tétouan-Al Hoceima": 3_556_729,
    "Oriental": 2_314_346,
    "Fès-Meknès": 4_236_892,
    "Rabat-Salé-Kénitra": 4_580_866,
    "Béni Mellal-Khénifra": 2_520_776,
    "Casablanca-Settat": 6_861_739,
    "Marrakech-Safi": 4_520_569,
    "Drâa-Tafilalet": 1_635_008,
    "Souss-Massa": 2_676_847,
    "Guelmim-Oued Noun": 433_757,
    "Laâyoune-Sakia El Hamra": 367_758,
    "Dakhla-Oued Ed-Dahab": 142_955,
}

# National snapshot: World Bank WDI (CC BY 4.0), underlying WHO sources.
# Each value keeps its own reference year — they are NOT all the same year.
NATIONAL_INDICATORS = [
    # code, name, value, year, unit
    ("SH.XPD.CHEX.GD.ZS", "Current health expenditure", 6.06, 2023, "% of GDP"),
    ("SH.XPD.CHEX.PC.CD", "Current health expenditure per capita", 232, 2023, "current US$"),
    ("SH.XPD.OOPC.CH.ZS", "Out-of-pocket share of health expenditure", 37.25, 2023, "%"),
    ("SH.MED.PHYS.ZS", "Physicians", 0.74, 2021, "per 1,000 people"),
    ("SH.MED.BEDS.ZS", "Hospital beds", 0.73, 2023, "per 1,000 people"),
    ("SH.MED.NUMW.P3", "Nurses and midwives", 0.87, 2023, "per 1,000 people"),
    ("SH.UHC.SRVS.CV.XD", "UHC service coverage index", 65, 2023, "index 0-100"),
    ("SP.DYN.LE00.IN", "Life expectancy at birth", 75.5, 2024, "years"),
    ("SP.POP.GROW", "Population growth", 0.91, 2025, "annual %"),
    ("NY.GDP.PCAP.CD", "GDP per capita", 4672, 2025, "current US$"),
]


def national_indicators() -> pd.DataFrame:
    df = pd.DataFrame(NATIONAL_INDICATORS,
                      columns=["indicator_code", "indicator_name", "value", "year", "unit"])
    df["source"] = "World Bank WDI (WHO underlying sources)"
    df["licence"] = "CC BY 4.0"
    df["data_status"] = "observed"
    return df


def _wavg(group: pd.DataFrame, col: str) -> float:
    sub = group.dropna(subset=[col])
    return float(np.average(sub[col], weights=sub.population_2024))


def aggregate_regions(communes: pd.DataFrame | None = None) -> pd.DataFrame:
    """Aggregate 1,503 HCP RGPH 2024 communes to the 12 regions."""
    if communes is None:
        communes = pd.read_csv(RAW / "hcp_rgph2024_communes.csv")
    rows = []
    for region, g in communes.groupby("region"):
        pop = int(g.population_2024.sum())
        rural_pop = int(g.loc[g.type == "rural", "population_2024"].sum())
        pop14 = POPULATION_2014[region]
        rows.append(dict(
            region_name=region,
            communes=int(len(g)),
            population_2024=pop,
            population_2014=pop14,
            population_growth_2014_2024_pct=round(100 * (pop / pop14 - 1), 2),
            population_cagr_2014_2024_pct=round(100 * ((pop / pop14) ** 0.1 - 1), 2),
            households_2024=int(g.households_2024.sum()),
            avg_household_size=round(pop / g.households_2024.sum(), 2),
            rural_population_share_pct=round(100 * rural_pop / pop, 1),
            unemployment_pct=round(_wavg(g, "unemployment"), 1),
            illiteracy_pct=round(_wavg(g, "illiteracy"), 1),
            disability_pct=round(_wavg(g, "disability"), 2),
            dependent_age_share_pct=round(_wavg(g, "dependent_age_share"), 1),
            no_running_water_pct=round(_wavg(g, "no_running_water"), 1),
            unsafe_wastewater_pct=round(_wavg(g, "unsafe_wastewater"), 1),
            vulnerability_score_mean=round(_wavg(g, "vulnerability_score"), 3),
            data_status="observed_hcp_rgph2024",
        ))
    df = pd.DataFrame(rows)
    assert df.population_2024.sum() == 36_828_330, df.population_2024.sum()
    return df


def _norm(series: pd.Series) -> pd.Series:
    lo, hi = series.min(), series.max()
    return (series - lo) / (hi - lo) if hi > lo else series * 0 + 0.5


# Transparent weights — a judgement, documented and sensitivity-tested.
REAL_WEIGHTS = {"market_size": 0.25, "need": 0.25, "growth": 0.15,
                "socioeconomic_capacity": 0.15,
                "basic_infrastructure_living_conditions": 0.10,
                "public_supply_gap": 0.10}


def real_opportunity_scores(regions: pd.DataFrame,
                            facilities: pd.DataFrame | None = None,
                            weights: dict | None = None) -> pd.DataFrame:
    """Opportunity score from REAL indicators (min-max normalised, 0-100).

    market_size       log population 2024 (HCP)
    need              vulnerability + disability + dependent-age share (HCP)
    growth            population CAGR 2014-2024 (HCP censuses)
    socioeconomic_capacity
                      low unemployment + low illiteracy (HCP). A PROXY for
                      ability to pay, not measured income/expenditure.
    basic_infrastructure_living_conditions
                      running-water + safe-wastewater access (HCP).
                      Living conditions, NOT healthcare infrastructure.
    public_supply_gap few PUBLIC facilities per 100k (data.gov.ma MSPS).
                      Private supply by region is not published, so this
                      is not a complete competition measure.

    Also returns two separate lenses, because social need is not the same
    as commercial opportunity:
      healthcare_need_score    = 60% need + 40% public supply gap
      commercial_viability_score = 35% market + 30% socioeconomic capacity
                                   + 20% growth + 15% living conditions
    """
    df = regions.copy()
    components = {
        "market_size": _norm(np.log(df.population_2024)),
        "need": (_norm(df.vulnerability_score_mean) + _norm(df.disability_pct)
                 + _norm(df.dependent_age_share_pct)) / 3,
        "growth": _norm(df.population_cagr_2014_2024_pct),
        "socioeconomic_capacity": (_norm(-df.unemployment_pct) + _norm(-df.illiteracy_pct)) / 2,
        "basic_infrastructure_living_conditions": (_norm(-df.no_running_water_pct)
                           + _norm(-df.unsafe_wastewater_pct)) / 2,
    }
    if facilities is not None and len(facilities):
        merged = df.merge(facilities, on="region_name", how="left")
        df["mapped_facilities"] = merged["mapped_facilities_total"].fillna(0).astype(int)
        df["mapped_facilities_per_100k"] = (
            df.mapped_facilities / df.population_2024 * 100_000).round(2)
        components["public_supply_gap"] = _norm(-df.mapped_facilities_per_100k)
    w = dict(REAL_WEIGHTS if weights is None else weights)
    w = {k: v for k, v in w.items() if k in components}
    total = sum(w.values())
    df["opportunity_score"] = 100 * sum(
        (w[k] / total) * components[k] for k in components)
    for k, comp in components.items():
        df[f"component_{k}"] = (100 * comp).round(1)
    df["opportunity_score"] = df.opportunity_score.round(2)
    df["score_basis"] = ("real_indicators_with_facilities" if "public_supply_gap" in components
                         else "real_indicators_no_facility_layer")
    gap = components.get("public_supply_gap", components["need"])
    df["healthcare_need_score"] = (100 * (0.60 * components["need"] + 0.40 * gap)).round(1)
    df["commercial_viability_score"] = (100 * (
        0.35 * components["market_size"] + 0.30 * components["socioeconomic_capacity"]
        + 0.20 * components["growth"]
        + 0.15 * components["basic_infrastructure_living_conditions"])).round(1)
    df["need_minus_commercial"] = (df.healthcare_need_score
                                   - df.commercial_viability_score).round(1)
    return df.sort_values("opportunity_score", ascending=False).reset_index(drop=True)


def project_population(regions: pd.DataFrame, target_year: int = 2030) -> pd.DataFrame:
    """Scenario projection: 2014-2024 CAGR continued. A scenario, not a forecast."""
    years = target_year - 2024
    out = regions[["region_name", "population_2024",
                   "population_cagr_2014_2024_pct"]].copy()
    out[f"population_{target_year}_scenario"] = (
        out.population_2024
        * (1 + out.population_cagr_2014_2024_pct / 100) ** years).round().astype(int)
    out["method"] = "2014-2024 intercensal CAGR continued (scenario)"
    return out.sort_values(f"population_{target_year}_scenario", ascending=False)


# --- data.gov.ma (Ministère de la Santé et de la Protection Sociale, ODbL) ---
_REGION_NAME_MAP = {
    "Laayoune-Sakia El Hamra": "Laâyoune-Sakia El Hamra",
    "Eddakhla-Oued Eddahab": "Dakhla-Oued Ed-Dahab",
    "Tanger-Tetouan-Al Hoceima": "Tanger-Tétouan-Al Hoceima",
}


def load_facilities_datagovma() -> pd.DataFrame:
    """Public facilities by region, end-2025 lists from data.gov.ma.

    Hospitals (184) + primary-care establishments ESSP (3,248), each named
    with region/province/commune/category in the source files.
    """
    if (RAW / "hopitaux_2025.xlsx").exists():
        hospitals = pd.read_excel(RAW / "hopitaux_2025.xlsx")
        essp = pd.read_excel(RAW / "essp_2025.xlsx", header=4).iloc[:, :5]
        essp.columns = ["region", "province", "commune", "name", "category"]
    else:  # CSV copies shipped in the GitHub repository
        hospitals = pd.read_csv(RAW / "hopitaux_2025.csv")
        essp = pd.read_csv(RAW / "essp_2025.csv")
        essp.columns = ["region", "province", "commune", "name", "category"]
    essp = essp.dropna(subset=["region"])
    h = hospitals.groupby("Région").size().rename("public_hospitals_2025")
    e = essp.groupby("region").size().rename("primary_care_facilities_2025")
    df = pd.DataFrame({
        "region_name": h.index.union(e.index),
    })
    df["public_hospitals_2025"] = df.region_name.map(h).fillna(0).astype(int)
    df["primary_care_facilities_2025"] = df.region_name.map(e).fillna(0).astype(int)
    df["region_name"] = df.region_name.replace(_REGION_NAME_MAP)
    df["mapped_facilities_total"] = (df.public_hospitals_2025
                                     + df.primary_care_facilities_2025)
    df["source"] = "data.gov.ma MSPS 2025 lists (ODbL)"
    df["data_status"] = "observed_official_list_2025"
    return df.sort_values("mapped_facilities_total", ascending=False).reset_index(drop=True)


def private_infrastructure_national() -> pd.DataFrame:
    """Private-sector health infrastructure, national totals 2025 (MSPS).

    The source file is national only — no regional breakdown is published,
    so these counts are never allocated to regions.
    """
    if (RAW / "infrastructures_privees_2025.xlsx").exists():
        raw = pd.read_excel(RAW / "infrastructures_privees_2025.xlsx", header=None)
        df = raw.iloc[2:, :2].copy()
        df.columns = ["infrastructure_type_fr", "count_2025"]
    else:
        df = pd.read_csv(RAW / "infrastructures_privees_2025.csv")
    df["count_2025"] = df.count_2025.astype(int)
    df["source"] = "data.gov.ma MSPS Infrastructures privées 2025 (ODbL)"
    df["data_status"] = "observed_official_national_total"
    return df.reset_index(drop=True)


def weight_sensitivity_real(regions: pd.DataFrame,
                            facilities: pd.DataFrame | None = None) -> pd.DataFrame:
    """Rank stability when each weight is perturbed ±50% (renormalised).

    Answers the reviewer's question: do regional rankings survive
    reasonable disagreement about the weights?
    """
    base = real_opportunity_scores(regions, facilities)
    ranks = {"region_name": base.region_name,
             "rank_base": range(1, len(base) + 1)}
    out = pd.DataFrame(ranks)
    for key in REAL_WEIGHTS:
        for label, factor in (("low", 0.5), ("high", 1.5)):
            w = dict(REAL_WEIGHTS); w[key] = w[key] * factor
            scored = real_opportunity_scores(regions, facilities, weights=w)
            rank_map = {r: i + 1 for i, r in enumerate(scored.region_name)}
            out[f"rank_{key}_{label}"] = out.region_name.map(rank_map)
    rank_cols = [c for c in out.columns if c.startswith("rank_")]
    out["rank_min"] = out[rank_cols].min(axis=1)
    out["rank_max"] = out[rank_cols].max(axis=1)
    out["rank_range"] = out.rank_max - out.rank_min
    return out
