# MedStrat AI — Methodology (v0.3)

## Positioning (honest)
MedStrat AI is a **data-driven healthcare business intelligence platform**.
It uses transparent weighted scoring, financial modelling, Monte Carlo
simulation and optimisation. It does **not** currently contain a trained
machine-learning model or an LLM consultant, and does not claim to.
"AI" in the name is a brand; the analytical methods are documented here.

## Opportunity score
Min-max normalised real indicators, documented weights:
market size 25% · healthcare need 25% · population growth 15% ·
socioeconomic capacity 15% · basic infrastructure & living conditions 10% ·
public supply gap 10%.

Component honesty:
- **Socioeconomic capacity** (low unemployment + low illiteracy) is a proxy
  for ability to pay, not measured household income or expenditure.
- **Basic infrastructure & living conditions** (water/wastewater access) is
  not healthcare infrastructure and is no longer labelled as such.
- **Public supply gap** counts public facilities only. Regional private
  supply is not published by MSPS, so private-competition analysis is not possible regionally
  and is labelled that way everywhere it appears.

## Need vs commercial viability
Two separate lenses are always reported:
- Healthcare need = 60% need + 40% public supply gap.
- Commercial viability = 35% market + 30% socioeconomic capacity +
  20% growth + 15% living conditions.
Example: Oriental scores need 80.8 but commercial viability 32.3 — high
social need does not imply a profitable private clinic. Casablanca-Settat
leads commercially (70.0) with need 69.3.

The healthcare need score is itself a **proxy estimate**, not measured
clinical need: few public facilities per 100k suggests a supply gap, but
does not by itself prove unmet demand (private provision, referral
patterns and actual utilisation are not observed in these datasets).

## Weight sensitivity
Each weight is perturbed ±50% (renormalised) in
`data/weight_sensitivity_real.csv`. Casablanca-Settat stays rank 1 under
every perturbation; Fès-Meknès ranges rank 2–6, so mid-table order should
be read as approximate, not exact.

## Financial model
Formulas are in `src/medstrat_core.py`; inputs and their provenance in
`reports/ASSUMPTIONS.md`. Monte Carlo spreads express assumption
uncertainty — 5,000 simulations do not validate ungrounded assumptions.
Downside stress tests (combined volume/price/cost shocks) are reported
alongside scenarios in every strategy report.

## Decision workflow
Idea → region → market evidence → feasibility → scenarios/stress test →
strategy report (`src/report.py`, Streamlit "Decision Workflow" page,
website idea analyser). The user finishes with a verdict and its evidence,
not a collection of tables.
