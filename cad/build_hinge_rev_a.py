"""Build the Revision A Tempest mast hinge in FreeCAD.

Run with:
    freecadcmd.exe cad/build_hinge_rev_a.py

The generated part documents use standard FreeCAD Part primitives and Boolean
features. Every dimensional property on those primitives is connected to a
named Spreadsheet parameter. No sketches are used in this revision.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import FreeCAD as App
import Mesh
import Part


ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "cad"
STEP_DIR = ROOT / "fabrication" / "STEP"
DXF_DIR = ROOT / "fabrication" / "DXF"
DRAWING_DIR = ROOT / "fabrication" / "Drawings"
SHOE_SCAN_PATH = (
    ROOT / "reference" / "scans" / "Mast_Shoe" / "processed"
    / "Mast_Shoe_segmented_open_surface.obj"
)
SHOE_REGISTRATION_PATH = (
    ROOT / "reference" / "scans" / "Mast_Shoe" / "registered"
    / "planar_registration_report.json"
)
SHOE_SEGMENTATION_PATH = (
    ROOT / "reference" / "scans" / "Mast_Shoe" / "processed"
    / "segmentation_report.json"
)

for directory in (CAD_DIR, STEP_DIR, DXF_DIR, DRAWING_DIR):
    directory.mkdir(parents=True, exist_ok=True)

MM_PER_IN = 25.4


# Values are inches unless the kind is "angle", "count", or "scalar". REPORT values are
# user-supplied physical measurements. DESIGN values are Revision A selections
# that remain subject to structural and on-boat verification.
PARAMETERS = [
    ("LowerWidth", 5.125, "length", "REPORTED", "Original base-plate width"),
    ("LowerLength", 6.125, "length", "REPORTED", "Original base-plate length"),
    ("LowerThickness", 0.250, "length", "REPORTED", "Original base-plate thickness retained"),
    ("UpperWidth", 5.125, "length", "DESIGN", "Upper hinge leaf width; matches lower hinge plate"),
    ("UpperLength", 6.125, "length", "DESIGN", "Upper hinge leaf length; matches lower hinge plate"),
    ("UpperThickness", 0.250, "length", "DESIGN", "Upper hinge mounting-leaf thickness beneath existing tabernacle"),
    ("TabBaseWidth", 4.125, "length", "REPORTED", "Existing tabernacle bottom-plate width retained intact"),
    ("TabBaseLength", 5.500, "length", "REPORTED", "Existing tabernacle bottom-plate length retained intact"),
    ("TabBaseThickness", 0.250, "length", "REPORTED", "Existing tabernacle bottom-plate thickness retained intact"),
    ("DeckHoleSpanX", 4.000, "length", "REPORTED", "Deck-hole transverse center spacing"),
    ("DeckHoleSpanY", 5.000, "length", "REPORTED", "Deck-hole fore/aft center spacing"),
    ("DeckHoleDiameter", 0.344, "length", "DESIGN", "Clearance for provisional 5/16 deck fastener"),
    ("DeckCounterboreDiameter", 0.625, "length", "DESIGN", "Flush low-head fastener counterbore"),
    ("DeckCounterboreDepth", 0.125, "length", "DESIGN", "Leaves 0.125 inch plate ligament"),
    ("ShoeHoleSpacing", 2.000, "length", "REPORTED", "Shoe mounting-hole center spacing"),
    ("ShoeHoleDiameter", 0.344, "length", "DESIGN", "Clearance for reported 5/16 shoe fastener"),
    ("DowelDiameter", 0.250, "length", "DESIGN", "Vertical locating dowel nominal diameter"),
    ("DowelReceiverDiameter", 0.252, "length", "DESIGN", "Upper reamed receiver diameter"),
    ("DowelLowerEmbed", 0.125, "length", "DESIGN", "Dowel press-fit depth in lower plate"),
    ("DowelUpperEmbed", 0.125, "length", "DESIGN", "Dowel engagement in upper plate"),
    ("DowelPatternA", 1.550, "length", "DESIGN", "First coordinate of 90-degree clocked dowel seed"),
    ("DowelPatternB", 1.650, "length", "DESIGN", "Second coordinate of 90-degree clocked dowel seed"),
    ("KnuckleSpan", 4.750, "length", "DESIGN", "Overall five-knuckle axial span"),
    ("KnuckleGap", 0.020, "length", "DESIGN", "Axial clearance between adjacent knuckles"),
    ("KnuckleWidth", 0.934, "length", "DERIVED", "(KnuckleSpan - 4 KnuckleGap) / 5"),
    ("KnuckleOuterDiameter", 1.000, "length", "DESIGN", "Machined or welded hinge barrel outside diameter"),
    ("KnuckleBoreDiameter", 0.750, "length", "DESIGN", "Bushing outside diameter"),
    ("HingePinDiameter", 0.625, "length", "DESIGN", "Removable primary hinge pin"),
    ("HingePinClearance", 0.010, "length", "DESIGN", "Diametral running clearance in bushing"),
    ("HingePinLength", 5.500, "length", "DESIGN", "Pin grip plus head and retainer allowance"),
    ("HingePinHeadDiameter", 0.875, "length", "DESIGN", "Integral pin head diameter"),
    ("HingePinHeadThickness", 0.125, "length", "DESIGN", "Integral pin head thickness"),
    ("HingePinRetainerHole", 0.156, "length", "DESIGN", "Hairpin/R-clip cross-hole diameter"),
    ("HingeWebOverlap", 0.250, "length", "DESIGN", "Upper knuckle-web overlap onto the upper plate extension only"),
    ("HingeAxisY", -3.5625, "length", "DERIVED", "-UpperLength/2 - HingeSupportInsideBendRadius - LowerThickness/2"),
    ("HingeAxisZ", 0.000, "length", "DERIVED", "-TabBaseThickness - UpperThickness + KnuckleOuterDiameter/2"),
    ("HingeSupportBendAngle", 90.000, "angle", "DESIGN", "Integral lower aft-edge upfold angle"),
    ("HingeSupportInsideBendRadius", 0.375, "length", "DESIGN", "Inside radius of integral lower hinge-support upfold"),
    ("HingeSupportFlangeHeight", 0.625, "length", "DESIGN", "Straight height above aft-bend tangent to hinge barrel crown"),
    ("HingeSupportClearance", 0.020, "length", "DESIGN", "Radial and axial clearance around upper knuckles through lower upfold"),
    ("HingeSupportBendAllowance", 0.746128, "length", "DERIVED", "90 deg x (inside radius + K x lower thickness)"),
    ("LockOuterDiameter", 0.875, "length", "DESIGN", "Forward locking clevis barrel outside diameter"),
    ("LockPinDiameter", 0.500, "length", "DESIGN", "Forward removable locking pin"),
    ("LockBoreDiameter", 0.515, "length", "DESIGN", "Forward locking pin running bore"),
    ("LockPinLength", 2.250, "length", "DESIGN", "Forward pin overall shaft length"),
    ("LockPinHeadDiameter", 0.750, "length", "DESIGN", "Forward pin head diameter"),
    ("LockPinHeadThickness", 0.125, "length", "DESIGN", "Forward pin head thickness"),
    ("LockPinRetainerHole", 0.125, "length", "DESIGN", "Forward pin retainer cross-hole"),
    ("LockLugWidth", 0.750, "length", "DESIGN", "Upper center locking lug width"),
    ("LockEarWidth", 0.500, "length", "DESIGN", "Each lower locking clevis ear width"),
    ("LockAxialGap", 0.020, "length", "DESIGN", "Locking clevis axial clearance each side"),
    ("LockAxisY", 3.500, "length", "DERIVED", "LowerLength/2 + LockOuterDiameter/2"),
    ("LockAxisZ", -0.0625, "length", "DERIVED", "-TabBaseThickness - UpperThickness + LockOuterDiameter/2"),
    ("LockWebOverlap", 0.250, "length", "DESIGN", "Locking-lug overlap onto plate"),
    ("WingThickness", 0.250, "length", "DESIGN", "Integral formed-wing thickness; matches lower plate"),
    ("WingFlangeWidth", 1.750, "length", "DESIGN", "Straight side-flange length beyond bend tangent"),
    ("WingForeAftLength", 4.500, "length", "DESIGN", "Fore/aft length of each formed side flange"),
    ("WingBendAngle", 45.000, "angle", "DESIGN", "Upward side-flange bend angle"),
    ("WingInsideBendRadius", 0.375, "length", "DESIGN", "Provisional inside bend radius; tooling hold"),
    ("WingKFactor", 0.400, "scalar", "DESIGN", "Provisional neutral-axis K-factor for flat pattern"),
    ("WingBendAllowance", 0.373064, "length", "DERIVED", "45 deg x (inside radius + K x thickness)"),
    ("WingCornerRadius", 0.375, "length", "DESIGN", "Free-corner radius on each formed attachment flange"),
    ("WingHoleDiameter", 1.000, "length", "DESIGN", "Carabiner-friendly A-frame attachment hole diameter"),
    ("WingHoleCount", 3, "count", "DESIGN", "Separated attachment holes per formed side flange"),
    ("WingHolePitch", 1.250, "length", "DESIGN", "Fore/aft attachment-hole pitch; leaves 0.250 inch web between holes"),
    ("WingHoleAcross", 0.875, "length", "DESIGN", "Hole center past straight-flange tangent"),
    ("BushingOuterDiameter", 0.750, "length", "DESIGN", "Replaceable hinge bushing outside diameter"),
    ("BushingInnerDiameter", 0.635, "length", "DESIGN", "Hinge bushing inside diameter"),
    ("TabSideThickness", 0.250, "length", "REPORTED", "Original fabricated side-plate thickness"),
    ("TabSideHeight", 8.125, "length", "REPORTED", "Side height above tabernacle base top"),
    ("TabInsideWidth", 3.625, "length", "DERIVED", "TabBaseWidth - 2 TabSideThickness"),
    ("TabSlotLength", 3.750, "length", "REPORTED", "Corrected slot length"),
    ("TabSlotWidth", 0.438, "length", "DESIGN", "Midpoint of scan references; verify before release"),
    ("TabSlotLowerZ", 3.375, "length", "REPORTED", "Slot lower end above base top"),
    ("TabSlotCenterY", 0.375, "length", "DERIVED", "2.375 inches aft of forward edge"),
    ("TabTopCornerRadius", 0.250, "length", "REFERENCE", "Reference-only upper-corner approximation for retained tabernacle walls"),
    ("ShoeEnvelopeWidth", 2.750, "length", "REPORTED", "Reference-only maximum shoe width"),
    ("ShoeEnvelopeLength", 4.625, "length", "REPORTED", "Reference-only maximum shoe length"),
    ("ShoeEnvelopeHeight", 0.750, "length", "REPORTED", "Reference-only raised-wall height"),
    ("ShoeScanScale", 11.858998168, "length", "REFERENCE", "Uniform inches/raw-unit scale from reported 2 inch hole spacing"),
    ("CutterMargin", 0.250, "length", "DESIGN", "Boolean cutter extension"),
]

P = {name: value for name, value, _kind, _status, _description in PARAMETERS}

DOWEL_COORDINATE_EXPRESSIONS = (
    ("Parameters.DowelPatternA", "Parameters.DowelPatternB"),
    ("-Parameters.DowelPatternB", "Parameters.DowelPatternA"),
    ("-Parameters.DowelPatternA", "-Parameters.DowelPatternB"),
    ("Parameters.DowelPatternB", "-Parameters.DowelPatternA"),
)


def dowel_coordinates():
    """Return four positions related by successive 90-degree rotations."""
    a = P["DowelPatternA"]
    b = P["DowelPatternB"]
    return ((a, b), (-b, a), (-a, -b), (b, -a))


def inch(value: float) -> float:
    return value * MM_PER_IN


def expr(name: str) -> str:
    return f"Parameters.{name}"


def close_document(name: str) -> None:
    if name in App.listDocuments():
        App.closeDocument(name)


def add_parameter_sheet(doc: App.Document):
    sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
    sheet.Label = "Revision A Named Parameters"
    headers = ("Parameter", "Value", "Status", "Engineering definition")
    for column, value in zip(("A", "B", "C", "D"), headers):
        sheet.set(f"{column}1", value)
    for row, (name, value, kind, status, description) in enumerate(PARAMETERS, start=2):
        sheet.set(f"A{row}", name)
        if kind == "length":
            quantity = f"{value:.6f} in"
            # Spreadsheet treats a leading negative quantity as text unless it
            # is entered as a formula.
            sheet.set(f"B{row}", f"={quantity}" if value < 0 else quantity)
        elif kind == "angle":
            sheet.set(f"B{row}", f"{value:.6f} deg")
        else:
            sheet.set(f"B{row}", f"{value:.6f}")
        sheet.setAlias(f"B{row}", name)
        sheet.set(f"C{row}", status)
        sheet.set(f"D{row}", description)
    sheet.setColumnWidth("A", 25)
    sheet.setColumnWidth("B", 18)
    sheet.setColumnWidth("C", 14)
    sheet.setColumnWidth("D", 55)
    return sheet


def add_metadata(doc: App.Document, part_name: str, release_status: str):
    info = doc.addObject("App::FeaturePython", "EngineeringMetadata")
    info.Label = "Engineering Metadata"
    info.addProperty("App::PropertyString", "PartName", "Revision")
    info.addProperty("App::PropertyString", "Revision", "Revision")
    info.addProperty("App::PropertyString", "ReleaseStatus", "Revision")
    info.addProperty("App::PropertyString", "CoordinateSystem", "Revision")
    info.addProperty("App::PropertyString", "CompressionLoadPath", "Engineering")
    info.addProperty("App::PropertyString", "PinLoadIntent", "Engineering")
    info.addProperty("App::PropertyString", "MaterialBasis", "Engineering")
    info.addProperty("App::PropertyString", "ModelMethod", "Engineering")
    info.PartName = part_name
    info.Revision = "A"
    info.ReleaseStatus = release_status
    info.CoordinateSystem = (
        "Origin at shoe-hole midpoint on shoe mounting plane; "
        "X port/starboard, Y fore/aft (forward positive), Z up"
    )
    info.CompressionLoadPath = (
        "Upper plate lower bearing face to lower plate upper bearing face; "
        "hinge and lock pins are excluded from primary sailing compression"
    )
    info.PinLoadIntent = "Alignment, raising rotation, and closed-state retention only"
    info.MaterialBasis = (
        "Geometry model uses provisional 316L plate/barrel, polymer bushings, "
        "and galling-resistant pin recommendations; final selection requires loads"
    )
    info.ModelMethod = (
        "Standard Part primitives and Boolean features driven by Spreadsheet expressions; "
        "no sketches are used"
    )
    return info


def set_expression(obj, property_name: str, expression: str) -> None:
    obj.setExpression(property_name, expression)


def add_box(doc, name, lx, ly, lz, x, y, z, group=None):
    obj = doc.addObject("Part::Box", name)
    obj.Label = name.replace("_", " ")
    obj.Length = 1
    obj.Width = 1
    obj.Height = 1
    set_expression(obj, "Length", lx)
    set_expression(obj, "Width", ly)
    set_expression(obj, "Height", lz)
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    if group:
        group.addObject(obj)
    return obj


def add_box_rotated_y(doc, name, lx, ly, lz, x, y, z, angle, group=None):
    obj = doc.addObject("Part::Box", name)
    obj.Label = name.replace("_", " ")
    obj.Length = 1
    obj.Width = 1
    obj.Height = 1
    obj.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 1)
    set_expression(obj, "Length", lx)
    set_expression(obj, "Width", ly)
    set_expression(obj, "Height", lz)
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    set_expression(obj, "Placement.Rotation.Angle", angle)
    if group:
        group.addObject(obj)
    return obj


def add_cylinder_x(doc, name, diameter, length, x, y, z, group=None):
    obj = doc.addObject("Part::Cylinder", name)
    obj.Label = name.replace("_", " ")
    obj.Radius = 1
    obj.Height = 1
    obj.Angle = 360
    obj.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 90)
    set_expression(obj, "Radius", f"{diameter} / 2")
    set_expression(obj, "Height", length)
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    if group:
        group.addObject(obj)
    return obj


def add_cylinder_z(doc, name, diameter, height, x, y, z, group=None):
    obj = doc.addObject("Part::Cylinder", name)
    obj.Label = name.replace("_", " ")
    obj.Radius = 1
    obj.Height = 1
    obj.Angle = 360
    set_expression(obj, "Radius", f"{diameter} / 2")
    set_expression(obj, "Height", height)
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    if group:
        group.addObject(obj)
    return obj


def add_cylinder_rotated_y(doc, name, diameter, height, x, y, z, angle, group=None):
    obj = doc.addObject("Part::Cylinder", name)
    obj.Label = name.replace("_", " ")
    obj.Radius = 1
    obj.Height = 1
    obj.Angle = 360
    obj.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 1)
    set_expression(obj, "Radius", f"{diameter} / 2")
    set_expression(obj, "Height", height)
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    set_expression(obj, "Placement.Rotation.Angle", angle)
    if group:
        group.addObject(obj)
    return obj


def sector_rotation(side):
    """Map a partial Z-axis cylinder to a port or starboard Y-axis bend."""
    matrix = App.Matrix()
    if side == "Port":
        rows = ((0, -1, 0), (0, 0, 1), (-1, 0, 0))
    else:
        rows = ((0, 1, 0), (0, 0, -1), (-1, 0, 0))
    matrix.A11, matrix.A12, matrix.A13 = rows[0]
    matrix.A21, matrix.A22, matrix.A23 = rows[1]
    matrix.A31, matrix.A32, matrix.A33 = rows[2]
    return App.Rotation(matrix)


def add_bend_sector_cylinder(doc, name, radius, height, x, y, z, side, group=None):
    obj = doc.addObject("Part::Cylinder", name)
    obj.Label = name.replace("_", " ")
    obj.Radius = 1
    obj.Height = 1
    obj.Angle = 1
    obj.Placement.Rotation = sector_rotation(side)
    set_expression(obj, "Radius", radius)
    set_expression(obj, "Height", height)
    set_expression(obj, "Angle", expr("WingBendAngle"))
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    if group:
        group.addObject(obj)
    return obj


def aft_sector_rotation():
    """Map a partial Z-axis cylinder to the lower plate's aft X-axis bend."""
    matrix = App.Matrix()
    rows = ((0, 0, 1), (-1, 0, 0), (0, -1, 0))
    matrix.A11, matrix.A12, matrix.A13 = rows[0]
    matrix.A21, matrix.A22, matrix.A23 = rows[1]
    matrix.A31, matrix.A32, matrix.A33 = rows[2]
    return App.Rotation(matrix)


