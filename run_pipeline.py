"""MedStrat AI v0.3 pipeline — REAL market data.

Regional intelligence from HCP RGPH 2024 census (1,503 communes -> 12
regions), national health indicators from World Bank WDI/WHO snapshot, and
mapped healthcare facilities per region when a facilities file is present
in data/raw (data.gov.ma / OpenStreetMap). Business finance uses editable
illustrative assumptions — labelled as such everywhere.

Usage:  python run_pipeline_v2.py
Outputs: data/*.csv, reports/metrics.json, reports/medstrat_dashboard.html
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.medstrat_core import (feasibility, generate_business_assumptions,
                               monte_carlo, optimise_operations, scenarios,
                               sensitivity)
from src.real_data import (aggregate_regions, load_facilities_datagovma,
                           national_indicators, private_infrastructure_national,
                           project_population, real_opportunity_scores, weight_sensitivity_real)

ROOT = Path(__file__).parent
EXAMPLE_BUSINESS = "Diagnostic laboratory"


def load_facilities() -> pd.DataFrame | None:
    if (ROOT / "data" / "raw" / "hopitaux_2025.xlsx").exists() or (ROOT / "data" / "raw" / "hopitaux_2025.csv").exists():
        return load_facilities_datagovma()
    return None


def svg_bars(labels, values, colour="#2dd4bf", width=540, row=26, fmt="{:,.1f}"):
    mx = max(values) or 1
    parts = [f'<svg viewBox="0 0 {width} {row*len(values)+8}" width="100%">']
    for i, (lab, v) in enumerate(zip(labels, values)):
        y = i * row + 4
        w = (width - 225) * v / mx
        parts.append(
            f'<text x="0" y="{y+15}" fill="#cbd5e1" font-size="12">{lab}</text>'
            f'<rect x="195" y="{y+3}" width="{w:.0f}" height="14" rx="4" fill="{colour}"/>'
            f'<text x="{200+w:.0f}" y="{y+15}" fill="#e2e8f0" font-size="12">{fmt.format(v)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_dashboard(m, scored, scen, sens, national, projection):
    top = scored.iloc[0]
    mc = m["monte_carlo"]
    nat = {r.indicator_code: r for r in national.itertuples()}
    kpis = [
        ("Population (HCP census 2024)", "36,828,330", "1,503 communes · 12 regions"),
        ("Top opportunity region", f"{top.opportunity_score:.1f}/100", top.region_name),
        ("Health spending", f"{nat['SH.XPD.CHEX.GD.ZS'].value:.2f}% of GDP",
         f"World Bank/WHO {int(nat['SH.XPD.CHEX.GD.ZS'].year)}"),
        ("Physicians", f"{nat['SH.MED.PHYS.ZS'].value:.2f}/1,000",
         f"World Bank/WHO {int(nat['SH.MED.PHYS.ZS'].year)}"),
        ("Hospital beds", f"{nat['SH.MED.BEDS.ZS'].value:.2f}/1,000",
         f"World Bank/WHO {int(nat['SH.MED.BEDS.ZS'].year)}"),
        ("UHC coverage index", f"{nat['SH.UHC.SRVS.CV.XD'].value:.0f}/100",
         f"WHO {int(nat['SH.UHC.SRVS.CV.XD'].year)}"),
    ]
    if m.get("facilities"):
        kpis.append(("Public health facilities 2025", f"{m['facilities']['total']:,}",
                     m["facilities"]["source"]))
    kpi_html = "".join(
        f'<div class="kpi"><div class="kpi-label">{a}</div><div class="kpi-value">{b}</div>'
        f'<div class="kpi-sub">{c}</div></div>' for a, b, c in kpis)
    has_fac = "mapped_facilities_per_100k" in scored
    fac_col = "<th>Public facilities/100k</th>" if has_fac else ""
    region_rows = "".join(
        f"<tr><td>{i+1}</td><td>{r.region_name}</td><td>{r.opportunity_score:.1f}</td>"
        f"<td>{r.population_2024:,}</td><td>{r.population_growth_2014_2024_pct:+.1f}%</td>"
        f"<td>{r.unemployment_pct:.1f}%</td><td>{r.vulnerability_score_mean:.3f}</td>"
        + (f"<td>{r.mapped_facilities_per_100k:.1f}</td>" if has_fac else "") + "</tr>"
        for i, r in scored.iterrows())
    scen_rows = "".join(
        f"<tr><td>{r.scenario}</td><td>{r.services_per_month:,.0f}</td>"
        f"<td>{r.monthly_revenue_mad:,.0f}</td><td>{r.monthly_operating_profit_mad:,.0f}</td>"
        f"<td>{r.roi_pct:.1f}%</td><td>{r.payback_months if r.payback_months else '—'}</td></tr>"
        for r in scen.itertuples())
    nat_rows = "".join(
        f"<tr><td>{r.indicator_name}</td><td>{r.value:g} {r.unit}</td><td>{int(r.year)}</td></tr>"
        for r in national.itertuples())
    nav = ["Executive Overview", "Market Intelligence", "Business Feasibility",
           "Financial Simulator", "Operational Optimization", "AI Consultant",
           "Reports & Export"]
    nav_html = "".join(f'<div class="nav{" active" if i==0 else ""}">{n}</div>'
                       for i, n in enumerate(nav))
    proj_top = projection.head(6)
    fac_note = "" if m.get("facilities") else " (facility layer pending — renormalised)"
    fac_src = (", " + m["facilities"]["source"]) if m.get("facilities") else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>MedStrat AI — Executive Overview (Real Data)</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#040d1d;color:#e2e8f0;
font-family:Inter,Segoe UI,Arial,sans-serif}}
.layout{{display:flex;min-height:100vh}}
aside{{width:225px;background:#071426;border-right:1px solid #123;padding:22px 16px;flex:none}}
.logo{{font-size:21px;font-weight:800;color:#38bdf8;letter-spacing:.4px}}
.logo span{{color:#2dd4bf}}.tag{{color:#94a3b8;font-size:12px;margin:4px 0 24px}}
.nav{{padding:10px 12px;border-radius:9px;color:#cbd5e1;font-size:14px;margin:3px 0}}
.nav.active{{background:#0c2b4d;color:#fff;border:1px solid #155e8a}}
main{{flex:1;padding:24px 28px;min-width:0}}
h1{{font-size:25px;margin:0}} .sub{{color:#94a3b8;margin:5px 0 18px;font-size:14px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:13px}}
.kpi,.card{{background:linear-gradient(160deg,#0a1e38,#071426);border:1px solid #16365c;
border-radius:14px;padding:16px}}
.kpi-label{{color:#94a3b8;font-size:12px;text-transform:uppercase;letter-spacing:.6px}}
.kpi-value{{font-size:26px;font-weight:800;margin:6px 0 3px;color:#fff}}
.kpi-sub{{color:#7dd3fc;font-size:12.5px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px;margin-top:14px}}
h2{{font-size:16px;margin:0 0 12px}} table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{text-align:left;padding:6px 7px;border-bottom:1px solid #16365c}}
th{{color:#94a3b8;font-weight:600}} .note{{color:#94a3b8;font-size:12.5px;line-height:1.55}}
.badge{{display:inline-block;background:#052e22;color:#34d399;border:1px solid #065f46;
border-radius:20px;padding:3px 11px;font-size:12px;font-weight:700}}
.badge2{{display:inline-block;background:#3b2f0b;color:#fbbf24;border:1px solid #92600a;
border-radius:20px;padding:3px 11px;font-size:12px;font-weight:700}}
@media(max-width:760px){{aside{{display:none}}main{{padding:16px}}}}
</style></head><body><div class="layout">
<aside><div class="logo">MED<span>STRAT</span> AI</div>
<div class="tag">Data-Driven Healthcare Business Intelligence &amp; Strategy Platform</div>{nav_html}
<p class="note" style="margin-top:26px">Morocco · real open data<br>HCP · World Bank/WHO · data.gov.ma</p></aside>
<main>
<h1>Executive Overview</h1>
<p class="sub">Healthcare market opportunity and business feasibility for Morocco.
<span class="badge">REAL MARKET DATA — HCP RGPH 2024 census</span>
<span class="badge2">Business prices/costs = editable assumptions</span></p>
<div class="kpis">{kpi_html}</div>
<div class="grid">
<div class="card"><h2>Regional opportunity score — real indicators</h2>
{svg_bars(scored.region_name.tolist(), scored.opportunity_score.tolist())}
<p class="note">Weights: market size 25% · need 25% · growth 15% · purchasing power 15% ·
infrastructure 10% · competition gap 10%{fac_note}.
Inputs are observed census indicators; weights are a documented judgement, not a fact.</p></div>
<div class="card"><h2>Population 2024 by region (HCP census)</h2>
{svg_bars(scored.region_name.tolist(), (scored.population_2024/1e6).tolist(), colour="#38bdf8", fmt="{:.2f}M")}
<p class="note">Fastest 2014–2024 growth: Dakhla-Oued Ed-Dahab +53.9%, Laâyoune-Sakia El Hamra +22.6%.
Only Oriental shrank (−0.85%).</p></div>
<div class="card"><h2>Regional ranking detail (real)</h2>
<table><tr><th>#</th><th>Region</th><th>Score</th><th>Population 2024</th><th>Growth 2014–24</th><th>Unemployment</th><th>Vulnerability</th>{fac_col}</tr>
{region_rows}</table>
<p class="note">Population-weighted from 1,503 communes. Vulnerability = AMANAH index on HCP indicators.</p></div>
<div class="card"><h2>Morocco health system — national indicators</h2>
<table><tr><th>Indicator</th><th>Value</th><th>Year</th></tr>{nat_rows}</table>
<p class="note">Source: World Bank WDI, underlying WHO data (CC BY 4.0). Each value keeps its own year.</p></div>
<div class="card"><h2>Population 2030 scenario (2014–24 CAGR continued)</h2>
{svg_bars(proj_top.region_name.tolist(), (proj_top.population_2030_scenario/1e6).tolist(), colour="#a78bfa", fmt="{:.2f}M")}
<p class="note">A scenario, not an official projection: each region's intercensal growth rate held constant.</p></div>
<div class="card"><h2>Private health infrastructure — Morocco 2025 (national)</h2>
<table><tr><th>Type (MSPS)</th><th>Count</th></tr>{m['private_rows']}</table>
<p class="note">Total {m['private_total']:,} private infrastructures. Source: data.gov.ma,
Ministère de la Santé et de la Protection Sociale (ODbL). National totals only —
the source publishes no regional breakdown, so none is invented here.</p></div>
<div class="card"><h2>Scenario simulator — {EXAMPLE_BUSINESS} (MAD/month, assumptions)</h2>
<table><tr><th>Scenario</th><th>Services</th><th>Revenue</th><th>Operating profit</th><th>ROI/yr</th><th>Payback (mo)</th></tr>
{scen_rows}</table>
<h2 style="margin-top:18px">Sensitivity — profit swing from ±20% shock (MAD)</h2>
{svg_bars(sens.driver.tolist(), sens.swing_mad.tolist(), colour="#f59e0b", fmt="{:,.0f}")}
<p class="note">Monte Carlo median monthly profit {mc['median_monthly_profit_mad']:,.0f} MAD;
{mc['probability_profitable_pct']:.0f}% of simulated months profitable. Prices/costs are
illustrative defaults — replace with local quotes before any decision.</p></div>
</div>
<p class="note" style="margin-top:16px">MedStrat AI v0.3 · Created by Kawtar Majmou ·
Sources: HCP RGPH 2024 (CC BY 4.0), World Bank WDI/WHO (CC BY 4.0){fac_src}.
Decision support only — not an investment guarantee.</p>
</main></div></body></html>"""


