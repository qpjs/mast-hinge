# Design Log

## Decision 001 - Establish a boat-fixed common coordinate system

**Decision:** Use the midpoint of the two shoe mounting-hole axes at the shoe
mounting plane as the origin. X is port/starboard, Y is fore/aft, and Z is up.

**Reason:** The shoe-hole pattern is shared by the original mast-step hardware
and remains physically accessible for inspection. A common datum prevents
assembly offsets from being hidden in individual part files.

**Alternatives considered:** Part-local origins; a corner of the deck mounting
plate; mast-section centroid.

**Status:** Accepted, pending confirmation of positive fore/aft orientation in a
labeled photograph.

## Decision 002 - Reject provisional concept dimensions as Phase 1 inputs

**Decision:** Treat every dimension in `tempest_mast_hinge_v0_1.FCMacro` and its
preview STL as `REFERENCE_ONLY`.

**Reason:** The macro labels most dimensions provisional and includes replacement
hinge geometry before the existing hardware and rig geometry are validated.

**Alternatives considered:** Seed parametric models with the concept values and
replace them later.

**Status:** Accepted.

## Decision 003 - Model the original tabernacle as a fabricated assembly

**Decision:** Represent the bottom plate and two vertical side plates as distinct
parametric components in `Tabernacle.FCStd`; omit cosmetic weld beads in Revision
A.

**Reason:** This preserves the actual load path and fabrication method and permits
plate thickness, placement, and flat patterns to be inspected independently.

**Alternatives considered:** One U-shaped extrusion; one fused feature without
component identity.

**Status:** Accepted.

## Decision 004 - Gate shoe CAD on scan-scale verification

**Decision:** Preserve the mast-shoe OBJ as source evidence, but do not fit or
release a parametric solid until the mesh is checked against at least three
physical dimensions, including the two-hole center spacing and two independent
overall dimensions.

**Reason:** OBJ files do not declare engineering units, and photogrammetry can
contain global scale error or nonuniform distortion. A visually accurate mesh is
not sufficient for a fabrication datum.

**Alternatives considered:** Assume millimeters; scale from graph paper visible in
photographs; scale from the earlier concept macro.

**Status:** Accepted.

## Decision 005 - Defer all hinge geometry and material selection

**Decision:** Do not create `UpperHinge.FCStd`, `LowerHinge.FCStd`, or replacement
hinge features until Phase 1 is accepted and the Phase 2 optimizer exists.

**Reason:** Pivot location, bearing interfaces, loads, and galvanic compatibility
cannot be resolved before the baseline geometry and load paths are known.

**Alternatives considered:** Carry forward the earlier concept hinge as a
placeholder.

**Status:** Accepted.

## Decision 006 - Treat the mast-shoe OBJ as a scene mesh

**Decision:** Preserve the complete OBJ scene as raw evidence. Create any shoe-only
mesh as a documented derivative, using the diffuse texture and geometric
continuity to separate the casting from the green capture paper.

**Reason:** The OBJ includes the background paper. Using its full bounding box or
converting the whole mesh to a solid would introduce non-part geometry and false
datums.

**Alternatives considered:** Treat all OBJ faces as the shoe; crop only by a
rectangular bounding box; delete the paper from the raw source file.

**Status:** Accepted.

## Decision 007 - Segment the shoe by a paper-plane superlevel component

**Decision:** Classify green-textured faces, robustly fit the local paper plane,
and retain the connected surface containing the maximum positive plane residual
above a named clearance. Preserve UV coordinates and render both plan and
oblique QA views.

**Reason:** The shoe and paper are part of one connected scan, so connected-body
separation alone fails. Texture classification locates the paper, while a seeded
height component prevents unrelated raised scene geometry from entering the
shoe derivative.

**Alternatives considered:** Whole-scene bounding box; topology-only component
split; color-only deletion; manual destructive trimming of the raw OBJ.

**Status:** Accepted for reference-surface extraction. The result remains
unscaled, open, and prohibited as direct fabrication geometry.

## Decision 008 - Calibrate graph-paper references at five squares per inch

**Decision:** Use a nominal pitch of `0.200 in = 5.08 mm` per small square for the
supplied graph-paper images. Rectify the photographed paper plane before taking
measurements and report line-selection and fit uncertainty.