def add_aft_bend_sector_cylinder(doc, name, radius, height, x, y, z, group=None):
    obj = doc.addObject("Part::Cylinder", name)
    obj.Label = name.replace("_", " ")
    obj.Radius = 1
    obj.Height = 1
    obj.Angle = 1
    obj.Placement.Rotation = aft_sector_rotation()
    set_expression(obj, "Radius", radius)
    set_expression(obj, "Height", height)
    set_expression(obj, "Angle", expr("HingeSupportBendAngle"))
    set_expression(obj, "Placement.Base.x", x)
    set_expression(obj, "Placement.Base.y", y)
    set_expression(obj, "Placement.Base.z", z)
    if group:
        group.addObject(obj)
    return obj


def wing_geometry_expressions(side):
    """Return the rotation and tangent base of a straight formed flange."""
    if side == "Port":
        angle = "Parameters.WingBendAngle - 180 deg"
        base_x = (
            "-Parameters.LowerWidth / 2 - Parameters.WingInsideBendRadius * "
            "sin(Parameters.WingBendAngle)"
        )
        base_z = (
            "-Parameters.TabBaseThickness - Parameters.UpperThickness + Parameters.WingInsideBendRadius - "
            "Parameters.WingInsideBendRadius * cos(Parameters.WingBendAngle)"
        )
    else:
        angle = "-Parameters.WingBendAngle"
        base_x = (
            "Parameters.LowerWidth / 2 + "
            "(Parameters.WingInsideBendRadius + Parameters.WingThickness) * "
            "sin(Parameters.WingBendAngle)"
        )
        base_z = (
            "-Parameters.TabBaseThickness - Parameters.UpperThickness + Parameters.WingInsideBendRadius - "
            "(Parameters.WingInsideBendRadius + Parameters.WingThickness) * "
            "cos(Parameters.WingBendAngle)"
        )
    return angle, base_x, base_z


