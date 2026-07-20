"""Validate Revision A FreeCAD hinge geometry and export a machine-readable report.

Run with FreeCADCmd, not the system Python interpreter.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import FreeCAD as App
import Mesh
import Part


ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "cad"
STEP_DIR = ROOT / "fabrication" / "STEP"
DXF_DIR = ROOT / "fabrication" / "DXF"
RESULT_DIR = ROOT / "analysis" / "results"
RESULT_DIR.mkdir(parents=True, exist_ok=True)
MM_PER_IN = 25.4


def load_manifest():
    return json.loads((ROOT / "fabrication" / "REV_A_parameters.json").read_text(encoding="ascii"))


def transform_about_x(shape, angle_degrees, pivot_y_mm, pivot_z_mm):
    to_origin = App.Matrix()
    to_origin.move(App.Vector(0, -pivot_y_mm, -pivot_z_mm))
    rotation = App.Matrix()
    rotation.rotateX(math.radians(angle_degrees))
    from_origin = App.Matrix()
    from_origin.move(App.Vector(0, pivot_y_mm, pivot_z_mm))
    matrix = from_origin.multiply(rotation.multiply(to_origin))
    return shape.transformGeometry(matrix)


def expression_coverage(doc):
    primitives = []
    missing = []
    for obj in doc.Objects:
        if obj.TypeId not in ("Part::Box", "Part::Cylinder"):
            continue
        expressions = {name.lstrip(".") for name, _expression in obj.ExpressionEngine}
        if obj.TypeId == "Part::Box":
            required = {"Length", "Width", "Height", "Placement.Base.x", "Placement.Base.y", "Placement.Base.z"}
        else:
            required = {"Radius", "Height", "Placement.Base.x", "Placement.Base.y", "Placement.Base.z"}
            if obj.Name.startswith("Formed_Bend_"):
                required.add("Angle")
        absent = sorted(required - expressions)
        primitives.append({"object": obj.Name, "type": obj.TypeId, "expression_count": len(expressions)})
        if absent:
            missing.append({"object": obj.Name, "missing": absent})
    return primitives, missing


def import_step_shape(path):
    shape = Part.read(str(path))
    return {
        "path": str(path.relative_to(ROOT)),
        "valid": shape.isValid(),
        "solid_count": len(shape.Solids),
        "volume_mm3": shape.Volume,
    }


def read_simple_r12_entities(path):
    lines = path.read_text(encoding="ascii").splitlines()
    pairs = list(zip(lines[0::2], lines[1::2]))
    entities = []
    current = None
    for code, value in pairs:
        if code == "0":
            if current:
                entities.append(current)
            current = {"type": value} if value in ("LINE", "ARC", "CIRCLE") else None
        elif current is not None:
            current[code] = value
    if current:
        entities.append(current)
    return entities


def main():
    manifest = load_manifest()
    parameters = {item["name"]: item["value"] for item in manifest["parameters"]}

    lower_doc = App.openDocument(str(CAD_DIR / "LowerHinge.FCStd"))
    upper_doc = App.openDocument(str(CAD_DIR / "UpperHinge.FCStd"))
    shoe_doc = App.openDocument(str(CAD_DIR / "Shoe.FCStd"))
    assembly_doc = App.openDocument(str(CAD_DIR / "Assembly.FCStd"))
    lower = lower_doc.getObject("LowerHinge_REV_A").Shape
    upper = upper_doc.getObject("UpperHinge_REV_A").Shape

    a = parameters["DowelPatternA"]
    b = parameters["DowelPatternB"]
    expected_dowels = ((a, b), (-b, a), (-a, -b), (b, -a))
    actual_dowels = []
    for index in range(1, 5):
        center = assembly_doc.getObject(f"Locating_Dowel_{index}").Shape.CenterOfMass
        actual_dowels.append((center.x / MM_PER_IN, center.y / MM_PER_IN))
    dowel_position_error = max(
        math.hypot(actual[0] - expected[0], actual[1] - expected[1])
        for actual, expected in zip(actual_dowels, expected_dowels)
    )
    dowel_rotation_error = max(
        math.hypot(
            actual_dowels[(index + 1) % 4][0] + actual_dowels[index][1],
            actual_dowels[(index + 1) % 4][1] - actual_dowels[index][0],
        )
        for index in range(4)
    )
    receiver_radius = parameters["DowelReceiverDiameter"] / 2
    dowel_clearances = {
        "upper_plate_edge_min_in": parameters["UpperWidth"] / 2 - max(abs(x) for x, _y in expected_dowels) - receiver_radius,
        "tabernacle_side_min_in": parameters["TabInsideWidth"] / 2 - max(abs(x) for x, _y in expected_dowels) - receiver_radius,
        "shoe_envelope_min_in": min(abs(x) for x, _y in expected_dowels) - receiver_radius - parameters["ShoeEnvelopeWidth"] / 2,
    }

    wing_geometry = {}
    expected_hole_count = int(parameters["WingHoleCount"])
    maximum_hole_y = (
        (expected_hole_count - 1) / 2 * parameters["WingHolePitch"]
    )
    wing_hole_radius = parameters["WingHoleDiameter"] / 2
    wing_hole_edge_clearances = {
        "between_holes_in": parameters["WingHolePitch"] - parameters["WingHoleDiameter"],
        "bend_tangent_in": parameters["WingHoleAcross"] - wing_hole_radius,
        "free_edge_in": (
            parameters["WingFlangeWidth"]
            - parameters["WingHoleAcross"]
            - wing_hole_radius
        ),
        "fore_aft_end_in": (
            parameters["WingForeAftLength"] / 2
            - maximum_hole_y
            - wing_hole_radius
        ),
    }
    expected_bend_allowance = math.radians(parameters["WingBendAngle"]) * (
        parameters["WingInsideBendRadius"]
        + parameters["WingKFactor"] * parameters["WingThickness"]
    )
    bend_allowance_error = abs(
        parameters["WingBendAllowance"] - expected_bend_allowance
    )
    expected_support_bend_allowance = math.radians(
        parameters["HingeSupportBendAngle"]
    ) * (
        parameters["HingeSupportInsideBendRadius"]
        + parameters["WingKFactor"] * parameters["LowerThickness"]
    )
    support_bend_allowance_error = abs(
        parameters["HingeSupportBendAllowance"]
        - expected_support_bend_allowance
    )
    wing_geometry_valid = True
    for side, expected_x_sign in (("Port", -1), ("Starboard", 1)):
        wing = lower_doc.getObject(f"Formed_Wing_{side}_Main")
        bend_outer = lower_doc.getObject(f"Formed_Bend_{side}_Outer")
        bend_inner = lower_doc.getObject(f"Formed_Bend_{side}_Inner_Cutter")
        bend = lower_doc.getObject(f"Formed_Bend_{side}")
        direction = wing.Placement.Rotation.multVec(App.Vector(1, 0, 0))
        rise_angle = math.degrees(math.atan2(direction.z, abs(direction.x)))
        outer_radius_in = bend_outer.Radius.Value / MM_PER_IN
        inner_radius_in = bend_inner.Radius.Value / MM_PER_IN
        outer_angle_deg = bend_outer.Angle.Value
        inner_angle_deg = bend_inner.Angle.Value
        bend_thickness = outer_radius_in - inner_radius_in
        corner_features = [
            lower_doc.getObject(f"Formed_Wing_{side}_Corner_Aft"),
            lower_doc.getObject(f"Formed_Wing_{side}_Corner_Forward"),
        ]
        corner_radii_in = [
            feature.Radius.Value / MM_PER_IN for feature in corner_features
        ]
        hole_cutters = [
            lower_doc.getObject(f"Wing_Hole_Cutter_{side}_{index}")
            for index in range(1, expected_hole_count + 1)
        ]
        hole_y_coordinates = [
            cutter.Shape.CenterOfMass.y / MM_PER_IN for cutter in hole_cutters
        ]
        normal_errors = []
        for cutter in hole_cutters:
            axis = cutter.Placement.Rotation.multVec(App.Vector(0, 0, 1))
            normal_errors.append(abs(axis.dot(direction)))
        side_valid = (
            direction.x * expected_x_sign > 0
            and abs(rise_angle - parameters["WingBendAngle"]) < 1.0e-8
            and abs(outer_angle_deg - parameters["WingBendAngle"]) < 1.0e-8
            and abs(inner_angle_deg - parameters["WingBendAngle"]) < 1.0e-8
            and abs(bend_thickness - parameters["WingThickness"]) < 1.0e-8
            and bend.Shape.isValid()
            and all(
                abs(radius - parameters["WingCornerRadius"]) < 1.0e-8
                for radius in corner_radii_in
            )
            and len(hole_cutters) == expected_hole_count
            and max(normal_errors) < 1.0e-10
        )
        wing_geometry_valid = wing_geometry_valid and side_valid
        wing_geometry[side.lower()] = {
            "outward_direction": [direction.x, direction.y, direction.z],
            "rise_angle_deg": rise_angle,
            "inside_bend_radius_in": inner_radius_in,
            "radial_bend_thickness_in": bend_thickness,
            "bend_sector_angle_deg": outer_angle_deg,
            "free_corner_radii_in": corner_radii_in,
            "attachment_hole_count": len(hole_cutters),
            "attachment_hole_y_coordinates_in": hole_y_coordinates,
            "max_hole_axis_orthogonality_error": max(normal_errors),
            "valid": side_valid,
        }

    support_outer = lower_doc.getObject("Formed_Bend_Aft_Outer")
    support_inner = lower_doc.getObject("Formed_Bend_Aft_Inner_Cutter")
    support_bend = lower_doc.getObject("Formed_Bend_Aft")
    support_flange = lower_doc.getObject("Formed_Hinge_Support_Flange")
    support_clearance_cutters = [
        lower_doc.getObject(f"Hinge_Support_Upper_Knuckle_Clearance_{index}")
        for index in (2, 4)
    ]
    support_flange_bbox = support_flange.Shape.BoundBox
    support_barrel_contact_volumes = [
        lower_doc.getObject(f"Lower_Knuckle_{index}_Barrel")
        .Shape.common(support_flange.Shape).Volume
        for index in (1, 3, 5)
    ]
    support_geometry_valid = (
        support_bend.Shape.isValid()
        and abs(support_outer.Angle.Value - parameters["HingeSupportBendAngle"]) < 1.0e-8
        and abs(support_inner.Angle.Value - parameters["HingeSupportBendAngle"]) < 1.0e-8
        and abs(
            (support_outer.Radius.Value - support_inner.Radius.Value) / MM_PER_IN
            - parameters["LowerThickness"]
        ) < 1.0e-8
        and abs(
            (support_flange_bbox.YMin + support_flange_bbox.YMax) / (2 * MM_PER_IN)
            - parameters["HingeAxisY"]
        ) < 1.0e-8
        and abs(
            support_flange_bbox.ZMax / MM_PER_IN
            - (parameters["HingeAxisZ"] + parameters["KnuckleOuterDiameter"] / 2)
        ) < 1.0e-8
        and len(support_clearance_cutters) == 2
        and min(support_barrel_contact_volumes) > 0
    )
    hinge_support_geometry = {
        "valid": support_geometry_valid,
        "bend_angle_deg": support_outer.Angle.Value,
        "inside_bend_radius_in": support_inner.Radius.Value / MM_PER_IN,
        "radial_bend_thickness_in": (
            support_outer.Radius.Value - support_inner.Radius.Value
        ) / MM_PER_IN,
        "straight_flange_height_in": support_flange.Shape.BoundBox.ZLength / MM_PER_IN,
        "flange_center_y_in": (
            support_flange_bbox.YMin + support_flange_bbox.YMax
        ) / (2 * MM_PER_IN),
        "lower_barrel_contact_volumes_mm3": support_barrel_contact_volumes,
        "upper_knuckle_clearance_window_count": len(support_clearance_cutters),
        "bend_allowance_in": parameters["HingeSupportBendAllowance"],
        "calculated_bend_allowance_in": expected_support_bend_allowance,
        "bend_allowance_error_in": support_bend_allowance_error,
    }

    lower_primitives, lower_missing = expression_coverage(lower_doc)
    upper_primitives, upper_missing = expression_coverage(upper_doc)

    shoe = shoe_doc.getObject("Mast_Shoe_Scan_Reference")
    assembly_shoe = assembly_doc.getObject("Shoe_Scan_Reference")
    raised_shoe = assembly_doc.getObject("Shoe_Scan_Raised_90")
    shoe_registration = json.loads(
        (
            ROOT / "reference" / "scans" / "Mast_Shoe" / "registered"
            / "planar_registration_report.json"
        ).read_text(encoding="ascii")
    )
    raw_hole_spacing = shoe_registration["pair_measurements"][
        "upper_mount__to__lower_mount"
    ]["mesh_distance_raw"]
    registered_hole_spacing = raw_hole_spacing * parameters["ShoeScanScale"]
    shoe_bbox = shoe.Mesh.BoundBox
    shoe_reference = {
        "facet_count": shoe.Mesh.CountFacets,
        "assembly_facet_count": assembly_shoe.Mesh.CountFacets,
        "raised_facet_count": raised_shoe.Mesh.CountFacets,
        "registered_hole_spacing_in": registered_hole_spacing,
        "plan_width_in": shoe_bbox.XLength / MM_PER_IN,
        "plan_length_in": shoe_bbox.YLength / MM_PER_IN,
        "height_range_in": [shoe_bbox.ZMin / MM_PER_IN, shoe_bbox.ZMax / MM_PER_IN],
        "status": shoe.Status,
    }
    shoe_reference_valid = (
        shoe.Mesh.CountFacets > 100000
        and assembly_shoe.Mesh.CountFacets == shoe.Mesh.CountFacets
        and raised_shoe.Mesh.CountFacets == shoe.Mesh.CountFacets
        and abs(registered_hole_spacing - parameters["ShoeHoleSpacing"]) < 1.0e-8
        and assembly_doc.getObject("Shoe_Reference_Envelope") is None
    )

    tab_wall_geometry = {}
    tab_wall_valid = True
    for side in ("Port", "Starboard"):
        wall_object = assembly_doc.getObject(f"Tabernacle_Side_{side}")
        wall = wall_object.Shape
        valid = (
            wall.isValid()
            and len(wall.Solids) == 1
            and abs(wall.BoundBox.ZMax / MM_PER_IN - parameters["TabSideHeight"]) < 1.0e-8
            and wall_object.Status.startswith("EXISTING PART")
        )
        tab_wall_valid = tab_wall_valid and valid
        tab_wall_geometry[side.lower()] = {
            "valid": valid,
            "solid_count": len(wall.Solids),
            "top_corner_radius_in": parameters["TabTopCornerRadius"],
        }

    tab_base = assembly_doc.getObject("Existing_Tabernacle_Base")
    tab_base_shape = tab_base.Shape
    tab_base_bbox = tab_base_shape.BoundBox
    tab_base_valid = (
        tab_base_shape.isValid()
        and len(tab_base_shape.Solids) == 1
        and abs(tab_base_bbox.XLength / MM_PER_IN - parameters["TabBaseWidth"]) < 1.0e-8
        and abs(tab_base_bbox.YLength / MM_PER_IN - parameters["TabBaseLength"]) < 1.0e-8
        and abs(tab_base_bbox.ZMin / MM_PER_IN + parameters["TabBaseThickness"]) < 1.0e-8
        and abs(tab_base_bbox.ZMax / MM_PER_IN) < 1.0e-8
        and tab_base.Status.startswith("EXISTING PART")
    )
    retained_tabernacle_geometry = {
        "bottom_plate_valid": tab_base_valid,
        "bottom_plate_solid_count": len(tab_base_shape.Solids),
        "bottom_plate_z_range_in": [
            tab_base_bbox.ZMin / MM_PER_IN,
            tab_base_bbox.ZMax / MM_PER_IN,
        ],
        "bottom_plate_thickness_in": parameters["TabBaseThickness"],
        "side_walls": tab_wall_geometry,
        "deck_to_shoe_stack_height_in": (
            parameters["LowerThickness"]
            + parameters["UpperThickness"]
            + parameters["TabBaseThickness"]
        ),
    }
    hinge_leaf_match_error = max(
        abs(parameters["UpperWidth"] - parameters["LowerWidth"]),
        abs(parameters["UpperLength"] - parameters["LowerLength"]),
    )
    tabernacle_to_hinge_web_clearance = (
        (parameters["UpperLength"] - parameters["TabBaseLength"]) / 2
        - parameters["HingeWebOverlap"]
    )
    tabernacle_hinge_common_volume = upper.common(tab_base_shape).Volume
    hinge_to_tabernacle_isolation = {
        "upper_and_lower_leaf_envelope_match_error_in": hinge_leaf_match_error,
        "tabernacle_to_upper_knuckle_web_clearance_in": tabernacle_to_hinge_web_clearance,
        "upper_hinge_to_existing_tabernacle_common_volume_mm3": tabernacle_hinge_common_volume,
        "valid": (
            hinge_leaf_match_error < 1.0e-9
            and tabernacle_to_hinge_web_clearance > 0
            and tabernacle_hinge_common_volume < 1.0e-6
        ),
    }

    closed_common = lower.common(upper)
    pivot_y = parameters["HingeAxisY"] * MM_PER_IN
    pivot_z = parameters["HingeAxisZ"] * MM_PER_IN
    sweep = []
    max_interference = 0.0
    for angle in range(0, 100, 5):
        moving = transform_about_x(upper, angle, pivot_y, pivot_z)
        common = lower.common(moving)
        volume = common.Volume
        max_interference = max(max_interference, volume)
        sweep.append(
            {
                "angle_deg": angle,
                "interference_volume_mm3": volume,
                "moving_shape_valid": moving.isValid(),
            }
        )

    raised = assembly_doc.getObject("Upper_Assembly_Raised_90").Shape
    assembly_stl = Mesh.Mesh(
        str(CAD_DIR / "Assembly-Closed Sailing Position.stl")
    )
    assembly_stl_bbox = assembly_stl.BoundBox
    expected_stack_height = (
        parameters["LowerThickness"]
        + parameters["UpperThickness"]
        + parameters["TabBaseThickness"]
    )
    assembly_stl_valid = (
        assembly_stl.CountFacets > shoe.Mesh.CountFacets
        and abs(assembly_stl_bbox.ZMin / MM_PER_IN + expected_stack_height) < 1.0e-5
        and abs(assembly_stl_bbox.ZMax / MM_PER_IN - parameters["TabSideHeight"]) < 1.0e-5
    )
    step_checks = [
        import_step_shape(STEP_DIR / "LowerHinge_REV_A.step"),
        import_step_shape(STEP_DIR / "UpperHinge_REV_A.step"),
        import_step_shape(STEP_DIR / "Assembly_REV_A.step"),
        import_step_shape(STEP_DIR / "HingeHardware_REV_A.step"),
    ]
    lower_dxf_entities = read_simple_r12_entities(
        DXF_DIR / "LowerPlate_Profile_REV_A.dxf"
    )
    lower_dxf_layer_counts = {}
    profile_x_coordinates = []
    profile_y_coordinates = []
    for entity in lower_dxf_entities:
        key = f"{entity['type']}:{entity.get('8', '')}"
        lower_dxf_layer_counts[key] = lower_dxf_layer_counts.get(key, 0) + 1
        if entity["type"] == "LINE" and entity.get("8") == "PROFILE":
            profile_x_coordinates.extend((float(entity["10"]), float(entity["11"])))
            profile_y_coordinates.extend((float(entity["20"]), float(entity["21"])))
    expected_flat_half_width = (
        parameters["LowerWidth"] / 2
        + parameters["WingBendAllowance"]
        + parameters["WingFlangeWidth"]
    )
    lower_dxf_width_error = abs(
        max(abs(value) for value in profile_x_coordinates) - expected_flat_half_width
    )
    expected_flat_aft_extent = (
        parameters["LowerLength"] / 2
        + parameters["HingeSupportBendAllowance"]
        + parameters["HingeSupportFlangeHeight"]
    )
    lower_dxf_aft_extent_error = abs(
        min(profile_y_coordinates) + expected_flat_aft_extent
    )
    lower_dxf_expected_counts = {
        "LINE:PROFILE": 12,
        "ARC:PROFILE": 4,
        "LINE:BEND_LINE": 6,
        "CIRCLE:THRU_HOLES": 4,
        "CIRCLE:FORMED_WING_HOLES": 2 * expected_hole_count,
    }

    errors = []
    if not lower.isValid() or len(lower.Solids) != 1:
        errors.append("Lower hinge is not one valid solid")
    if not upper.isValid() or len(upper.Solids) != 1:
        errors.append("Upper hinge is not one valid solid")
    if closed_common.Volume > 1.0e-6:
        errors.append("Closed upper/lower solids interfere")
    if max_interference > 1.0e-6:
        errors.append("Rotation sweep contains upper/lower interference")
    if lower_missing or upper_missing:
        errors.append("One or more primitive dimensions lack Spreadsheet expressions")
    if dowel_position_error > 1.0e-9 or dowel_rotation_error > 1.0e-9:
        errors.append("Dowel locations do not form the required 90-degree clocked pattern")
    if min(dowel_clearances.values()) <= 0:
        errors.append("Clocked dowel pattern violates a modeled plate, side-plate, or shoe clearance")
    if not wing_geometry_valid:
        errors.append("Formed side flange angle, direction, or attachment-hole geometry is invalid")
    if min(wing_hole_edge_clearances.values()) <= 0:
        errors.append("Wing attachment holes overlap or break through a flange edge")
    if not support_geometry_valid or support_bend_allowance_error > 1.0e-6:
        errors.append("Integral 90-degree lower hinge-support upfold is invalid")
    if not tab_wall_valid:
        errors.append("A retained rounded-corner tabernacle side wall reference is invalid")
    if not tab_base_valid:
        errors.append("The retained existing tabernacle bottom plate is missing or invalid")
    if not hinge_to_tabernacle_isolation["valid"]:
        errors.append("Hinge geometry intersects the existing tabernacle or the leaf envelopes differ")
    if not shoe_reference_valid:
        errors.append("Registered shoe scan reference is missing, mis-scaled, or replaced by the old envelope")
    if bend_allowance_error > 1.0e-6:
        errors.append("Flat-pattern bend allowance does not match the named radius, K-factor, thickness, and angle")
    if not raised.isValid():
        errors.append("Raised assembly reference is invalid")
    if not assembly_stl_valid:
        errors.append("Closed sailing-position STL is missing or stale")
    if not all(item["valid"] and item["solid_count"] > 0 for item in step_checks):
        errors.append("A STEP export failed the round-trip validity check")
    if any(
        lower_dxf_layer_counts.get(key, 0) != count
        for key, count in lower_dxf_expected_counts.items()
    ) or lower_dxf_width_error > 1.0e-6 or lower_dxf_aft_extent_error > 1.0e-6:
        errors.append("Lower formed-plate DXF profile, bend lines, or hole pattern is invalid")

    report = {
        "revision": "A",
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "native_shapes": {
            "lower": {
                "valid": lower.isValid(),
                "solid_count": len(lower.Solids),
                "volume_mm3": lower.Volume,
            },
            "upper": {
                "valid": upper.isValid(),
                "solid_count": len(upper.Solids),
                "volume_mm3": upper.Volume,
            },
            "raised_reference": {
                "valid": raised.isValid(),
                "solid_count": len(raised.Solids),
            },
        },
        "closed_interference_volume_mm3": closed_common.Volume,
        "max_sweep_interference_volume_mm3": max_interference,
        "rotation_sweep": sweep,
        "parameterization": {
            "lower_primitive_count": len(lower_primitives),
            "upper_primitive_count": len(upper_primitives),
            "lower_missing_expressions": lower_missing,
            "upper_missing_expressions": upper_missing,
        },
        "dowel_pattern": {
            "expected_coordinates_in": expected_dowels,
            "actual_coordinates_in": actual_dowels,
            "position_error_in": dowel_position_error,
            "successive_rotation_error_in": dowel_rotation_error,
            "clearances": dowel_clearances,
        },
        "formed_wing_geometry": {
            "bend_allowance_in": parameters["WingBendAllowance"],
            "calculated_bend_allowance_in": expected_bend_allowance,
            "bend_allowance_error_in": bend_allowance_error,
            "attachment_hole_edge_clearances_in": wing_hole_edge_clearances,
            "sides": wing_geometry,
        },
        "integral_lower_hinge_support": hinge_support_geometry,
        "hinge_to_tabernacle_isolation": hinge_to_tabernacle_isolation,
        "retained_existing_tabernacle_geometry": retained_tabernacle_geometry,
        "closed_sailing_position_stl": {
            "valid": assembly_stl_valid,
            "facet_count": assembly_stl.CountFacets,
            "is_solid": assembly_stl.isSolid(),
            "bounding_box_in": [
                assembly_stl_bbox.XMin / MM_PER_IN,
                assembly_stl_bbox.XMax / MM_PER_IN,
                assembly_stl_bbox.YMin / MM_PER_IN,
                assembly_stl_bbox.YMax / MM_PER_IN,
                assembly_stl_bbox.ZMin / MM_PER_IN,
                assembly_stl_bbox.ZMax / MM_PER_IN,
            ],
            "includes_open_shoe_reference": True,
        },
        "shoe_scan_reference": shoe_reference,
        "step_round_trip": step_checks,
        "lower_flat_pattern_dxf": {
            "layer_entity_counts": lower_dxf_layer_counts,
            "expected_layer_entity_counts": lower_dxf_expected_counts,
            "expected_half_width_in": expected_flat_half_width,
            "profile_half_width_error_in": lower_dxf_width_error,
            "expected_aft_extent_in": expected_flat_aft_extent,
            "profile_aft_extent_error_in": lower_dxf_aft_extent_error,
        },
        "engineering_hold_remains": manifest["engineering_hold_reasons"],
    }
    output = RESULT_DIR / "hinge_rev_a_validation.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps({"status": report["status"], "errors": errors, "report": str(output)}, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
