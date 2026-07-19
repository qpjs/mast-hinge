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


def main():
    manifest = load_manifest()
    parameters = {item["name"]: item["value"] for item in manifest["parameters"]}

    lower_doc = App.openDocument(str(CAD_DIR / "LowerHinge.FCStd"))
    upper_doc = App.openDocument(str(CAD_DIR / "UpperHinge.FCStd"))
    assembly_doc = App.openDocument(str(CAD_DIR / "Assembly.FCStd"))
    lower = lower_doc.getObject("LowerHinge_REV_A").Shape
    upper = upper_doc.getObject("UpperHinge_REV_A").Shape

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
    if not raised.isValid():
        errors.append("Raised assembly reference is invalid")
    if not all(item["valid"] and item["solid_count"] > 0 for item in step_checks):
        errors.append("A STEP export failed the round-trip validity check")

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
        "step_round_trip": step_checks,
        "engineering_hold_remains": manifest["engineering_hold_reasons"],
    }
    output = RESULT_DIR / "hinge_rev_a_validation.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps({"status": report["status"], "errors": errors, "report": str(output)}, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
