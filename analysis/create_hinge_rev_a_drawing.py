"""Create the Revision A engineering drawing package as a landscape-letter PDF."""

from __future__ import annotations

import json
import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import inch
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "fabrication" / "REV_A_parameters.json").read_text(encoding="ascii"))
P = {item["name"]: item["value"] for item in MANIFEST["parameters"]}
OUT = ROOT / "fabrication" / "Drawings" / "Tempest_Mast_Hinge_REV_A.pdf"
IMG_DIR = ROOT / "fabrication" / "Drawings"
PAGE_W, PAGE_H = landscape(letter)

INK = colors.HexColor("#182026")
MID = colors.HexColor("#5B6670")
LIGHT = colors.HexColor("#D9DEE2")
PALE = colors.HexColor("#F3F5F6")
HOLD = colors.HexColor("#A43A2F")
ACCENT = colors.HexColor("#316C8C")


def dowel_coordinates():
    a = P["DowelPatternA"]
    b = P["DowelPatternB"]
    return ((a, b), (-b, a), (-a, -b), (b, -a))


def label(c, x, y, text, size=7, bold=False, color=INK, align="left"):
    font = "Helvetica-Bold" if bold else "Helvetica"
    c.setFont(font, size)
    c.setFillColor(color)
    if align == "center":
        c.drawCentredString(x, y, text)
    elif align == "right":
        c.drawRightString(x, y, text)
    else:
        c.drawString(x, y, text)


def wrapped(c, x, y, text, width, size=7, leading=9, color=INK, bold=False):
    words = text.split()
    lines = []
    current = ""
    font = "Helvetica-Bold" if bold else "Helvetica"
    for word in words:
        candidate = f"{current} {word}".strip()
        if stringWidth(candidate, font, size) <= width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    for line in lines:
        label(c, x, y, line, size=size, bold=bold, color=color)
        y -= leading
    return y


def title_block(c, sheet, title):
    bottom = 0.20 * inch
    height = 0.58 * inch
    c.setStrokeColor(INK)
    c.setLineWidth(0.8)
    c.rect(0.25 * inch, bottom, PAGE_W - 0.50 * inch, height)
    x1 = 6.55 * inch
    x2 = 8.65 * inch
    x3 = 9.55 * inch
    for x in (x1, x2, x3):
        c.line(x, bottom, x, bottom + height)
    label(c, 0.38 * inch, bottom + 0.36 * inch, "O'DAY TEMPEST MAST HINGE", 11, True)
    label(c, 0.38 * inch, bottom + 0.14 * inch, title, 7.5, False, MID)
    label(c, x1 + 0.12 * inch, bottom + 0.36 * inch, "REVISION", 6, True, MID)
    label(c, x1 + 1.35 * inch, bottom + 0.33 * inch, "A", 15, True)
    label(c, x1 + 0.12 * inch, bottom + 0.14 * inch, "UNITS: INCH", 7, True)
    label(c, x2 + 0.12 * inch, bottom + 0.36 * inch, "SHEET", 6, True, MID)
    label(c, x2 + 0.45 * inch, bottom + 0.13 * inch, f"{sheet} OF 3", 9, True)
    label(c, x3 + 0.12 * inch, bottom + 0.36 * inch, "STATUS", 6, True, MID)
    label(c, x3 + 0.12 * inch, bottom + 0.13 * inch, "ENGINEERING HOLD", 7.5, True, HOLD)


def sheet_header(c, title, subtitle):
    label(c, 0.35 * inch, PAGE_H - 0.43 * inch, title, 15, True)
    label(c, 0.35 * inch, PAGE_H - 0.67 * inch, subtitle, 7.5, False, MID)
    c.setStrokeColor(HOLD)
    c.setFillColor(colors.HexColor("#F9ECEA"))
    c.roundRect(8.18 * inch, PAGE_H - 0.69 * inch, 2.45 * inch, 0.36 * inch, 0.04 * inch, fill=1)
    label(c, 9.405 * inch, PAGE_H - 0.565 * inch, "DO NOT FABRICATE", 10, True, HOLD, "center")


