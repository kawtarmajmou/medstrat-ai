"""Strategy report generator: the decision workflow's final step.

Combines real regional evidence (src/real_data.py) with transparent
financial scenarios (src/medstrat_core.py). Every figure is labelled
observed / calculated / illustrative assumption.
"""
from __future__ import annotations

import pandas as pd

from .medstrat_core import (assumption_provenance, feasibility, monte_carlo,
                            scenarios, stress_test)
from .real_data import (aggregate_regions, load_facilities_datagovma,
                        real_opportunity_scores, weight_sensitivity_real)


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(out)


def strategy_report(business_type: str, region_name: str,
                    business_overrides: dict | None = None) -> str:
    from .medstrat_core import generate_business_assumptions
    regions = aggregate_regions()
    facilities = load_facilities_datagovma()
    scored = real_opportunity_scores(regions, facilities)
    row = scored[scored.region_name == region_name]
    if row.empty:
        raise ValueError(f"unknown region: {region_name}")
    r = row.iloc[0]
    sens = weight_sensitivity_real(regions, facilities)
    srow = sens[sens.region_name == region_name].iloc[0]
    businesses = generate_business_assumptions()
    b = businesses[businesses.business_type == business_type]
    if b.empty:
        raise ValueError(f"unknown business type: {business_type}")
    business = dict(b.iloc[0])
    if business_overrides:
        business.update(business_overrides)
    f = feasibility(business)
    mc = monte_carlo(business)
    scen = scenarios(business)
    stress = stress_test(business)
    verdict = ("Proceed to local validation"
               if r.commercial_viability_score >= 50 and f.monthly_operating_profit_mad > 0
               else "Validate carefully before committing capital"
               if f.monthly_operating_profit_mad > 0
               else "Not viable under current assumptions")
    lines = [
        f"# MedStrat AI — Strategy Report: {business_type} in {region_name}",
        "",
        f"**Verdict: {verdict}.**",
        "",
        "## Market evidence (observed, official sources)",
        f"- Opportunity score: **{r.opportunity_score:.1f}/100** "
        f"(rank {int(srow.rank_base)}/12; rank range {int(srow.rank_min)}–{int(srow.rank_max)} "
        "under ±50% weight perturbations)",
        f"- Healthcare need score: **{r.healthcare_need_score:.1f}/100** vs "
        f"commercial viability score: **{r.commercial_viability_score:.1f}/100** "
        f"(gap {r.need_minus_commercial:+.1f}) — need and ability to pay are different things",
        f"- Population 2024 (HCP census): {int(r.population_2024):,}; "
        f"growth 2014–2024: {r.population_growth_2014_2024_pct:+.2f}%",
        f"- Public facilities per 100k (MSPS 2025): {r.mapped_facilities_per_100k} "
        "(private supply by region is not published — public-supply view only; private competition cannot be measured regionally)",
        f"- Unemployment {r.unemployment_pct}% and illiteracy {r.illiteracy_pct}% "
        "(socioeconomic-capacity proxy, not measured income)",
        "",
        "## Financial scenario (illustrative assumptions — validate locally)",
        f"- Monthly revenue: {f.monthly_revenue_mad:,.0f} MAD; operating profit: "
        f"{f.monthly_operating_profit_mad:,.0f} MAD ({f.operating_margin_pct:.1f}% margin)",
        f"- Break-even: {f.break_even_services_per_month:,.0f} services/month "
        f"vs assumed {f.services_per_month:,.0f}",
        f"- ROI {f.roi_pct:.1f}%/year; payback "
        f"{f.payback_months if f.payback_months else 'not reached'} months",
        f"- Monte Carlo (5,000 runs, assumption spreads): median profit "
        f"{mc['median_monthly_profit_mad']:,.0f} MAD, "
        f"{mc['probability_profitable_pct']:.0f}% of simulated months profitable. "
        "Simulation expresses assumption uncertainty; it does not validate the assumptions.",
        "",
        "### Scenarios",
        _md(scen[["scenario", "monthly_operating_profit_mad", "operating_margin_pct"]]),
        "",
        "### Downside stress test",
        _md(stress),
        "",
        "## Assumption provenance",
        _md(assumption_provenance()),
        "",
        "## Limitations",
        "- Regional private-provider distribution is not published; private competition cannot be measured regionally.",
        "- Socioeconomic capacity is a proxy (unemployment/illiteracy), not household income.",
        "- Financial inputs are illustrative until replaced with dated local quotes.",
        "- Scores use documented weights; rank ranges above show sensitivity to those weights.",
        "",
        "Sources: HCP RGPH 2024 (CC BY 4.0) · data.gov.ma MSPS 2025 (ODbL) · "
        "World Bank/WHO. Decision support only, not investment advice.",
    ]
    return "\n".join(lines)
