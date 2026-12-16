import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.medstrat_core import (
    consultant_answer, feasibility, forecast_demand, generate_business_assumptions,
    generate_demand_history, generate_regions, kmeans_regions, monte_carlo,
    opportunity_scores, optimise_operations, scenarios, sensitivity,
    weight_sensitivity,
)

REGIONS = generate_regions()
BUSINESSES = generate_business_assumptions()
LAB = BUSINESSES[BUSINESSES.business_type == "Diagnostic laboratory"].iloc[0]


def test_twelve_regions_labelled_synthetic():
    assert len(REGIONS) == 12
    assert set(REGIONS.data_status) == {"synthetic_demo"}


def test_opportunity_ranking_sorted_and_bounded():
    scored = opportunity_scores(REGIONS)
    assert scored.opportunity_score.is_monotonic_decreasing
    assert scored.opportunity_score.between(-100, 100).all()


def test_weight_sensitivity_covers_all_regions():
    out = weight_sensitivity(REGIONS)
    assert len(out) == 12 and (out.rank_range >= 0).all()


def test_break_even_identity():
    f = feasibility(LAB)
    at_be = feasibility(LAB, services_per_month=f.break_even_services_per_month)
    assert abs(at_be.monthly_operating_profit_mad) < 1.0


def test_feasibility_formulas():
    f = feasibility(LAB, services_per_month=1000)
    assert f.monthly_revenue_mad == 1000 * LAB.avg_price_per_service_mad
    assert f.monthly_variable_costs_mad == 1000 * LAB.variable_cost_per_service_mad


def test_scenarios_ordered_by_profit():
    s = scenarios(LAB).set_index("scenario")
    assert (s.loc["Conservative"].monthly_operating_profit_mad
            < s.loc["Expected"].monthly_operating_profit_mad
            < s.loc["Optimistic"].monthly_operating_profit_mad)


def test_sensitivity_and_monte_carlo():
    assert len(sensitivity(LAB)) == 3
    mc = monte_carlo(LAB, n=2000)
    assert 0 <= mc["probability_profitable_pct"] <= 100
    assert mc["p10_monthly_profit_mad"] <= mc["median_monthly_profit_mad"] <= mc["p90_monthly_profit_mad"]


def test_optimisation_feasible_and_ranked():
    plans = optimise_operations(LAB)
    assert len(plans) > 0
    assert plans.monthly_operating_profit_mad.is_monotonic_decreasing
    assert (plans.utilisation_pct <= 92).all()


def test_clustering_and_forecast():
    clusters = kmeans_regions(REGIONS)
    assert clusters.cluster.nunique() == 3
    history = generate_demand_history(REGIONS)
    fc = forecast_demand(history, "Fès-Meknès")
    assert len(fc["forecast_next_6m"]) == 6 and fc["mae_model"] >= 0


def test_consultant_grounded_answers():
    scored, f, mc = opportunity_scores(REGIONS), feasibility(LAB), monte_carlo(LAB, n=500)
    assert scored.iloc[0].region_name in consultant_answer("best region?", scored, LAB, f, mc)
    assert "break-even" in consultant_answer("break-even?", scored, LAB, f, mc)
