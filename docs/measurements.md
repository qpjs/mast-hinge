# Measurement Register

## Status vocabulary

- `REQUIRED`: not supplied; blocks the corresponding model.
- `REFERENCE_ONLY`: visible in a photo, tracing, scan, or old concept but not
  verified for fabrication.
- `MEASURED`: supplied with a stated method and usable uncertainty.
- `VERIFIED`: confirmed by a second method or a second independent measurement.
- `N/A`: intentionally not applicable.

All dimensions are recorded primarily in decimal inches. Preserve the original
instrument reading in the notes and use the exact conversion
`1 in = 25.4 mm`. Millimeter equivalents are retained where they help reproduce
existing analysis outputs.

## Reference calibration

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| RC-001 | Graph-paper pitch | MEASURED | 0.200 in/square | Not supplied | User statement: 5 squares/inch | Exact metric equivalent: 5.08 mm/square. |
| RC-002 | Mast-shoe tracing planar rectification | VERIFIED | 0.00383 in median grid residual | 0.01555 in maximum inlier residual | `analysis/rectify_graph_photo.py`; 273/322 RANSAC inliers | Applies only to geometry in the graph-paper plane in `IMG_4199.JPEG`. |
| RC-003 | Base-plate tracing planar rectification | VERIFIED | 0.00365 in median grid residual | 0.01563 in maximum inlier residual | `analysis/rectify_graph_photo.py`; 832/841 RANSAC inliers | Applies only to geometry in the graph-paper plane in `IMG_4200.JPEG`. |

## Planar reference results

These values are reproducible observations from pencil tracings and unscaled
photogrammetry. They are not released fabrication dimensions. Pencil tracing
fidelity has no supplied uncertainty, and the OBJ fits still require direct
physical checks.

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| PR-001 | Shoe-tracing mounting-hole spacing | REFERENCE_ONLY | 2.02689 in | Grid fit <= 0.01555 in; tracing error unknown | `IMG_4199`; seeded multi-threshold circle detection | Center-to-center in the paper plane; 51.48297 mm. |
| PR-002 | Base-plate-tracing inner-hole spacing | REFERENCE_ONLY | 2.03158 in | Grid fit <= 0.01563 in; tracing error unknown | `IMG_4200`; seeded multi-threshold circle detection | Independent shared-pattern trace; differs from PR-001 by 0.00469 in. |
| PR-003 | Base-plate outer-hole span, traced | REFERENCE_ONLY | 5.02554 / 5.01834 in | Grid fit <= 0.01563 in; tracing error unknown | Top / bottom pair in `IMG_4200` | Image-axis spans; boat orientation is not assigned. |
| PR-004 | Base-plate outer-hole span, traced | REFERENCE_ONLY | 4.04168 / 3.97338 in | Grid fit <= 0.01563 in; tracing error unknown | Left / right pair in `IMG_4200` | Image-axis spans; asymmetry must be checked on the physical plate. |
| PR-005 | Shoe OBJ fitted uniform scale | REFERENCE_ONLY | 12.01843 in/raw unit | Trace uncertainty unknown | Two mounting holes; `analysis/register_planar_references.py` | Fitted scan plan envelope is 2.80830 x 4.59542 in. The scan perimeter visually follows the pencil outline. |
| PR-006 | Base-plate OBJ fitted uniform scale | REFERENCE_ONLY | 39.01265 in/raw unit | Trace uncertainty unknown | Four outer holes; `analysis/register_planar_references.py` | Outer-hole residuals are 0.00921-0.01517 in. Fitted scan plan envelope is 5.32245 x 6.21657 in. |
| PR-007 | Base-plate inner-hole registration | REFERENCE_ONLY | 0.05939 / 0.15134 in residual | Trace and local scan uncertainty unknown | Inner holes excluded from PR-006 scale fit | The disagreement is unresolved; do not use the small central scan holes as datums. |
| PR-008 | Tabernacle OBJ inferred uniform scale | REFERENCE_ONLY | 40.25376 in/raw unit | 40.20727-40.30025 in/raw from trace disagreement; other errors additional | Shared two-hole spacing in tabernacle scan, PR-001, and PR-002; `analysis/infer_tabernacle_dimensions.py` | The two trace-derived scales differ by 0.23%. No nominal dimension was assumed. |
| PR-009 | Tabernacle scan plan envelope, OBJ X / Z | REFERENCE_ONLY | 5.69900 / 4.41044 in | Scale-only ranges: 5.69242-5.70558 / 4.40534-4.41553 in | PR-008 scale applied to segmented mesh bounds | OBJ axes are not assigned to boat axes. Mesh extrema can include corrosion, weld, and reconstruction error. |
| PR-010 | Tabernacle vertical scan dimensions | REFERENCE_ONLY | 8.60879 in mounting plane to highest point; 0.27137 in bottom-plate top; 8.33742 in plate rise | Scale-only ranges <= +/-0.00994 in; local scan and plane-fit errors additional | Fitted desk/mounting plane and horizontal scan faces | The desk contact plane is treated as the mounting plane for this inference only. |
| PR-011 | Tabernacle side-plate thickness, OBJ -Z / +Z | REFERENCE_ONLY | 0.25132 / 0.24242 in | Trace-scale range < 0.00030 in each; local surface error dominates | Paired vertical face clusters in segmented scan | Keep sides separate; do not average into a nominal plate thickness. |
| PR-012 | Tabernacle clear / outside side-plate width | REFERENCE_ONLY | 3.66661 / 4.16034 in | Trace-scale range +/-0.00424 / 0.00480 in; local surface error additional | Vertical face clusters in segmented scan | Consistent with PR-011 thicknesses within scan fitting error. |
| PR-013 | Tabernacle slots, OBJ -Z / +Z | REFERENCE_ONLY | Width 0.41009 / 0.46705 in; length 3.79906 / 3.84463 in; center height 5.82402 / 5.64776 in | Trace-scale ranges < 0.014 in; local incomplete mesh error dominates | Side projection and enclosed-opening fit; QA image | The side-to-side disagreement is too large to infer one fabrication value. Direct slot measurements remain required. |

