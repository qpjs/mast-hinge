# Tabernacle Scan Provenance

`raw/` contains an unchanged extraction of the user-supplied `Tabernacle.zip`
plus the original ZIP archive. The OBJ is a scene mesh containing the complete
fabricated tabernacle and the wooden desk used during capture.

Do not modify files under `raw/`. The tabernacle-only derivative, QA renders,
and processing report are stored under `processed/`.

The OBJ format does not declare engineering units. No fabrication dimension may
be taken from this scan until its uniform scale and local fidelity are checked
against direct physical measurements.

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
