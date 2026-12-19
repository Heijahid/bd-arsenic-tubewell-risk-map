import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from arsenic_risk import (Well, choose_power, classify, depth_summary,
                          idw_predict, load_wells_csv, loo_cv_rmse, risk_grid)

WELLS = [Well(0, 0, 30, 100), Well(2, 0, 30, 0), Well(0, 2, 90, 20), Well(2, 2, 90, 40)]


def test_idw_exact_at_sample():
    assert idw_predict(WELLS, 0, 0) == 100


def test_idw_midpoint_is_mean_for_equal_distances():
    # Centre is equidistant from all four wells -> plain mean for any power.
    assert abs(idw_predict(WELLS, 1, 1, power=2.0) - 40.0) < 1e-9
    assert abs(idw_predict(WELLS, 1, 1, power=3.0) - 40.0) < 1e-9


def test_idw_closer_to_high_well_is_higher():
    assert idw_predict(WELLS, 0.2, 0.2) > idw_predict(WELLS, 1.8, 0.2)


def test_classify_thresholds():
    assert "WHO" in classify(10)
    assert "Bangladesh standard (10-50" in classify(50)
    assert "above Bangladesh" in classify(50.1)


def test_choose_power_returns_candidate_with_lowest_rmse():
    best, scores = choose_power(WELLS)
    assert scores[best] == min(scores.values())
    assert loo_cv_rmse(WELLS, best) == scores[best]


def test_risk_grid_area_shares_sum_to_100():
    r = risk_grid(WELLS, nx=20, ny=20)
    assert abs(sum(r["area_share_pct"].values()) - 100.0) < 0.3
    assert len(r["grid_ug_l"]) == 20 and len(r["grid_ug_l"][0]) == 20


def test_depth_summary():
    s = depth_summary(WELLS)
    assert s["shallow_le_50m"] == {"n": 2, "over_standard_pct": 50.0}
    assert s["deep_gt_50m"] == {"n": 2, "over_standard_pct": 0.0}


def test_sample_csv_loads():
    path = os.path.join(os.path.dirname(__file__), "..",
                        "examples", "sample_wells_synthetic.csv")
    wells = load_wells_csv(path)
    assert len(wells) == 28
    assert all(w.arsenic_ug_l >= 0 for w in wells)