## Coordinate datum measurements

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| CS-001 | Fore/aft orientation of shoe opening | REQUIRED | | | Labeled photo | Mark bow and starboard in one image. |
| CS-002 | Shoe mounting plane definition | REQUIRED | | | Surface inspection | Identify the intact datum surface used for `Z = 0`. |
| CS-003 | Shoe-hole midpoint to tabernacle/deck pattern | REQUIRED | | | CMM/height gauge preferred | X/Y offsets, including signs. |

## Mast shoe - cast part

The OBJ is a scene mesh containing the cast shoe and the green paper used during
capture. It is not a pre-segmented shoe mesh. The shoe must be isolated from the
paper before any surface fitting. The scan remains a geometric reference only
until its units, uniform scale, and surface fidelity are verified against
physical dimensions.

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| SH-001 | Mounting-hole center spacing | REQUIRED | Trace refs: 2.02689 / 2.03158 in | | Caliper/CMM | Axis-to-axis, not edge-to-edge. Direct measurement must resolve PR-001/PR-002. |
| SH-002 | Forward mounting-hole diameter | REQUIRED | | | Pin gauges/caliper | Record ovality if corroded. |
| SH-003 | Aft mounting-hole diameter | REQUIRED | | | Pin gauges/caliper | Record ovality if corroded. |
| SH-004 | Overall base length along Y | REQUIRED | | | Caliper/height gauge | Maximum footprint. |
| SH-005 | Overall base width along X | REQUIRED | | | Caliper/height gauge | Maximum footprint. |
| SH-006 | Overall height from mounting plane | REQUIRED | | | Height gauge | Maximum Z. |
| SH-007 | Base thickness at each hole | REQUIRED | | | Depth micrometer | Report forward and aft separately. |
| SH-008 | Mast-pocket inside width at defined stations | REQUIRED | | | Caliper/CMM | At Z = 0.1969, 0.3937, 0.5906 in (5, 10, 15 mm) or supplied stations. |
| SH-009 | Mast-pocket inside length at defined stations | REQUIRED | | | Caliper/CMM | At same Z stations as SH-008. |
| SH-010 | Wall thickness at port/starboard/forward arcs | REQUIRED | | | Ultrasonic or caliper where accessible | Multiple stations. |
| SH-011 | Opening/gap width and endpoint positions | REQUIRED | | | Caliper/CMM | X/Y relative to hole midpoint. |
| SH-012 | Draft/taper and major casting radii | REQUIRED | | | CMM/scan cross-sections | Needed for parametric casting surfaces. |
| SH-013 | OBJ scale check dimensions | REQUIRED | | | Compare mesh to SH-001, SH-004, SH-005 | At least three non-collinear checks. |
| SH-014 | Shoe/background segmentation review | VERIFIED | Shoe isolated | N/A | `analysis/inspect_shoe_scan.py`; plan and oblique QA renders | Paper geometry excluded. Derivative is an open surface at the fitted paper plane. |

## Tabernacle - fabricated welded assembly

