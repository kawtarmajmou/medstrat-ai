"""MedStrat AI core engine.

Decision support for healthcare business strategy in Morocco.
All bundled data are SYNTHETIC DEMO data for portfolio demonstration:
they are not official statistics, market prices, or investment advice.
Financial formulas are transparent by design (see README).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- data ----
# Region names are Morocco's 12 regions. Every numeric value below is a
# synthetic demo parameter chosen to make the prototype behave plausibly;
# replace with sourced HCP / World Bank / WHO / OSM data before real use.
_REGIONS = [
    # name, capital lat, lon, pop_m(demo), demand, access_gap, growth, competition, income_idx
    ("Tanger-Tétouan-Al Hoceïma", 35.76, -5.83, 4.0, 0.72, 0.55, 0.68, 0.58, 0.62),
    ("L'Oriental", 34.68, -1.91, 2.3, 0.55, 0.72, 0.45, 0.35, 0.45),
    ("Fès-Meknès", 34.02, -5.00, 4.4, 0.74, 0.62, 0.58, 0.52, 0.55),
    ("Rabat-Salé-Kénitra", 34.02, -6.84, 4.9, 0.82, 0.38, 0.66, 0.78, 0.80),
    ("Béni Mellal-Khénifra", 32.34, -6.35, 2.6, 0.58, 0.78, 0.50, 0.30, 0.42),
    ("Casablanca-Settat", 33.59, -7.62, 7.4, 0.95, 0.30, 0.74, 0.95, 0.92),
    ("Marrakech-Safi", 31.63, -8.01, 4.8, 0.78, 0.58, 0.70, 0.62, 0.60),
    ("Drâa-Tafilalet", 31.93, -4.43, 1.7, 0.48, 0.88, 0.42, 0.20, 0.36),
    ("Souss-Massa", 30.42, -9.60, 2.9, 0.68, 0.60, 0.64, 0.48, 0.58),
    ("Guelmim-Oued Noun", 28.99, -10.06, 0.45, 0.40, 0.85, 0.38, 0.18, 0.40),
    ("Laâyoune-Sakia El Hamra", 27.15, -13.20, 0.40, 0.46, 0.70, 0.52, 0.25, 0.66),
    ("Dakhla-Oued Ed-Dahab", 23.68, -15.93, 0.20, 0.42, 0.80, 0.60, 0.15, 0.62),
]

_BUSINESSES = [
    # type, investment MAD, rent/mo, staff/mo, other fixed/mo, price/service, var cost/service, base services/mo, staff FTE, rooms
    ("Diagnostic laboratory", 1_800_000, 28_000, 95_000, 32_000, 320, 140, 1_150, 9, 4),
    ("Multispecialty clinic", 4_500_000, 65_000, 260_000, 80_000, 450, 170, 1_900, 18, 8),
    ("Dental centre", 1_200_000, 22_000, 70_000, 20_000, 550, 210, 430, 6, 4),
    ("Physiotherapy centre", 650_000, 15_000, 48_000, 12_000, 220, 60, 560, 5, 3),
    ("Telehealth hub", 900_000, 14_000, 95_000, 35_000, 160, 55, 1_600, 7, 2),
    ("Imaging centre", 6_000_000, 55_000, 180_000, 95_000, 950, 380, 720, 11, 5),
]


def generate_regions(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for i, (name, lat, lon, pop, dem, gap, gro, comp, inc) in enumerate(_REGIONS, 1):
        facilities = int(round(pop * (26 + 34 * (1 - gap)) * rng.uniform(0.92, 1.08)))
        rows.append(dict(
            region_id=i, region_name=name, capital_lat=lat, capital_lon=lon,
            population_m_demo=pop, demand_index=dem, accessibility_gap=gap,
            growth_index=gro, competitor_density=comp, income_index=inc,
            facilities_demo=facilities,
            facilities_per_100k_demo=round(facilities / (pop * 10), 2),
            data_status="synthetic_demo",
        ))
    return pd.DataFrame(rows)


def generate_business_assumptions() -> pd.DataFrame:
    cols = ["business_type", "initial_investment_mad", "monthly_rent_mad",
            "monthly_staff_cost_mad", "other_fixed_monthly_mad",
            "avg_price_per_service_mad", "variable_cost_per_service_mad",
            "base_services_per_month", "staff_fte", "rooms"]
    df = pd.DataFrame(_BUSINESSES, columns=cols)
    df["data_status"] = "synthetic_demo_assumption"
    return df


def generate_demand_history(regions: pd.DataFrame, months: int = 36,
                            seed: int = 7) -> pd.DataFrame:
    """Synthetic monthly service-demand index per region, 2023-2025."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2023-01-01", periods=months, freq="MS")
    rows = []
    for _, r in regions.iterrows():
        base = 40 + 90 * r.demand_index
        trend = 0.25 + 0.9 * r.growth_index
        for t, d in enumerate(dates):
            seasonal = 6 * math.sin(2 * math.pi * (d.month - 1) / 12)
            value = base + trend * t + seasonal + rng.normal(0, 2.5)
            rows.append(dict(region_name=r.region_name, month=d,
                             demand_index_value=round(max(value, 1.0), 2),
                             data_status="synthetic_demo"))
    return pd.DataFrame(rows)