def local_x_offset_expressions(base_x, base_z, angle, offset):
    """Move a flange primitive along its rotated local X direction."""
    x = f"({base_x}) + cos({angle}) * ({offset})"
    z = f"({base_z}) - sin({angle}) * ({offset})"
    return x, z


def add_fuse(doc, name, shapes):
    obj = doc.addObject("Part::MultiFuse", name)
    obj.Label = name.replace("_", " ")
    obj.Shapes = shapes
    obj.Refine = True
    return obj


def add_cut(doc, name, base, tool):
    obj = doc.addObject("Part::Cut", name)
    obj.Label = name.replace("_", " ")
    obj.Base = base
    obj.Tool = tool
    obj.Refine = True
    return obj


def set_view(obj, color=None, transparency=None, visible=None):
    """Apply presentation settings when the GUI module is available."""
    if not App.GuiUp or obj.ViewObject is None:
        return
    if color is not None:
        obj.ViewObject.ShapeColor = color
    if transparency is not None:
        obj.ViewObject.Transparency = transparency
    if visible is not None:
        obj.ViewObject.Visibility = visible


def add_knuckle_segment(doc, index, owner, construction):
    prefix = f"{owner}_Knuckle_{index + 1}"
    x_start = (
        f"-Parameters.KnuckleSpan / 2 + {index} * "
        "(Parameters.KnuckleWidth + Parameters.KnuckleGap)"
    )
    barrel = add_cylinder_x(
        doc,
        f"{prefix}_Barrel",
        expr("KnuckleOuterDiameter"),
        expr("KnuckleWidth"),
        x_start,
        expr("HingeAxisY"),
        expr("HingeAxisZ"),
        construction,
    )
    if owner == "Lower":
        web_y = "Parameters.HingeAxisY"
        web_length = (
            "-Parameters.UpperLength / 2 - Parameters.HingeAxisY"
        )
        web_z = (
            "-Parameters.TabBaseThickness - Parameters.UpperThickness - "
            "Parameters.LowerThickness"
        )
        web_height = (
            "Parameters.HingeAxisZ + Parameters.TabBaseThickness + "
            "Parameters.UpperThickness + Parameters.LowerThickness"
        )
    else:
        web_y = "Parameters.HingeAxisY"
        web_length = (
            "-Parameters.UpperLength / 2 + Parameters.HingeWebOverlap - "
            "Parameters.HingeAxisY"
        )
        web_z = "-Parameters.TabBaseThickness - Parameters.UpperThickness"
        web_height = "Parameters.UpperThickness"
    web = add_box(
        doc,
        f"{prefix}_Web",
        expr("KnuckleWidth"),
        web_length,
        web_height,
        x_start,
        web_y,
        web_z,
        construction,
    )
    return barrel, web


