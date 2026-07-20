# Measurement Register

## Status vocabulary

- `REQUIRED`: not supplied; blocks the corresponding model.
- `REFERENCE_ONLY`: visible in a photo, tracing, scan, or old concept but not
  verified for fabrication.
- `REPORTED`: supplied as a physical measurement, but the instrument,
  resolution, uncertainty, feature interpretation, or applicability still needs
  confirmation before fabrication release.
- `DEFERRED`: explicitly excluded from the current revision because it is
  unavailable and the retained interface does not require its detailed geometry;
  becomes `REQUIRED` if that interface changes.
- `MEASURED`: supplied with a stated method and usable uncertainty.
- `VERIFIED`: confirmed by a second method or a second independent measurement.
- `N/A`: intentionally not applicable.

All dimensions are recorded primarily in decimal inches. Preserve the original
instrument reading in the notes and use the exact conversion
`1 in = 25.4 mm`. Millimeter equivalents are retained where they help reproduce
existing analysis outputs.

## Physical measurement method

| ID | Item | Status | Reported value | Disposition |
|---|---|---:|---:|---|
| MI-001 | Instrument | REPORTED | Ruler | Applies to the supplied shoe, base-plate, and tabernacle readings unless corrected. |
| MI-002 | Smallest ruler graduation | REPORTED | 1/16 in | Instrument resolution is known; reading uncertainty and endpoint repeatability were not supplied. |
| MI-003 | Hole-spacing convention | REPORTED | Center-to-center unless otherwise stated | Applies to distances between hole or slot centers; it does not redefine reported hole diameters. |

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
| PR-014 | Shoe physical-dimension scan cross-check | REFERENCE_ONLY | 11.76893-12.09580 in/raw unit | 2.78% candidate spread; 1/16 in ruler resolution; endpoint uncertainty additional | Reported 2 in hole spacing, 4.625 in length, and 2.750 in width; `analysis/check_shoe_measurements.py` | No consensus scale selected. |
| PR-015 | Base-plate planar physical-dimension scan cross-check | REFERENCE_ONLY | 37.56538-39.22706 in/raw unit | 4.42% candidate spread; 1/16 in ruler resolution; endpoint uncertainty additional | Reported envelope and four outer-hole spans; `analysis/check_base_plate_measurements.py` | Four hole-span candidates alone are 38.63780-39.22706 in/raw and bracket the traced fit of 39.01265 in/raw. |
| PR-016 | Base-plate thickness scan cross-check | REFERENCE_ONLY | 34.04650 in/raw unit from 0.250 in thickness | 1/16 in ruler resolution; desk-plane/top-face and endpoint uncertainties additional | Robust horizontal scan-face height; `analysis/check_base_plate_measurements.py` | Does not agree with the planar candidates; treat scan thickness as vertically distorted. |
| PR-017 | Tabernacle physical-dimension scan cross-check | REFERENCE_ONLY | 37.08338-41.51250 in/raw unit | 11.94% all-feature spread; 1/16 in ruler resolution; feature applicability uncertainty remains | Reported envelope, side height, plate thickness, shared 2 in hole spacing, and slot geometry; `analysis/check_tabernacle_measurements.py` | Slot-length candidates are 39.73393 / 39.26301 and slot-center-height candidates are 38.01422 / 39.20060 in/raw. |

## Coordinate datum measurements

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| CS-001 | Fore/aft orientation of shoe opening | REPORTED | Open side is back; closed side is front | Terminology confirmation pending | User statement and scan appearance | Provisionally maps OBJ -Z to aft and OBJ +Z to forward. Confirm that `front` means bow; starboard/X sign remains unassigned. |
| CS-002 | Shoe mounting plane definition | REQUIRED | | | Surface inspection | Identify the intact datum surface used for `Z = 0`. |
| CS-003 | Shoe-hole midpoint to tabernacle/deck pattern | REQUIRED | | | CMM/height gauge preferred | X/Y offsets, including signs. |

## Mast shoe - cast part

The OBJ is a scene mesh containing the cast shoe and the green paper used during
capture. It is not a pre-segmented shoe mesh. The shoe must be isolated from the
paper before any surface fitting. The scan remains a geometric reference only
until its units, uniform scale, and surface fidelity are verified against
physical dimensions.

The mast extrusion slides downward over the shoe's raised exterior. The shoe is
therefore the male locating form. Its recessed interior is a casting cavity, not
the mast-engagement pocket. Fit-critical measurements apply to the shoe exterior
and the mast extrusion interior.