def image_box(c, path, x, y, w, h, caption):
    c.setStrokeColor(LIGHT)
    c.setFillColor(PALE)
    c.rect(x, y, w, h, fill=1)
    c.drawImage(str(path), x + 2, y + 2, width=w - 4, height=h - 4, preserveAspectRatio=True, anchor="c")
    label(c, x + 4, y + 4, caption, 6.5, True, colors.white)


def table(c, x, y_top, widths, rows, row_h=0.25 * inch, header=True, font_size=6.5):
    total = sum(widths)
    y = y_top
    for row_index, row in enumerate(rows):
        fill = colors.HexColor("#E5EAED") if header and row_index == 0 else (PALE if row_index % 2 == 0 else colors.white)
        c.setFillColor(fill)
        c.setStrokeColor(LIGHT)
        c.rect(x, y - row_h, total, row_h, fill=1)
        cursor = x
        for width, value in zip(widths, row):
            c.line(cursor, y - row_h, cursor, y)
            label(c, cursor + 4, y - row_h + 6, str(value), font_size, header and row_index == 0)
            cursor += width
        c.line(x + total, y - row_h, x + total, y)
        y -= row_h
    return y


def arrow(c, x1, y1, x2, y2, size=4):
    c.setStrokeColor(MID)
    c.setFillColor(MID)
    c.line(x1, y1, x2, y2)
    if abs(x2 - x1) >= abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        c.line(x1, y1, x1 + direction * size, y1 + size / 2)
        c.line(x1, y1, x1 + direction * size, y1 - size / 2)
        c.line(x2, y2, x2 - direction * size, y2 + size / 2)
        c.line(x2, y2, x2 - direction * size, y2 - size / 2)
    else:
        direction = 1 if y2 > y1 else -1
        c.line(x1, y1, x1 + size / 2, y1 + direction * size)
        c.line(x1, y1, x1 - size / 2, y1 + direction * size)
        c.line(x2, y2, x2 + size / 2, y2 - direction * size)
        c.line(x2, y2, x2 - size / 2, y2 - direction * size)


def dim_h(c, x1, x2, y, object_y, text):
    c.setStrokeColor(MID)
    c.line(x1, object_y, x1, y)
    c.line(x2, object_y, x2, y)
    arrow(c, x1, y, x2, y)
    label(c, (x1 + x2) / 2, y + 4, text, 6.5, True, align="center")


def dim_v(c, y1, y2, x, object_x, text):
    c.setStrokeColor(MID)
    c.line(object_x, y1, x, y1)
    c.line(object_x, y2, x, y2)
    arrow(c, x, y1, x, y2)
    c.saveState()
    c.translate(x - 5, (y1 + y2) / 2)
    c.rotate(90)
    label(c, 0, 0, text, 6.5, True, align="center")
    c.restoreState()


