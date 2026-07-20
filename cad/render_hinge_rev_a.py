"""Render Revision A assembly views with the FreeCAD GUI executable."""

from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui


ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = ROOT / "cad" / "Assembly.FCStd"
OUT = ROOT / "fabrication" / "Drawings"
OUT.mkdir(parents=True, exist_ok=True)


doc = App.openDocument(str(ASSEMBLY))
Gui.activeDocument().activeView().setAnimationEnabled(False)
view = Gui.activeDocument().activeView()


def set_visible(names, state):
    for name in names:
        obj = doc.getObject(name)
        if obj and obj.ViewObject:
            obj.ViewObject.Visibility = state


closed_names = [
    "Lower_Hinge",
    "Upper_Hinge",
    "Hinge_Pin",
    "Forward_Lock_Pin",
    "Hinge_Bushing_1",
    "Hinge_Bushing_2",
    "Hinge_Bushing_3",
    "Hinge_Bushing_4",
    "Hinge_Bushing_5",
    "Locating_Dowel_1",
    "Locating_Dowel_2",
    "Locating_Dowel_3",
    "Locating_Dowel_4",
    "Existing_Tabernacle_Base",
    "Tabernacle_Side_Port",
    "Tabernacle_Side_Starboard",
    "Shoe_Scan_Reference",
]

colors = {
    "Lower_Hinge": (0.72, 0.75, 0.78),
    "Upper_Hinge": (0.88, 0.89, 0.91),
    "Hinge_Pin": (0.32, 0.35, 0.38),
    "Forward_Lock_Pin": (0.32, 0.35, 0.38),
    "Existing_Tabernacle_Base": (0.64, 0.47, 0.27),
    "Tabernacle_Side_Port": (0.73, 0.55, 0.30),
    "Tabernacle_Side_Starboard": (0.73, 0.55, 0.30),
    "Shoe_Scan_Reference": (0.48, 0.50, 0.52),
    "Shoe_Scan_Raised_90": (0.31, 0.53, 0.76),
    "Upper_Assembly_Raised_90": (0.31, 0.53, 0.76),
}
for name, color in colors.items():
    obj = doc.getObject(name)
    if obj and obj.ViewObject:
        obj.ViewObject.ShapeColor = color

for name in [f"Hinge_Bushing_{index}" for index in range(1, 6)]:
    doc.getObject(name).ViewObject.ShapeColor = (0.80, 0.69, 0.30)

doc.getObject("Shoe_Scan_Reference").ViewObject.Transparency = 2
doc.getObject("Shoe_Scan_Raised_90").ViewObject.Transparency = 25
doc.getObject("Upper_Assembly_Raised_90").ViewObject.Transparency = 28

# Closed sailing-position view.
set_visible(closed_names, True)
set_visible(["Upper_Assembly_Raised_90", "Shoe_Scan_Raised_90"], False)
view.viewAxonometric()
view.fitAll()
view.saveImage(str(OUT / "Assembly_REV_A_closed.png"), 1800, 1350, "Current")

# Plan view makes the alternating knuckles, deck pattern, and wings legible.
view.viewTop()
view.fitAll()
view.saveImage(str(OUT / "Assembly_REV_A_plan.png"), 1800, 1350, "Current")

# Raised-motion reference. Retain the lower hinge and main pin as datums.
set_visible(closed_names, False)
set_visible(["Lower_Hinge", "Hinge_Pin", "Upper_Assembly_Raised_90", "Shoe_Scan_Raised_90"], True)
view.viewAxonometric()
view.fitAll()
view.saveImage(str(OUT / "Assembly_REV_A_raised_90.png"), 1800, 1350, "Current")

App.closeDocument(doc.Name)
Gui.getMainWindow().close()
