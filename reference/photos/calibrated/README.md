# Calibrated Planar References

These images are perspective-corrected derivatives of the unchanged source
photographs in `reference/photos/originals/`. They are metric references only
for pencil geometry lying in the graph-paper plane.

The user identified the small-square pitch as five squares per inch, or
`0.200 in` (`5.08 mm`). Each calibration JSON records the source SHA-256, crop,
detected line families, homography, RANSAC residuals, and output settings. The
red lines in each `*_grid_qa.png` must coincide with the photographed green
graph lines.

Run from the repository root:

```powershell
py -3 analysis\rectify_graph_photo.py `
  --image reference\photos\originals\IMG_4199.JPEG `
  --output-dir reference\photos\calibrated\Mast_Shoe `
  --grid-pitch-in 0.2 `
  --crop 500 50 1320 1700

py -3 analysis\rectify_graph_photo.py `
  --image reference\photos\originals\IMG_4200.JPEG `
  --output-dir reference\photos\calibrated\Base_Plate `
  --grid-pitch-in 0.2 `
  --crop 0 330 1190 1535
```

Limitations:

- Pencil width and tracing fidelity are not included in the grid-fit residual.
- Raised hardware in a graph-paper photograph remains affected by parallax.
- No thickness, height, hole diameter, or countersink may be inferred from these
  planar calibrations.