def draw_lower_plan(c, x, y, scale):
    w = P["LowerWidth"] * scale
    h = P["LowerLength"] * scale
    bend_angle = math.radians(P["WingBendAngle"])
    flange_projection = (
        (P["WingInsideBendRadius"] + P["WingThickness"]) * math.sin(bend_angle)
        + P["WingFlangeWidth"] * math.cos(bend_angle)
    ) * scale
    flange_length = P["WingForeAftLength"] * scale
    c.setStrokeColor(INK)
    c.setFillColor(colors.HexColor("#DCE1E4"))
    c.rect(x - w / 2, y - h / 2, w, h, fill=1)
    c.setFillColor(colors.HexColor("#C7D6DE"))
    corner_radius_x = P["WingCornerRadius"] * math.cos(bend_angle) * scale
    corner_radius_y = P["WingCornerRadius"] * scale
    curve_x = 0.55228475 * corner_radius_x
    curve_y = 0.55228475 * corner_radius_y
    bottom = y - flange_length / 2
    top = y + flange_length / 2
    for side in (-1, 1):
        root = x + side * w / 2
        outer = root + side * flange_projection
        path = c.beginPath()
        path.moveTo(root, bottom)
        path.lineTo(outer - side * corner_radius_x, bottom)
        path.curveTo(
            outer - side * (corner_radius_x - curve_x),
            bottom,
            outer,
            bottom + corner_radius_y - curve_y,
            outer,
            bottom + corner_radius_y,
        )
        path.lineTo(outer, top - corner_radius_y)
        path.curveTo(
            outer,
            top - corner_radius_y + curve_y,
            outer - side * (corner_radius_x - curve_x),
            top,
            outer - side * corner_radius_x,
            top,
        )
        path.lineTo(root, top)
        path.close()
        c.drawPath(path, fill=1, stroke=1)
    c.saveState()
    c.setDash(3, 2)
    c.setStrokeColor(ACCENT)
    c.line(x - w / 2, y - flange_length / 2, x - w / 2, y + flange_length / 2)
    c.line(x + w / 2, y - flange_length / 2, x + w / 2, y + flange_length / 2)
    c.restoreState()
    hole_radius_y = P["WingHoleDiameter"] / 2 * scale
    hole_radius_x = hole_radius_y * math.cos(bend_angle)
    hole_x_offset = (
        (P["WingInsideBendRadius"] + P["WingThickness"] / 2) * math.sin(bend_angle)
        + P["WingHoleAcross"] * math.cos(bend_angle)
    ) * scale
    for side in (-1, 1):
        hole_x = x + side * (w / 2 + hole_x_offset)
        for hole_index in range(int(P["WingHoleCount"])):
            hole_y = y + (hole_index - (P["WingHoleCount"] - 1) / 2) * P["WingHolePitch"] * scale
            c.setFillColor(colors.white)
            c.ellipse(
                hole_x - hole_radius_x,
                hole_y - hole_radius_y,
                hole_x + hole_radius_x,
                hole_y + hole_radius_y,
                fill=1,
            )
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx = x + sx * P["DeckHoleSpanX"] / 2 * scale
            hy = y + sy * P["DeckHoleSpanY"] / 2 * scale
            c.setFillColor(colors.white)
            c.circle(hx, hy, P["DeckCounterboreDiameter"] / 2 * scale, fill=1)
            c.setFillColor(INK)
            c.circle(hx, hy, P["DeckHoleDiameter"] / 2 * scale, fill=1)
    segment = P["KnuckleWidth"] * scale
    gap = P["KnuckleGap"] * scale
    start = x - P["KnuckleSpan"] / 2 * scale
    barrel_y = y + P["HingeAxisY"] * scale
    support_height = P["LowerThickness"] * scale
    c.setFillColor(colors.HexColor("#6E7A82"))
    c.rect(
        x - w / 2,
        barrel_y - support_height / 2,
        w,
        support_height,
        fill=1,
    )
    for index in (1, 3):
        c.setFillColor(colors.white)
        c.rect(
            start + index * (segment + gap) - P["HingeSupportClearance"] * scale,
            barrel_y - support_height / 2 - 1,
            segment + 2 * P["HingeSupportClearance"] * scale,
            support_height + 2,
            fill=1,
            stroke=0,
        )
    for index in (0, 2, 4):
        c.setFillColor(colors.HexColor("#9DA7AE"))
        c.roundRect(start + index * (segment + gap), barrel_y - 0.16 * inch, segment, 0.32 * inch, 0.08 * inch, fill=1)
    lock_y = y + P["LockAxisY"] * scale
    c.setFillColor(colors.HexColor("#9DA7AE"))
    for center_x in (-0.645, 0.645):
        c.roundRect(x + (center_x - P["LockEarWidth"] / 2) * scale, lock_y - 0.14 * inch, P["LockEarWidth"] * scale, 0.28 * inch, 0.06 * inch, fill=1)
    dim_h(c, x - w / 2, x + w / 2, y - h / 2 - 0.40 * inch, y - h / 2, f"{P['LowerWidth']:.3f}")
    dim_v(c, y - h / 2, y + h / 2, x - w / 2 - 0.42 * inch, x - w / 2, f"{P['LowerLength']:.3f}")
    dim_h(c, x - P["DeckHoleSpanX"] / 2 * scale, x + P["DeckHoleSpanX"] / 2 * scale, y + h / 2 + 0.30 * inch, y + P["DeckHoleSpanY"] / 2 * scale, f"{P['DeckHoleSpanX']:.3f} C-C")
    dim_v(c, y - P["DeckHoleSpanY"] / 2 * scale, y + P["DeckHoleSpanY"] / 2 * scale, x + w / 2 + 0.35 * inch, x + P["DeckHoleSpanX"] / 2 * scale, f"{P['DeckHoleSpanY']:.3f} C-C")
    label(c, x, y + h / 2 + 0.55 * inch, "FORWARD +Y", 7, True, ACCENT, "center")


