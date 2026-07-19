#!/usr/bin/env python3
"""Perspective-rectify a green graph-paper photograph to a calibrated grid."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


MM_PER_INCH = 25.4


@dataclass
class DetectedLine:
    position: float
    slope: float
    intercept: float
    length: float
    grid_index: int = 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Detect green graph-paper lines and fit a pixel-to-grid homography. "
            "The crop must contain graph lines and exclude rulers or page edges."
        )
    )
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--crop",
        type=int,
        nargs=4,
        metavar=("X_MIN", "Y_MIN", "X_MAX", "Y_MAX"),
        required=True,
    )
    pitch_group = parser.add_mutually_exclusive_group()
    pitch_group.add_argument("--grid-pitch-in", type=float)
    pitch_group.add_argument("--grid-pitch-mm", type=float)
    parser.add_argument("--pixels-per-square", type=int, default=120)
    parser.add_argument("--margin-squares", type=int, default=2)
    parser.add_argument("--green-red-delta", type=float, default=5.0)
    parser.add_argument("--green-blue-delta", type=float, default=3.0)
    parser.add_argument("--green-minimum", type=float, default=50.0)
    parser.add_argument("--cluster-tolerance-px", type=float, default=6.0)
    parser.add_argument("--hough-threshold", type=int, default=100)
    parser.add_argument("--minimum-line-length-px", type=int, default=400)
    parser.add_argument("--maximum-line-gap-px", type=int, default=40)
    parser.add_argument("--axis-angle-tolerance-deg", type=float, default=8.0)
    parser.add_argument("--ransac-threshold-squares", type=float, default=0.08)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def green_mask(image: np.ndarray, args: argparse.Namespace) -> np.ndarray:
    red = image[:, :, 0].astype(np.float64)
    green = image[:, :, 1].astype(np.float64)
    blue = image[:, :, 2].astype(np.float64)
    mask = (
        (green - red > args.green_red_delta)
        & (green - blue > args.green_blue_delta)
        & (green > args.green_minimum)
    )
    x_min, y_min, x_max, y_max = args.crop
    crop_mask = np.zeros_like(mask)
    crop_mask[y_min:y_max, x_min:x_max] = True
    return (mask & crop_mask).astype(np.uint8) * 255


def cluster_lines(
    items: list[DetectedLine],
    tolerance: float,
) -> list[DetectedLine]:
    clusters: list[list[DetectedLine]] = []
    for item in sorted(items, key=lambda line: line.position):
        if not clusters:
            clusters.append([item])
            continue
        cluster_position = float(
            np.average(
                [line.position for line in clusters[-1]],
                weights=[line.length for line in clusters[-1]],
            )
        )
        if item.position - cluster_position > tolerance:
            clusters.append([item])
        else:
            clusters[-1].append(item)

    result: list[DetectedLine] = []
    for cluster in clusters:
        weights = np.asarray([line.length for line in cluster])
        result.append(
            DetectedLine(
                position=float(
                    np.average([line.position for line in cluster], weights=weights)
                ),
                slope=float(
                    np.average([line.slope for line in cluster], weights=weights)
                ),
                intercept=float(
                    np.average([line.intercept for line in cluster], weights=weights)
                ),
                length=float(weights.max()),
            )
        )
    return result


def assign_grid_indices(lines: list[DetectedLine], tolerance: float) -> float:
    if len(lines) < 4:
        raise ValueError("At least four detected lines are required per grid axis.")
    differences = np.diff([line.position for line in lines])
    usable = differences[differences > 2.0 * tolerance]
    if len(usable) < 3:
        raise ValueError("Unable to estimate graph-line spacing.")
    preliminary = float(np.median(usable))
    one_step = usable[(usable > 0.55 * preliminary) & (usable < 1.45 * preliminary)]
    spacing = float(np.median(one_step)) if len(one_step) else preliminary

    grid_index = 0
    lines[0].grid_index = grid_index
    for previous, current in zip(lines[:-1], lines[1:]):
        step_count = max(1, int(round((current.position - previous.position) / spacing)))
        grid_index += step_count
        current.grid_index = grid_index
    return spacing


def detect_line_families(
    mask: np.ndarray,
    args: argparse.Namespace,
) -> tuple[list[DetectedLine], list[DetectedLine], float, float]:
    segments = cv2.HoughLinesP(
        mask,
        1.0,
        np.pi / 3600.0,
        threshold=args.hough_threshold,
        minLineLength=args.minimum_line_length_px,
        maxLineGap=args.maximum_line_gap_px,
    )
    if segments is None:
        raise ValueError("No graph-line segments were detected.")
    segments = np.asarray(segments).reshape(-1, 4)
    x_min, y_min, x_max, y_max = args.crop
    reference_x = 0.5 * (x_min + x_max)
    reference_y = 0.5 * (y_min + y_max)
    vertical: list[DetectedLine] = []
    horizontal: list[DetectedLine] = []

    for x1, y1, x2, y2 in segments:
        delta_x = float(x2 - x1)
        delta_y = float(y2 - y1)
        length = math.hypot(delta_x, delta_y)
        angle = math.degrees(math.atan2(delta_y, delta_x))
        if abs(angle) > 90.0 - args.axis_angle_tolerance_deg:
            if abs(delta_y) < 1e-9:
                continue
            slope = delta_x / delta_y
            intercept = x1 - slope * y1
            position = slope * reference_y + intercept
            vertical.append(DetectedLine(position, slope, intercept, length))
        elif abs(angle) < args.axis_angle_tolerance_deg:
            if abs(delta_x) < 1e-9:
                continue
            slope = delta_y / delta_x
            intercept = y1 - slope * x1
            position = slope * reference_x + intercept
            horizontal.append(DetectedLine(position, slope, intercept, length))

    vertical = cluster_lines(vertical, args.cluster_tolerance_px)
    horizontal = cluster_lines(horizontal, args.cluster_tolerance_px)
    vertical = [line for line in vertical if x_min <= line.position <= x_max]
    horizontal = [line for line in horizontal if y_min <= line.position <= y_max]
    vertical_spacing = assign_grid_indices(vertical, args.cluster_tolerance_px)
    horizontal_spacing = assign_grid_indices(horizontal, args.cluster_tolerance_px)
    return vertical, horizontal, vertical_spacing, horizontal_spacing


def line_intersection(
    vertical: DetectedLine,
    horizontal: DetectedLine,
) -> tuple[float, float]:
    denominator = 1.0 - vertical.slope * horizontal.slope
    if abs(denominator) < 1e-12:
        raise ValueError("Detected graph lines are nearly parallel across families.")
    x = (
        vertical.slope * horizontal.intercept + vertical.intercept
    ) / denominator
    y = horizontal.slope * x + horizontal.intercept
    return x, y


def homography_from_grid(
    vertical: list[DetectedLine],
    horizontal: list[DetectedLine],
    args: argparse.Namespace,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    source_points = []
    target_points = []
    for vertical_line in vertical:
        for horizontal_line in horizontal:
            source_points.append(line_intersection(vertical_line, horizontal_line))
            target_points.append(
                (vertical_line.grid_index, horizontal_line.grid_index)
            )
    source = np.asarray(source_points, dtype=np.float64)
    target = np.asarray(target_points, dtype=np.float64)
    homography, inliers = cv2.findHomography(
        source,
        target,
        cv2.RANSAC,
        args.ransac_threshold_squares,
    )
    if homography is None or inliers is None:
        raise ValueError("Unable to fit a pixel-to-grid homography.")
    predicted = cv2.perspectiveTransform(
        source[None].astype(np.float32), homography
    )[0]
    residuals = np.linalg.norm(predicted - target, axis=1)
    return homography, inliers[:, 0].astype(bool), source, residuals


def render_rectified(
    image: np.ndarray,
    homography: np.ndarray,
    vertical: list[DetectedLine],
    horizontal: list[DetectedLine],
    args: argparse.Namespace,
    output_dir: Path,
) -> tuple[Path, Path, np.ndarray]:
    pixels_per_square = args.pixels_per_square
    margin_squares = args.margin_squares
    max_x_index = max(line.grid_index for line in vertical)
    max_y_index = max(line.grid_index for line in horizontal)
    output_width = (max_x_index + 2 * margin_squares) * pixels_per_square + 1
    output_height = (max_y_index + 2 * margin_squares) * pixels_per_square + 1
    grid_to_output = np.asarray(
        (
            (pixels_per_square, 0.0, margin_squares * pixels_per_square),
            (0.0, pixels_per_square, margin_squares * pixels_per_square),
            (0.0, 0.0, 1.0),
        ),
        dtype=np.float64,
    )
    pixel_to_output = grid_to_output @ homography
    rectified_bgr = cv2.warpPerspective(
        cv2.cvtColor(image, cv2.COLOR_RGB2BGR),
        pixel_to_output,
        (output_width, output_height),
        flags=cv2.INTER_CUBIC,
        borderValue=(245, 245, 245),
    )
    rectified_path = output_dir / f"{args.image.stem}_rectified.png"
    cv2.imwrite(str(rectified_path), rectified_bgr)

    overlay = rectified_bgr.copy()
    x_origin = margin_squares * pixels_per_square
    y_origin = margin_squares * pixels_per_square
    for line in vertical:
        x = x_origin + line.grid_index * pixels_per_square
        cv2.line(overlay, (x, 0), (x, output_height - 1), (0, 0, 255), 1)
    for line in horizontal:
        y = y_origin + line.grid_index * pixels_per_square
        cv2.line(overlay, (0, y), (output_width - 1, y), (0, 0, 255), 1)
    overlay_path = output_dir / f"{args.image.stem}_grid_qa.png"
    cv2.imwrite(str(overlay_path), overlay)
    return rectified_path, overlay_path, pixel_to_output


def line_report(line: DetectedLine) -> dict[str, float | int]:
    return {
        "position_px_at_reference": line.position,
        "slope": line.slope,
        "intercept": line.intercept,
        "maximum_segment_length_px": line.length,
        "grid_index": line.grid_index,
    }


def main() -> None:
    args = parse_args()
    grid_pitch_in = args.grid_pitch_in
    if grid_pitch_in is None and args.grid_pitch_mm is None:
        grid_pitch_in = 0.2
    if grid_pitch_in is None:
        grid_pitch_in = args.grid_pitch_mm / MM_PER_INCH
    if grid_pitch_in <= 0.0:
        raise ValueError("The graph-paper pitch must be positive.")
    grid_pitch_mm = grid_pitch_in * MM_PER_INCH
    if args.margin_squares < 0:
        raise ValueError("--margin-squares cannot be negative.")
    image = np.asarray(Image.open(args.image).convert("RGB"))
    x_min, y_min, x_max, y_max = args.crop
    if not (0 <= x_min < x_max <= image.shape[1]):
        raise ValueError("Crop X coordinates are outside the image.")
    if not (0 <= y_min < y_max <= image.shape[0]):
        raise ValueError("Crop Y coordinates are outside the image.")

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    mask = green_mask(image, args)
    vertical, horizontal, vertical_spacing, horizontal_spacing = (
        detect_line_families(mask, args)
    )
    homography, inliers, source_points, residuals = homography_from_grid(
        vertical, horizontal, args
    )
    rectified_path, overlay_path, pixel_to_output = render_rectified(
        image,
        homography,
        vertical,
        horizontal,
        args,
        output_dir,
    )

    inlier_residuals_in = residuals[inliers] * grid_pitch_in
    inlier_residuals_mm = inlier_residuals_in * MM_PER_INCH
    report = {
        "status": "CALIBRATED_PLANAR_REFERENCE",
        "source": {
            "image": str(args.image),
            "sha256": file_sha256(args.image),
            "image_size_px": [int(image.shape[1]), int(image.shape[0])],
        },
        "settings": {
            "crop_xyxy_px": args.crop,
            "grid_pitch_in": grid_pitch_in,
            "grid_pitch_mm": grid_pitch_mm,
            "pixels_per_square": args.pixels_per_square,
            "margin_squares": args.margin_squares,
        },
        "detection": {
            "vertical_line_count": len(vertical),
            "horizontal_line_count": len(horizontal),
            "vertical_spacing_px_at_reference": vertical_spacing,
            "horizontal_spacing_px_at_reference": horizontal_spacing,
            "control_point_count": int(len(source_points)),
            "inlier_control_point_count": int(np.count_nonzero(inliers)),
            "inlier_residual_median_in": float(np.median(inlier_residuals_in)),
            "inlier_residual_maximum_in": float(np.max(inlier_residuals_in)),
            "inlier_residual_median_mm": float(np.median(inlier_residuals_mm)),
            "inlier_residual_maximum_mm": float(np.max(inlier_residuals_mm)),
        },
        "transforms": {
            "pixel_to_grid_squares": homography.tolist(),
            "pixel_to_rectified_output": pixel_to_output.tolist(),
            "pixel_to_imperial_inches": (
                np.diag((grid_pitch_in, grid_pitch_in, 1.0)) @ homography
            ).tolist(),
            "pixel_to_metric_mm": (
                np.diag((grid_pitch_mm, grid_pitch_mm, 1.0)) @ homography
            ).tolist(),
        },
        "vertical_lines": [line_report(line) for line in vertical],
        "horizontal_lines": [line_report(line) for line in horizontal],
        "limitations": [
            "Valid only for geometry lying in the graph-paper plane.",
            "Pencil tracing width and tracing fidelity are separate uncertainties.",
            "Raised hardware dimensions remain subject to parallax.",
        ],
    }
    report_path = output_dir / f"{args.image.stem}_calibration.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")

    print(json.dumps(report["detection"], indent=2))
    print(f"Wrote {rectified_path}")
    print(f"Wrote {overlay_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