def build_lower_document():
    name = "LowerHinge"
    close_document(name)
    doc = App.newDocument(name)
    add_parameter_sheet(doc)
    add_metadata(doc, "Lower formed hinge plate and welded attachments", "REVISION A - ENGINEERING HOLD")
    construction = doc.addObject("App::DocumentObjectGroup", "Construction")
    construction.Label = "Parametric Construction"

    plate = add_box(
        doc,
        "Lower_Plate_Blank",
        expr("LowerWidth"),
        expr("LowerLength"),
        expr("LowerThickness"),
        "-Parameters.LowerWidth / 2",
        "-Parameters.LowerLength / 2",
        "-Parameters.TabBaseThickness - Parameters.UpperThickness - Parameters.LowerThickness",
        construction,
    )
    solids = [plate]

    for index in (0, 2, 4):
        solids.extend(add_knuckle_segment(doc, index, "Lower", construction))

    # Two lower clevis ears alternate around the upper center locking lug.
    left_x = (
        "-Parameters.LockLugWidth / 2 - Parameters.LockAxialGap - "
        "Parameters.LockEarWidth"
    )
    right_x = "Parameters.LockLugWidth / 2 + Parameters.LockAxialGap"
    for side, x_start in (("Port", left_x), ("Starboard", right_x)):
        barrel = add_cylinder_x(
            doc,
            f"Lower_Lock_{side}_Barrel",
            expr("LockOuterDiameter"),
            expr("LockEarWidth"),
            x_start,
            expr("LockAxisY"),
            expr("LockAxisZ"),
            construction,
        )
        web = add_box(
            doc,
            f"Lower_Lock_{side}_Web",
            expr("LockEarWidth"),
            (
                "Parameters.LockAxisY - Parameters.LowerLength / 2"
            ),
            (
                "Parameters.LockAxisZ + Parameters.TabBaseThickness + "
                "Parameters.UpperThickness + Parameters.LowerThickness"
            ),
            x_start,
            "Parameters.LowerLength / 2",
            "-Parameters.TabBaseThickness - Parameters.UpperThickness - Parameters.LowerThickness",
            construction,
        )
        solids.extend((barrel, web))

    # The A-frame interfaces use true tangent bends and integral straight legs.
    for side in ("Port", "Starboard"):
        bend_center_x = (
            "-Parameters.LowerWidth / 2" if side == "Port"
            else "Parameters.LowerWidth / 2"
        )
        if side == "Port":
            outer_y = "-Parameters.WingForeAftLength / 2"
            inner_y = (
                "-Parameters.WingForeAftLength / 2 - Parameters.CutterMargin"
            )
        else:
            outer_y = "Parameters.WingForeAftLength / 2"
            inner_y = (
                "Parameters.WingForeAftLength / 2 + Parameters.CutterMargin"
            )
        bend_center_z = (
            "-Parameters.TabBaseThickness - Parameters.UpperThickness + "
            "Parameters.WingInsideBendRadius"
        )
        outer_sector = add_bend_sector_cylinder(
            doc,
            f"Formed_Bend_{side}_Outer",
            "Parameters.WingInsideBendRadius + Parameters.WingThickness",
            expr("WingForeAftLength"),
            bend_center_x,
            outer_y,
            bend_center_z,
            side,
            construction,
        )
        inner_sector = add_bend_sector_cylinder(
            doc,
            f"Formed_Bend_{side}_Inner_Cutter",
            expr("WingInsideBendRadius"),
            "Parameters.WingForeAftLength + 2 * Parameters.CutterMargin",
            bend_center_x,
            inner_y,
            bend_center_z,
            side,
            construction,
        )
        bend = add_cut(
            doc,
            f"Formed_Bend_{side}",
            outer_sector,
            inner_sector,
        )
        solids.append(bend)
        angle, base_x, base_z = wing_geometry_expressions(side)
        wing_main = add_box_rotated_y(
            doc,
            f"Formed_Wing_{side}_Main",
            "Parameters.WingFlangeWidth - Parameters.WingCornerRadius",
            expr("WingForeAftLength"),
            expr("WingThickness"),
            base_x,
            "-Parameters.WingForeAftLength / 2",
            base_z,
            angle,
            construction,
        )
        corner_center_offset = (
            "Parameters.WingFlangeWidth - Parameters.WingCornerRadius"
        )
        corner_x, corner_z = local_x_offset_expressions(
            base_x, base_z, angle, corner_center_offset
        )
        outer_web = add_box_rotated_y(
            doc,
            f"Formed_Wing_{side}_Outer_Web",
            expr("WingCornerRadius"),
            "Parameters.WingForeAftLength - 2 * Parameters.WingCornerRadius",
            expr("WingThickness"),
            corner_x,
            "-Parameters.WingForeAftLength / 2 + Parameters.WingCornerRadius",
            corner_z,
            angle,
            construction,
        )
        wing_pieces = [wing_main, outer_web]
        for corner_name, corner_y in (
            (
                "Aft",
                "-Parameters.WingForeAftLength / 2 + Parameters.WingCornerRadius",
            ),
            (
                "Forward",
                "Parameters.WingForeAftLength / 2 - Parameters.WingCornerRadius",
            ),
        ):
            wing_pieces.append(
                add_cylinder_rotated_y(
                    doc,
                    f"Formed_Wing_{side}_Corner_{corner_name}",
                    "2 * Parameters.WingCornerRadius",
                    expr("WingThickness"),
                    corner_x,
                    corner_y,
                    corner_z,
                    angle,
                    construction,
                )
            )
        wing = add_fuse(doc, f"Formed_Wing_{side}", wing_pieces)
        solids.append(wing)

    # The aft edge is part of the lower laser-cut blank and folds upward 90
    # degrees. Circular windows clear the two moving upper knuckles, while the
    # three remaining segments back and support the lower barrels.
    hinge_support_center_z = (
        "-Parameters.TabBaseThickness - Parameters.UpperThickness + "
        "Parameters.HingeSupportInsideBendRadius"
    )
    hinge_support_bend_outer = add_aft_bend_sector_cylinder(
        doc,
        "Formed_Bend_Aft_Outer",
        "Parameters.HingeSupportInsideBendRadius + Parameters.LowerThickness",
        expr("LowerWidth"),
        "-Parameters.LowerWidth / 2",
        "-Parameters.LowerLength / 2",
        hinge_support_center_z,
        construction,
    )
    hinge_support_bend_inner = add_aft_bend_sector_cylinder(
        doc,
        "Formed_Bend_Aft_Inner_Cutter",
        expr("HingeSupportInsideBendRadius"),
        "Parameters.LowerWidth + 2 * Parameters.CutterMargin",
        "-Parameters.LowerWidth / 2 - Parameters.CutterMargin",
        "-Parameters.LowerLength / 2",
        hinge_support_center_z,
        construction,
    )
    hinge_support_bend = add_cut(
        doc,
        "Formed_Bend_Aft",
        hinge_support_bend_outer,
        hinge_support_bend_inner,
    )
    hinge_support_flange = add_box(
        doc,
        "Formed_Hinge_Support_Flange",
        expr("LowerWidth"),
        expr("LowerThickness"),
        expr("HingeSupportFlangeHeight"),
        "-Parameters.LowerWidth / 2",
        (
            "-Parameters.LowerLength / 2 - "
            "Parameters.HingeSupportInsideBendRadius - Parameters.LowerThickness"
        ),
        hinge_support_center_z,
        construction,
    )
    solids.extend((hinge_support_bend, hinge_support_flange))

    fused = add_fuse(doc, "Lower_Weldment_Unmachined", solids)

    cutters = []
    through_z = (
        "-Parameters.TabBaseThickness - Parameters.UpperThickness - "
        "Parameters.LowerThickness - Parameters.CutterMargin"
    )
    through_height = "Parameters.LowerThickness + 2 * Parameters.CutterMargin"
    for ix, x_sign in enumerate((-1, 1), start=1):
        for iy, y_sign in enumerate((-1, 1), start=1):
            x = f"{x_sign} * Parameters.DeckHoleSpanX / 2"
            y = f"{y_sign} * Parameters.DeckHoleSpanY / 2"
            cutters.append(
                add_cylinder_z(
                    doc,
                    f"Deck_Through_Cutter_{ix}_{iy}",
                    expr("DeckHoleDiameter"),
                    through_height,
                    x,
                    y,
                    through_z,
                    construction,
                )
            )
            cutters.append(
                add_cylinder_z(
                    doc,
                    f"Deck_Counterbore_Cutter_{ix}_{iy}",
                    expr("DeckCounterboreDiameter"),
                    "Parameters.DeckCounterboreDepth + Parameters.CutterMargin",
                    x,
                    y,
                    "-Parameters.TabBaseThickness - Parameters.UpperThickness - "
                    "Parameters.DeckCounterboreDepth",
                    construction,
                )
            )

    for index, (x_expression, y_expression) in enumerate(DOWEL_COORDINATE_EXPRESSIONS, start=1):
        cutters.append(
            add_cylinder_z(
                doc,
                f"Dowel_Seat_Cutter_{index}",
                expr("DowelDiameter"),
                "Parameters.DowelLowerEmbed + Parameters.CutterMargin",
                x_expression,
                y_expression,
                "-Parameters.TabBaseThickness - Parameters.UpperThickness - "
                "Parameters.DowelLowerEmbed",
                construction,
            )
        )

    cutters.append(
        add_cylinder_x(
            doc,
            "Hinge_Bore_Cutter",
            expr("KnuckleBoreDiameter"),
            "Parameters.KnuckleSpan + 2 * Parameters.CutterMargin",
            "-Parameters.KnuckleSpan / 2 - Parameters.CutterMargin",
            expr("HingeAxisY"),
            expr("HingeAxisZ"),
            construction,
        )
    )
    for index in (1, 3):
        x_start = (
            f"-Parameters.KnuckleSpan / 2 + {index} * "
            "(Parameters.KnuckleWidth + Parameters.KnuckleGap) - "
            "Parameters.HingeSupportClearance"
        )
        cutters.append(
            add_cylinder_x(
                doc,
                f"Hinge_Support_Upper_Knuckle_Clearance_{index + 1}",
                (
                    "Parameters.KnuckleOuterDiameter + "
                    "2 * Parameters.HingeSupportClearance"
                ),
                "Parameters.KnuckleWidth + 2 * Parameters.HingeSupportClearance",
                x_start,
                expr("HingeAxisY"),
                expr("HingeAxisZ"),
                construction,
            )
        )
    cutters.append(
        add_cylinder_x(
            doc,
            "Lock_Bore_Cutter",
            expr("LockBoreDiameter"),
            (
                "Parameters.LockLugWidth + 2 * Parameters.LockEarWidth + "
                "2 * Parameters.LockAxialGap + 2 * Parameters.CutterMargin"
            ),
            (
                "-Parameters.LockLugWidth / 2 - Parameters.LockAxialGap - "
                "Parameters.LockEarWidth - Parameters.CutterMargin"
            ),
            expr("LockAxisY"),
            expr("LockAxisZ"),
            construction,
        )
    )
    for side in ("Port", "Starboard"):
        angle, base_x, base_z = wing_geometry_expressions(side)
        hole_u = "Parameters.WingHoleAcross"
        cutter_x = (
            f"({base_x}) + cos({angle}) * ({hole_u}) - "
            f"sin({angle}) * Parameters.CutterMargin"
        )
        cutter_z = (
            f"({base_z}) - sin({angle}) * ({hole_u}) - "
            f"cos({angle}) * Parameters.CutterMargin"
        )
        for hole_index in range(int(P["WingHoleCount"])):
            pitch_factor = hole_index - (P["WingHoleCount"] - 1) / 2
            cutters.append(
                add_cylinder_rotated_y(
                doc,
                f"Wing_Hole_Cutter_{side}_{hole_index + 1}",
                expr("WingHoleDiameter"),
                "Parameters.WingThickness + 2 * Parameters.CutterMargin",
                cutter_x,
                f"{pitch_factor:.6f} * Parameters.WingHolePitch",
                cutter_z,
                angle,
                construction,
            )
            )

    cutter_fuse = add_fuse(doc, "Lower_Machining_Cutters", cutters)
    final = add_cut(doc, "LowerHinge_REV_A", fused, cutter_fuse)
    final.Label = "LOWER HINGE REV A - ENGINEERING HOLD"
    final.addProperty("App::PropertyString", "BearingFace", "Engineering")
    final.addProperty("App::PropertyString", "Fabrication", "Engineering")
    final.BearingFace = "Machine upper face flat; it is the primary compression stop"
    final.Fabrication = (
        "Laser-cut lower blank with integral 45-degree side flanges and 90-degree "
        "aft hinge-support upfold; TIG-weld barrels/webs to the upfold; machine "
        "bearing face and line-bore after welding"
    )
    set_view(final, color=(0.69, 0.72, 0.75))
    set_view(construction, visible=False)
    doc.recompute()
    path = CAD_DIR / "LowerHinge.FCStd"
    doc.recompute()
    doc.saveAs(str(path))
    Part.export([final], str(STEP_DIR / "LowerHinge_REV_A.step"))
    return doc, final