Model as three structural plates: one bottom plate and two vertical side plates.
Cosmetic weld beads are excluded from Revision A. `IMG_4198.JPEG` preserves a
side-plate tracing, but the photographed ruler supplies scale in only one axis.
That photograph cannot by itself become a fabrication profile. PR-008 through
PR-013 use the shared mounting holes to transfer the two graph-paper scales to
the 3D scan, providing reference dimensions that still require direct checks.

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| TB-001 | Bottom plate overall X width | REQUIRED | PR-009 raw-axis refs: 5.69900 / 4.41044 in | | Caliper/tape | Assign boat axes and exclude weld protrusion. |
| TB-002 | Bottom plate overall Y length | REQUIRED | PR-009 raw-axis refs: 5.69900 / 4.41044 in | | Caliper/tape | Assign boat axes and exclude weld protrusion. |
| TB-003 | Bottom plate thickness | REQUIRED | PR-010 ref: 0.27137 in | | Micrometer | Measure away from corrosion/weld. |
| TB-004 | Side plate thickness, port | REQUIRED | PR-011 unassigned refs: 0.25132 / 0.24242 in | | Micrometer | Assign port/starboard from labeled orientation. |
| TB-005 | Side plate thickness, starboard | REQUIRED | PR-011 unassigned refs: 0.25132 / 0.24242 in | | Micrometer | Assign port/starboard from labeled orientation. |
| TB-006 | Clear inside width between side plates | REQUIRED | PR-012 ref: 3.66661 in | | Inside caliper | Measure at bottom, mid, and top. |
| TB-007 | Port side plate height/profile | REQUIRED | PR-010 unassigned height ref: 8.33742 in | | Height gauge + tracing/scan | Include top corner radii; assign side. |
| TB-008 | Starboard side plate height/profile | REQUIRED | PR-010 unassigned height ref: 8.33742 in | | Height gauge + tracing/scan | Include top corner radii; assign side. |
| TB-009 | Side plate Y length and placement | REQUIRED | | | Caliper/CMM | Relative to shoe-hole midpoint. |
| TB-010 | Slot width, port/starboard | REQUIRED | PR-013 unassigned refs: 0.41009 / 0.46705 in | | Pin gauges/caliper | Report separately and assign side. |
| TB-011 | Slot overall length, port/starboard | REQUIRED | PR-013 unassigned refs: 3.79906 / 3.84463 in | | Caliper | Report separately and assign side. |
| TB-012 | Slot center X/Y/Z, port/starboard | REQUIRED | PR-013 height refs: 5.82402 / 5.64776 in | | Height gauge/CMM | Relative to project origin; report separately and assign side. |
| TB-013 | Shoe mounting-hole spacing and diameters | REQUIRED | Spacing refs: 2.02689 / 2.03158 in | | Caliper/pin gauges | Include X/Y location and diameters. |
| TB-014 | Plate perpendicularity/parallelism | REQUIRED | | | Square/CMM | As-built condition. |
| TB-015 | Side-plate tracing two-axis calibration | REQUIRED | | | Flatbed scan at stated DPI, or retrace on 5-square/in graph paper | Include the full outer profile and slot; keep the paper flat. |
| TB-016 | Tabernacle/desk scene segmentation review | VERIFIED | Tabernacle isolated | N/A | `analysis/inspect_tabernacle_scan.py`; plan and oblique QA renders | Desk geometry excluded. Derivative is an open surface at the fitted desk plane. |
| TB-017 | Tabernacle graph-trace scale transfer | REFERENCE_ONLY | PR-008 through PR-013 | See individual references | `analysis/infer_tabernacle_dimensions.py` | Reproducible and QA-reviewed; direct checks still block CAD release. |

## Deck mounting plate

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| DM-001 | Overall X width | REQUIRED | | | Caliper/tape | |
| DM-002 | Overall Y length | REQUIRED | | | Caliper/tape | |
| DM-003 | Thickness | REQUIRED | | | Micrometer | Multiple locations. |
| DM-004 | Corner radii or corner profile | REQUIRED | | | Radius gauges/scan | All corners. |
| DM-005 | Four deck-hole diameters | REQUIRED | | | Pin gauges/caliper | Report each if worn. |
| DM-006 | Four deck-hole center coordinates | REQUIRED | | | CMM or edge distances | X/Y about project origin. |
| DM-007 | Two shoe-hole diameters | REQUIRED | | | Pin gauges/caliper | If present in this plate. |
| DM-008 | Two shoe-hole center coordinates | REQUIRED | | | CMM or edge distances | X/Y about project origin. |
| DM-009 | Countersink/counterbore details | REQUIRED | | | Depth/angle gauges | Both faces; `N/A` if none. |
| DM-010 | Plate/wood scene segmentation review | VERIFIED | Plate isolated | N/A | `analysis/inspect_base_plate_scan.py`; plan and oblique QA renders | Desk geometry excluded. Derivative is an open surface at the fitted desk plane. |

## Mast heel

No unambiguous mast-heel reference has been identified in the current image set.

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| MH-001 | Heel part identification and labeled photos | REQUIRED | | | Photos | Top, bottom, four sides, bow/starboard labels. |
| MH-002 | Mast extrusion section at heel | REQUIRED | | | Section tracing/scan | Include wall thickness and track geometry. |
| MH-003 | Heel overall X/Y/Z envelope | REQUIRED | | | Caliper/height gauge | |
| MH-004 | Heel-to-mast attachment geometry | REQUIRED | | | Caliper/CMM | Hole sizes, coordinates, fasteners. |
| MH-005 | Heel-to-shoe contact surfaces/clearances | REQUIRED | | | Plastigage/feeler/CMM | With sailing load orientation stated. |

## Rig geometry - deferred until Phase 2

The detailed rig survey will be added after Phase 1 acceptance. Required items
will include mast extrusion reference axis, masthead and stay tang coordinates,
chainplate coordinates, forestay and backstay deck attachment coordinates,
sailing rake, stay pin-to-pin lengths, and adjustment ranges.
