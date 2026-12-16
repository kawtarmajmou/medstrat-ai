"""MedStrat AI finance engine.

Transparent financial calculations for healthcare business scenarios in
Morocco: feasibility, break-even, ROI, payback, scenarios, sensitivity,
Monte Carlo and operational optimisation. Business inputs are editable
ILLUSTRATIVE assumptions (see reports/ASSUMPTIONS.md), not observed market
prices. Market data lives in src/real_data.py (official sources).
No machine-learning or LLM model is used in this module; "AI" in the
project name is a brand, and the platform is positioned honestly as a
data-driven healthcare business intelligence platform.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- data ----
_BUSINESSES = [
    # type, investment MAD, rent/mo, staff/mo, other fixed/mo, price/service, var cost/service, base services/mo, staff FTE, rooms
    ("Diagnostic laboratory", 1_800_000, 28_000, 95_000, 32_000, 320, 140, 1_150, 9, 4),
    ("Multispecialty clinic", 4_500_000, 65_000, 260_000, 80_000, 450, 170, 1_900, 18, 8),
    ("Dental centre", 1_200_000, 22_000, 70_000, 20_000, 550, 210, 430, 6, 4),
    ("Physiotherapy centre", 650_000, 15_000, 48_000, 12_000, 220, 60, 560, 5, 3),
    ("Telehealth hub", 900_000, 14_000, 95_000, 35_000, 160, 55, 1_600, 7, 2),
    ("Imaging centre", 6_000_000, 55_000, 180_000, 95_000, 950, 380, 720, 11, 5),
]



def generate_business_assumptions() -> pd.DataFrame:
    cols = ["business_type", "initial_investment_mad", "monthly_rent_mad",
            "monthly_staff_cost_mad", "other_fixed_monthly_mad",
            "avg_price_per_service_mad", "variable_cost_per_service_mad",
            "base_services_per_month", "staff_fte", "rooms"]
    df = pd.DataFrame(_BUSINESSES, columns=cols)
    df["data_status"] = "illustrative_assumption_not_market_price"
    return df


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




# ------------------------------------------------- assumption provenance ---
def assumption_provenance() -> pd.DataFrame:
    """Where every financial input comes from, and how to validate it."""
    rows = [
        ("initial_investment_mad", "Illustrative order-of-magnitude per business type",
         "Equipment supplier quotes + fit-out estimates"),
        ("monthly_rent_mad", "Illustrative; varies strongly by city/neighbourhood",
         "Local commercial listings / agency quotes for the exact site"),
        ("monthly_staff_cost_mad", "Illustrative staffing bundle per model",
         "Moroccan salary benchmarks + CNSS charges for planned roles"),
        ("avg_price_per_service_mad", "Illustrative; NOT an observed tariff",
         "NGAP nomenclature (CNOPS, on data.gov.ma) + competitor price checks"),
        ("variable_cost_per_service_mad", "Illustrative consumables/reagent share",
         "Supplier price lists per test/procedure"),
        ("base_services_per_month", "Illustrative operating volume scenario",
         "Catchment population x utilisation assumptions, validated locally"),
        ("Monte Carlo distributions", "Triangular/normal spreads around assumptions; "
         "chosen to express uncertainty, not fitted to observed data",
         "Replace spreads with observed variance once operating data exists"),
    ]
    return pd.DataFrame(rows, columns=["input", "current_basis", "how_to_validate"])


def stress_test(business) -> pd.DataFrame:
    """Downside viability: combined adverse shocks, not one-at-a-time."""
    shocks = [
        ("Base case", 1.00, 1.00, 1.00),
        ("Volume -30%", 0.70, 1.00, 1.00),
        ("Price -15%", 1.00, 0.85, 1.00),
        ("Costs +20%", 1.00, 1.00, 1.20),
        ("Combined downside", 0.70, 0.85, 1.20),
        ("Severe downside", 0.50, 0.80, 1.30),
    ]
    rows = []
    for name, vol, price, cost in shocks:
        b = dict(business)
        for k in ("monthly_rent_mad", "monthly_staff_cost_mad", "other_fixed_monthly_mad"):
            b[k] = float(b[k]) * cost
        f = feasibility(b, services_per_month=float(b["base_services_per_month"]) * vol,
                        price_multiplier=price)
        rows.append(dict(scenario=name, monthly_profit_mad=round(f.monthly_operating_profit_mad),
                         margin_pct=round(f.operating_margin_pct, 1),
                         profitable=f.monthly_operating_profit_mad > 0))
    return pd.DataFrame(rows)