def draw_upper_plan(c, x, y, scale):
    w = P["UpperWidth"] * scale
    h = P["UpperLength"] * scale
    c.setStrokeColor(INK)
    c.setFillColor(colors.HexColor("#E7EAEC"))
    c.rect(x - w / 2, y - h / 2, w, h, fill=1)
    for sy in (-1, 1):
        c.setFillColor(INK)
        c.circle(x, y + sy * P["ShoeHoleSpacing"] / 2 * scale, P["ShoeHoleDiameter"] / 2 * scale, fill=1)
    for dowel_x, dowel_y in dowel_coordinates():
        c.setFillColor(colors.HexColor("#65717A"))
        c.circle(
            x + dowel_x * scale,
            y + dowel_y * scale,
            P["DowelReceiverDiameter"] / 2 * scale,
            fill=1,
        )
    segment = P["KnuckleWidth"] * scale
    gap = P["KnuckleGap"] * scale
    start = x - P["KnuckleSpan"] / 2 * scale
    barrel_y = y + P["HingeAxisY"] * scale
    for index in (1, 3):
        c.setFillColor(colors.HexColor("#9DA7AE"))
        c.roundRect(start + index * (segment + gap), barrel_y - 0.16 * inch, segment, 0.32 * inch, 0.08 * inch, fill=1)
    dim_h(c, x - w / 2, x + w / 2, y - h / 2 - 0.40 * inch, y - h / 2, f"{P['UpperWidth']:.3f}")
    dim_v(c, y - h / 2, y + h / 2, x - w / 2 - 0.42 * inch, x - w / 2, f"{P['UpperLength']:.3f}")
    dim_v(c, y - P["ShoeHoleSpacing"] / 2 * scale, y + P["ShoeHoleSpacing"] / 2 * scale, x + 0.38 * inch, x, f"{P['ShoeHoleSpacing']:.3f} C-C")
    label(c, x, y + h / 2 + 0.48 * inch, "FORWARD +Y", 7, True, ACCENT, "center")


def draw_tab_elevation(c, x, y, scale):
    width = P["TabBaseLength"] * scale
    height = P["TabSideHeight"] * scale
    c.setStrokeColor(INK)
    c.setFillColor(colors.HexColor("#C7A66B"))
    radius = P["TabTopCornerRadius"] * scale
    curve = 0.55228475 * radius
    path = c.beginPath()
    path.moveTo(x, y)
    path.lineTo(x + width, y)
    path.lineTo(x + width, y + height - radius)
    path.curveTo(
        x + width,
        y + height - radius + curve,
        x + width - radius + curve,
        y + height,
        x + width - radius,
        y + height,
    )
    path.lineTo(x + radius, y + height)
    path.curveTo(
        x + radius - curve,
        y + height,
        x,
        y + height - radius + curve,
        x,
        y + height - radius,
    )
    path.close()
    c.drawPath(path, fill=1, stroke=1)
    slot_y = y + P["TabSlotLowerZ"] * scale
    slot_h = P["TabSlotLength"] * scale
    slot_w = P["TabSlotWidth"] * scale
    c.setFillColor(colors.white)
    c.roundRect(x + width * 0.58, slot_y, slot_w, slot_h, slot_w / 2, fill=1)
    dim_v(c, y, y + height, x - 0.30 * inch, x, f"{P['TabSideHeight']:.3f}")
    dim_v(c, slot_y, slot_y + slot_h, x + width + 0.28 * inch, x + width, f"SLOT {P['TabSlotLength']:.3f}")
    label(c, x + width / 2, y - 0.20 * inch, "TABERNACLE SIDE ELEVATION", 7, True, align="center")


