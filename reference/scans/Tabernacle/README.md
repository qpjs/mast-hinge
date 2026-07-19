# Tabernacle Scan Provenance

`raw/` contains an unchanged extraction of the user-supplied `Tabernacle.zip`
plus the original ZIP archive. The OBJ is a scene mesh containing the complete
fabricated tabernacle and the wooden desk used during capture.

Do not modify files under `raw/`. The tabernacle-only derivative, QA renders,
and processing report are stored under `processed/`. Reproducible scale and
dimension inferences are stored under `inferred/`.

The OBJ format does not declare engineering units. Its uniform scale has been
inferred from the mounting-hole pattern shared with two independently
graph-calibrated tracings. Local fidelity still requires direct physical checks,
so no inferred value is a released fabrication dimension.

## Processed derivative

Run from the repository root:

```powershell
py -3 analysis\inspect_tabernacle_scan.py `
  --obj reference\scans\Tabernacle\raw\Tabernacle.obj `
  --texture reference\scans\Tabernacle\raw\tex_u1_v1_diffuse.jpg `
  --output-dir reference\scans\Tabernacle\processed
```

The script classifies reddish wood-textured, near-horizontal faces, robustly
fits the desk plane, and keeps the raised connected component containing the
maximum positive plane offset. Large synthetic closure triangles are excluded
from scene QA rendering and are not treated as physical geometry.

Current output:

- Raw scene: 334,990 vertices and 669,984 triangular faces.
- Tabernacle reference surface: 313,807 vertices and 626,569 triangular faces.
- Tabernacle raw-coordinate extents: `0.1415768 x 0.2122439 x 0.1095658` in
  scan X/Y/Z order. These have no declared engineering unit and are not approved
  dimensions.
- `segmentation_report.json` records source hashes and settings.
- `segmentation_preview.png` verifies the bottom plate, two mounting holes, and
  exclusion of the wooden desk in plan.
- `segmentation_oblique.png` verifies both vertical plates and elongated slots.
- `Tabernacle_segmented_open_surface.obj` is not watertight and has no verified
  engineering scale.

## Graph-trace scale inference

Run from the repository root after generating the registered shoe and base-plate
references:

```powershell
py -3 analysis\infer_tabernacle_dimensions.py
```

The two tabernacle mounting holes are matched to the same two-hole pattern in
the shoe and base-plate tracings. Their independently inferred scales are
`40.20727` and `40.30025 in/raw unit`; the arithmetic mean is
`40.25376 in/raw unit`. The 0.23% candidate spread is only the disagreement
between those two traced references. Grid calibration residual, pencil-line
fidelity, scan reconstruction, and local surface damage add uncertainty that is
not included in that interval.

Current output:

- `inferred_dimensions_report.json` retains raw, inch, and millimeter values.
- `inferred_dimensions_qa.png` verifies that the reported slot envelopes track
  the two projected scan openings.
- Values are `REFERENCE_ONLY`; dimensions that differ materially between the
  two nominally matching sides are not averaged into invented nominal values.

## Physical-dimension cross-check

The reported tabernacle envelope is 5 1/2 x 4 1/8 in, with 8 1/8 in side
height above the bottom plate and 1/4 in plate thickness. Reproduce the
independent scan checks, including the shoe's reported shared 2 in hole spacing:

```powershell
py -3 analysis\check_tabernacle_measurements.py `
  --overall-length-in 5.5 `
  --overall-width-in 4.125 `
  --side-height-in 8.125 `
  --plate-thickness-in 0.25 `
  --shared-hole-spacing-in 2 `
  --slot-length-in 3.75 `
  --slot-lower-height-above-base-in 3.375
```

The 2 3/8 in slot center offset from the front edge is preserved but not fitted
because scan fore/aft orientation is not assigned. The corrected 3 3/4 in slot
length is fitted independently to both scan slots, producing `39.73393` and
`39.26301 in/raw unit`. The corrected lower end is 3 3/8 in above the base top,
which derives a 5 1/4 in center, 7 1/8 in upper end, and 1 in top clearance.
The two scan center-height checks imply `38.01422` and `39.20060 in/raw unit`.
The current candidates span
`37.08338-41.51250 in/raw unit`. The side height implies `39.22819`, and the
shared 2 in hole spacing implies `39.67388 in/raw unit`; no consensus scale is
selected.
