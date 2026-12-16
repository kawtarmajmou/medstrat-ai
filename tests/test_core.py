"""Finance-engine tests: formulas, stress test, provenance, report."""
import math

from src.medstrat_core import (assumption_provenance, feasibility,
                               generate_business_assumptions, monte_carlo,
                               optimise_operations, scenarios, sensitivity,
                               stress_test)
from src.report import strategy_report

BUSINESSES = generate_business_assumptions()
LAB = BUSINESSES.iloc[0]


def test_assumptions_labelled_illustrative():
    assert set(BUSINESSES.data_status) == {"illustrative_assumption_not_market_price"}
    assert len(BUSINESSES) == 6


def test_feasibility_formulas():
    f = feasibility(LAB)
    assert f.monthly_revenue_mad == 1150 * 320
    assert f.monthly_operating_profit_mad == 52_000
    assert abs(f.break_even_services_per_month - 155_000 / 180) < 0.01
    assert f.payback_months == round(1_800_000 / 52_000, 1)


def test_break_even_is_zero_profit_point():
    f = feasibility(LAB)
    at_be = feasibility(LAB, services_per_month=f.break_even_services_per_month)
    assert abs(at_be.monthly_operating_profit_mad) < 1.0


def test_scenarios_ordered():
    s = scenarios(LAB).set_index("scenario")
    assert (s.loc["Conservative", "monthly_operating_profit_mad"]
            < s.loc["Expected", "monthly_operating_profit_mad"]
            < s.loc["Optimistic", "monthly_operating_profit_mad"])


def test_sensitivity_and_monte_carlo():
    assert len(sensitivity(LAB)) == 3
    mc = monte_carlo(LAB)
    assert mc["simulations"] == 5000
    assert mc["p10_monthly_profit_mad"] < mc["median_monthly_profit_mad"] < mc["p90_monthly_profit_mad"]
    assert 0 <= mc["probability_profitable_pct"] <= 100


def test_stress_test_downside_can_fail():
    st = stress_test(LAB).set_index("scenario")
    assert bool(st.loc["Base case", "profitable"])
    assert not bool(st.loc["Combined downside", "profitable"])


def test_operations_plan_feasible():
    plans = optimise_operations(LAB)
    assert len(plans) > 0


def test_assumption_provenance_complete():
    prov = assumption_provenance()
    assert {"input", "current_basis", "how_to_validate"} <= set(prov.columns)
    assert len(prov) >= 6


def test_strategy_report_decision_workflow():
    report = strategy_report("Diagnostic laboratory", "Fès-Meknès")
    for needle in ("Verdict", "Healthcare need score", "commercial viability",
                   "Break-even", "stress test", "Assumption provenance",
                   "Limitations", "not investment advice"):
        assert needle in report