def page_one(c):
    sheet_header(c, "ASSEMBLY AND DESIGN BASIS", "Revision A geometry package - native FreeCAD, STEP, DXF, PDF, and rendered views")
    image_box(c, IMG_DIR / "Assembly_REV_A_closed.png", 0.35 * inch, 2.30 * inch, 5.75 * inch, 4.55 * inch, "CLOSED SAILING POSITION")
    image_box(c, IMG_DIR / "Assembly_REV_A_plan.png", 6.30 * inch, 4.65 * inch, 2.05 * inch, 2.20 * inch, "PLAN")
    image_box(c, IMG_DIR / "Assembly_REV_A_raised_90.png", 8.55 * inch, 4.65 * inch, 2.05 * inch, 2.20 * inch, "90 DEGREE REFERENCE")
    label(c, 6.30 * inch, 4.35 * inch, "BILL OF MATERIALS", 8, True)
    rows = [
        ("ITEM", "DESCRIPTION", "QTY"),
        ("1", "Lower formed hinge assembly", "1"),
        ("2", "Upper hinge mounting leaf", "1"),
        ("3", "5/8 removable hinge pin", "1"),
        ("4", "1/2 forward locking pin", "1"),
        ("5", "Replaceable hinge bushing", "5"),
        ("6", "1/4 vertical locating dowel", "4"),
        ("7", "Retained existing tabernacle assembly", "1"),
        ("8", "Registered existing-shoe scan reference", "1"),
    ]
    table(c, 6.30 * inch, 4.20 * inch, [0.45 * inch, 3.25 * inch, 0.55 * inch], rows, row_h=0.245 * inch)
    label(c, 0.35 * inch, 2.05 * inch, "DESIGN BASIS", 8, True)
    notes = [
        "Matching 5.125 x 6.125 hinge leaves surround a smaller, separate 4.125 x 5.500 retained tabernacle footprint.",
        "Closed compression transfers through the machined upper/lower bearing faces. Pins provide alignment, rotation, and retention.",
        "The integral 90-degree aft upfold backs all three lower knuckles; two clearance windows admit the moving upper knuckles.",
        "Four vertical dowels use a 90-degree clocked pattern. A separate 0.500 forward pin resists opening.",
        "Integral port and starboard flanges each have three separated 1.000 carabiner-friendly holes on 1.250 pitch.",
    ]
    yy = 1.88 * inch
    for number, note in enumerate(notes, start=1):
        label(c, 0.42 * inch, yy, f"{number}.", 6.8, True, ACCENT)
        yy = wrapped(c, 0.64 * inch, yy, note, 5.30 * inch, 6.8, 8.3) - 1
    title_block(c, 1, "ASSEMBLY AND DESIGN BASIS")
    c.showPage()


def page_two(c):
    sheet_header(c, "LOWER FORMED HINGE ASSEMBLY", "Deck plate with integral 45-degree side flanges, 90-degree aft hinge support, knuckles, and locking clevis")
    draw_lower_plan(c, 3.15 * inch, 3.75 * inch, 0.68 * inch)
    label(c, 6.20 * inch, 6.75 * inch, "KEY DIMENSIONS", 8, True)
    rows = [
        ("FEATURE", "VALUE", "STATUS"),
        ("Plate", "5.125 x 6.125 x 0.250", "REPORTED"),
        ("Deck pattern", "4.000 x 5.000 C-C", "REPORTED"),
        ("Deck holes", "0.344 THRU", "DESIGN"),
        ("Counterbore", "0.625 DIA x 0.125 DEEP", "DESIGN"),
        ("Hinge barrel", "1.000 OD / 0.750 BORE", "DESIGN"),
        ("Hinge axis", "Y -3.5625 / Z 0.000", "DESIGN"),
        ("Aft support", "90 DEG; R0.375; 0.625 STRAIGHT", "DESIGN"),
        ("Formed flanges", "1.750 x 4.500; 45 DEG; R0.375", "DESIGN"),
        ("Flange holes", "3/SIDE; 1.000 DIA; 1.250 PITCH", "DESIGN"),
    ]
    table(c, 6.20 * inch, 6.58 * inch, [1.25 * inch, 2.05 * inch, 0.85 * inch], rows, row_h=0.260 * inch, font_size=6.0)
    label(c, 6.20 * inch, 3.74 * inch, "FABRICATION NOTES", 8, True)
    notes = [
        "Laser cut the lower plate, both side tabs, and aft hinge-support tab as one blank.",
        "Form both side flanges upward 45 degrees and the aft hinge support upward 90 degrees using matched tooling and a restrained sequence.",
        "The flat pattern uses 0.375 inside radii, K 0.40, 0.373 side bend allowance, and 0.746 aft bend allowance. Shop must verify deductions and tooling.",
        "Machine the two upper-knuckle clearance windows through the formed aft support before final hinge line-boring.",
        "Machine barrels from tube or solid stock and laser cut the barrel and locking webs.",
        "TIG weld in a restrained fixture. Use balanced weld sequence to control plate distortion.",
        "Stress relieve as appropriate for selected material, then machine the bearing face flat.",
        "Line-bore all five assembled hinge knuckles after welding. Target bore is 0.750 for replaceable bushings.",
        "Counterbore deck fasteners flush or below the positive-stop bearing face.",
        "Deburr all edges. Break exposed edges 0.015-0.030 unless otherwise specified.",
        "Final weld size, material, corrosion isolation, and deck fasteners remain on engineering hold.",
    ]
    yy = 3.54 * inch
    for number, note in enumerate(notes, start=1):
        label(c, 6.24 * inch, yy, f"{number}.", 6.6, True, ACCENT)
        yy = wrapped(c, 6.47 * inch, yy, note, 3.98 * inch, 6.6, 8.2) - 2
    title_block(c, 2, "LOWER FORMED HINGE ASSEMBLY")
    c.showPage()


