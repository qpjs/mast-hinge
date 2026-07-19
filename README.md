# O'Day Tempest Mast Hinge Engineering Project

This repository reverse engineers the mast-step assembly from a 1968 O'Day
Tempest before developing a fabrication-ready hinged replacement. The finished
assembly must preserve the original standing-rig geometry while allowing the
mast to be raised with the shrouds and backstay connected. Only the forestay is
to be connected after raising, using its normal final adjustment travel.

## Project status

Phase 1 is active. No replacement hinge geometry is authorized yet.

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

Initial physical dimensions for the shoe, base plate, and tabernacle are now
recorded as user-reported fractional-inch observations. Independent feature
checks expose nonuniform scan error, so no single physical scan scale has been
released and no Phase 1 CAD part has been authorized yet.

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
PDF drawing, a rendered image, and an updated design log. Fabrication exports
remain empty until a part passes its phase review.