### User-reported shoe measurements - 2026-07-18

The following values preserve the user's fractional-inch statements. They were
measured with a ruler having 1/16 in graduations. Reading uncertainty and
endpoint repeatability were not supplied. The phrase `estruded wall` is
retained verbatim pending feature clarification.

| Report ID | User description | Status | Reported value | Decimal equivalent | Interpretation status |
|---|---|---:|---:|---:|---|
| UR-SH-001 | Between holes on shoe | REPORTED | 2 in | 2.0000 in | Confirmed center-to-center by MI-003. |
| UR-SH-002 | Hole size | REPORTED | 5/16 in | 0.3125 in | Confirm that this applies to both mounting holes and whether it is measured diameter or nominal fastener size. |
| UR-SH-003 | Length | REPORTED | 4 5/8 in | 4.6250 in | Treated as maximum footprint for scan cross-check. |
| UR-SH-004 | Width | REPORTED | 2 3/4 in | 2.7500 in | Treated as maximum footprint for scan cross-check. |
| UR-SH-005 | Plate at back, open side | REPORTED | 3/16 in | 0.1875 in | Likely a local base thickness, but feature and measurement points require confirmation. |
| UR-SH-006 | Plate at front, closed side | REPORTED | 5/16 in | 0.3125 in | Likely a local base thickness, but feature and measurement points require confirmation. |
| UR-SH-007 | Raised mast-engagement wall height | REPORTED | 3/4 in | 0.7500 in | User-confirmed interpretation: height of the raised shoe wall above the adjacent base top. |
| UR-SH-008 | Mast/shoe engagement | REPORTED | Mast fits down over shoe with little extra room | Numeric clearance not supplied | Shoe exterior is the male locating surface; mast extrusion interior is the mating surface. Separate heel fitting and retention method remain to be confirmed. |

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| SH-001 | Mounting-hole center spacing | REPORTED | 2.0000 in; trace refs: 2.02689 / 2.03158 in | 1/16 in ruler resolution; reading uncertainty not supplied | Ruler; confirmed center-to-center; scan cross-check | The reported value is 0.02689 / 0.03158 in below the two trace results. |
| SH-002 | Forward mounting-hole diameter | REQUIRED | Common reported hole size: 0.3125 in | | Pin gauges/caliper | Confirm UR-SH-002 applies to this hole and record ovality if corroded. |
| SH-003 | Aft mounting-hole diameter | REQUIRED | Common reported hole size: 0.3125 in | | Pin gauges/caliper | Confirm UR-SH-002 applies to this hole and record ovality if corroded. |
| SH-004 | Overall base length along Y | REPORTED | 4.6250 in | 1/16 in ruler resolution; reading uncertainty not supplied | Ruler; maximum interpretation pending | Confirm maximum endpoints. |
| SH-005 | Overall base width along X | REPORTED | 2.7500 in | 1/16 in ruler resolution; reading uncertainty not supplied | Ruler; maximum interpretation pending | Confirm maximum endpoints. |
| SH-006 | Overall height from mounting plane | REQUIRED | | | Height gauge | Maximum Z. |
| SH-007 | Base thickness at each hole | REQUIRED | Aft/open plate ref: 0.1875 in; forward/closed plate ref: 0.3125 in | Feature interpretation pending | Ruler | Confirm these are base thicknesses at the two hole axes; verify with a depth micrometer. |
| SH-008 | Mast-engagement exterior width at defined stations | REQUIRED | | | Outside caliper/CMM | Measure near bottom, mid-height, and near top of raised shoe walls; record exact height above adjacent base top. |
| SH-009 | Mast-engagement exterior length at defined stations | REQUIRED | | | Outside caliper/CMM | At the same stations as SH-008; include the forward closed end and aft wall endpoints. |
| SH-010 | Raised engagement-wall thickness at port/starboard/forward arcs | REQUIRED | | | Ultrasonic or caliper where accessible | Needed for the casting solid; the exterior, rather than cavity, controls mast fit. |
| SH-011 | Aft opening/gap width and endpoint positions | REQUIRED | | | Caliper/CMM | X/Y relative to hole midpoint; check clearance to mast extrusion features. |
| SH-012 | Draft/taper and major casting radii | REQUIRED | | | CMM/scan cross-sections | Needed for parametric casting surfaces. |
| SH-013 | OBJ scale check dimensions | REFERENCE_ONLY | Three reported checks received; implied scales 11.76893-12.09580 in/raw unit | 2.78% candidate-scale spread; 1/16 in ruler resolution | `analysis/check_shoe_measurements.py` | No uniform scale selected. Resolve endpoints and local scan fidelity. |
| SH-014 | Shoe/background segmentation review | VERIFIED | Shoe isolated | N/A | `analysis/inspect_shoe_scan.py`; plan and oblique QA renders | Paper geometry excluded. Derivative is an open surface at the fitted paper plane. |
| SH-015 | Raised mast-engagement wall height | REPORTED | 0.7500 in | 1/16 in ruler resolution; local base-top datum and reading uncertainty remain | Ruler + user clarification | Measure at forward, port, and starboard locations with caliper/height gauge to check casting variation. |

