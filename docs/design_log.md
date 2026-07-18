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
