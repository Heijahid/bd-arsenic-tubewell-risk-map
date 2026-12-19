"""Arsenic tubewell risk mapping for Bangladesh — IDW interpolation with
leave-one-out cross-validation to choose the distance power.

Given sampled wells (x_km, y_km, depth_m, arsenic_ug_l), this module
interpolates arsenic concentration over a grid by inverse-distance
weighting (IDW), classifies each cell against the WHO guideline value
(10 µg/L) and the Bangladesh national standard (50 µg/L), and reports
how much of the mapped area falls in each class. The IDW power p is not
guessed: it is selected by leave-one-out cross-validation (LOO-CV) on
the sampled wells, and the CV error is reported so the map's honesty
can be judged.

Educational screening tool only. An interpolated map never replaces
testing an individual well.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass

WHO_GUIDELINE_UG_L = 10.0        # WHO guideline value for arsenic in drinking water
BANGLADESH_STANDARD_UG_L = 50.0  # Bangladesh national standard for arsenic


@dataclass
class Well:
    x_km: float
    y_km: float
    depth_m: float
    arsenic_ug_l: float
    name: str = ""


def load_wells_csv(path: str) -> list[Well]:
    """Load wells from CSV with columns x_km,y_km,depth_m,arsenic_ug_l[,name]."""
    wells: list[Well] = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            wells.append(Well(
                x_km=float(row["x_km"]), y_km=float(row["y_km"]),
                depth_m=float(row["depth_m"]),
                arsenic_ug_l=float(row["arsenic_ug_l"]),
                name=row.get("name", "") or "",
            ))
    if len(wells) < 3:
        raise ValueError("Need at least 3 sampled wells to interpolate.")
    return wells


def idw_predict(wells: list[Well], x: float, y: float, power: float = 2.0) -> float:
    """Inverse-distance-weighted arsenic estimate at (x, y), in µg/L.

    Exact at a sampled well (returns that well's measured value).
    """
    num = den = 0.0
    for w in wells:
        d2 = (w.x_km - x) ** 2 + (w.y_km - y) ** 2
        if d2 == 0.0:
            return w.arsenic_ug_l
        weight = 1.0 / d2 ** (power / 2.0)
        num += weight * w.arsenic_ug_l
        den += weight
    return num / den


def loo_cv_rmse(wells: list[Well], power: float) -> float:
    """Leave-one-out cross-validation RMSE (µg/L) for a given IDW power."""
    sq = 0.0
    for i, held in enumerate(wells):
        rest = wells[:i] + wells[i + 1:]
        pred = idw_predict(rest, held.x_km, held.y_km, power)
        sq += (pred - held.arsenic_ug_l) ** 2
    return math.sqrt(sq / len(wells))


def choose_power(wells: list[Well],
                 candidates: tuple[float, ...] = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0)
                 ) -> tuple[float, dict[float, float]]:
    """Pick the IDW power with the lowest LOO-CV RMSE. Returns (best, all)."""
    scores = {p: loo_cv_rmse(wells, p) for p in candidates}
    best = min(scores, key=scores.get)
    return best, scores


def classify(arsenic_ug_l: float) -> str:
    if arsenic_ug_l <= WHO_GUIDELINE_UG_L:
        return "within WHO guideline (<=10 ug/L)"
    if arsenic_ug_l <= BANGLADESH_STANDARD_UG_L:
        return "above WHO, within Bangladesh standard (10-50 ug/L)"
    return "above Bangladesh standard (>50 ug/L)"


def risk_grid(wells: list[Well], nx: int = 40, ny: int = 40,
              power: float | None = None, pad_km: float = 0.5) -> dict:
    """Interpolate over the wells' bounding box (+padding).

    Returns grid values, class area shares (%), and CV diagnostics.
    """
    if power is None:
        power, scores = choose_power(wells)
    else:
        scores = {power: loo_cv_rmse(wells, power)}
    xs = [w.x_km for w in wells]
    ys = [w.y_km for w in wells]
    x0, x1 = min(xs) - pad_km, max(xs) + pad_km
    y0, y1 = min(ys) - pad_km, max(ys) + pad_km
    grid, counts = [], {"who": 0, "bd": 0, "over": 0}
    for j in range(ny):
        y = y0 + (y1 - y0) * (j / (ny - 1) if ny > 1 else 0.5)
        row = []
        for i in range(nx):
            x = x0 + (x1 - x0) * (i / (nx - 1) if nx > 1 else 0.5)
            v = idw_predict(wells, x, y, power)
            row.append(round(v, 1))
            counts["who" if v <= WHO_GUIDELINE_UG_L
                   else "bd" if v <= BANGLADESH_STANDARD_UG_L else "over"] += 1
        grid.append(row)
    total = nx * ny
    return {
        "power": power,
        "cv_rmse_by_power": {str(p): round(s, 2) for p, s in scores.items()},
        "bounds_km": [x0, x1, y0, y1],
        "grid_ug_l": grid,
        "area_share_pct": {k: round(100.0 * c / total, 1) for k, c in counts.items()},
    }


def depth_summary(wells: list[Well]) -> dict:
    """Share of sampled wells over the Bangladesh standard, shallow vs deep.

    Split at 50 m depth (a common shallow/deep tubewell distinction in
    Bangladesh practice). Descriptive only — from the supplied samples.
    """
    def share(group: list[Well]) -> dict:
        if not group:
            return {"n": 0, "over_standard_pct": None}
        over = sum(1 for w in group if w.arsenic_ug_l > BANGLADESH_STANDARD_UG_L)
        return {"n": len(group), "over_standard_pct": round(100.0 * over / len(group), 1)}
    return {
        "shallow_le_50m": share([w for w in wells if w.depth_m <= 50]),
        "deep_gt_50m": share([w for w in wells if w.depth_m > 50]),
    }


if __name__ == "__main__":
    import json
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "examples/sample_wells_synthetic.csv"
    wells = load_wells_csv(path)
    result = risk_grid(wells)
    print(f"Sampled wells: {len(wells)}  (source: {path})")
    print(f"Chosen IDW power (LOO-CV): {result['power']}  "
          f"CV RMSE by power: {result['cv_rmse_by_power']}")
    print(f"Area share %: {result['area_share_pct']}  "
          f"[who=<=10, bd=10-50, over=>50 ug/L]")
    print(f"Depth summary: {json.dumps(depth_summary(wells))}")
    print("Reminder: screening map only — test each well before drinking from it.")