def build_upper_document():
    name = "UpperHinge"
    close_document(name)
    doc = App.newDocument(name)
    add_parameter_sheet(doc)
    add_metadata(doc, "Full-size upper hinge leaf with tabernacle-isolated knuckle webs", "REVISION A - ENGINEERING HOLD")
    construction = doc.addObject("App::DocumentObjectGroup", "Construction")
    construction.Label = "Parametric Construction"

    plate = add_box(
        doc,
        "Upper_Plate_Blank",
        expr("UpperWidth"),
        expr("UpperLength"),
        expr("UpperThickness"),
        "-Parameters.UpperWidth / 2",
        "-Parameters.UpperLength / 2",
        "-Parameters.TabBaseThickness - Parameters.UpperThickness",
        construction,
    )
    solids = [plate]
    for index in (1, 3):
        solids.extend(add_knuckle_segment(doc, index, "Upper", construction))

    lock_barrel = add_cylinder_x(
        doc,
        "Upper_Lock_Center_Barrel",
        expr("LockOuterDiameter"),
        expr("LockLugWidth"),
        "-Parameters.LockLugWidth / 2",
        expr("LockAxisY"),
        expr("LockAxisZ"),
        construction,
    )
    lock_web = add_box(
        doc,
        "Upper_Lock_Center_Web",
        expr("LockLugWidth"),
        (
            "Parameters.LockAxisY - "
            "(Parameters.UpperLength / 2 - Parameters.LockWebOverlap)"
        ),
        (
            "Parameters.LockAxisZ + Parameters.TabBaseThickness + "
            "Parameters.UpperThickness"
        ),
        "-Parameters.LockLugWidth / 2",
        "Parameters.UpperLength / 2 - Parameters.LockWebOverlap",
        "-Parameters.TabBaseThickness - Parameters.UpperThickness",
        construction,
    )
    solids.extend((lock_barrel, lock_web))
    fused = add_fuse(doc, "Upper_Weldment_Unmachined", solids)

    cutters = []
    through_z = (
        "-Parameters.TabBaseThickness - Parameters.UpperThickness - "
        "Parameters.CutterMargin"
    )
    through_height = "Parameters.UpperThickness + 2 * Parameters.CutterMargin"
    for index, y_sign in enumerate((-1, 1), start=1):
        cutters.append(
            add_cylinder_z(
                doc,
                f"Shoe_Hole_Cutter_{index}",
                expr("ShoeHoleDiameter"),
                through_height,
                "0 in",
                f"{y_sign} * Parameters.ShoeHoleSpacing / 2",
                through_z,
                construction,
            )
        )
    for index, (x_expression, y_expression) in enumerate(DOWEL_COORDINATE_EXPRESSIONS, start=1):
        cutters.append(
            add_cylinder_z(
                doc,
                f"Dowel_Receiver_Cutter_{index}",
                expr("DowelReceiverDiameter"),
                through_height,
                x_expression,
                y_expression,
                through_z,
                construction,
            )
        )
    cutters.append(
        add_cylinder_x(
            doc,
            "Hinge_Bore_Cutter",
            expr("KnuckleBoreDiameter"),
            "Parameters.KnuckleSpan + 2 * Parameters.CutterMargin",
            "-Parameters.KnuckleSpan / 2 - Parameters.CutterMargin",
            expr("HingeAxisY"),
            expr("HingeAxisZ"),
            construction,
        )
    )
    cutters.append(
        add_cylinder_x(
            doc,
            "Lock_Bore_Cutter",
            expr("LockBoreDiameter"),
            "Parameters.LockLugWidth + 2 * Parameters.CutterMargin",
            "-Parameters.LockLugWidth / 2 - Parameters.CutterMargin",
            expr("LockAxisY"),
            expr("LockAxisZ"),
            construction,
        )
    )
    cutter_fuse = add_fuse(doc, "Upper_Machining_Cutters", cutters)
    final = add_cut(doc, "UpperHinge_REV_A", fused, cutter_fuse)
    final.Label = "UPPER HINGE LEAF REV A - ENGINEERING HOLD"
    final.addProperty("App::PropertyString", "BearingFace", "Engineering")
    final.addProperty("App::PropertyString", "Fabrication", "Engineering")
    final.BearingFace = "Machine lower face flat; it is the closed positive stop and compression bearing"
    final.Fabrication = (
        "Machine the hinge leaf with knuckle webs confined to its exposed aft extension; "
        "retain positive clearance from the centered existing tabernacle footprint"
    )
    set_view(final, color=(0.84, 0.86, 0.88))
    set_view(construction, visible=False)
    doc.recompute()
    path = CAD_DIR / "UpperHinge.FCStd"
    doc.saveAs(str(path))
    Part.export([final], str(STEP_DIR / "UpperHinge_REV_A.step"))
    return doc, final


def make_pin_shape(diameter, length, head_diameter, head_thickness, retainer_hole):
    radius = inch(diameter / 2)
    shaft = Part.makeCylinder(radius, inch(length), App.Vector(-inch(length) / 2, 0, 0), App.Vector(1, 0, 0))
    head = Part.makeCylinder(
        inch(head_diameter / 2),
        inch(head_thickness),
        App.Vector(-inch(length) / 2 - inch(head_thickness), 0, 0),
        App.Vector(1, 0, 0),
    )
    pin = shaft.fuse(head)
    hole_x = inch(length) / 2 - inch(0.180)
    cross = Part.makeCylinder(
        inch(retainer_hole / 2),
        inch(diameter * 2),
        App.Vector(hole_x, -inch(diameter), 0),
        App.Vector(0, 1, 0),
    )
    return pin.cut(cross)