**Reason:** The user identified the paper scale. Rectification is required because
pixel spacing varies with perspective, and dimensions of raised objects still
suffer parallax even when the background grid is calibrated.

**Alternatives considered:** Ignore the grid; count pixels without rectification;
use the photographed ruler as the only scale.

**Status:** Accepted and implemented for `IMG_4199.JPEG` and `IMG_4200.JPEG`.
The QA overlays were visually reviewed. Direct measurements remain required for
thickness, height, and other out-of-plane features.

## Decision 009 - Segment the base plate from the wooden desk

**Decision:** Classify wood-textured, near-horizontal faces, robustly fit the desk
plane, and retain the raised connected component containing the maximum positive
desk-plane offset. Exclude the synthetic closure cap from QA rendering.

**Reason:** The plate and desk are one connected reconstruction. Texture separates
the reddish wood from the painted/rusted plate, while the plane-offset component
preserves the plate face, edge, and six holes without admitting desk geometry.

**Alternatives considered:** Whole-scene conversion; color-only deletion;
manual destructive trimming; use of the synthetic cap as a physical surface.

**Status:** Accepted for reference-surface extraction. The result remains
unscaled, open, and prohibited as direct fabrication geometry.

## Decision 010 - Register scan plans by corresponding through holes

**Decision:** Fit a uniform two-dimensional similarity transform between each
segmented OBJ plan projection and its calibrated pencil tracing. Use the two
shoe mounting holes for the shoe. Use only the four outer holes for the base
plate scale fit, while retaining the two small central holes as independent
residual checks.

**Reason:** Hole centers provide explicit correspondence without assuming OBJ
units or nominal inch dimensions. Excluding the base plate's small central holes
from the fit exposes, rather than conceals, their local disagreement with the
tracing.

**Alternatives considered:** Scale from the OBJ bounding box; fit all six base
plate holes; assume meters; force the results to nominal fractional-inch values.

**Status:** Accepted for reference-only scale assessment. The shoe outline and
base-plate perimeter visually agree with the registered scan projections. The
base-plate central-hole residual reaches 0.15134 in and remains unresolved. Direct
physical hole spacing and overall dimensions are still required.

## Decision 011 - Reject single-axis calibration of the side-plate tracing

**Decision:** Preserve `IMG_4198.JPEG` as profile evidence, but do not derive the
tabernacle side-plate outline or slot coordinates from it.

**Reason:** Its ruler constrains only one image direction. Camera perspective can
independently distort the perpendicular direction, so a one-axis pixel scale
cannot produce a dimensionally accurate two-dimensional profile.

**Alternatives considered:** Assume square camera pixels with no perspective;
assume standard paper size; infer the missing scale from the part photographs.

**Status:** Accepted. Supply a flatbed scan at a stated DPI or a new tracing on
the identified 5-square-per-inch graph paper, plus direct thickness and slot
width measurements.

## Decision 012 - Use decimal inches as the primary project unit

**Decision:** Record measurements, named CAD parameters, drawings, and shop
communication primarily in decimal inches. Retain exact millimeter equivalents
in analysis reports and enter explicit unit-bearing values in FreeCAD.

**Reason:** The source graph paper, rulers, boat hardware, and likely shop
inspection workflow are imperial. Explicit dual-unit machine reports preserve
reproducibility with FreeCAD's millimeter-based geometric kernel.

**Alternatives considered:** Millimeters only; fractional inches only; silently
round calculated evidence to common nominal fractions.

**Status:** Accepted. Use `1 in = 25.4 mm` exactly. Do not reinterpret measured or
trace-derived values as nominal fractional-inch dimensions without physical
verification.

## Decision 013 - Segment the tabernacle from the wooden desk

**Decision:** Preserve the complete OBJ scene as raw evidence. Fit the
texture-classified wooden desk plane and retain the raised connected component
containing the highest tabernacle surface. Preserve the bottom plate and two
vertical plates as one scan reference while retaining their fabricated-part
identity for future parametric CAD.

**Reason:** The tabernacle and desk are reconstructed as one scene mesh. A
height-gated connected component removes the desk without replacing the actual
welded assembly with an idealized U extrusion.

**Alternatives considered:** Convert the complete scene; manually crop the OBJ;
separate the three plates before scale verification; assume the OBJ uses meters.