def page_three(c):
    sheet_header(c, "UPPER HINGE LEAF AND SEPARATE TABERNACLE", "Full-size hinge leaf with plate-supported knuckles and a smaller, non-intersecting retained tabernacle")
    draw_upper_plan(c, 2.55 * inch, 3.75 * inch, 0.70 * inch)
    draw_tab_elevation(c, 4.65 * inch, 1.45 * inch, 0.52 * inch)
    label(c, 8.00 * inch, 6.72 * inch, "KEY DIMENSIONS", 8, True)
    rows = [
        ("FEATURE", "VALUE", "STATUS"),
        ("Upper hinge leaf", "5.125 x 6.125 x 0.250", "DESIGN"),
        ("Existing base", "4.125 x 5.500 x 0.250", "REPORTED"),
        ("Shoe holes", "0.344 / 2.000 C-C", "DESIGN"),
        ("Dowel holes", "0.252 REAM", "DESIGN"),
        ("Dowel clocking", "A 1.550 / B 1.650 / 90 DEG", "DESIGN"),
        ("Locking bore", "0.515", "DESIGN"),
        ("Existing sides", "0.250 x 8.125; TOP R0.250 REF", "MIXED"),
        ("Side slot", "0.438 x 3.750", "HOLD"),
    ]
    table(c, 8.00 * inch, 6.55 * inch, [0.75 * inch, 1.25 * inch, 0.55 * inch], rows, row_h=0.285 * inch, font_size=5.2)
    label(c, 8.00 * inch, 3.72 * inch, "ASSEMBLY NOTES", 8, True)
    notes = [
        "Retain the original tabernacle intact. Bolt its complete bottom plate to the centered upper hinge leaf through the shared shoe mounting holes.",
        "The upper knuckle webs terminate on the exposed hinge-leaf extension and have positive clearance from the existing tabernacle base.",
        "The added leaf raises the deck-to-shoe stack from the reported 0.500 inch baseline to 0.750 inch; standing-rig effects remain on engineering hold.",
        "Machine the upper leaf lower face after hinge welding. It is the positive stop and primary compression surface.",
        "Ream dowel receivers after welding using the closed lower plate as a transfer fixture.",
        "The assembly contains the registered 123,980-facet shoe-only scan surface. It is reference-only, not a fabrication solid.",
        "Verify slot width, deck hole diameter, shoe hole diameter, mast rotation clearance, and all load cases before release.",
    ]
    yy = 3.52 * inch
    for number, note in enumerate(notes, start=1):
        label(c, 8.04 * inch, yy, f"{number}.", 6.4, True, ACCENT)
        yy = wrapped(c, 8.26 * inch, yy, note, 2.24 * inch, 6.4, 8.0) - 2
    title_block(c, 3, "UPPER HINGE LEAF AND SEPARATE TABERNACLE")
    c.showPage()


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUT), pagesize=landscape(letter), pageCompression=1)
    c.setTitle("O'Day Tempest Mast Hinge Revision A")
    c.setAuthor("OpenAI Codex - engineering geometry package")
    c.setSubject("Revision A engineering hold drawing package")
    page_one(c)
    page_two(c)
    page_three(c)
    c.save()
    print(OUT)


if __name__ == "__main__":
    main()
