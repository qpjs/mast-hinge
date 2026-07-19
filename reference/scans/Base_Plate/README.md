# Base Plate Scan Provenance

`raw/` contains an unchanged extraction of the user-supplied `Base_Plate.zip`
plus the original ZIP archive. The OBJ is a scene mesh containing both the metal
plate and the wooden desk used during capture.

Do not modify files under `raw/`. The plate-only derivative, QA renders, and
processing report are stored under `processed/`.

The OBJ format does not declare engineering units. No fabrication dimension may
be taken from this scan until scale is verified against physical or rectified
graph-paper measurements.

## Processed derivative

Run from the repository root:

```powershell
py -3 analysis\inspect_base_plate_scan.py `
  --obj reference\scans\Base_Plate\raw\Base_Plate.obj `
  --texture reference\scans\Base_Plate\raw\tex_u1_v1_diffuse.jpg `
  --output-dir reference\scans\Base_Plate\processed
```

The script classifies reddish wood-textured faces with near-vertical face
normals, robustly fits the desk plane, and keeps the raised connected surface
containing the maximum positive plane offset. A synthetic scene-closure cap is
excluded from QA rendering and is not treated as physical geometry.

Current output:

- Raw scene: 181,596 vertices and 363,188 triangular faces.
- Plate reference surface: 129,248 vertices and 255,812 triangular faces.
- Plate raw-coordinate extents: `0.1364288 x 0.0092964 x 0.1593475` in scan
  X/Y/Z order. These have no declared engineering unit and are not approved
  dimensions.
- `segmentation_report.json` records source hashes and settings.
- `segmentation_preview.png` verifies the plan boundary and six holes.
- `segmentation_oblique.png` verifies the upper face, edge, and hole walls.
- `Base_Plate_segmented_open_surface.obj` is not watertight and has no verified
  engineering scale.

## Planar tracing registration

Run from the repository root:

```powershell
py -3 analysis\register_planar_references.py --part base_plate
```

The report and overlay under `registered/` fit the four projected outer scan
holes to the corresponding pencil-circle centers in calibrated `IMG_4200`. The
fitted factor is `39.01265 in/raw unit`; the outer-hole residuals are
`0.00921-0.01517 in`, and the cyan scan perimeter follows the traced rectangle.

The two small central holes are deliberately excluded from the fit. Their
registration residuals are `0.05939 in` and `0.15134 in`, which is too large to hide
inside a combined best fit. The disagreement must be resolved by direct
measurement. No registered value is a released fabrication dimension.