**Status:** Accepted for reference-surface extraction. Plan and oblique QA retain
the bottom plate, both vertical plates, both slots, and the two mounting holes.
The result remains unscaled, open, and prohibited as direct fabrication geometry.

## Decision 014 - Transfer graph-paper scale through the shared hole pattern

**Decision:** Infer the tabernacle scan's uniform scale from its two mounting
holes and both independently calibrated graph-paper tracings of the same
two-hole pattern. Record the arithmetic mean and the full range of the two
candidate scales. Use that scale to extract reference-only envelopes, face
spacing, thickness, height, and slot observations from the segmented mesh.

**Reason:** A known corresponding feature transfers planar scale to the complete
3D reconstruction without assuming OBJ units or rounding to a nominal hardware
dimension. The two independent trace values also provide a useful consistency
check: their inferred scale candidates differ by 0.23%.

**Alternatives considered:** Leave the scan wholly unscaled; assume OBJ units;
scale from an overall bounding box; choose one tracing and discard the other;
round scan values to likely fractional-inch stock sizes.

**Status:** Accepted for reverse-engineering reference only. The reported scale
range does not include pencil fidelity, graph calibration, local reconstruction,
surface damage, or desk-plane fitting error. Direct inspection remains required
before any value becomes a named CAD or released fabrication dimension.

## Decision 015 - Preserve reported shoe fractions and test scale independently

**Decision:** Record the 2026-07-18 shoe measurements exactly as reported in
fractional inches. Cross-check the clear hole-spacing, length, and width values
against their separate raw-scan features and report three implied scales. Do not
select or average a uniform scale while the measurement method, uncertainty,
and feature endpoints remain unspecified.

**Reason:** Independent scale checks reveal local scan distortion or ambiguous
physical endpoints. Preserving the source fractions prevents false precision,
while separate decimal equivalents support reproducible analysis.

**Alternatives considered:** Force the scan to the 2 in hole spacing; fit one
least-squares scale to all three values; assume common fractional dimensions are
exact; interpret `estruded wall` without clarification.

**Status:** Accepted for measurement intake and reference comparison. The shoe
CAD remains blocked. Clarify the measuring instrument and uncertainty, confirm
hole-size applicability and plate-thickness locations, and define the 3/4 in
wall feature before promoting the affected values to `MEASURED`.

## Decision 016 - Cross-check each reported base-plate feature independently

**Decision:** Preserve the reported 6 1/8 x 5 1/8 x 1/4 in base-plate dimensions
and 5 x 4 in corner-hole pattern as fractional-inch source observations. Compare
the two long hole pairs and two short hole pairs separately against the scan.
Treat the hole spacings as center-to-center only for this provisional comparison
and do not infer symmetry or center coordinates.

**Reason:** Independent side and end checks expose scan distortion and as-built
asymmetry. Overall dimensions, hole-pair distances, and thickness constrain
different parts and directions of the reconstruction.

**Alternatives considered:** Assume a perfectly centered 5 x 4 in rectangular
pattern; assign coordinates at +/-2.5 and +/-2 in; force the trace registration
to the reported overall envelope; treat the desk-to-surface scan height as an
exact thickness.

**Status:** Accepted for measurement intake and reference comparison. Direct
hole coordinates, hole diameters, measurement method, uncertainty, and axis
orientation remain required before deck-plate CAD release.

## Decision 017 - Record the shoe fore/aft mapping provisionally

**Decision:** Use the user's `front (closed side)` and `back (open side)`
description as a provisional longitudinal orientation. In the segmented shoe
scan, the opening is at negative OBJ Z, so the provisional mapping is OBJ +Z to
project forward/+Y and OBJ -Z to project aft/-Y. Leave the project X sign
unassigned.

**Reason:** The open and closed ends are unambiguous in the scan, allowing the
verbal orientation to be transferred without using shape symmetry. Port versus
starboard is not present in the supplied statement.

**Alternatives considered:** Leave fore/aft wholly unassigned; assume the image
top is forward without the user's description; also assign port/starboard from
the camera view.

**Status:** Provisional. Confirm that `front` means bow/forward and identify
starboard before fixing the scan-to-project coordinate transform in CAD.

## Decision 018 - Do not combine ambiguous tabernacle slot observations