def main():
    regions = aggregate_regions()
    facilities = load_facilities()
    scored = real_opportunity_scores(regions, facilities)
    national = national_indicators()
    projection = project_population(regions, 2030)
    businesses = generate_business_assumptions()
    example = businesses[businesses.business_type == EXAMPLE_BUSINESS].iloc[0]
    feas, scen, sens, mc = (feasibility(example), scenarios(example),
                            sensitivity(example), monte_carlo(example))
    ops = optimise_operations(example)
    private = private_infrastructure_national()

    data, reports = ROOT / "data", ROOT / "reports"
    if facilities is not None:
        facilities.to_csv(data / "facilities_by_region_datagovma_2025.csv", index=False)
    private.to_csv(data / "private_infrastructure_national_2025.csv", index=False)
    regions.to_csv(data / "regions_hcp_rgph2024.csv", index=False)
    scored.to_csv(data / "regional_opportunity_scores_real.csv", index=False)
    weight_sensitivity_real(regions, facilities).to_csv(data / "weight_sensitivity_real.csv", index=False)
    national.to_csv(data / "national_health_indicators_worldbank.csv", index=False)
    projection.to_csv(data / "population_2030_scenario.csv", index=False)
    businesses.to_csv(data / "business_assumptions_illustrative.csv", index=False)
    scen.to_csv(data / "example_scenarios.csv", index=False)
    sens.to_csv(data / "example_sensitivity.csv", index=False)
    ops.to_csv(data / "operations_plans.csv", index=False)

    metrics = {
        "project": "MedStrat AI v0.3",
        "data_status": "real_market_data_plus_illustrative_business_assumptions",
        "sources": ["HCP RGPH 2024 census via 1,503-commune table (CC BY 4.0)",
                    "HCP RGPH 2014 regional populations",
                    "World Bank WDI / WHO national snapshot (CC BY 4.0)",
                    "data.gov.ma MSPS facility lists end-2025 (ODbL)"],
        "population_2024_total": int(regions.population_2024.sum()),
        "communes": int(regions.communes.sum()),
        "top_region": {"name": scored.iloc[0].region_name,
                       "opportunity_score": float(scored.iloc[0].opportunity_score)},
        "ranking": scored[["region_name", "opportunity_score",
                           "population_2024"]].to_dict("records"),
        "facilities": ({"total": int(facilities.mapped_facilities_total.sum()),
                        "source": str(facilities.source.iloc[0])
                        if "source" in facilities else "mapped facilities file"}
                       if facilities is not None else None),
        "example_business": EXAMPLE_BUSINESS,
        "example_feasibility": feas.to_dict(),
        "monte_carlo": mc,
        "best_operations_plan": ops.iloc[0].to_dict() if len(ops) else {},
        "private_infrastructure_total_2025": int(private.count_2025.sum()),
        "private_rows": "".join(
            f"<tr><td>{r.infrastructure_type_fr}</td><td>{r.count_2025:,}</td></tr>"
            for r in private.itertuples()),
        "private_total": int(private.count_2025.sum()),
    }
    (reports / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    (reports / "medstrat_dashboard.html").write_text(
        build_dashboard(metrics, scored, scen, sens, national, projection))
    print(json.dumps({k: metrics[k] for k in
                      ("population_2024_total", "communes", "top_region", "facilities")},
                     indent=2, ensure_ascii=False))
    print(scored[["region_name", "opportunity_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
