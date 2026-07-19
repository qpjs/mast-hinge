# TODO

## Phase 1 - Active

- [x] Establish repository structure and evidence rules.
- [x] Preserve original photographs, Live Photo videos, and prior concept files.
- [x] Register the mast-shoe scan package as unverified source evidence.
- [x] Segment the shoe from the green-paper scene and document the method.
- [x] Visually inspect the shoe-only derivative against plan and oblique renders.
- [x] Register and segment the base-plate scan from the wooden desk scene.
- [x] Visually inspect the base-plate derivative against plan and oblique renders.
- [x] Register and segment the tabernacle scan from the wooden desk scene.
- [x] Visually inspect the tabernacle derivative against plan and oblique renders.
- [x] Rectify the graph-paper reference images at 0.200 in per square.
- [x] Cross-check scan scale against rectified outlines and hole patterns.
- [x] Infer reference-only tabernacle dimensions from the shared graph-traced hole pattern.
- [ ] Resolve the base-plate central-hole scan/tracing residual (up to 0.15134 in).
- [ ] Verify mast-shoe OBJ units and scale with SH-001, SH-004, and SH-005.
- [x] Record and cross-check the first user-reported physical shoe dimensions.
- [ ] Resolve the 2.78% spread among the three physical shoe scale checks.
- [x] Record the 1/16 in ruler measurement method and center-to-center convention.
- [x] Confirm the reported shoe 3/4 in value is raised-wall height.
- [x] Confirm that the mast extrusion fits over the exterior of the shoe.
- [ ] Measure mating shoe-exterior and mast-interior cross-sections.
- [ ] Obtain all `REQUIRED` mast-shoe measurements in `measurements.md`.
- [ ] Build and verify `cad/Shoe.FCStd` as a parametric casting model.
- [ ] Obtain all `REQUIRED` tabernacle measurements.
- [x] Record and cross-check the first user-reported tabernacle dimensions.
- [x] Correct the reported tabernacle slot length to 3 3/4 in.
- [x] Correct the tabernacle slot lower-end height to 3 3/8 in above the base top.
- [ ] Verify tabernacle OBJ scale against direct hole spacing and overall dimensions.
- [ ] Obtain a two-axis calibrated side-plate profile to replace `IMG_4198`.
- [ ] Build and verify `cad/Tabernacle.FCStd` as a fabricated assembly.
- [ ] Obtain all `REQUIRED` deck-mount measurements.
- [x] Record and cross-check the first user-reported base-plate dimensions.
- [x] Confirm the reported 5 x 4 in corner-hole pattern is center-to-center.
- [ ] Build and verify `cad/DeckMount.FCStd`.
- [x] Defer unavailable mast-lower-end detail while retaining the original tight shoe fit.
- [ ] Create an interface-only `cad/MastHeel.FCStd` reference after `cad/Shoe.FCStd`; do not represent unmeasured mast details.
- [ ] Build `cad/Assembly.FCStd` using the common coordinate system.
- [ ] Complete Phase 1 dimensional inspection and acceptance review.

## Phase 2 - Blocked by Phase 1

- [ ] Survey mast, masthead, stay tangs, chainplates, forestay, and backstay.
- [ ] Implement `analysis/mast_kinematics.py`.
- [ ] Implement `analysis/geometry_optimizer.py` without assuming pivot location.
- [ ] Validate standing-rig lengths from horizontal through sailing position.

## Hinge design - Revision A authorized by user override

- [ ] Resolve load cases and design factors.
- [ ] Select materials and electrical-isolation system.
- [x] Design bearing faces, alternating knuckles, removable hinge pin, forward
  locking pin, locating dowels, positive stop, and A-frame attachment wings.
- [x] Generate `cad/LowerHinge.FCStd`, `cad/UpperHinge.FCStd`, and
  `cad/Assembly.FCStd` with named Spreadsheet parameters.
- [x] Produce Revision A STEP, DXF, PDF, and rendered-image deliverables.
- [x] Replace the assembly shoe envelope with the registered shoe-only scan
  surface while preserving its reference-only status.
- [x] Validate single-solid B-reps, zero closed interference, STEP round trips,
  complete primitive expression coverage, and 0-95 degree rotation clearance.
- [ ] Replace the registered open shoe scan with the verified parametric casting.
- [ ] Validate the selected pivot against standing-rig geometry.
- [ ] Complete structural analysis and release material/weld specifications.
- [ ] Verify deck and shoe hole diameters, tabernacle slot width, dowel fits,
  fastener access, and on-boat installation clearances.
- [ ] Remove the engineering hold only after all release conditions are met.