def make_bushing_shape(width):
    outer = Part.makeCylinder(
        inch(P["BushingOuterDiameter"] / 2),
        inch(width),
        App.Vector(0, 0, 0),
        App.Vector(1, 0, 0),
    )
    inner = Part.makeCylinder(
        inch(P["BushingInnerDiameter"] / 2),
        inch(width + 0.020),
        App.Vector(-inch(0.010), 0, 0),
        App.Vector(1, 0, 0),
    )
    return outer.cut(inner)


def make_tabernacle_side_shape(x_center):
    x0 = x_center - P["TabSideThickness"] / 2
    radius = P["TabTopCornerRadius"]
    plate = Part.makeBox(
        inch(P["TabSideThickness"]),
        inch(P["TabBaseLength"]),
        inch(P["TabSideHeight"] - radius),
        App.Vector(inch(x0), -inch(P["TabBaseLength"] / 2), 0),
    )
    plate = plate.fuse(
        Part.makeBox(
            inch(P["TabSideThickness"]),
            inch(P["TabBaseLength"] - 2 * radius),
            inch(radius),
            App.Vector(
                inch(x0),
                -inch(P["TabBaseLength"] / 2 - radius),
                inch(P["TabSideHeight"] - radius),
            ),
        )
    )
    for y_center in (
        -P["TabBaseLength"] / 2 + radius,
        P["TabBaseLength"] / 2 - radius,
    ):
        plate = plate.fuse(
            Part.makeCylinder(
                inch(radius),
                inch(P["TabSideThickness"]),
                App.Vector(
                    inch(x0),
                    inch(y_center),
                    inch(P["TabSideHeight"] - radius),
                ),
                App.Vector(1, 0, 0),
            )
        )
    slot_center_z = P["TabSlotLowerZ"] + P["TabSlotLength"] / 2
    straight = P["TabSlotLength"] - P["TabSlotWidth"]
    cutter = Part.makeBox(
        inch(P["TabSideThickness"] + 0.200),
        inch(P["TabSlotWidth"]),
        inch(straight),
        App.Vector(
            inch(x0 - 0.100),
            inch(P["TabSlotCenterY"] - P["TabSlotWidth"] / 2),
            inch(slot_center_z - straight / 2),
        ),
    )
    for z_center in (slot_center_z - straight / 2, slot_center_z + straight / 2):
        cutter = cutter.fuse(
            Part.makeCylinder(
                inch(P["TabSlotWidth"] / 2),
                inch(P["TabSideThickness"] + 0.200),
                App.Vector(inch(x0 - 0.100), inch(P["TabSlotCenterY"]), inch(z_center)),
                App.Vector(1, 0, 0),
            )
        )
    return plate.cut(cutter).removeSplitter()


def make_existing_tabernacle_base_shape():
    """Represent the intact existing bottom plate as a separate retained part."""
    plate = Part.makeBox(
        inch(P["TabBaseWidth"]),
        inch(P["TabBaseLength"]),
        inch(P["TabBaseThickness"]),
        App.Vector(
            -inch(P["TabBaseWidth"] / 2),
            -inch(P["TabBaseLength"] / 2),
            -inch(P["TabBaseThickness"]),
        ),
    )
    cutters = []
    for y_sign in (-1, 1):
        cutters.append(
            Part.makeCylinder(
                inch(P["ShoeHoleDiameter"] / 2),
                inch(P["TabBaseThickness"] + 0.200),
                App.Vector(
                    0,
                    inch(y_sign * P["ShoeHoleSpacing"] / 2),
                    -inch(P["TabBaseThickness"] + 0.100),
                ),
            )
        )
    return plate.cut(Part.makeCompound(cutters)).removeSplitter()


def rotation_about_x_matrix(angle_degrees, pivot_y, pivot_z):
    to_origin = App.Matrix()
    to_origin.move(App.Vector(0, -pivot_y, -pivot_z))
    rotation = App.Matrix()
    rotation.rotateX(math.radians(angle_degrees))
    from_origin = App.Matrix()
    from_origin.move(App.Vector(0, pivot_y, pivot_z))
    return from_origin.multiply(rotation.multiply(to_origin))


def make_registered_shoe_mesh():
    """Scale and register the segmented shoe surface in project coordinates."""
    registration = json.loads(SHOE_REGISTRATION_PATH.read_text(encoding="ascii"))
    segmentation = json.loads(SHOE_SEGMENTATION_PATH.read_text(encoding="ascii"))
    holes = registration["mesh_projection"]["ordered_hole_centers_raw"]
    upper_x, upper_z = holes["upper_mount"]
    lower_x, lower_z = holes["lower_mount"]
    delta_x = upper_x - lower_x
    delta_z = upper_z - lower_z
    raw_spacing = math.hypot(delta_x, delta_z)
    forward_x = delta_x / raw_spacing
    forward_z = delta_z / raw_spacing
    starboard_x = forward_z
    starboard_z = -forward_x
    midpoint_x = (upper_x + lower_x) / 2
    midpoint_z = (upper_z + lower_z) / 2
    plane_a, plane_b, plane_c = segmentation["paper_detection"][
        "plane_coefficients_a_b_c"
    ]
    scale_mm = inch(P["ShoeScanScale"])

    matrix = App.Matrix()
    matrix.A11 = scale_mm * starboard_x
    matrix.A12 = 0
    matrix.A13 = scale_mm * starboard_z
    matrix.A14 = -scale_mm * (
        starboard_x * midpoint_x + starboard_z * midpoint_z
    )
    matrix.A21 = scale_mm * forward_x
    matrix.A22 = 0
    matrix.A23 = scale_mm * forward_z
    matrix.A24 = -scale_mm * (
        forward_x * midpoint_x + forward_z * midpoint_z
    )
    matrix.A31 = -scale_mm * plane_a
    matrix.A32 = scale_mm
    matrix.A33 = -scale_mm * plane_b
    matrix.A34 = -scale_mm * plane_c

    shoe_mesh = Mesh.Mesh(str(SHOE_SCAN_PATH))
    shoe_mesh.transform(matrix)
    metadata = {
        "source": str(SHOE_SCAN_PATH.relative_to(ROOT)),
        "registration": str(SHOE_REGISTRATION_PATH.relative_to(ROOT)),
        "segmentation": str(SHOE_SEGMENTATION_PATH.relative_to(ROOT)),
        "facet_count": shoe_mesh.CountFacets,
        "raw_hole_spacing": raw_spacing,
        "registered_hole_spacing_in": raw_spacing * P["ShoeScanScale"],
    }
    return shoe_mesh, metadata


def add_shoe_reference_properties(obj, metadata):
    obj.addProperty("App::PropertyString", "Status", "Engineering")
    obj.addProperty("App::PropertyString", "SourceMesh", "Engineering")
    obj.addProperty("App::PropertyString", "RegistrationReport", "Engineering")
    obj.addProperty("App::PropertyString", "ScaleBasis", "Engineering")
    obj.addProperty("App::PropertyInteger", "FacetCount", "Engineering")
    obj.Status = "SCAN-DERIVED REFERENCE SURFACE - NOT A FABRICATION SOLID"
    obj.SourceMesh = metadata["source"]
    obj.RegistrationReport = metadata["registration"]
    obj.ScaleBasis = "Uniform scale from reported 2.000 inch mounting-hole spacing"
    obj.FacetCount = metadata["facet_count"]


def build_shoe_document():
    name = "Shoe"
    close_document(name)
    doc = App.newDocument(name)
    add_parameter_sheet(doc)
    add_metadata(doc, "Existing cast mast shoe scan reference", "REVISION A - REFERENCE ONLY")
    shoe_mesh, metadata = make_registered_shoe_mesh()
    shoe = doc.addObject("Mesh::Feature", "Mast_Shoe_Scan_Reference")
    shoe.Label = "Existing Cast Mast Shoe - Registered Scan"
    shoe.Mesh = shoe_mesh
    add_shoe_reference_properties(shoe, metadata)
    set_view(shoe, color=(0.48, 0.50, 0.52), transparency=4)
    doc.recompute()
    doc.saveAs(str(CAD_DIR / "Shoe.FCStd"))
    return doc, shoe_mesh, metadata


def transform_about_x(shape, angle_degrees, pivot_y, pivot_z):
    return shape.transformGeometry(
        rotation_about_x_matrix(angle_degrees, pivot_y, pivot_z)
    )


