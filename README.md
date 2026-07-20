# O'Day Tempest Mast Hinge Engineering Project

This repository reverse engineers the mast-step assembly from a 1968 O'Day
Tempest before developing a fabrication-ready hinged replacement. The finished
assembly must preserve the original standing-rig geometry while allowing the
mast to be raised with the shrouds and backstay connected. Only the forestay is
to be connected after raising, using its normal final adjustment travel.

## Project status

Revision A hinge geometry was authorized by explicit user override on
2026-07-18 and is now available as a native FreeCAD engineering model. It is
an **engineering-hold design, not a released fabrication design**. The
standing-rig optimizer, structural load cases, final materials, and several
fit-critical measurements remain unresolved.

Open `cad/Assembly.FCStd` in FreeCAD for the complete closed assembly. The
parametric production parts are `cad/LowerHinge.FCStd` and
`cad/UpperHinge.FCStd`. Their named `Parameters` spreadsheets use explicit
inch units and drive all Part primitives and Boolean features.

Both hinge leaves now use the reported 5.125 x 6.125 in lower-plate envelope.
The retained 4.125 x 5.500 in tabernacle remains a separate assembly centered
on the upper leaf, with zero modeled solid overlap into the hinge knuckle webs.
The lower leaf includes an integral 90-degree aft upfold behind its three
knuckles, and each 45-degree side wing carries three separated 1.000 in holes.

The current source package includes photographs, graph-paper tracings, and scene
scans of the mast shoe, base plate, and fabricated tabernacle. All three scanned
parts have been separated from their capture backgrounds as raw-coordinate,
open reference surfaces. The graph-paper photographs have been
perspective-rectified at five squares per inch, with calibration reports and QA
overlays preserved beside the derived images. Corresponding mounting holes have
transferred those planar scales to the scan projections and the complete
tabernacle reconstruction. Those fitted scales remain reference-only;
raw OBJ coordinates and dimensions from the earlier concept macro are not
accepted as fabrication dimensions unless independently verified and entered
in `docs/measurements.md`.

Initial physical dimensions for the shoe, base plate, and tabernacle are
recorded as user-reported fractional-inch observations. Independent feature
checks expose nonuniform scan error, so no single physical scan scale has been
released. The Revision A hinge therefore exposes unverified interface values
as `DESIGN` or `ENGINEERING HOLD` parameters instead of treating them as
measurements.

The unavailable mast lower end is deferred by user direction. Revision A will
retain the original tight mast-over-shoe fit and will not assume or modify
unobserved mast-interior geometry.

## Coordinate system

All parts and assemblies use one boat-fixed coordinate system:

- Origin: midpoint between the two mast-shoe mounting-hole axes at the shoe
  mounting plane.
- X: port to starboard; starboard is positive.
- Y: fore to aft; forward is positive.
- Z: upward; the shoe mounting plane is `Z = 0`.

The fore/aft sign convention must be verified against labeled reference images
before CAD placement is released.

## Units

Decimal inches are the primary units for measurements, drawings, parameter
entry, and fabrication communication. Preserve the source instrument reading
and use the exact conversion `1 in = 25.4 mm`; do not round evidence to a nearby
fractional-inch nominal size. Machine-readable analysis reports retain both
inch and millimeter fields. FreeCAD parameters will be entered with explicit
`in` units even though its geometric kernel stores lengths internally in
millimeters.

## Phase gates

1. **Phase 1 - Existing hardware:** model the deck mounting plate, fabricated
   tabernacle, cast shoe, and mast lower-end/heel interface from verified
   dimensions and scans.
2. **Phase 1 verification:** compare every CAD part to independent measurements,
   check all named parameters, and confirm fully constrained sketches.
3. **Phase 2 - Geometry model:** implement mast and standing-rig kinematics only
   after Phase 1 is accepted.
4. **Phase 3 - Hinge design:** begin the hinge only after the geometry optimizer
   exists and the baseline sailing geometry is validated.

The user explicitly overrode gate 4 for Revision A. That override permits a
reviewable CAD design but does not convert missing rig, load, material, or
interface data into approved values. The gate remains the release condition
for any fabrication revision.

## Evidence rules

- Do not infer fabrication dimensions from a single unrectified photograph.
- Do not assume the OBJ unit or scale. Record scale verification before use.
- Record the instrument, method, units, and uncertainty for each measurement.
- Preserve raw references. Put processed or rectified derivatives in a separate
  subfolder and document the transformation.
- Use named FreeCAD parameters for every dimension; no numeric dimensional
  literals are to be buried in sketches or features.

## Deliverables

Each released revision requires native `FCStd`, STEP, DXF where applicable, a
PDF drawing, rendered images, and an updated design log. Revision A engineering
artifacts are present under `cad/` and `fabrication/`, and every drawing is
marked `DO NOT FABRICATE`.

## Revision A package

- `cad/Assembly.FCStd` - closed assembly plus hidden 90-degree motion reference.
- `cad/Assembly-Closed Sailing Position.stl` - closed-position review mesh including the open shoe-scan reference; not a watertight fabrication solid.
- `cad/Shoe.FCStd` - registered shoe-only scan surface in project coordinates.
- `cad/LowerHinge.FCStd` - parametric lower formed plate and welded hinge attachments.
- `cad/UpperHinge.FCStd` - full-size parametric leaf beneath, but geometrically separate from, the intact existing tabernacle.
- `fabrication/STEP/` - lower, upper, hardware, and assembly STEP exports.
- `fabrication/DXF/` - inch-unit lower formed-blank and upper plate laser profiles.
- `fabrication/Drawings/Tempest_Mast_Hinge_REV_A.pdf` - three-sheet drawing package.
- `fabrication/Drawings/Assembly_REV_A_*.png` - verified rendered views.
- `analysis/results/hinge_rev_a_validation.json` - solid, expression, STEP, and motion-sweep results.

The shoe scan is embedded in the native FCStd files for reference and rendering.
It is an open 123,980-facet surface registered from the reported 2.000 inch hole
spacing, not a closed fabrication solid, and is intentionally excluded from STEP.

Regenerate the package with FreeCAD 1.1 or later:

```powershell
& 'C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe' -c "p=r'cad/build_hinge_rev_a.py'; exec(compile(open(p).read(),p,'exec'), {'__file__':p,'__name__':'__main__'})"
```
