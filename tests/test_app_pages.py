"""Page-level integration: every Streamlit page's data calls succeed.

Streamlit itself is not required: each test exercises exactly the
functions and columns that page renders, so a missing column or function
(the failure mode reviewers look for) fails here.
"""
from src.medstrat_core import (feasibility, generate_business_assumptions,
                               monte_carlo, optimise_operations, scenarios,
                               sensitivity)
from src.real_data import (aggregate_regions, load_facilities_datagovma,
                           national_indicators, private_infrastructure_national,
                           project_population, real_opportunity_scores,
                           weight_sensitivity_real)
from src.report import strategy_report

REGIONS = aggregate_regions()
FACILITIES = load_facilities_datagovma()
SCORED = real_opportunity_scores(REGIONS, FACILITIES)
BUSINESS = generate_business_assumptions().iloc[0]


def test_decision_workflow_page():
    for col in ("healthcare_need_score", "commercial_viability_score",
                "need_minus_commercial", "opportunity_score"):
        assert col in SCORED.columns
    assert "Verdict" in strategy_report("Diagnostic laboratory", "Fès-Meknès")


def test_executive_overview_page():
    assert SCORED.iloc[0].region_name == "Casablanca-Settat"
    assert FACILITIES.mapped_facilities_total.sum() == 3432
    assert private_infrastructure_national().count_2025.sum() == 36342


def test_market_intelligence_page():
    assert len(SCORED) == 12 and len(FACILITIES) == 12
    assert len(national_indicators()) >= 8
    assert len(project_population(REGIONS, 2030)) == 12
    assert len(weight_sensitivity_real(REGIONS, FACILITIES)) == 12


def test_feasibility_and_simulator_pages():
    assert feasibility(BUSINESS).monthly_operating_profit_mad == 52_000
    assert len(scenarios(BUSINESS)) == 3
    assert len(sensitivity(BUSINESS)) == 3
    assert monte_carlo(BUSINESS)["simulations"] == 5000


def test_operations_and_export_pages():
    assert len(optimise_operations(BUSINESS)) > 0
    assert SCORED.to_csv(index=False).startswith("region_name")
    assert FACILITIES.to_csv(index=False).startswith("region_name")
