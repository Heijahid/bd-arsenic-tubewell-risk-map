# 💧 Bangladesh Arsenic Tubewell Risk Map

**Live demo:** https://heijahid.github.io/bd-arsenic-tubewell-risk-map/

Turn a handful of sampled tubewells into an arsenic **risk map** of a village
or union — with the interpolation strength chosen by cross-validation on your
own samples, and the map's expected error reported next to it.

## Why this exists

Arsenic in shallow tubewells is one of Bangladesh's defining environmental-
engineering problems, and it is famously *patchy*: one well can be safe while
its neighbour is not. Field teams and students often have measurements from
only some wells and need a defensible first picture of where the risk is
concentrated, where to sample next, and whether deeper wells in that locality
are actually cleaner. This tool gives that picture without pretending to be a
laboratory test.

## What it does

- **IDW interpolation** (inverse-distance weighting) of arsenic concentration
  (µg/L) over a grid covering your sampled wells.
- **Leave-one-out cross-validation** picks the IDW power `p` from
  {1, 1.5, 2, 2.5, 3, 4} and reports the CV RMSE for every candidate, so the
  smoothing is justified by data, not habit.
- **Classification** of every map cell against the WHO guideline value
  (10 µg/L) and the Bangladesh national standard (50 µg/L), with the share of
  mapped area in each class.
- **Shallow vs deep summary**: share of sampled wells over the Bangladesh
  standard at ≤50 m vs >50 m depth, from your samples only.
- **Browser demo** (`index.html`, no dependencies): paste your wells, get the
  colour risk map with sampled wells marked.

## Usage

Browser: open the live demo, replace the pre-loaded wells with your own
(`x_km,y_km,depth_m,arsenic_ug_l` per line), press *Draw risk map*.

Python (no dependencies, Python 3.10+):

```bash
python3 arsenic_risk.py examples/sample_wells_synthetic.csv
```

```
Sampled wells: 28  (source: examples/sample_wells_synthetic.csv)
Chosen IDW power (LOO-CV): 1.5  CV RMSE by power: {'1.0': 39.7, '1.5': 39.05, '2.0': 39.77, '2.5': 41.33, '3.0': 43.09, '4.0': 46.08}
Area share %: {'who': 0.9, 'bd': 67.9, 'over': 31.2}  [who=<=10, bd=10-50, over=>50 ug/L]
Depth summary: {"shallow_le_50m": {"n": 17, "over_standard_pct": 47.1}, "deep_gt_50m": {"n": 11, "over_standard_pct": 9.1}}
```

Or import it:

```python
from arsenic_risk import load_wells_csv, risk_grid, depth_summary
wells = load_wells_csv("my_wells.csv")   # x_km,y_km,depth_m,arsenic_ug_l[,name]
result = risk_grid(wells)                # grid, area shares, CV diagnostics
print(result["power"], result["area_share_pct"])
```

Coordinates are local kilometres (e.g. easting/northing relative to a village
origin, or projected coordinates scaled to km) — the tool deliberately does
not guess a map projection for you.

## Data honesty

- The bundled `examples/sample_wells_synthetic.csv` (28 wells) is
  **synthetic**, generated around an invented hotspot to demonstrate the
  method. It is not field data and describes no real place.
- The only external constants are the two published thresholds: WHO
  guideline value 10 µg/L and Bangladesh national standard 50 µg/L for
  arsenic in drinking water.
- The 50 m shallow/deep split is a common rule-of-thumb distinction in
  Bangladesh tubewell practice, used here only to summarise *your* samples.

## Limitations

- IDW smooths; real arsenic varies sharply over short distances and with
  depth/aquifer, which a 2-D map cannot see. Two wells at the same spot with
  different depths can differ completely.
- The map is only as good as the sampling density. Large CV RMSE means
  "sample more wells", not "trust the colours".
- No seasonal variation, no geology, no kriging variogram — by design, so
  every number can be checked by hand.

## Disclaimer

Educational screening tool. **Never decide whether a well is safe to drink
from based on this map — test the well.** If a well tests over the standard,
follow local DPHE / public-health guidance for safe water options.

## Tests

```bash
python3 -m pytest tests/   # or run the test functions directly
```

## License

MIT — see `LICENSE`.
