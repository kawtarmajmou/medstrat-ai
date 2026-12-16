<p align="center"><img src="reports/figures/banner.svg" alt="MedStrat AI — Data-Driven Healthcare Business Intelligence & Strategy Platform" width="100%"></p>

<p align="center">
<img src="https://img.shields.io/badge/Python-3.11+-102A43?style=flat-square&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/Streamlit-App-168C88?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit">
<img src="https://img.shields.io/badge/Data-HCP%20RGPH%202024-102A43?style=flat-square" alt="HCP census">
<img src="https://img.shields.io/badge/Data-data.gov.ma%20MSPS%202025-168C88?style=flat-square" alt="data.gov.ma">
<img src="https://img.shields.io/badge/Tests-23%20passing-168C88?style=flat-square" alt="Tests">
<img src="https://img.shields.io/badge/Version-0.3-102A43?style=flat-square" alt="Version 0.3">
</p>

**Data-Driven Healthcare Business Intelligence & Strategy Platform** — Morocco, real open data.

MedStrat AI helps healthcare entrepreneurs, investors and organisations explore
healthcare markets, evaluate business ideas, model financial outcomes and compare
strategies. Version 0.3 runs on **real public data** and is positioned honestly: a
data-driven business intelligence platform using transparent scoring,
financial modelling and simulation — no trained ML model or LLM is claimed
(see `reports/METHODOLOGY.md`).

| Layer | Real source | Coverage |
|---|---|---|
| Regional market indicators | HCP RGPH 2024 census (CC BY 4.0), 1,503 communes aggregated to 12 regions | Population, households, rural share, unemployment, illiteracy, disability, dependent-age share, water/wastewater access, vulnerability |
| Regional growth | HCP RGPH 2014 + 2024 legal populations | Intercensal growth and CAGR per region |
| Public healthcare facilities | data.gov.ma — Ministère de la Santé et de la Protection Sociale (ODbL), lists updated end-2025 | **184 hospitals + 3,248 primary-care facilities**, named, by region/province/commune/category |
| Private infrastructure | data.gov.ma — MSPS *Infrastructures privées 2025* (ODbL) | **36,342** nationally: 475 clinics, 859 laboratories, 10,596 pharmacies, 15,399 medical consultation cabinets, 6,552 dental cabinets, 386 radiology, 300 dialysis, 1,093 physiotherapy, 682 infirmaries |
| National health system | World Bank WDI / WHO (CC BY 4.0) | Health spending 6.06% of GDP (2023), $232 per capita (2023), physicians 0.74/1,000 (2021), beds 0.73/1,000 (2023), nurses/midwives 0.87/1,000 (2023), UHC index 65 (2023) |

> **Honest boundary:** private business inputs (rent, salaries, service prices)
> are not published in any open dataset, so the finance module uses **editable
> illustrative assumptions**, labelled everywhere. The market intelligence is
> real; the profit figures are scenarios, not market facts or investment advice.

**Positioning:** Business Analytics · Digital Transformation · Healthcare Innovation ·
Entrepreneurship

## Why this project stands out

| Strength | Evidence |
|---|---|
| Real Moroccan data, not demo data | Census total verified to the person: **36,828,330** |
| Need ≠ commercial opportunity | Oriental need **80.8** vs viability **32.3** — reported separately |
| Rank stability tested | Casablanca-Settat **#1 under every ±50% weight change** |
| Decision, not dashboards | Idea → region → evidence → feasibility → stress test → **strategy report** |
| Honest finance | Every assumption sourced, labelled, editable; downside stress tests included |
| Verified | **23 tests**, 72/72 region × business reports generated |

## Real findings

- Census check: commune populations sum to exactly **36,828,330**, the official
  HCP RGPH 2024 total.
- Opportunity ranking (real inputs, documented weights): **Casablanca-Settat
  67.6**, Rabat-Salé-Kénitra 63.3, Tanger-Tétouan-Al Hoceima 62.2, Fès-Meknès
  60.6, Marrakech-Safi 60.1 … Guelmim-Oued Noun 30.9.