def build_assembly(lower_final, upper_final, shoe_mesh, shoe_metadata):
    name = "Assembly"
    close_document(name)
    doc = App.newDocument(name)
    add_parameter_sheet(doc)
    add_metadata(doc, "Tempest mast hinge closed assembly", "REVISION A - ENGINEERING HOLD")

    closed = doc.addObject("App::DocumentObjectGroup", "Closed_Assembly")
    closed.Label = "Closed Sailing Position"
    motion = doc.addObject("App::DocumentObjectGroup", "Raised_90_Reference")
    motion.Label = "90 Degree Motion Reference"

    lower = doc.addObject("Part::Feature", "Lower_Hinge")
    lower.Label = "Lower Hinge"
    lower.Shape = lower_final.Shape.copy()
    set_view(lower, color=(0.66, 0.69, 0.72))
    closed.addObject(lower)

    upper = doc.addObject("Part::Feature", "Upper_Hinge")
    upper.Label = "Upper Hinge Leaf"
    upper.Shape = upper_final.Shape.copy()
    set_view(upper, color=(0.82, 0.84, 0.87))
    closed.addObject(upper)

    hinge_pin = doc.addObject("Part::Feature", "Hinge_Pin")
    hinge_pin.Label = "Removable 5/8 inch Hinge Pin"
    hinge_pin.Shape = make_pin_shape(
        P["HingePinDiameter"],
        P["HingePinLength"],
        P["HingePinHeadDiameter"],
        P["HingePinHeadThickness"],
        P["HingePinRetainerHole"],
    )
    hinge_pin.Placement.Base = App.Vector(0, inch(P["HingeAxisY"]), inch(P["HingeAxisZ"]))
    set_view(hinge_pin, color=(0.36, 0.39, 0.42))
    closed.addObject(hinge_pin)

    lock_pin = doc.addObject("Part::Feature", "Forward_Lock_Pin")
    lock_pin.Label = "Removable 1/2 inch Forward Lock Pin"
    lock_pin.Shape = make_pin_shape(
        P["LockPinDiameter"],
        P["LockPinLength"],
        P["LockPinHeadDiameter"],
        P["LockPinHeadThickness"],
        P["LockPinRetainerHole"],
    )
    lock_pin.Placement.Base = App.Vector(0, inch(P["LockAxisY"]), inch(P["LockAxisZ"]))
    set_view(lock_pin, color=(0.36, 0.39, 0.42))
    closed.addObject(lock_pin)

    # Bushings occupy each alternating knuckle and separate the pin from the barrel.
    for index in range(5):
        bushing = doc.addObject("Part::Feature", f"Hinge_Bushing_{index + 1}")
        bushing.Label = f"Replaceable Hinge Bushing {index + 1}"
        bushing.Shape = make_bushing_shape(P["KnuckleWidth"])
        x = -P["KnuckleSpan"] / 2 + index * (P["KnuckleWidth"] + P["KnuckleGap"])
        bushing.Placement.Base = App.Vector(inch(x), inch(P["HingeAxisY"]), inch(P["HingeAxisZ"]))
        set_view(bushing, color=(0.78, 0.70, 0.36))
        closed.addObject(bushing)

    for index, (x, y) in enumerate(dowel_coordinates(), start=1):
        dowel = doc.addObject("Part::Feature", f"Locating_Dowel_{index}")
        dowel.Label = f"Vertical Locating Dowel {index}"
        dowel.Shape = Part.makeCylinder(
            inch(P["DowelDiameter"] / 2),
            inch(P["DowelLowerEmbed"] + P["DowelUpperEmbed"]),
            App.Vector(
                inch(x),
                inch(y),
                -inch(
                    P["TabBaseThickness"]
                    + P["UpperThickness"]
                    + P["DowelLowerEmbed"]
                ),
            ),
        )
        set_view(dowel, color=(0.42, 0.45, 0.48))
        closed.addObject(dowel)

    # The complete existing tabernacle remains intact and mounts on this leaf.
    tab_shapes = []
    tab_base = doc.addObject("Part::Feature", "Existing_Tabernacle_Base")
    tab_base.Label = "Existing Tabernacle Bottom Plate - Retained"
    tab_base.Shape = make_existing_tabernacle_base_shape()
    tab_base.addProperty("App::PropertyString", "Status", "Engineering")
    tab_base.Status = "EXISTING PART - REPORTED-DIMENSION REFERENCE"
    set_view(tab_base, color=(0.64, 0.47, 0.27))
    closed.addObject(tab_base)
    tab_shapes.append(tab_base.Shape.copy())

    side_center = P["TabInsideWidth"] / 2 + P["TabSideThickness"] / 2
    for side, x_center in (("Port", -side_center), ("Starboard", side_center)):
        side_obj = doc.addObject("Part::Feature", f"Tabernacle_Side_{side}")
        side_obj.Label = f"Existing Tabernacle Side Plate - {side}"
        side_obj.Shape = make_tabernacle_side_shape(x_center)
        side_obj.addProperty("App::PropertyString", "Status", "Engineering")
        side_obj.Status = "EXISTING PART - REPORTED-DIMENSION REFERENCE"
        set_view(side_obj, color=(0.73, 0.56, 0.32))
        closed.addObject(side_obj)
        tab_shapes.append(side_obj.Shape.copy())

    shoe = doc.addObject("Mesh::Feature", "Shoe_Scan_Reference")
    shoe.Label = "Existing Cast Mast Shoe - Registered Scan"
    shoe.Mesh = shoe_mesh.copy()
    add_shoe_reference_properties(shoe, shoe_metadata)
    set_view(shoe, color=(0.48, 0.50, 0.52), transparency=4)
    closed.addObject(shoe)

    moving_shapes = [upper.Shape.copy()] + tab_shapes
    raised_shape = Part.makeCompound(moving_shapes)
    raised_shape = transform_about_x(
        raised_shape,
        90,
        inch(P["HingeAxisY"]),
        inch(P["HingeAxisZ"]),
    )
    raised = doc.addObject("Part::Feature", "Upper_Assembly_Raised_90")
    raised.Label = "Upper Assembly at 90 Degrees"
    raised.Shape = raised_shape
    set_view(raised, color=(0.36, 0.55, 0.78), transparency=65)
    motion.addObject(raised)
    raised_shoe_mesh = shoe_mesh.copy()
    raised_shoe_mesh.transform(
        rotation_about_x_matrix(
            90,
            inch(P["HingeAxisY"]),
            inch(P["HingeAxisZ"]),
        )
    )
    raised_shoe = doc.addObject("Mesh::Feature", "Shoe_Scan_Raised_90")
    raised_shoe.Label = "Existing Cast Mast Shoe at 90 Degrees"
    raised_shoe.Mesh = raised_shoe_mesh
    add_shoe_reference_properties(raised_shoe, shoe_metadata)
    set_view(raised_shoe, color=(0.31, 0.53, 0.76), transparency=32)
    motion.addObject(raised_shoe)
    set_view(motion, visible=False)

    doc.recompute()
    doc.saveAs(str(CAD_DIR / "Assembly.FCStd"))
    export_objects = [
        lower,
        upper,
        hinge_pin,
        lock_pin,
    ] + [
        obj
        for obj in closed.Group
        if obj.Name == "Existing_Tabernacle_Base"
        or obj.Name.startswith("Tabernacle_Side_")
    ]
    Part.export(export_objects, str(STEP_DIR / "Assembly_REV_A.step"))
    Mesh.export(
        list(closed.Group),
        str(CAD_DIR / "Assembly-Closed Sailing Position.stl"),
    )

    hardware = [hinge_pin, lock_pin] + [
        obj for obj in closed.Group if obj.Name.startswith("Hinge_Bushing_") or obj.Name.startswith("Locating_Dowel_")
    ]
    Part.export(hardware, str(STEP_DIR / "HingeHardware_REV_A.step"))
    return doc