**Decision:** Record the reported 2 3/8 in front-edge center offset, 4 3/4 in
`height of side slots`, and 4 3/8 in `lower part ... from top of base` as three
separate observations. Exclude their vertical values from scale fitting and CAD
parameters until their meanings are clarified.

**Reason:** If 4 3/4 in is interpreted as overall slot length and 4 3/8 in as
lower-edge height, the upper edge is 9 1/8 in above the base top, exceeding the
reported 8 1/8 in side height. At least one interpretation would therefore be
wrong.

**Alternatives considered:** Treat 4 3/4 in as slot length; treat it as slot
center height; silently replace it with the scan-inferred slot length; infer a
slot width from the difference between the two vertical statements.

**Status:** Awaiting clarification. The envelope, plate thickness, and side
height remain usable as reported scale checks; slot CAD remains blocked.

## Decision 019 - Correct and independently check the tabernacle slot length

**Decision:** Supersede the initial 4 3/4 in slot statement with the user's
confirmed 3 3/4 in overall slot length. Apply it as a common reported value to
both scan slots for independent scale checks. Do not yet combine it with the
4 3/8 in vertical-position statement.

**Reason:** The user explicitly identified the corrected feature and value. The
two reconstructed slot lengths imply `39.73393` and `39.26301 in/raw unit`,
consistent with the side-height and shared-hole checks.

**Alternatives considered:** Retain both lengths as competing observations;
derive the correction without confirmation; assume the 4 3/8 in value is the
lower edge and immediately calculate center and upper coordinates.

**Status:** Slot length corrected and accepted as `REPORTED`. Confirm the
4 3/8 in endpoint and side-specific equality before fabrication release.

## Decision 020 - Apply the measurement method and center convention

**Decision:** Record a ruler with 1/16 in minimum graduations as the measurement
method. Treat all supplied distances between holes as center-to-center unless
explicitly stated otherwise. This confirms the shoe's 2 in spacing and the base
plate's 5 x 4 in corner-hole pattern.

**Reason:** The user supplied both the instrument resolution and a global hole
measurement convention. These remove method ambiguity while leaving operator,
endpoint, and repeatability uncertainty explicit.

**Alternatives considered:** Continue treating hole spans as ambiguous; assume
the patterns are centered and assign coordinates at half the pair spacing;
promote ruler measurements to shop-release values without closer inspection.

**Status:** Accepted for reported measurement intake. Precision hole diameters,
absolute coordinates, and bearing-interface dimensions still require caliper,
pin-gauge, height-gauge, or CMM measurements as listed in the register.

## Decision 021 - Correct and derive the tabernacle slot vertical geometry

**Decision:** Supersede the initial 4 3/8 in lower-position statement with the
user-confirmed 3 3/8 in height from the bottom-plate top to the lower end of the
slot. Combine it with the confirmed 3 3/4 in slot length to derive a center at
5 1/4 in, an upper end at 7 1/8 in, and 1 in clearance below the reported
8 1/8 in side-plate top.

**Reason:** The correction was supplied in direct response to the endpoint
clarification. The resulting geometry is internally consistent and its slot
center produces independent scan-scale checks of `38.01422` and
`39.20060 in/raw unit`.

**Alternatives considered:** Retain 4 3/8 in as a competing reading; interpret
3 3/8 in as center height; derive vertical coordinates without including the
reported bottom-plate thickness.

**Status:** Accepted as `REPORTED`. The center is 5 1/4 in above the base top and
provisionally 5 1/2 in above the mounting plane when the reported 1/4 in bottom
plate thickness applies. Precision verification and side assignment remain.

## Decision 022 - Treat the shoe exterior as the mast-engagement interface

**Decision:** Model the cast shoe as a male locating form over which the mast
extrusion slides. Measure and parameterize the raised shoe exterior and the mast
extrusion interior as the mating geometry. Treat the shoe recess as a casting
cavity rather than a mast pocket.

**Reason:** The user clarified the installed relationship. Interface dimensions,
clearance, seating depth, and load transfer must follow the actual male-shoe/
female-mast arrangement.

**Alternatives considered:** Continue treating the shoe recess as the mast
pocket; assume a separate mast-heel casting; derive clearance from the shoe scan
alone without surveying the mast extrusion.