- Public-facility density is *lowest* where population is largest:
  Casablanca-Settat **5.6** and Rabat-Salé-Kénitra **6.1** public facilities per
  100k people, vs Guelmim-Oued Noun **24.1** and Drâa-Tafilalet 17.0 — a real
  supply-gap signal for private provision, read with purchasing power.
- Fastest intercensal growth: Dakhla-Oued Ed-Dahab **+53.9%** (2014–2024),
  Laâyoune-Sakia El Hamra +22.6%; Oriental is the only shrinking region (−0.85%).
- Private supply is concentrated in cabinets and pharmacies; only **475 clinics**
  and **859 laboratories** serve 36.8M people nationally.
- **Need ≠ commercial opportunity:** Oriental scores healthcare need **80.8**
  but commercial viability only **32.3**; Fès-Meknès need 81.0 vs viability
  47.5. Both lenses are always reported separately.
- **Rank stability:** Casablanca-Settat stays #1 under ±50% weight
  perturbations; Fès-Meknès ranges #2–#6 (`data/weight_sensitivity_real.csv`).

## Figures (generated from the real data)

![Healthcare need vs commercial viability](reports/figures/need_vs_commercial.svg)

![Regional rank stability](reports/figures/rank_stability.svg)

## Opportunity score (transparent)

Components (min-max normalised real indicators): market size 25% · healthcare
need 25% · growth 15% · socioeconomic capacity (proxy) 15% · basic
infrastructure & living conditions 10% · public healthcare supply gap
(public facilities/100k; regional private supply is not published) 10%.
Inputs are observed; weights are a documented judgement, sensitivity-tested
at ±50%. Change them in `src/real_data.py` (`REAL_WEIGHTS`).
Healthcare need (60% need + 40% public supply gap) and commercial viability
(35% market + 30% socioeconomic capacity + 20% growth + 15% living
conditions) are always reported separately — see `reports/METHODOLOGY.md`.

## Architecture

```mermaid
flowchart LR
    A[HCP RGPH 2024 census] --> D[real_data.py<br/>regional indicators]
    B[data.gov.ma MSPS 2025<br/>facility lists] --> D
    C[World Bank / WHO<br/>national snapshot] --> D
    D --> E[Opportunity, need &<br/>commercial viability scores]
    E --> G[report.py<br/>strategy report]
    F[medstrat_core.py<br/>feasibility · Monte Carlo · stress test] --> G
    G --> H[Streamlit decision workflow]
    G --> I[Website idea analyser]
    E --> J[HTML dashboard + CSV exports]
```

## Modules

| Module | Implementation |
|---|---|
| Market Intelligence | `src/real_data.py`: census aggregation, facility layer, scoring, 2030 population scenario |
| Business Feasibility | `feasibility`: revenue, operating profit, break-even, ROI, payback (assumptions) |
| Financial Simulator | `scenarios`, `sensitivity` (±20% tornado), `monte_carlo` (5,000 runs) |
| Operational Optimization | `optimise_operations`: staff × rooms × hours under capacity constraints |
| Reports | Standalone dark HTML dashboard + `metrics.json` + CSV exports |

## Run it

```bash
pip install -r requirements.txt
python run_pipeline.py     # regenerates data/, metrics, HTML dashboard
streamlit run app.py       # interactive app
pytest tests -q            # 23 tests, incl. official census total
```

No installation needed to view results: open `reports/medstrat_dashboard.html`.

## Data provenance

Raw files in `data/raw/` with sources, licences and limitations in
`reports/DATA_DICTIONARY.md`. Note: the data.gov.ma group URL must be used
without tracking parameters (`https://www.data.gov.ma/data/group/sante`);
a `utm_source` parameter makes the portal return zero datasets. World Bank
and OpenStreetMap APIs timed out from the build environment, so national
indicators are a sourced snapshot (each value with its year) and facilities
come from the official MSPS lists instead of OSM.

## Roadmap

Regional private-supply data if MSPS publishes it → NGAP tariff-based pricing
scenarios (CNOPS, on data.gov.ma) → commune-level site selection →
grounded AI consultant only if it can cite platform calculations and sources.

---

Created by **Kawtar Majmou** · Software Engineer | Data & AI Analyst ·
[GitHub](https://github.com/kawtarmajmou) · [Portfolio](https://kawtar-majmou.netlify.app)
