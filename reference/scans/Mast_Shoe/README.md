# Mast Shoe Scan Provenance

`raw/` contains an unchanged extraction of the user-supplied `Mast_Shoe.zip` plus
the original ZIP archive. The OBJ is a scene mesh containing both the cast mast
shoe and the green paper used during capture.

Do not modify files under `raw/`. Put shoe-only segmentation, repaired meshes,
registered meshes, cross-sections, and surface-fit reports under `processed/`,
with the processing command and source commit recorded here or in the design log.

The OBJ format does not declare engineering units. No fabrication dimension may
be taken from this scan until scale is verified against the physical part.

## Processed derivative

Run from the repository root:

```powershell
py -3 analysis\inspect_shoe_scan.py `
  --obj reference\scans\Mast_Shoe\raw\Mast_Shoe.obj `
  --texture reference\scans\Mast_Shoe\raw\tex_u1_v1_diffuse.jpg `
  --output-dir reference\scans\Mast_Shoe\processed
```

The script classifies green-textured faces, robustly fits the paper plane, and
keeps the raised connected surface containing the maximum plane residual. The
default clearance is a named ratio of the scene height range.

Current output:

- Raw scene: 295,831 vertices and 591,760 triangular faces.
- Shoe reference surface: 62,425 vertices and 123,980 triangular faces.
- Shoe raw-coordinate extents: `0.2336661 x 0.0932267 x 0.3823640` in scan
  X/Y/Z order. These have no declared engineering unit and are not approved
  dimensions.
- `segmentation_report.json` records source hashes and settings.
- `segmentation_preview.png` verifies the plan boundary against the texture.
- `segmentation_oblique.png` verifies the recessed casting cavity, raised
  mast-engagement walls, aft gap, and mounting holes.
- `Mast_Shoe_segmented_open_surface.obj` is not watertight and has no verified
  engineering scale.

## Planar tracing registration

Run from the repository root:

```powershell
py -3 analysis\register_planar_references.py --part shoe
```

The report and overlay under `registered/` fit the two projected scan holes to
the pencil-circle centers in calibrated `IMG_4199`. The fitted factor is
`12.01843 in/raw unit`; the resulting scan plan envelope is
`2.80830 x 4.59542 in`. The cyan scan perimeter visually follows the pencil
outline. This is a reference-only scale assessment, not a verified OBJ unit or
a released shoe dimension.

## Physical-dimension cross-check

The first user-reported physical dimensions are 2 in mounting-hole spacing,
4 5/8 in overall length, and 2 3/4 in overall width. Reproduce their independent
scan-scale checks from the repository root:

```powershell
py -3 analysis\check_shoe_measurements.py `
  --hole-spacing-in 2 `
  --overall-length-in 4.625 `
  --overall-width-in 2.75
```

The resulting candidates are intentionally not averaged. Their spread measures
2.78% of the minimum candidate scale. The measurements used a ruler with 1/16
in graduations; endpoint and repeatability uncertainty remain additional. See
`measurement_checks/physical_dimension_crosscheck.json` for raw features,
inch/millimeter results, and residual projections.

The user described the closed side as front and the open side as back. The scan
opening lies at negative OBJ Z, provisionally mapping OBJ +Z to project
forward/+Y. Project X remains unsigned until starboard is identified, and the
fore/aft mapping remains provisional until `front` is confirmed to mean bow.

The mast extrusion slides over the raised shoe exterior. Do not interpret the
recessed casting cavity as the mast pocket or fit surface. The scan exterior
remains reference-only until cross-checked against shoe outside measurements and
the mast extrusion's inside section.

The raised mast-engagement wall height is user-reported as 3/4 in above the
adjacent base top, measured with a 1/16 in-graduation ruler. This is not the
overall shoe height or casting-wall thickness.

## Revision A assembly reference

`cad/Shoe.FCStd` and `cad/Assembly.FCStd` embed the 123,980-facet segmented
surface. The build script uniformly scales it from the reported 2.000 in hole
spacing, centers the two hole axes on the project origin, aligns their line with
project Y, maps the open side aft, and maps the fitted paper plane to Z = 0.
The embedded mesh remains reference-only, is not watertight, and is excluded
from STEP fabrication exports.