**Status:** Interface direction accepted. Confirm whether the mast end contains
any separate insert, cap, or retention hardware. Exterior shoe cross-sections,
mast interior section, seating depth, and contact clearances remain required.

## Decision 023 - Interpret the 3/4 in shoe value as raised-wall height

**Decision:** Record 3/4 in as the height of the raised mast-engagement wall
above the adjacent shoe base top, not wall thickness or overall shoe height.

**Reason:** The user explicitly confirmed the feature definition after the
male-shoe/female-mast interface was established.

**Alternatives considered:** Treat 3/4 in as casting-wall thickness; treat it as
overall height from the mounting plane; infer the endpoints from the scan.

**Status:** Accepted as `REPORTED` with 1/16 in ruler resolution. Multiple local
height checks remain required because the casting base thickness and wall top
are not uniform precision datums.

## Decision 024 - Do not infer unseen mast-lower-end hardware

**Decision:** Do not assume a bare open extrusion or a separate heel fitting
from the current photographs. Require a direct photograph of the mast lower end
before defining `cad/MastHeel.FCStd` contents.

**Reason:** The stored stills show the detached shoe, deck plate, tabernacle, and
tracings, but not the mast extrusion. A photograph of the shoe establishes its
shape, not what is attached inside the mast.

**Alternatives considered:** Treat absence from the hardware layout as proof no
heel fitting exists; infer the mast interior from the shoe exterior; omit the
mast-lower-end model without documenting the evidence gap.

**Status:** Awaiting one direct view into the mast bottom and one lower exterior
side view, both labeled bow and starboard.

## Decision 025 - Defer mast-lower-end detail and retain the original fit

**Decision:** Accept the user's functional description that the unavailable mast
fits tightly over the shoe. Defer detailed mast-lower-end inspection for
Revision A. Preserve the original shoe exterior as the controlling retained
interface and prohibit new geometry from depending on an assumed mast interior.

**Reason:** The mast is not locally available, and the user has directed that
the known tight over-shoe fit is sufficient. Retaining the existing shoe/mast
interface avoids inventing inaccessible geometry while allowing the deck plate,
tabernacle, shoe, and later hinge support structure to proceed.

**Alternatives considered:** Block all Phase 1 work until the mast is available;
assume a bare extrusion; invent nominal clearance; replace or resize the shoe to
match an inferred mast section.

**Status:** Accepted for Revision A scope. `MastHeel.FCStd` may contain only a
documented interface reference derived from the verified shoe exterior, not a
fabrication-accurate mast solid. Any change to the shoe/mast fit reopens MH-001
through MH-005 as `REQUIRED`.

## Decision 026 - Authorize Revision A hinge geometry by user override

**Decision:** Begin a reviewable hinge design before completion of the original
Phase 1 and optimizer gates, following the user's explicit instruction that the
requirements may be unset. Keep the resulting package on engineering hold.

**Reason:** The user requested tangible FreeCAD geometry now. A native,
parameterized assembly permits meaningful packaging and fabrication review
while preserving a clear distinction between selected design values and
verified measurements.

**Alternatives considered:** Refuse to model until every original gate is
complete; create only a nonparametric visual concept; silently treat missing
inputs as verified.

**Status:** Accepted for Revision A engineering review. This decision does not
authorize fabrication or waive rig, structural, material, or fit validation.

## Decision 027 - Make the upper hinge plate the tabernacle bottom plate

**Decision:** Replace the original welded tabernacle bottom plate with the new
0.250 in upper hinge plate. Retain a separate 0.250 in lower deck plate.

**Reason:** The resulting 0.500 in deck-to-shoe stack equals the reported
original 0.250 in base plate plus 0.250 in tabernacle base. Stacking a hinge
plate beneath the intact tabernacle would raise the mast and alter the standing
rig geometry before the optimizer can assess it.

**Alternatives considered:** Add the hinge beneath the complete original
tabernacle; machine both plates thinner; recess the upper plate into the lower;
use the existing corroded tabernacle base as a finished hinge leaf.

**Status:** Superseded by Decision 035. Revision A now retains the complete
existing tabernacle and adds a separate mounting leaf beneath it.

## Decision 028 - Use five alternating bushed hinge knuckles

