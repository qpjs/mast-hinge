#!/usr/bin/env python3
"""Register unscaled scan projections to calibrated graph-paper tracings."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from inspect_shoe_scan import load_obj


MM_PER_INCH = 25.4


@dataclass(frozen=True)
class LandmarkRegion:
    name: str
    seed_x: float
    seed_y: float
    half_width: int
    half_height: int
    minimum_radius: int
    maximum_radius: int


PARTS = {
    "shoe": {
        "mesh": Path(
            "reference/scans/Mast_Shoe/processed/"
            "Mast_Shoe_segmented_open_surface.obj"
        ),
        "image": Path(
            "reference/photos/calibrated/Mast_Shoe/IMG_4199_rectified.png"
        ),
        "calibration": Path(
            "reference/photos/calibrated/Mast_Shoe/IMG_4199_calibration.json"
        ),
        "output_dir": Path("reference/scans/Mast_Shoe/registered"),
        "regions": (
            LandmarkRegion("upper_mount", 1107, 1069, 180, 180, 45, 110),
            LandmarkRegion("lower_mount", 1128, 2278, 180, 180, 35, 100),
        ),
        "expected_mesh_holes": 2,
    },
    "base_plate": {
        "mesh": Path(
            "reference/scans/Base_Plate/processed/"
            "Base_Plate_segmented_open_surface.obj"
        ),
        "image": Path(
            "reference/photos/calibrated/Base_Plate/IMG_4200_rectified.png"
        ),
        "calibration": Path(
            "reference/photos/calibrated/Base_Plate/IMG_4200_calibration.json"
        ),
        "output_dir": Path("reference/scans/Base_Plate/registered"),
        "regions": (
            LandmarkRegion("outer_top_left", 712, 725, 180, 190, 35, 110),
            LandmarkRegion("outer_bottom_left", 707, 3152, 180, 210, 35, 110),
            LandmarkRegion("outer_top_right", 3726, 771, 110, 210, 35, 110),
            LandmarkRegion("outer_bottom_right", 3718, 3154, 110, 210, 35, 110),
            LandmarkRegion("inner_left", 1692, 1945, 210, 220, 25, 90),
            LandmarkRegion("inner_right", 2911, 1897, 220, 220, 30, 100),
        ),
        "expected_mesh_holes": 6,
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Match scan-projection holes to pencil circles in a calibrated "
            "graph-paper tracing. Outputs remain reference-only."
        )
    )
    parser.add_argument("--part", choices=tuple(PARTS), required=True)
    parser.add_argument("--projection-resolution", type=int, default=5000)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def detect_landmark_circles(
    image: np.ndarray,
    regions: tuple[LandmarkRegion, ...],
) -> tuple[dict[str, np.ndarray], dict[str, dict[str, float | int]]]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    parameter_votes = (30, 35, 40, 45, 50)
    centers: dict[str, np.ndarray] = {}
    reports: dict[str, dict[str, float | int]] = {}

    for region in regions:
        x_min = max(0, int(round(region.seed_x - region.half_width)))
        x_max = min(image.shape[1], int(round(region.seed_x + region.half_width)))
        y_min = max(0, int(round(region.seed_y - region.half_height)))
        y_max = min(image.shape[0], int(round(region.seed_y + region.half_height)))
        crop = gray[y_min:y_max, x_min:x_max]
        candidates = []
        for vote_threshold in parameter_votes:
            circles = cv2.HoughCircles(
                crop,
                cv2.HOUGH_GRADIENT,
                dp=1.0,
                minDist=80,
                param1=80,
                param2=vote_threshold,
                minRadius=region.minimum_radius,
                maxRadius=region.maximum_radius,
            )
            if circles is None:
                continue
            circles = circles[0].astype(np.float64)
            circles[:, 0] += x_min
            circles[:, 1] += y_min
            distances = np.hypot(
                circles[:, 0] - region.seed_x,
                circles[:, 1] - region.seed_y,
            )
            candidates.append(circles[int(np.argmin(distances))])

        if len(candidates) < 3:
            raise ValueError(
                f"Unable to locate a stable pencil circle for {region.name}."
            )
        candidates_array = np.asarray(candidates)
        median = np.median(candidates_array, axis=0)
        center_spread = np.linalg.norm(
            candidates_array[:, :2] - median[:2], axis=1
        )
        centers[region.name] = median[:2]
        reports[region.name] = {
            "center_x_px": float(median[0]),
            "center_y_px": float(median[1]),
            "median_radius_px": float(median[2]),
            "detection_run_count": len(candidates),
            "maximum_center_spread_px": float(center_spread.max()),
        }
    return centers, reports


def project_mesh(
    mesh_path: Path,
    resolution: int,
) -> tuple[list[dict[str, float | int]], np.ndarray, dict[str, list[float]]]:
    mesh = load_obj(mesh_path)
    plan_points = mesh.vertices[:, (0, 2)]
    minimum = plan_points.min(axis=0)
    maximum = plan_points.max(axis=0)
    size = maximum - minimum
    scale = resolution / float(size.max())
    image_size = np.ceil(size * scale).astype(int) + 21
    pixels = np.rint((plan_points - minimum) * scale).astype(np.int32) + 10
    pixels[:, 1] = image_size[1] - 1 - pixels[:, 1]
    triangles = pixels[mesh.face_vertices]
    mask = np.zeros((image_size[1], image_size[0]), dtype=np.uint8)
    for start in range(0, len(triangles), 10000):
        cv2.fillPoly(mask, triangles[start : start + 10000], 255)

    inverse = (mask == 0).astype(np.uint8)
    component_count, _, stats, centroids = cv2.connectedComponentsWithStats(
        inverse, 8
    )
    enclosed = []
    for component in range(1, component_count):
        x, y, width, height, area = stats[component]
        touches_border = (
            x == 0
            or y == 0
            or x + width == mask.shape[1]
            or y + height == mask.shape[0]
        )
        if touches_border or area < 100:
            continue
        center_x, center_y = centroids[component]
        raw_x = (center_x - 10) / scale + minimum[0]
        raw_z = ((image_size[1] - 1 - center_y) - 10) / scale + minimum[1]
        enclosed.append(
            {
                "area_px": int(area),
                "center_x_raw": float(raw_x),
                "center_z_raw": float(raw_z),
            }
        )
    enclosed.sort(key=lambda item: int(item["area_px"]), reverse=True)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError("The mesh projection has no external contour.")
    contour = max(contours, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    contour_raw = np.empty_like(contour)
    contour_raw[:, 0] = (contour[:, 0] - 10) / scale + minimum[0]
    contour_raw[:, 1] = (
        (image_size[1] - 1 - contour[:, 1]) - 10
    ) / scale + minimum[1]
    contour_raw = contour_raw[:: max(1, len(contour_raw) // 2500)]
    bounds = {
        "minimum_x_z_raw": minimum.tolist(),
        "maximum_x_z_raw": maximum.tolist(),
        "size_x_z_raw": size.tolist(),
    }
    return enclosed, contour_raw, bounds


def order_mesh_holes(
    part: str,
    enclosed: list[dict[str, float | int]],
) -> dict[str, np.ndarray]:
    expected_count = int(PARTS[part]["expected_mesh_holes"])
    if len(enclosed) < expected_count:
        raise ValueError(
            f"Expected {expected_count} mesh holes, found {len(enclosed)}."
        )
    holes = np.asarray(
        [
            (item["center_x_raw"], item["center_z_raw"])
            for item in enclosed[:expected_count]
        ],
        dtype=np.float64,
    )
    if part == "shoe":
        order = np.argsort(holes[:, 1])[::-1]
        return {"upper_mount": holes[order[0]], "lower_mount": holes[order[1]]}

    outer = holes[np.argsort(np.linalg.norm(holes, axis=1))[::-1][:4]]
    inner = np.asarray(
        [point for point in holes if not np.any(np.all(point == outer, axis=1))]
    )
    positive_z = outer[outer[:, 1] > 0]
    negative_z = outer[outer[:, 1] < 0]
    if len(positive_z) != 2 or len(negative_z) != 2 or len(inner) != 2:
        raise ValueError("Unable to classify the six base-plate holes.")
    return {
        "outer_top_left": negative_z[np.argmin(negative_z[:, 0])],
        "outer_bottom_left": negative_z[np.argmax(negative_z[:, 0])],
        "outer_top_right": positive_z[np.argmin(positive_z[:, 0])],
        "outer_bottom_right": positive_z[np.argmax(positive_z[:, 0])],
        "inner_left": inner[np.argmin(inner[:, 1])],
        "inner_right": inner[np.argmax(inner[:, 1])],
    }


def fit_similarity(
    source: np.ndarray,
    target: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, str]:
    observations = target.reshape(-1)
    candidates = []
    for orientation in ("rotation", "reflection"):
        design_rows = []
        for x_value, z_value in source:
            if orientation == "rotation":
                design_rows.append((x_value, -z_value, 1.0, 0.0))
                design_rows.append((z_value, x_value, 0.0, 1.0))
            else:
                design_rows.append((x_value, z_value, 1.0, 0.0))
                design_rows.append((-z_value, x_value, 0.0, 1.0))
        parameters, _, _, _ = np.linalg.lstsq(
            np.asarray(design_rows), observations, rcond=None
        )
        a_value, b_value, translate_u, translate_v = parameters
        if orientation == "rotation":
            matrix = np.asarray(
                (
                    (a_value, -b_value, translate_u),
                    (b_value, a_value, translate_v),
                )
            )
        else:
            matrix = np.asarray(
                (
                    (a_value, b_value, translate_u),
                    (b_value, -a_value, translate_v),
                )
            )
        homogeneous = np.column_stack((source, np.ones(len(source))))
        predicted = homogeneous @ matrix.T
        squared_error = float(np.sum((predicted - target) ** 2))
        candidates.append((squared_error, matrix, predicted, orientation))
    _, matrix, predicted, orientation = min(candidates, key=lambda item: item[0])
    return matrix, predicted, orientation


def transform_points(points: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    return np.column_stack((points, np.ones(len(points)))) @ matrix.T


def measurement_report(
    names: list[str],
    trace_points: np.ndarray,
    mesh_points: np.ndarray,
    pixel_size_in: float,
) -> dict[str, dict[str, float]]:
    pairs = {}
    for first_index in range(len(names)):
        for second_index in range(first_index + 1, len(names)):
            first = names[first_index]
            second = names[second_index]
            trace_distance_in = float(
                np.linalg.norm(trace_points[second_index] - trace_points[first_index])
                * pixel_size_in
            )
            mesh_distance = float(
                np.linalg.norm(mesh_points[second_index] - mesh_points[first_index])
            )
            pairs[f"{first}__to__{second}"] = {
                "trace_distance_in": trace_distance_in,
                "trace_distance_mm": trace_distance_in * MM_PER_INCH,
                "mesh_distance_raw": mesh_distance,
                "implied_scale_in_per_raw_unit": trace_distance_in / mesh_distance,
                "implied_scale_mm_per_raw_unit": (
                    trace_distance_in * MM_PER_INCH / mesh_distance
                ),
            }
    return pairs


def render_qa(
    image: np.ndarray,
    names: list[str],
    trace_points: np.ndarray,
    predicted_points: np.ndarray,
    contour_points: np.ndarray,
    output_path: Path,
) -> None:
    overlay = image.copy()
    contour_pixels = np.rint(contour_points).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(overlay, [contour_pixels], True, (255, 180, 0), 3, cv2.LINE_AA)
    for name, trace_point, predicted_point in zip(
        names, trace_points, predicted_points
    ):
        trace_pixel = tuple(np.rint(trace_point).astype(int))
        predicted_pixel = tuple(np.rint(predicted_point).astype(int))
        cv2.drawMarker(
            overlay,
            trace_pixel,
            (0, 0, 255),
            cv2.MARKER_CROSS,
            32,
            3,
        )
        cv2.drawMarker(
            overlay,
            predicted_pixel,
            (255, 180, 0),
            cv2.MARKER_TILTED_CROSS,
            32,
            3,
        )
        cv2.putText(
            overlay,
            name,
            (trace_pixel[0] + 18, trace_pixel[1] - 18),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (20, 20, 20),
            4,
            cv2.LINE_AA,
        )
        cv2.putText(
            overlay,
            name,
            (trace_pixel[0] + 18, trace_pixel[1] - 18),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (245, 245, 245),
            2,
            cv2.LINE_AA,
        )
    cv2.imwrite(str(output_path), overlay)


def main() -> None:
    args = parse_args()
    if args.projection_resolution < 1000:
        raise ValueError("--projection-resolution must be at least 1000 pixels.")
    config = PARTS[args.part]
    mesh_path = Path(config["mesh"])
    image_path = Path(config["image"])
    calibration_path = Path(config["calibration"])
    output_dir = Path(config["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Unable to read {image_path}.")
    calibration = json.loads(calibration_path.read_text(encoding="ascii"))
    pitch_in = calibration["settings"].get("grid_pitch_in")
    if pitch_in is None:
        pitch_in = float(calibration["settings"]["grid_pitch_mm"]) / MM_PER_INCH
    pitch_in = float(pitch_in)
    pixels_per_square = float(calibration["settings"]["pixels_per_square"])
    pixel_size_in = pitch_in / pixels_per_square

    trace_centers, trace_detection = detect_landmark_circles(
        image, config["regions"]
    )
    enclosed, contour_raw, mesh_bounds = project_mesh(
        mesh_path, args.projection_resolution
    )
    mesh_centers = order_mesh_holes(args.part, enclosed)
    names = [region.name for region in config["regions"]]
    trace_points = np.asarray([trace_centers[name] for name in names])
    mesh_points = np.asarray([mesh_centers[name] for name in names])

    fit_names = names
    if args.part == "base_plate":
        fit_names = [name for name in names if name.startswith("outer_")]
    fit_indices = [names.index(name) for name in fit_names]
    matrix, _, transform_orientation = fit_similarity(
        mesh_points[fit_indices], trace_points[fit_indices]
    )
    predicted_points = transform_points(mesh_points, matrix)
    contour_points = transform_points(contour_raw, matrix)
    residuals_px = np.linalg.norm(predicted_points - trace_points, axis=1)
    scale_px_per_raw = math.hypot(matrix[0, 0], matrix[1, 0])
    scale_in_per_raw = scale_px_per_raw * pixel_size_in
    scale_mm_per_raw = scale_in_per_raw * MM_PER_INCH

    qa_path = output_dir / "planar_registration_qa.png"
    render_qa(
        image,
        names,
        trace_points,
        predicted_points,
        contour_points,
        qa_path,
    )
    pair_measurements = measurement_report(
        names, trace_points, mesh_points, pixel_size_in
    )
    report = {
        "status": "REFERENCE_ONLY_TRACE_REGISTERED_UNVERIFIED_SCALE",
        "part": args.part,
        "source": {
            "segmented_mesh": str(mesh_path),
            "segmented_mesh_sha256": file_sha256(mesh_path),
            "rectified_tracing": str(image_path),
            "rectified_tracing_sha256": file_sha256(image_path),
            "calibration": str(calibration_path),
            "calibration_sha256": file_sha256(calibration_path),
        },
        "trace_detection": {
            "method": "seeded_multi-threshold_Hough_circle_median",
            "pixel_size_in": pixel_size_in,
            "pixel_size_mm": pixel_size_in * MM_PER_INCH,
            "landmarks": trace_detection,
        },
        "mesh_projection": {
            "projection_axes": ["OBJ_X", "OBJ_Z"],
            "projection_resolution_px": args.projection_resolution,
            "bounds": mesh_bounds,
            "selected_enclosed_components": enclosed[
                : int(config["expected_mesh_holes"])
            ],
            "ordered_hole_centers_raw": {
                name: mesh_centers[name].tolist() for name in names
            },
        },
        "registration": {
            "fit_landmarks": fit_names,
            "transform_orientation": transform_orientation,
            "similarity_matrix_raw_x_z_to_rectified_px": matrix.tolist(),
            "uniform_scale_in_per_raw_unit": scale_in_per_raw,
            "uniform_scale_mm_per_raw_unit": scale_mm_per_raw,
            "landmark_residuals_in": {
                name: float(residual * pixel_size_in)
                for name, residual in zip(names, residuals_px)
            },
            "landmark_residuals_mm": {
                name: float(residual * pixel_size_in * MM_PER_INCH)
                for name, residual in zip(names, residuals_px)
            },
            "maximum_landmark_residual_in": float(
                residuals_px.max() * pixel_size_in
            ),
            "maximum_landmark_residual_mm": float(
                residuals_px.max() * pixel_size_in * MM_PER_INCH
            ),
            "scaled_scan_plan_bounds_in": (
                np.asarray(mesh_bounds["size_x_z_raw"]) * scale_in_per_raw
            ).tolist(),
            "scaled_scan_plan_bounds_mm": (
                np.asarray(mesh_bounds["size_x_z_raw"]) * scale_mm_per_raw
            ).tolist(),
        },
        "pair_measurements": pair_measurements,
        "limitations": [
            "Pencil circles and outlines are traced references, not hole gauges.",
            "The graph calibration residual does not include tracing error.",
            "No OBJ unit is assumed; the reported factor is a fitted scale only.",
            "Physical hole spacing and two overall dimensions remain required.",
            "The scan is open and may contain local photogrammetry distortion.",
        ],
    }
    report_path = output_dir / "planar_registration_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps(report["registration"], indent=2))
    print(f"Wrote {qa_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