## Tabernacle - fabricated welded assembly

Model as three structural plates: one bottom plate and two vertical side plates.
Cosmetic weld beads are excluded from Revision A. `IMG_4198.JPEG` preserves a
side-plate tracing, but the photographed ruler supplies scale in only one axis.
That photograph cannot by itself become a fabrication profile. PR-008 through
PR-013 use the shared mounting holes to transfer the two graph-paper scales to
the 3D scan, providing reference dimensions that still require direct checks.

### User-reported tabernacle measurements - 2026-07-18

These values preserve the user's fractional-inch statements. They were measured
with a ruler having 1/16 in graduations. Reading uncertainty, endpoint
repeatability, boat-axis orientation, and some feature definitions were not
supplied. The slot length and lower-end height were corrected by the user after
their initial reports; derived vertical values retain the reported 1/4 in bottom
plate thickness as an explicit dependency.

| Report ID | User description | Status | Reported value | Decimal equivalent | Interpretation status |
|---|---|---:|---:|---:|---|
| UR-TB-001 | Length | REPORTED | 5 1/2 in | 5.5000 in | Treated as maximum long base-plate envelope for scan cross-check; confirm endpoints and boat axis. |
| UR-TB-002 | Width | REPORTED | 4 1/8 in | 4.1250 in | Treated as maximum short base-plate envelope for scan cross-check; confirm endpoints and boat axis. |
| UR-TB-003 | Height of sides, not including thickness of plate | REPORTED | 8 1/8 in | 8.1250 in | Treated as vertical height above the top of the bottom plate. |
| UR-TB-004 | Plates thickness | REPORTED | 1/4 in | 0.2500 in | Provisionally applied to the bottom and both side plates; confirm applicability. |
| UR-TB-005 | Distance of side slots from front, on center | REPORTED | 2 3/8 in | 2.3750 in | Interpreted only as a longitudinal centerline offset from the front edge; front orientation remains to be assigned to the scan. |
| UR-TB-006 | Side-slot overall length | REPORTED | 3 3/4 in | 3.7500 in | User-confirmed correction superseding the initial 4 3/4 in statement. Applied to both side slots pending any side-specific difference. |
| UR-TB-007 | Lower end of slot above top of base | REPORTED | 3 3/8 in | 3.3750 in | User-confirmed correction superseding the initial 4 3/8 in statement. With UR-TB-006, center is 5.2500 in and upper end is 7.1250 in above the base top. |

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| TB-001 | Bottom plate overall X width | REPORTED | 4.1250 in; PR-009 raw refs: 5.69900 / 4.41044 in | 1/16 in ruler resolution; endpoints and axis assignment unresolved | Ruler | Assign boat axes and exclude weld protrusion. |
| TB-002 | Bottom plate overall Y length | REPORTED | 5.5000 in; PR-009 raw refs: 5.69900 / 4.41044 in | 1/16 in ruler resolution; endpoints and axis assignment unresolved | Ruler | Assign boat axes and exclude weld protrusion. |
| TB-003 | Bottom plate thickness | REPORTED | 0.2500 in; PR-010 ref: 0.27137 in | 1/16 in ruler resolution; applicability unresolved | Ruler | Confirm `plates thickness` includes bottom plate; verify with micrometer away from corrosion/weld. |
| TB-004 | Side plate thickness, port | REPORTED | 0.2500 in; PR-011 refs: 0.25132 / 0.24242 in | 1/16 in ruler resolution; side assignment unresolved | Ruler | Confirm applicability and assign port/starboard. |
| TB-005 | Side plate thickness, starboard | REPORTED | 0.2500 in; PR-011 refs: 0.25132 / 0.24242 in | 1/16 in ruler resolution; side assignment unresolved | Ruler | Confirm applicability and assign port/starboard. |
| TB-006 | Clear inside width between side plates | REQUIRED | PR-012 ref: 3.66661 in | | Inside caliper | Measure at bottom, mid, and top. |
| TB-007 | Port side plate height/profile | REPORTED | 8.1250 in height ref; PR-010 scan ref: 8.33742 in | Profile and side assignment still required | User statement + scan | Reported height excludes bottom plate thickness. Include top corner radii and assign side. |
| TB-008 | Starboard side plate height/profile | REPORTED | 8.1250 in height ref; PR-010 scan ref: 8.33742 in | Profile and side assignment still required | User statement + scan | Reported height excludes bottom plate thickness. Include top corner radii and assign side. |
| TB-009 | Side plate Y length and placement | REQUIRED | | | Caliper/CMM | Relative to shoe-hole midpoint. |
| TB-010 | Slot width, port/starboard | REQUIRED | PR-013 unassigned refs: 0.41009 / 0.46705 in | | Pin gauges/caliper | Report separately and assign side. |
| TB-011 | Slot overall length, port/starboard | REPORTED | Common reported length: 3.7500 in; PR-013 unassigned scan refs: 3.79906 / 3.84463 in | 1/16 in ruler resolution; side-specific variation unresolved | Ruler + scan | Confirm whether the common value applies identically to both sides and assign port/starboard. |
| TB-012 | Slot center X/Y/Z, port/starboard | REPORTED | 2.3750 in from front; 5.2500 in above base top; provisionally 5.5000 in above mounting plane | Base-thickness dependency, origin conversion, and side assignment remain | Ruler + derived geometry + scan | Vertical center uses 3.3750 in lower end + half of 3.7500 in slot; mounting-plane value adds reported 0.2500 in base thickness. |
| TB-013 | Shoe mounting-hole spacing and diameters | REQUIRED | Spacing refs: 2.02689 / 2.03158 in | | Caliper/pin gauges | Include X/Y location and diameters. |
| TB-014 | Plate perpendicularity/parallelism | REQUIRED | | | Square/CMM | As-built condition. |
| TB-015 | Side-plate tracing two-axis calibration | REQUIRED | | | Flatbed scan at stated DPI, or retrace on 5-square/in graph paper | Include the full outer profile and slot; keep the paper flat. |
| TB-016 | Tabernacle/desk scene segmentation review | VERIFIED | Tabernacle isolated | N/A | `analysis/inspect_tabernacle_scan.py`; plan and oblique QA renders | Desk geometry excluded. Derivative is an open surface at the fitted desk plane. |
| TB-017 | Tabernacle graph-trace scale transfer | REFERENCE_ONLY | PR-008 through PR-013 | See individual references | `analysis/infer_tabernacle_dimensions.py` | Reproducible and QA-reviewed; direct checks still block CAD release. |
| TB-018 | Tabernacle physical-dimension scale check | REFERENCE_ONLY | 37.08338-41.51250 in/raw unit | 11.94% all-feature spread; 1/16 in ruler resolution | `analysis/check_tabernacle_measurements.py` | No consensus scale selected. Slot center-height candidates are 38.01422 / 39.20060 in/raw. |