def write_r12_dxf(
    path,
    width,
    length,
    holes,
    title,
    outline=None,
    bend_lines=None,
    profile_entities=None,
):
    def line(x1, y1, x2, y2, layer="PROFILE"):
        return ["0", "LINE", "8", layer, "10", f"{x1:.6f}", "20", f"{y1:.6f}", "11", f"{x2:.6f}", "21", f"{y2:.6f}"]

    def circle(x, y, diameter, layer):
        return ["0", "CIRCLE", "8", layer, "10", f"{x:.6f}", "20", f"{y:.6f}", "40", f"{diameter / 2:.6f}"]

    def arc(x, y, radius, start_angle, end_angle, layer="PROFILE"):
        return [
            "0", "ARC", "8", layer,
            "10", f"{x:.6f}", "20", f"{y:.6f}",
            "40", f"{radius:.6f}",
            "50", f"{start_angle:.6f}", "51", f"{end_angle:.6f}",
        ]

    x0, x1 = -width / 2, width / 2
    y0, y1 = -length / 2, length / 2
    if outline is None:
        outline = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    entities = []
    if profile_entities is None:
        for start, end in zip(outline, outline[1:] + outline[:1]):
            entities += line(start[0], start[1], end[0], end[1])
    else:
        for entity in profile_entities:
            if entity[0] == "LINE":
                entities += line(*entity[1:])
            elif entity[0] == "ARC":
                entities += arc(*entity[1:])
            else:
                raise ValueError(f"Unsupported DXF profile entity {entity[0]}")
    for start, end in bend_lines or ():
        entities += line(start[0], start[1], end[0], end[1], "BEND_LINE")
    for x, y, diameter, layer in holes:
        entities += circle(x, y, diameter, layer)
    content = [
        "999",
        f"{title} - REVISION A - UNITS INCH",
        "0",
        "SECTION",
        "2",
        "HEADER",
        "9",
        "$INSUNITS",
        "70",
        "1",
        "0",
        "ENDSEC",
        "0",
        "SECTION",
        "2",
        "ENTITIES",
    ] + entities + ["0", "ENDSEC", "0", "EOF"]
    path.write_text("\n".join(content) + "\n", encoding="ascii")


def write_dxf_profiles():
    lower_holes = []
    for x_sign in (-1, 1):
        for y_sign in (-1, 1):
            lower_holes.append(
                (
                    x_sign * P["DeckHoleSpanX"] / 2,
                    y_sign * P["DeckHoleSpanY"] / 2,
                    P["DeckHoleDiameter"],
                    "THRU_HOLES",
                )
            )
    for side in (-1, 1):
        wing_x = side * (
            P["LowerWidth"] / 2 + P["WingBendAllowance"] + P["WingHoleAcross"]
        )
        for hole_index in range(int(P["WingHoleCount"])):
            wing_y = (hole_index - (P["WingHoleCount"] - 1) / 2) * P["WingHolePitch"]
            lower_holes.append((wing_x, wing_y, P["WingHoleDiameter"], "FORMED_WING_HOLES"))
    plate_x = P["LowerWidth"] / 2
    plate_y = P["LowerLength"] / 2
    hinge_support_y = (
        plate_y
        + P["HingeSupportBendAllowance"]
        + P["HingeSupportFlangeHeight"]
    )
    wing_x = plate_x + P["WingBendAllowance"] + P["WingFlangeWidth"]
    wing_y = P["WingForeAftLength"] / 2
    corner_radius = P["WingCornerRadius"]
    lower_profile_entities = (
        ("LINE", -plate_x, -hinge_support_y, plate_x, -hinge_support_y),
        ("LINE", plate_x, -hinge_support_y, plate_x, -wing_y),
        ("LINE", plate_x, -wing_y, wing_x - corner_radius, -wing_y),
        ("ARC", wing_x - corner_radius, -wing_y + corner_radius, corner_radius, 270, 360),
        ("LINE", wing_x, -wing_y + corner_radius, wing_x, wing_y - corner_radius),
        ("ARC", wing_x - corner_radius, wing_y - corner_radius, corner_radius, 0, 90),
        ("LINE", wing_x - corner_radius, wing_y, plate_x, wing_y),
        ("LINE", plate_x, wing_y, plate_x, plate_y),
        ("LINE", plate_x, plate_y, -plate_x, plate_y),
        ("LINE", -plate_x, plate_y, -plate_x, wing_y),
        ("LINE", -plate_x, wing_y, -wing_x + corner_radius, wing_y),
        ("ARC", -wing_x + corner_radius, wing_y - corner_radius, corner_radius, 90, 180),
        ("LINE", -wing_x, wing_y - corner_radius, -wing_x, -wing_y + corner_radius),
        ("ARC", -wing_x + corner_radius, -wing_y + corner_radius, corner_radius, 180, 270),
        ("LINE", -wing_x + corner_radius, -wing_y, -plate_x, -wing_y),
        ("LINE", -plate_x, -wing_y, -plate_x, -hinge_support_y),
    )
    lower_bend_lines = (
        ((-plate_x, -wing_y), (-plate_x, wing_y)),
        ((plate_x, -wing_y), (plate_x, wing_y)),
        ((-plate_x - P["WingBendAllowance"], -wing_y), (-plate_x - P["WingBendAllowance"], wing_y)),
        ((plate_x + P["WingBendAllowance"], -wing_y), (plate_x + P["WingBendAllowance"], wing_y)),
        ((-plate_x, -plate_y), (plate_x, -plate_y)),
        (
            (-plate_x, -plate_y - P["HingeSupportBendAllowance"]),
            (plate_x, -plate_y - P["HingeSupportBendAllowance"]),
        ),
    )
    write_r12_dxf(
        DXF_DIR / "LowerPlate_Profile_REV_A.dxf",
        P["LowerWidth"],
        P["LowerLength"],
        lower_holes,
        "LOWER FORMED PLATE LASER PROFILE",
        bend_lines=lower_bend_lines,
        profile_entities=lower_profile_entities,
    )
    upper_holes = [
        (0, -P["ShoeHoleSpacing"] / 2, P["ShoeHoleDiameter"], "SHOE_HOLES"),
        (0, P["ShoeHoleSpacing"] / 2, P["ShoeHoleDiameter"], "SHOE_HOLES"),
    ]
    for x, y in dowel_coordinates():
        upper_holes.append(
            (
                x,
                y,
                P["DowelReceiverDiameter"],
                "REAM_AFTER_WELD",
            )
        )
    write_r12_dxf(
        DXF_DIR / "UpperPlate_Profile_REV_A.dxf",
        P["UpperWidth"],
        P["UpperLength"],
        upper_holes,
        "UPPER HINGE LEAF LASER PROFILE",
    )


def write_parameter_manifest(lower_final, upper_final):
    manifest = {
        "revision": "A",
        "release_status": "ENGINEERING_HOLD",
        "units": "inch",
        "coordinate_system": {
            "origin": "shoe mounting-hole midpoint at shoe mounting plane",
            "x": "port/starboard; starboard positive",
            "y": "fore/aft; forward positive",
            "z": "up",
        },
        "parameters": [
            {
                "name": name,
                "value": value,
                "kind": kind,
                "status": status,
                "description": description,
            }
            for name, value, kind, status, description in PARAMETERS
        ],
        "geometry": {
            "lower_volume_in3": lower_final.Shape.Volume / MM_PER_IN**3,
            "upper_volume_in3": upper_final.Shape.Volume / MM_PER_IN**3,
            "mast_step_stack_height_in": (
                P["LowerThickness"]
                + P["UpperThickness"]
                + P["TabBaseThickness"]
            ),
            "hinge_axis": [0.0, P["HingeAxisY"], P["HingeAxisZ"]],
            "locking_axis": [0.0, P["LockAxisY"], P["LockAxisZ"]],
        },
        "shoe_scan_reference": {
            "source": str(SHOE_SCAN_PATH.relative_to(ROOT)),
            "registration": str(SHOE_REGISTRATION_PATH.relative_to(ROOT)),
            "facet_count": 123980,
            "uniform_scale_in_per_raw_unit": P["ShoeScanScale"],
            "scale_basis": "reported 2.000 inch mounting-hole spacing",
            "step_exported": False,
        },
        "engineering_hold_reasons": [
            "Deck and shoe fastener diameters require direct verification.",
            "Standing-rig geometry and pivot optimization have not been validated.",
            "Structural design loads and final materials have not been approved.",
            "Tabernacle slot width is a scan-derived design value.",
            "The shoe scan is an open reference surface with unresolved scale spread.",
        ],
    }
    (ROOT / "fabrication" / "REV_A_parameters.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="ascii"
    )


def main():
    lower_doc, lower_final = build_lower_document()
    upper_doc, upper_final = build_upper_document()
    shoe_doc, shoe_mesh, shoe_metadata = build_shoe_document()
    lower_doc.recompute()
    upper_doc.recompute()
    if lower_final.Shape.isNull() or upper_final.Shape.isNull():
        raise RuntimeError("Generated a null hinge shape")
    build_assembly(lower_final, upper_final, shoe_mesh, shoe_metadata)
    write_dxf_profiles()
    write_parameter_manifest(lower_final, upper_final)
    print(f"Generated Revision A hinge files under {ROOT}")


if __name__ == "__main__":
    main()
