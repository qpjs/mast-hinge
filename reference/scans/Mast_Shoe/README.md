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
- `segmentation_oblique.png` verifies the pocket, rim, walls, gap, and holes.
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
