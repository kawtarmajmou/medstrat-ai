"""MedStrat AI v0.2 — Streamlit application (real market data).

Run:  streamlit run app.py
Market data: HCP RGPH 2024 census, data.gov.ma MSPS facility lists 2025,
World Bank WDI/WHO national snapshot. Business prices/costs are editable
illustrative assumptions. Not investment advice.
"""
import streamlit as st

from src.medstrat_core import (feasibility, generate_business_assumptions,
                               monte_carlo, optimise_operations, scenarios,
                               sensitivity)
from src.real_data import (aggregate_regions, load_facilities_datagovma,
                           national_indicators, private_infrastructure_national,
                           project_population, real_opportunity_scores)

st.set_page_config(page_title="MedStrat AI", layout="wide")
regions = aggregate_regions()
facilities = load_facilities_datagovma()
scored = real_opportunity_scores(regions, facilities)
businesses = generate_business_assumptions()

st.sidebar.title("MedStrat AI")
st.sidebar.caption("Data-Driven Healthcare Business Intelligence & Strategy Platform")
page = st.sidebar.radio("Module", [
    "Decision Workflow", "Executive Overview", "Market Intelligence",
    "Business Feasibility", "Financial Simulator",
    "Operational Optimization", "Reports & Export"])
st.sidebar.success("Real market data: HCP census 2024 · data.gov.ma MSPS 2025 · World Bank/WHO")
st.sidebar.warning("Business prices/costs are illustrative assumptions — edit before deciding.")

business_name = st.sidebar.selectbox("Business model", businesses.business_type)
business = businesses[businesses.business_type == business_name].iloc[0]
feas, mc = feasibility(business), monte_carlo(business)

if page == "Decision Workflow":
    st.title("Decision Workflow — idea to strategy report")
    st.caption("1 Idea → 2 Region → 3 Market evidence → 4 Feasibility → "
               "5 Scenarios → 6 Strategy report. Financial inputs are "
               "illustrative assumptions; market data is official.")
    region_name = st.selectbox("Target region", scored.region_name)
    r = scored[scored.region_name == region_name].iloc[0]
    c = st.columns(3)
    c[0].metric("Opportunity score", f"{r.opportunity_score:.1f}/100")
    c[1].metric("Healthcare need", f"{r.healthcare_need_score:.1f}/100")
    c[2].metric("Commercial viability", f"{r.commercial_viability_score:.1f}/100")
    st.info("Need and commercial viability are shown separately: a region can "
            "need care most yet support a private business least.")
    if st.button("Generate strategy report"):
        from src.report import strategy_report
        report = strategy_report(business_name, region_name)
        st.markdown(report)
        st.download_button("Download report (Markdown)", report,
                           "medstrat_strategy_report.md")

elif page == "Executive Overview":
    st.title("Executive Overview — Morocco (real data)")
    c = st.columns(4)
    c[0].metric("Population 2024 (HCP)", "36,828,330")
    c[1].metric("Top opportunity region", scored.iloc[0].region_name,
                f"{scored.iloc[0].opportunity_score:.1f}/100")
    c[2].metric("Public facilities 2025", f"{facilities.mapped_facilities_total.sum():,}",
                "184 hospitals + 3,248 primary care")
    c[3].metric("Private infrastructures 2025",
                f"{private_infrastructure_national().count_2025.sum():,}", "national total")
    st.bar_chart(scored.set_index("region_name").opportunity_score)
    st.dataframe(scored, use_container_width=True)

elif page == "Market Intelligence":
    st.title("Market Intelligence — real indicators")
    st.subheader("Regional opportunity ranking (HCP 2024 + MSPS facilities 2025)")
    st.dataframe(scored, use_container_width=True)
    st.subheader("Public facilities by region (data.gov.ma, MSPS, ODbL)")
    st.dataframe(facilities, use_container_width=True)
    st.subheader("Private infrastructure — national totals 2025 (no regional split published)")
    st.dataframe(private_infrastructure_national(), use_container_width=True)
    st.subheader("National health indicators (World Bank WDI / WHO)")
    st.dataframe(national_indicators(), use_container_width=True)
    st.subheader("Population 2030 scenario (2014–24 CAGR continued)")
    st.dataframe(project_population(regions, 2030), use_container_width=True)

elif page == "Business Feasibility":
    st.title("Business Feasibility Analyzer")
    st.caption("Assumptions below are illustrative defaults, not market prices.")
    services = st.slider("Services per month", 0, int(business.base_services_per_month * 2),
                         int(business.base_services_per_month))
    price_m = st.slider("Price multiplier", 0.5, 1.5, 1.0, 0.01)
    st.json(feasibility(business, services_per_month=services,
                        price_multiplier=price_m).to_dict())

elif page == "Financial Simulator":
    st.title("Financial & Business Simulator")
    st.dataframe(scenarios(business), use_container_width=True)
    st.subheader("Sensitivity (±20%)")
    st.dataframe(sensitivity(business), use_container_width=True)
    st.subheader("Monte Carlo")
    st.json(mc)

elif page == "Operational Optimization":
    st.title("Operational & Resource Optimization")
    target = st.slider("Target services/month", 100,
                       int(business.base_services_per_month * 1.6),
                       int(business.base_services_per_month))
    plans = optimise_operations(business, target_services=target)
    st.dataframe(plans, use_container_width=True) if len(plans) else st.error(
        "No feasible plan under the capacity constraints.")

else:
    st.title("Reports & Export")
    st.download_button("Regional scores (CSV)", scored.to_csv(index=False),
                       "regional_opportunity_scores_real.csv")
    st.download_button("Facilities by region (CSV)", facilities.to_csv(index=False),
                       "facilities_by_region_datagovma_2025.csv")
    st.info("Run `python run_pipeline.py` to regenerate the HTML dashboard and metrics.")
