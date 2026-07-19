"""Validate Revision A FreeCAD hinge geometry and export a machine-readable report.

Run with FreeCADCmd, not the system Python interpreter.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import FreeCAD as App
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
            current = {"type": value} if value in ("LINE", "CIRCLE") else None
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
    expected_bend_allowance = math.radians(parameters["WingBendAngle"]) * (
        parameters["WingInsideBendRadius"]
        + parameters["WingKFactor"] * parameters["WingThickness"]
    )
    bend_allowance_error = abs(
        parameters["WingBendAllowance"] - expected_bend_allowance
    )
    wing_geometry_valid = True
    for side, expected_x_sign in (("Port", -1), ("Starboard", 1)):
        wing = lower_doc.getObject(f"Formed_Wing_{side}")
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
            "attachment_hole_count": len(hole_cutters),
            "attachment_hole_y_coordinates_in": hole_y_coordinates,
            "max_hole_axis_orthogonality_error": max(normal_errors),
            "valid": side_valid,
        }

    lower_primitives, lower_missing = expression_coverage(lower_doc)
    upper_primitives, upper_missing = expression_coverage(upper_doc)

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
    for entity in lower_dxf_entities:
        key = f"{entity['type']}:{entity.get('8', '')}"
        lower_dxf_layer_counts[key] = lower_dxf_layer_counts.get(key, 0) + 1
        if entity["type"] == "LINE" and entity.get("8") == "PROFILE":
            profile_x_coordinates.extend((float(entity["10"]), float(entity["11"])))
    expected_flat_half_width = (
        parameters["LowerWidth"] / 2
        + parameters["WingBendAllowance"]
        + parameters["WingFlangeWidth"]
    )
    lower_dxf_width_error = abs(
        max(abs(value) for value in profile_x_coordinates) - expected_flat_half_width
    )
    lower_dxf_expected_counts = {
        "LINE:PROFILE": 12,
        "LINE:BEND_LINE": 4,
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
    if bend_allowance_error > 1.0e-6:
        errors.append("Flat-pattern bend allowance does not match the named radius, K-factor, thickness, and angle")
    if not raised.isValid():
        errors.append("Raised assembly reference is invalid")
    if not all(item["valid"] and item["solid_count"] > 0 for item in step_checks):
        errors.append("A STEP export failed the round-trip validity check")
    if any(
        lower_dxf_layer_counts.get(key, 0) != count
        for key, count in lower_dxf_expected_counts.items()
    ) or lower_dxf_width_error > 1.0e-6:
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
            "sides": wing_geometry,
        },
        "step_round_trip": step_checks,
        "lower_flat_pattern_dxf": {
            "layer_entity_counts": lower_dxf_layer_counts,
            "expected_layer_entity_counts": lower_dxf_expected_counts,
            "expected_half_width_in": expected_flat_half_width,
            "profile_half_width_error_in": lower_dxf_width_error,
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