# ------------------------------------------------------- market scoring ----
DEFAULT_WEIGHTS = {"demand": 0.35, "access_gap": 0.25, "growth": 0.20,
                   "income": 0.10, "competition": 0.10}  # competition subtracted


def opportunity_scores(regions: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    """Transparent weighted score O = wD*D + wA*A + wG*G + wI*I - wC*C (0-100)."""
    w = dict(DEFAULT_WEIGHTS if weights is None else weights)
    total = sum(w.values())
    if total <= 0:
        raise ValueError("weights must sum to a positive value")
    w = {k: v / total for k, v in w.items()}
    df = regions.copy()
    df["opportunity_score"] = 100 * (
        w["demand"] * df.demand_index + w["access_gap"] * df.accessibility_gap
        + w["growth"] * df.growth_index + w["income"] * df.income_index
        - w["competition"] * df.competitor_density)
    df["opportunity_score"] = df["opportunity_score"].round(2)
    return df.sort_values("opportunity_score", ascending=False).reset_index(drop=True)


def weight_sensitivity(regions: pd.DataFrame) -> pd.DataFrame:
    """Rank of each region under alternative weighting philosophies."""
    variants = {
        "balanced": DEFAULT_WEIGHTS,
        "demand_first": {"demand": .55, "access_gap": .10, "growth": .15, "income": .10, "competition": .10},
        "access_first": {"demand": .20, "access_gap": .50, "growth": .10, "income": .05, "competition": .15},
        "growth_first": {"demand": .25, "access_gap": .15, "growth": .45, "income": .05, "competition": .10},
    }
    out = pd.DataFrame({"region_name": regions.region_name})
    for name, w in variants.items():
        scored = opportunity_scores(regions, w)
        ranks = {r: i + 1 for i, r in enumerate(scored.region_name)}
        out[f"rank_{name}"] = out.region_name.map(ranks)
    rank_cols = [c for c in out.columns if c.startswith("rank_")]
    out["rank_range"] = out[rank_cols].max(axis=1) - out[rank_cols].min(axis=1)
    return out.sort_values("rank_balanced").reset_index(drop=True)


# ------------------------------------------------------------ finance ------
@dataclass
class Feasibility:
    business_type: str
    services_per_month: float
    monthly_revenue_mad: float
    monthly_fixed_costs_mad: float
    monthly_variable_costs_mad: float
    monthly_operating_profit_mad: float
    operating_margin_pct: float
    break_even_services_per_month: float
    annual_operating_profit_mad: float
    roi_pct: float
    payback_months: float | None

    def to_dict(self):
        return asdict(self)


def feasibility(business: pd.Series | dict, services_per_month: float | None = None,
                price_multiplier: float = 1.0, fixed_multiplier: float = 1.0) -> Feasibility:
    b = dict(business)
    services = float(b["base_services_per_month"] if services_per_month is None else services_per_month)
    if services < 0:
        raise ValueError("services_per_month cannot be negative")
    price = float(b["avg_price_per_service_mad"]) * price_multiplier
    var = float(b["variable_cost_per_service_mad"])
    fixed = (float(b["monthly_rent_mad"]) + float(b["monthly_staff_cost_mad"])
             + float(b["other_fixed_monthly_mad"])) * fixed_multiplier
    revenue = services * price
    variable = services * var
    profit = revenue - fixed - variable
    contribution = price - var
    break_even = fixed / contribution if contribution > 0 else math.inf
    annual = profit * 12
    investment = float(b["initial_investment_mad"])
    return Feasibility(
        business_type=b["business_type"], services_per_month=round(services, 1),
        monthly_revenue_mad=round(revenue, 2), monthly_fixed_costs_mad=round(fixed, 2),
        monthly_variable_costs_mad=round(variable, 2),
        monthly_operating_profit_mad=round(profit, 2),
        operating_margin_pct=round(100 * profit / revenue, 2) if revenue else 0.0,
        break_even_services_per_month=round(break_even, 2),
        annual_operating_profit_mad=round(annual, 2),
        roi_pct=round(100 * annual / investment, 2) if investment else 0.0,
        payback_months=round(investment / profit, 1) if profit > 0 else None,
    )


def scenarios(business) -> pd.DataFrame:
    """Conservative / expected / optimistic, per the blueprint."""
    specs = [("Conservative", 0.70, 0.95, 1.10),
             ("Expected", 1.00, 1.00, 1.00),
             ("Optimistic", 1.25, 1.05, 0.97)]
    base = float(dict(business)["base_services_per_month"])
    rows = []
    for name, vol, price_m, fixed_m in specs:
        f = feasibility(business, services_per_month=base * vol,
                        price_multiplier=price_m, fixed_multiplier=fixed_m)
        rows.append({"scenario": name, **f.to_dict()})
    return pd.DataFrame(rows)


def sensitivity(business, pct: float = 0.20) -> pd.DataFrame:
    """One-at-a-time +/-pct shocks on monthly operating profit (tornado data)."""
    base = feasibility(business).monthly_operating_profit_mad
    b = dict(business)
    shocks = {
        "Service volume": (feasibility(b, services_per_month=b["base_services_per_month"] * (1 - pct)),
                           feasibility(b, services_per_month=b["base_services_per_month"] * (1 + pct))),
        "Average price": (feasibility(b, price_multiplier=1 - pct),
                          feasibility(b, price_multiplier=1 + pct)),
        "Fixed costs": (feasibility(b, fixed_multiplier=1 + pct),   # worse when higher
                        feasibility(b, fixed_multiplier=1 - pct)),
    }
    rows = [{"driver": k, "profit_low_mad": lo.monthly_operating_profit_mad,
             "profit_high_mad": hi.monthly_operating_profit_mad,
             "swing_mad": round(hi.monthly_operating_profit_mad - lo.monthly_operating_profit_mad, 2),
             "base_profit_mad": base} for k, (lo, hi) in shocks.items()]
    return pd.DataFrame(rows).sort_values("swing_mad", ascending=False).reset_index(drop=True)


def monte_carlo(business, n: int = 5000, seed: int = 11) -> dict:
    """Uncertainty ranges: volume, price and fixed costs vary jointly."""
    rng = np.random.default_rng(seed)
    b = dict(business)
    volume = np.clip(rng.normal(1.0, 0.22, n), 0.25, 1.9) * b["base_services_per_month"]
    price = np.clip(rng.normal(1.0, 0.08, n), 0.7, 1.3) * b["avg_price_per_service_mad"]
    fixed = np.clip(rng.normal(1.0, 0.10, n), 0.7, 1.4) * (
        b["monthly_rent_mad"] + b["monthly_staff_cost_mad"] + b["other_fixed_monthly_mad"])
    profit = volume * (price - b["variable_cost_per_service_mad"]) - fixed
    return {
        "simulations": n,
        "mean_monthly_profit_mad": round(float(profit.mean()), 2),
        "median_monthly_profit_mad": round(float(np.median(profit)), 2),
        "p10_monthly_profit_mad": round(float(np.percentile(profit, 10)), 2),
        "p90_monthly_profit_mad": round(float(np.percentile(profit, 90)), 2),
        "probability_profitable_pct": round(100 * float((profit > 0).mean()), 1),
    }


# --------------------------------------------------------- optimisation ----
def optimise_operations(business, target_services: float | None = None) -> pd.DataFrame:
    """Search staff x rooms x hours plans; keep feasible, rank by profit.

    Capacity model (demo): each FTE delivers 150 services/month at 8h/day,
    each room caps throughput at 380 services/month. A plan is feasible if
    capacity covers >=95% of target and utilisation stays <=92%.
    """
    b = dict(business)
    target = float(b["base_services_per_month"] if target_services is None else target_services)
    staff_unit_cost = b["monthly_staff_cost_mad"] / max(b["staff_fte"], 1)
    room_unit_cost = (b["monthly_rent_mad"] + b["other_fixed_monthly_mad"]) / max(b["rooms"], 1)
    rows = []
    for staff in range(2, 26):
        for rooms in range(1, 11):
            for hours in (8, 10, 12):
                capacity = min(staff * 150 * hours / 8, rooms * 380 * hours / 8)
                served = min(target, capacity)
                if capacity < 0.95 * target or served / capacity > 0.92:
                    continue
                # overtime premium on staff cost beyond 8h/day
                fixed = (staff * staff_unit_cost * (1 + 0.12 * (hours - 8))
                         + rooms * room_unit_cost)
                profit = served * (b["avg_price_per_service_mad"]
                                   - b["variable_cost_per_service_mad"]) - fixed
                rows.append(dict(staff_fte=staff, rooms=rooms, hours_per_day=hours,
                                 capacity_services=round(capacity), served_services=round(served),
                                 utilisation_pct=round(100 * served / capacity, 1),
                                 monthly_fixed_costs_mad=round(fixed, 2),
                                 monthly_operating_profit_mad=round(profit, 2)))
    if not rows:
        return pd.DataFrame()
    return (pd.DataFrame(rows).sort_values("monthly_operating_profit_mad", ascending=False)
            .head(5).reset_index(drop=True))


# ------------------------------------------------------------- analytics ---
def kmeans_regions(regions: pd.DataFrame, k: int = 3, seed: int = 3,
                   iterations: int = 100) -> pd.DataFrame:
    """Deterministic NumPy K-Means on standardised market indicators."""
    feats = ["demand_index", "accessibility_gap", "growth_index",
             "competitor_density", "income_index"]
    X = regions[feats].to_numpy(float)
    X = (X - X.mean(0)) / X.std(0)
    rng = np.random.default_rng(seed)
    centres = X[rng.choice(len(X), k, replace=False)].copy()
    labels = np.zeros(len(X), dtype=int)
    for _ in range(iterations):
        dist = ((X[:, None, :] - centres[None, :, :]) ** 2).sum(2)
        new = dist.argmin(1)
        if (new == labels).all():
            labels = new
            break
        labels = new
        for j in range(k):
            if (labels == j).any():
                centres[j] = X[labels == j].mean(0)
    # silhouette (small n, exact)
    D = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(2))
    sil = []
    for i in range(len(X)):
        same = labels == labels[i]; same[i] = False
        a = D[i, same].mean() if same.any() else 0.0
        b = min(D[i, labels == j].mean() for j in range(k) if j != labels[i])
        sil.append((b - a) / max(a, b) if max(a, b) > 0 else 0.0)
    out = regions[["region_name"]].copy()
    out["cluster"] = labels
    out.attrs["silhouette"] = round(float(np.mean(sil)), 3)
    return out