**Decision:** Use three lower and two upper knuckles across a 4.750 in span,
with 0.020 in axial gaps, 1.000 in barrel outside diameter, 0.750 in line-bored
bushing seats, and a removable 0.625 in pin.

**Reason:** Alternating load paths distribute raising loads across the available
base width. Replaceable bushings isolate the pin from welded barrels, control
clearance, and reduce stainless-on-stainless galling risk.

**Alternatives considered:** Two outboard ears with one center lug; an unbushed
pin directly in stainless; a continuous piano-hinge tube; retaining the old
tabernacle slots as the only pivot.

**Status:** Geometry accepted for Revision A. Bushing material, pin alloy,
fits, and allowable bearing loads remain on engineering hold.

## Decision 029 - Carry sailing compression through machined bearing faces

**Decision:** Make the full upper-plate lower face and lower-plate upper face the
closed positive stop and primary compression interface. Use four 0.250 in
vertical dowels for location and a separate 0.500 in forward pin for retention.

**Reason:** Direct face-to-face bearing prevents mast compression from being
reacted primarily by hinge or locking pins. Dowel and pin functions remain
alignment, rotation, and separation resistance.

**Alternatives considered:** Support the mast on the hinge pin; use the forward
pin as a compression stop; use four raised bearing buttons; rely on fastener
preload without positive bearing faces.

**Status:** Accepted for Revision A. Flatness, surface finish, bedding, dowel
fits, and clamp/uplift loads require structural and fabrication review.

## Decision 030 - Include forward locking and future A-frame interfaces

**Decision:** Add a central upper locking lug between two lower clevis ears on a
0.500 in removable pin. Add port and starboard 0.250 in lower-plate wings with
0.500 in holes for future A-frame or guy-pole clevises.

**Reason:** A distinct forward pin provides positive closed-state retention
without sharing the hinge bearing. Outboard wings reserve a symmetric,
fixture-friendly attachment interface without committing to an unverified
A-frame geometry.

**Alternatives considered:** Threaded clamps; toggle latches; locking through
the hinge pin; omitting future raising-system interfaces.

**Status:** Superseded for the wing geometry by Decision 033. The forward
locking clevis remains accepted packaging geometry.

## Decision 031 - Release Revision A only as an engineering-hold package

**Decision:** Produce native FCStd, STEP, inch-unit DXF, PDF drawings, rendered
images, and a machine-readable parameter manifest, all marked engineering hold.
Automate geometric validation from 0 through 95 degrees.

**Reason:** The package is suitable for design review but lacks verified deck
and shoe hole sizes, a rig-geometry optimum, structural design loads, and final
material approval. Explicit status prevents the model's completeness from
being mistaken for fabrication authorization.

**Alternatives considered:** Withhold all exports; label the design
fabrication-ready; export geometry without a reproducible build or validation
record.

**Status:** Accepted. Current regenerated validation results are recorded in
`analysis/results/hinge_rev_a_validation.json`.

## Decision 032 - Clock the four locating dowels around the plate

**Decision:** Replace the rectangular dowel array with four positions generated
by successive 90 degree rotations of the seed coordinate X 1.550, Y 1.650 in.

**Reason:** The clocked pattern offsets adjacent receiver locations and avoids
placing both dowels on each side at matching positive or negative coordinates.
It also creates an orientation-specific mating pattern.

**Alternatives considered:** Retain the rectangular array; use three dowels;
place four dowels on the plate centerlines; use an equal-radius square pattern.

**Status:** Accepted for Revision A packaging. Receiver fit, transfer-reaming
process, edge clearance, and bearing loads remain on engineering hold.

## Decision 033 - Form the attachment wings from the lower plate

**Decision:** Extend the lower plate blank to port and starboard and form each
integral flange upward 45 degrees. Use a 1.750 in straight flange length, 4.500
in fore/aft length, and four 0.375 in attachment holes per side on 1.000 in
pitch. Eliminate the separate vertical welded wing lugs.

**Reason:** An integral formed interface removes two structural weld joints,
spreads future A-frame attachment loads into the lower plate, and provides a
multi-position connection surface.

**Alternatives considered:** Retain the welded 90 degree lugs; bolt separate
clevis rails to the lower plate; use three holes per side; bend the flanges to
90 degrees.