## Deck mounting plate

### User-reported base-plate measurements - 2026-07-18

These values preserve the user's fractional-inch statements. They were measured
with a ruler having 1/16 in graduations. Reading uncertainty, endpoint
repeatability, and boat-axis orientation were not supplied.

| Report ID | User description | Status | Reported value | Decimal equivalent | Interpretation status |
|---|---|---:|---:|---:|---|
| UR-DM-001 | Length | REPORTED | 6 1/8 in | 6.1250 in | Treated as maximum long envelope for scan cross-check; confirm endpoints and boat axis. |
| UR-DM-002 | Width | REPORTED | 5 1/8 in | 5.1250 in | Treated as maximum short envelope for scan cross-check; confirm endpoints and boat axis. |
| UR-DM-003 | Thickness | REPORTED | 1/4 in | 0.2500 in | Treated as plate thickness; confirm measurement locations and verify with a micrometer. |
| UR-DM-004 | Corner holes, lengthwise | REPORTED | 5 in | 5.0000 in | Confirmed center-to-center by MI-003; applied to both long sides pending side-specific readings. |
| UR-DM-005 | Corner holes, widthwise | REPORTED | 4 in | 4.0000 in | Confirmed center-to-center by MI-003; applied to both ends pending end-specific readings. |

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| DM-001 | Overall X width | REPORTED | 5.1250 in | 1/16 in ruler resolution; reading uncertainty unresolved | Ruler | Confirm X assignment and maximum endpoints. |
| DM-002 | Overall Y length | REPORTED | 6.1250 in | 1/16 in ruler resolution; reading uncertainty unresolved | Ruler | Confirm Y assignment and maximum endpoints. |
| DM-003 | Thickness | REPORTED | 0.2500 in | 1/16 in ruler resolution; reading uncertainty unresolved | Ruler | Confirm with micrometer at multiple locations. |
| DM-004 | Corner radii or corner profile | REQUIRED | | | Radius gauges/scan | All corners. |
| DM-005 | Four deck-hole diameters | REQUIRED | | | Pin gauges/caliper | Report each if worn. |
| DM-006 | Four deck-hole center coordinates | REQUIRED | | | CMM or edge distances | X/Y about project origin. |
| DM-007 | Two shoe-hole diameters | REQUIRED | | | Pin gauges/caliper | If present in this plate. |
| DM-008 | Two shoe-hole center coordinates | REQUIRED | | | CMM or edge distances | X/Y about project origin. |
| DM-009 | Countersink/counterbore details | REQUIRED | | | Depth/angle gauges | Both faces; `N/A` if none. |
| DM-010 | Plate/wood scene segmentation review | VERIFIED | Plate isolated | N/A | `analysis/inspect_base_plate_scan.py`; plan and oblique QA renders | Desk geometry excluded. Derivative is an open surface at the fitted desk plane. |
| DM-011 | Outer-hole lengthwise pair spacing | REPORTED | 5.0000 in | 1/16 in ruler resolution; side-to-side variation unresolved | Ruler; confirmed center-to-center | Obtain each long-side reading separately for release. |
| DM-012 | Outer-hole widthwise pair spacing | REPORTED | 4.0000 in | 1/16 in ruler resolution; end-to-end variation unresolved | Ruler; confirmed center-to-center | Obtain each end reading separately for release. |
| DM-013 | OBJ physical-dimension scale check | REFERENCE_ONLY | Planar candidates 37.56538-39.22706 in/raw; thickness candidate 34.04650 in/raw | 4.42% planar / 15.22% all-feature spread; 1/16 in ruler resolution | `analysis/check_base_plate_measurements.py` | No uniform scale selected. Four hole-span candidates cluster at 38.63780-39.22706 in/raw. |