def forecast_demand(history: pd.DataFrame, region_name: str,
                    horizon: int = 6, holdout: int = 6) -> dict:
    """Trend + monthly seasonality (least squares) vs seasonal-naive baseline.

    Evaluated on a time-based holdout; synthetic data, so this validates the
    method, not real-world demand.
    """
    s = (history[history.region_name == region_name]
         .sort_values("month").reset_index(drop=True))
    y = s.demand_index_value.to_numpy(float)
    months = s.month.dt.month.to_numpy()

    def design(t, m):
        return np.column_stack([np.ones(len(t)), t] +
                               [(m == j).astype(float) for j in range(2, 13)])

    t_all = np.arange(len(y), dtype=float)
    train = len(y) - holdout
    coef, *_ = np.linalg.lstsq(design(t_all[:train], months[:train]), y[:train], rcond=None)
    pred_hold = design(t_all[train:], months[train:]) @ coef
    naive_hold = y[train - 12: len(y) - 12]
    mae = float(np.mean(np.abs(y[train:] - pred_hold)))
    mae_naive = float(np.mean(np.abs(y[train:] - naive_hold)))
    coef_full, *_ = np.linalg.lstsq(design(t_all, months), y, rcond=None)
    future_months = np.array([((months[-1] + i - 1) % 12) + 1 for i in range(1, horizon + 1)])
    future_t = np.arange(len(y), len(y) + horizon, dtype=float)
    future = design(future_t, future_months) @ coef_full
    return {"region_name": region_name, "holdout_months": holdout,
            "mae_model": round(mae, 2), "mae_seasonal_naive": round(mae_naive, 2),
            "forecast_next_6m": [round(float(v), 1) for v in future]}