**Status:** Accepted as Revision A packaging geometry. The CAD models the true
0.375 in inside-radius bend. The DXF uses K 0.40 and 0.373 in bend allowance;
shop tooling/deduction, material grain direction, attachment load cases, and
local reinforcement remain on engineering hold.

## Decision 034 - Round exposed plate corners and embed the actual shoe scan

**Decision:** Increase the formed-wing attachment holes to 0.625 in diameter,
set their pitch to 0.875 in, and round each wing's two free corners to 0.375 in.
Round the two upper corners of each tabernacle side wall to 0.250 in. Replace the
assembly's rectangular shoe envelope with the segmented shoe-only scan surface.

**Reason:** The larger openings provide a more useful future attachment
interface. Rounded exposed corners remove sharp snag and impact points. The
scan surface communicates the retained casting, recess, walls, aft opening, and
actual irregular outline that the envelope concealed.

**Alternatives considered:** Retain 0.375 in holes; use three larger holes;
round all flange-root corners; retain square tabernacle tops; create an invented
nominal shoe solid; wait for a watertight reverse-engineered casting.

**Status:** Accepted for Revision A visualization and packaging. The shoe mesh
is uniformly scaled from the reported 2.000 in mounting-hole spacing, centered
at the hole midpoint, aligned with its open side aft, and placed on the scanned
paper plane at Z = 0. It remains an open reference surface and is excluded from
STEP. Hole load cases, edge-distance approval, and final corner radii remain on
engineering hold.

## Decision 035 - Retain the complete tabernacle and enlarge attachment holes

**Decision:** Keep the original tabernacle bottom plate and both welded side
walls intact. Mount the complete existing tabernacle above a separate 0.250 in
upper hinge leaf using the shared shoe/tabernacle holes. Shift the hinge and
locking geometry down by the retained 0.250 in base thickness. Increase all
eight formed-wing attachment holes from 0.625 to 1.000 in diameter for direct
carabiner compatibility.

**Reason:** User direction requires a bolt-on hinge that does not cut apart or
re-fabricate the existing tabernacle and accepts the intended carabiners. The
separate leaf preserves the old welded assembly but increases the reported
deck-to-shoe stack from 0.500 to 0.750 in.

**Alternatives considered:** Replace the original bottom plate as in Decision
027; weld new side walls to the hinge leaf; use adapters in the 0.625 in wing
holes; reduce the upper and lower leaves to preserve the old stack height.

**Status:** Superseded by Decision 036 after user review. The four 1.000 in
holes overlapped on 0.875 in pitch, the upper leaf did not match the lower leaf,
and the upper knuckle webs overlapped the retained tabernacle footprint.

## Decision 036 - Isolate the hinge, separate the wing holes, and add an aft upfold

**Decision:** Make the upper and lower hinge leaves the same 5.125 x 6.125 x
0.250 in envelope while keeping the existing 4.125 x 5.500 x 0.250 in
tabernacle base as a smaller separate part. Shorten the upper knuckle-web
overlap so it terminates 0.0625 in before the tabernacle footprint. Use three
1.000 in holes per side wing on 1.250 in pitch. Extend the lower laser-cut blank
aft, bend it upward 90 degrees on a 0.375 in inside radius, and carry a 0.625 in
straight flange behind the hinge line. Machine two 1.040 in windows through the
formed support for the moving upper knuckles; retain support behind all three
lower knuckles.

**Reason:** The hinge barrels and webs must attach only to the dedicated hinge
leaves, not intersect the retained tabernacle. Matching leaf envelopes provide
a clear supporting margin around that part. Three holes eliminate the 0.125 in
diametral overlap of the prior four-hole pattern and leave 0.250 in material
between adjacent holes. The integral aft upfold gives the lower barrels a
formed plate load path in addition to their individual webs.

**Alternatives considered:** Keep the 4.125 x 5.500 upper leaf; notch or modify
the existing tabernacle for the hinge webs; reduce the hole diameter; keep four
holes at a larger pitch by lengthening the wings; weld a separate vertical
hinge backer instead of forming the lower blank.

**Status:** Accepted for Revision A packaging by user direction. Native and
STEP geometry must retain zero upper/lower interference, zero hinge/tabernacle
common volume, positive wing-hole separation, and clearance through the two
upper-knuckle windows. Structural sizing, bend tooling, weld design, fatigue,
and standing-rig effects remain on engineering hold.