## Mast lower end / retained heel interface

The user reports that the mast extrusion fits tightly down over the cast shoe
and has accepted that functional description as sufficient while the mast is
unavailable. Revision A must retain the original shoe exterior unchanged and
must not rely on unobserved mast-interior geometry. Detailed heel geometry is
deferred and becomes required if a later revision modifies or replaces the
shoe-to-mast fit.

| ID | Parameter | Status | Value | Uncertainty | Method / source | Notes |
|---|---|---:|---:|---:|---|---|
| MH-001 | Heel configuration and labeled photos | DEFERRED | Mast extrusion fits tightly over original shoe; lower end not visible | Detail unavailable | User scope decision | No mast-interior geometry may be assumed. Reopen if the original shoe fit is changed. |
| MH-002 | Mast extrusion inside section at heel | DEFERRED | | | Inside caliper + section tracing/scan | Required only if a design feature references or changes the mast interior. |
| MH-003 | Mast lower-end cut and shoe engagement depth | DEFERRED | Existing engagement retained | | Caliper/depth gauge | Required if axial seating or engagement depth is changed. |
| MH-004 | Mast-to-shoe retention or attachment geometry | DEFERRED | Existing arrangement retained, unobserved | | Inspection + caliper | Do not add, remove, or depend on retention features without reopening this survey. |
| MH-005 | Mast-inside to shoe-exterior contact and clearance | DEFERRED | Tight fit reported; numeric clearance unavailable | | Feeler gauge/transfer medium/CMM | Original shoe exterior is the controlling retained envelope for Revision A. |

## Revision A hinge design parameters

These are selected or derived design values, not new measurements. The complete
machine-readable register is `fabrication/REV_A_parameters.json`, and each
native hinge document contains the same values in its `Parameters` Spreadsheet.
Values marked `DESIGN` or `HOLD` must not be used to overwrite `REQUIRED`
measurement entries above.

