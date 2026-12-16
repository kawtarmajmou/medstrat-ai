# MedStrat AI — Data Dictionary (v0.3, real data)

## Real sources

| File | Source | Licence | Coverage / date |
|---|---|---|---|
| `data/raw/hcp_rgph2024_communes.csv` | Haut-Commissariat au Plan, RGPH 2024 census indicators, processed commune table (via author's AMANAH project) | CC BY 4.0 | 1,503 communes; population sums to official 36,828,330 |
| `data/raw/hopitaux_2025.xlsx` | data.gov.ma — MSPS *Liste des hôpitaux* | ODbL | 184 named public hospitals by region/province/commune/category, end-2025 |
| `data/raw/essp_2025.xlsx` | data.gov.ma — MSPS *Répartition des établissements de soins de santé primaire* | ODbL | 3,248 primary-care facilities by region/province/commune/category, 2025 |
| `data/raw/infrastructures_privees_2025.xlsx` | data.gov.ma — MSPS *Infrastructures de santé du secteur privé* | ODbL | 36,342 private infrastructures, **national totals only**, 2025 |
| National snapshot in `src/real_data.py` | World Bank WDI, underlying WHO data | CC BY 4.0 | Each indicator with its own year (2021–2025) |
| 2014 populations in `src/real_data.py` | HCP RGPH 2014 legal population by region | CC BY 4.0 | Intercensal growth 2014–2024 |

Dataset pages: https://www.data.gov.ma/data/group/sante (use without
tracking parameters — `utm_source` returns zero datasets on this portal).
World Bank country page: https://data.worldbank.org/country/morocco

## Derived files

| File | Contents | Status |
|---|---|---|
| `data/regions_hcp_rgph2024.csv` | 12-region census aggregation (population-weighted indicators) | calculated from observed |
| `data/facilities_by_region_datagovma_2025.csv` | Hospitals + primary-care facilities per region | calculated from observed |
| `data/regional_opportunity_scores_real.csv` | Opportunity score + components per region | model on observed inputs; weights are judgement |
| `data/private_infrastructure_national_2025.csv` | Private infrastructure counts by type | observed national totals |
| `data/national_health_indicators_worldbank.csv` | National health indicators with year/unit | observed |
| `data/population_2030_scenario.csv` | 2014–24 CAGR continued to 2030 | scenario, not official projection |
| `data/business_assumptions_illustrative.csv` | Rent, salaries, prices, volumes for 6 business models | **illustrative assumptions — not market data** |
| `data/example_scenarios.csv`, `example_sensitivity.csv`, `operations_plans.csv` | Finance/simulation outputs | calculated from assumptions |
| `reports/metrics.json` | Headline metrics | calculated |

## Limitations (read before citing)

- Facility counts are official lists, not capacity: no bed counts, staffing
  or activity volumes are published in these files.
- Private infrastructure has **no regional breakdown** in the source; it is
  never allocated to regions in this project.
- Unemployment/illiteracy/disability are population-weighted commune census
  indicators as processed in the source table; definitions follow HCP.
- Opportunity-score weights are an explicit modelling choice; sensitivity to
  weights should be checked before any real decision.
- Finance outputs depend entirely on editable assumptions. Validate rent,
  salaries and prices locally (e.g. NGAP tariffs on data.gov.ma) first.
