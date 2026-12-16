import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.real_data import (aggregate_regions, national_indicators,
                           project_population, real_opportunity_scores)

REGIONS = aggregate_regions()


def test_official_census_total():
    assert len(REGIONS) == 12
    assert REGIONS.communes.sum() == 1503
    assert REGIONS.population_2024.sum() == 36_828_330  # HCP RGPH 2024


def test_real_growth_facts():
    g = REGIONS.set_index("region_name").population_growth_2014_2024_pct
    assert g.idxmax() == "Dakhla-Oued Ed-Dahab"
    assert g["Oriental"] < 0  # only shrinking region


def test_real_scores_bounded_and_sorted():
    s = real_opportunity_scores(REGIONS)
    assert s.opportunity_score.is_monotonic_decreasing
    assert s.opportunity_score.between(0, 100).all()
    assert s.iloc[0].region_name == "Casablanca-Settat"


def test_projection_is_scenario():
    p = project_population(REGIONS, 2030)
    assert (p.population_2030_scenario > 0).all()
    assert p.method.str.contains("scenario").all()


def test_national_indicators_sourced():
    n = national_indicators()
    assert (n.data_status == "observed").all()
    assert n.year.between(2021, 2025).all()


def test_official_facility_counts():
    from src.real_data import (load_facilities_datagovma,
                               private_infrastructure_national)
    f = load_facilities_datagovma()
    assert len(f) == 12 and (f.mapped_facilities_total > 0).all()
    assert f.public_hospitals_2025.sum() == 184
    assert f.primary_care_facilities_2025.sum() == 3248
    p = private_infrastructure_national()
    assert p.count_2025.sum() == 36342


def test_need_vs_commercial_distinction():
    from src.real_data import (aggregate_regions, load_facilities_datagovma,
                               real_opportunity_scores)
    s = real_opportunity_scores(aggregate_regions(), load_facilities_datagovma())
    oriental = s[s.region_name == "Oriental"].iloc[0]
    # High social need, weak commercial viability: the two must not merge.
    assert oriental.healthcare_need_score > 75
    assert oriental.commercial_viability_score < 40
    casa = s[s.region_name == "Casablanca-Settat"].iloc[0]
    assert casa.commercial_viability_score > oriental.commercial_viability_score


def test_weight_sensitivity_rank_stability():
    from src.real_data import (aggregate_regions, load_facilities_datagovma,
                               weight_sensitivity_real)
    w = weight_sensitivity_real(aggregate_regions(), load_facilities_datagovma())
    casa = w[w.region_name == "Casablanca-Settat"].iloc[0]
    assert casa.rank_base == 1 and casa.rank_max == 1  # stable leader
    assert (w.rank_range >= 0).all() and len(w) == 12


def test_weight_sensitivity_valid_ranks():
    """Every perturbation must produce a valid 1..12 ranking permutation,
    and rank_min/max/range must be recomputed correctly from those ranks."""
    from src.real_data import (aggregate_regions, load_facilities_datagovma,
                               weight_sensitivity_real)
    w = weight_sensitivity_real(aggregate_regions(), load_facilities_datagovma())
    rank_cols = [c for c in w.columns
                 if c.startswith("rank_") and c not in ("rank_min", "rank_max", "rank_range")]
    assert len(rank_cols) == 13  # base + 6 weights x low/high
    for col in rank_cols:
        assert sorted(w[col]) == list(range(1, 13)), col
    recomputed_min = w[rank_cols].min(axis=1)
    recomputed_max = w[rank_cols].max(axis=1)
    assert (w.rank_min == recomputed_min).all()
    assert (w.rank_max == recomputed_max).all()
    assert (w.rank_range == recomputed_max - recomputed_min).all()
    # At least one region must actually move: sensitivity is not decorative.
    assert w.rank_range.max() >= 2