| ID | Parameter | Status | Revision A value | Basis / disposition |
|---|---|---:|---:|---|
| HA-001 | Lower plate envelope | REPORTED BASIS | 5.125 x 6.125 x 0.250 in | Retains the reported original base-plate envelope and thickness. |
| HA-002 | Upper hinge leaf envelope | DESIGN | 5.125 x 6.125 x 0.250 in | Matches the lower hinge plate. The retained 4.125 x 5.500 in tabernacle is centered separately on this larger leaf. |
| HA-003 | Deck through-hole diameter | DESIGN | 0.344 in | Provisional clearance for a 5/16 in fastener; verify DM-005. |
| HA-004 | Deck counterbore | DESIGN | 0.625 dia x 0.125 deep | Keeps fastener heads below the positive-stop bearing interface. |
| HA-005 | Hinge axis | DESIGN | X 0.000, Y -3.5625, Z 0.000 in | Aft of the matching 6.125 in leaves and centered through the integral lower support upfold; not rig-optimized. |
| HA-006 | Alternating knuckles | DESIGN | 5 across 4.750 in; 0.020 in gaps | Three lower and two upper knuckles. |
| HA-007 | Hinge barrel / bushing bore | DESIGN | 1.000 OD / 0.750 bore in | Line-bore after welding. |
| HA-008 | Removable hinge pin | DESIGN | 0.625 dia x 5.500 in | Alignment and raising rotation; not primary sailing compression. |
| HA-009 | Forward locking pin | DESIGN | 0.500 dia x 2.250 in | Closed-state retention; not primary sailing compression. |
| HA-010 | Vertical locating dowels | DESIGN | Four, 0.250 dia in | Clocked 90 deg from seed (X 1.550, Y 1.650): (1.550, 1.650), (-1.650, 1.550), (-1.550, -1.650), (1.650, -1.550) in. |
| HA-011 | Formed A-frame attachment flanges | DESIGN | Two integral 1.750 straight x 4.500 x 0.250 in flanges, bent upward 45 deg on 0.375 inside radius; 0.375 free-corner radius | Three 1.000 dia carabiner-friendly holes per side at 1.250 in pitch and 0.875 in past the straight-flange tangent. This leaves 0.250 in material between holes, 0.500 in at each fore/aft end, and 0.375 in at both across-flange edges. Flat pattern uses K 0.40 and 0.373 bend allowance; tooling remains a shop-verification item. |
| HA-012 | Tabernacle slot width | HOLD | 0.438 in | Midpoint packaging value from scan references; verify TB-010. |
| HA-013 | Tabernacle slot length / lower height | REPORTED BASIS | 3.750 / 3.375 in | Preserves corrected physical statements separately. |
| HA-014 | Material system | HOLD | Not released | Geometry notes contain provisional candidates only. |
| HA-015 | Release state | ENGINEERING HOLD | Do not fabricate | Requires rig, load, material, and interface validation. |
| HA-016 | Tabernacle side-wall top corners | REFERENCE | 0.250 in radius | Reference-only visual approximation on the modeled existing walls; no alteration of the retained tabernacle is specified. |
| HA-017 | Assembly shoe representation | REFERENCE | Registered 123,980-facet segmented scan | Uniformly scaled from reported 2.000 in hole spacing, centered at hole midpoint, open side aft, paper plane at Z = 0. Not a fabrication solid. |
| HA-018 | Retained tabernacle and stack | REPORTED BASIS / HOLD | Existing 4.125 x 5.500 x 0.250 in bottom plate retained; total deck-to-shoe stack 0.750 in | Complete existing tabernacle mounts above the separate hinge leaf. The added 0.250 in stack and its standing-rig effect require validation before release. |
| HA-019 | Integral lower hinge support | DESIGN | Full-width aft tab folded upward 90 deg on 0.375 inside radius; 0.625 in straight height; 0.746 in bend allowance at K 0.40 | Backs all three lower knuckles. Two 1.040 dia post-form clearance windows admit the upper knuckles. Tooling, local stresses, weld sequence, and final window machining remain on engineering hold. |
| HA-020 | Hinge-to-tabernacle isolation | DESIGN / VALIDATED GEOMETRY | 0.0625 in minimum plan clearance from upper knuckle webs to retained tabernacle base; zero modeled common volume | The hinge knuckles and webs terminate on the 5.125 x 6.125 upper leaf, not in the existing tabernacle solid. |

## Rig geometry - deferred until Phase 2

The detailed rig survey will be added after Phase 1 acceptance. Required items
will include mast extrusion reference axis, masthead and stay tang coordinates,
chainplate coordinates, forestay and backstay deck attachment coordinates,
sailing rake, stay pin-to-pin lengths, and adjustment ranges.