# ------------------------------------------------------------- consultant --
def consultant_answer(question: str, scored: pd.DataFrame, business,
                      feas: Feasibility, mc: dict) -> str:
    """Rule-based, traceable answers grounded only in platform calculations."""
    q = question.lower()
    top = scored.iloc[0]
    if any(w in q for w in ("region", "market", "where", "opportunit")):
        return (f"Top-ranked demo region: {top.region_name} "
                f"(opportunity score {top.opportunity_score:.1f}/100; demand "
                f"{top.demand_index:.2f}, accessibility gap {top.accessibility_gap:.2f}, "
                f"competition {top.competitor_density:.2f}). The score is a screening "
                f"signal on synthetic demo data, not proof of demand.")
    if any(w in q for w in ("break", "even", "profit", "feasib", "payback", "roi")):
        payback = (f"{feas.payback_months:.0f} months" if feas.payback_months
                   else "not reached at current assumptions")
        return (f"{feas.business_type}: break-even is "
                f"{feas.break_even_services_per_month:,.0f} services/month; at "
                f"{feas.services_per_month:,.0f} services, monthly operating profit is "
                f"{feas.monthly_operating_profit_mad:,.0f} MAD "
                f"({feas.operating_margin_pct:.1f}% margin), ROI {feas.roi_pct:.1f}%/year, "
                f"payback {payback}. Estimates only — validate prices and costs locally.")
    if any(w in q for w in ("risk", "uncertain", "monte", "scenario")):
        return (f"Monte Carlo ({mc['simulations']:,} runs): median monthly profit "
                f"{mc['median_monthly_profit_mad']:,.0f} MAD, 10th–90th percentile "
                f"{mc['p10_monthly_profit_mad']:,.0f} to {mc['p90_monthly_profit_mad']:,.0f} MAD, "
                f"probability of a profitable month {mc['probability_profitable_pct']:.0f}%.")
    return ("Ask me about regions/opportunity, break-even/profitability, or risk/scenarios. "
            "I answer only from this platform's calculations and label synthetic assumptions.")
