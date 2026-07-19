#!/usr/bin/env python3
"""Infer reference-only tabernacle dimensions from traced hole spacing and scan."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from inspect_shoe_scan import load_obj
from register_planar_references import project_mesh


MESH_PATH = Path(
    "reference/scans/Tabernacle/processed/Tabernacle_segmented_open_surface.obj"
)
SEGMENTATION_REPORT_PATH = Path(
    "reference/scans/Tabernacle/processed/segmentation_report.json"
)
SHOE_REPORT_PATH = Path(
    "reference/scans/Mast_Shoe/registered/planar_registration_report.json"
)
BASE_REPORT_PATH = Path(
    "reference/scans/Base_Plate/registered/planar_registration_report.json"
)
OUTPUT_DIR = Path("reference/scans/Tabernacle/inferred")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def scaled_dimension(
    raw_value: float,
    scale_low: float,
    scale_high: float,
    scale_consensus: float,
) -> dict[str, float | list[float]]:
    inferred_in = float(raw_value * scale_consensus)
    range_in = [
        float(raw_value * scale_low),
        float(raw_value * scale_high),
    ]
    return {
        "raw_scan_units": float(raw_value),
        "inferred_in": inferred_in,
        "inferred_mm": inferred_in * 25.4,
        "trace_scale_range_in": range_in,
        "trace_scale_range_mm": [value * 25.4 for value in range_in],
    }


def weighted_two_cluster(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
    centers = np.quantile(values, (0.2, 0.8)).astype(np.float64)
    for _ in range(40):
        labels = np.argmin(np.abs(values[:, None] - centers[None, :]), axis=1)
        updated = centers.copy()
        for cluster in range(2):
            selected = labels == cluster
            if np.any(selected):
                updated[cluster] = np.average(
                    values[selected], weights=weights[selected]
                )
        if np.max(np.abs(updated - centers)) < 1e-12:
            break
        centers = updated
    return np.sort(centers)


def bottom_plate_top_height(
    face_heights: np.ndarray,
    face_normals: np.ndarray,
    face_areas: np.ndarray,
) -> float:
    selected = (np.abs(face_normals[:, 1]) > 0.95) & (face_heights < 0.03)
    heights = face_heights[selected]
    weights = face_areas[selected]
    edges = np.linspace(0.0, 0.03, 301)
    histogram, _ = np.histogram(heights, bins=edges, weights=weights)
    peak = int(np.argmax(histogram))
    low = edges[max(0, peak - 1)]
    high = edges[min(len(edges) - 1, peak + 2)]
    local = (heights >= low) & (heights <= high)
    return float(np.average(heights[local], weights=weights[local]))


def project_side_plate(
    mesh,
    selected_faces: np.ndarray,
    mounting_hole_mid_x: float,
    resolution: int = 3000,
) -> tuple[np.ndarray, dict[str, float | int]]:
    plan_points = mesh.vertices[:, (0, 1)]
    minimum = plan_points.min(axis=0)
    maximum = plan_points.max(axis=0)
    size = maximum - minimum
    scale = resolution / float(size.max())
    image_size = np.ceil(size * scale).astype(int) + 21
    pixels = np.rint((plan_points - minimum) * scale).astype(np.int32) + 10
    pixels[:, 1] = image_size[1] - 1 - pixels[:, 1]
    triangles = pixels[mesh.face_vertices[selected_faces]]
    mask = np.zeros((image_size[1], image_size[0]), dtype=np.uint8)
    for start in range(0, len(triangles), 10000):
        cv2.fillPoly(mask, triangles[start : start + 10000], 255)

    inverse = (mask == 0).astype(np.uint8)
    component_count, _, stats, centroids = cv2.connectedComponentsWithStats(
        inverse, 8
    )
    candidates = []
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
        center_x_px, center_y_px = centroids[component]
        center_x_raw = (center_x_px - 10) / scale + minimum[0]
        center_y_raw = (
            (image_size[1] - 1 - center_y_px) - 10
        ) / scale + minimum[1]
        width_raw = width / scale
        height_raw = height / scale
        aspect = height_raw / max(width_raw, 1e-12)
        if (
            aspect > 5.0
            and 0.005 < width_raw < 0.02
            and abs(center_x_raw - mounting_hole_mid_x) < 0.02
        ):
            candidates.append(
                {
                    "area_px": int(area),
                    "center_x_raw": float(center_x_raw),
                    "center_y_raw": float(center_y_raw),
                    "width_raw": float(width_raw),
                    "length_raw": float(height_raw),
                    "bbox_px": [int(x), int(y), int(width), int(height)],
                }
            )
    if not candidates:
        raise ValueError("No elongated slot was found in a side-plate projection.")
    slot = max(candidates, key=lambda item: int(item["area_px"]))
    return mask, slot


def make_qa(
    negative_mask: np.ndarray,
    negative_slot: dict[str, float | int],
    positive_mask: np.ndarray,
    positive_slot: dict[str, float | int],
    output_path: Path,
) -> None:
    views = []
    for label, mask, slot in (
        ("OBJ -Z plate", negative_mask, negative_slot),
        ("OBJ +Z plate", positive_mask, positive_slot),
    ):
        view = np.full((*mask.shape, 3), (57, 71, 67), dtype=np.uint8)
        view[mask > 0] = (58, 164, 232)
        x, y, width, height = slot["bbox_px"]
        cv2.rectangle(view, (x, y), (x + width, y + height), (0, 0, 255), 4)
        cv2.putText(
            view,
            label,
            (30, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.1,
            (245, 245, 245),
            3,
            cv2.LINE_AA,
        )
        views.append(view)
    target_height = max(view.shape[0] for view in views)
    padded = []
    for view in views:
        if view.shape[0] < target_height:
            pad = np.full(
                (target_height - view.shape[0], view.shape[1], 3),
                (57, 71, 67),
                dtype=np.uint8,
            )
            view = np.vstack((view, pad))
        padded.append(view)
    separator = np.full((target_height, 12, 3), 235, dtype=np.uint8)
    cv2.imwrite(str(output_path), np.hstack((padded[0], separator, padded[1])))


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    mesh = load_obj(MESH_PATH)
    segmentation_report = json.loads(
        SEGMENTATION_REPORT_PATH.read_text(encoding="ascii")
    )
    shoe_report = json.loads(SHOE_REPORT_PATH.read_text(encoding="ascii"))
    base_report = json.loads(BASE_REPORT_PATH.read_text(encoding="ascii"))

    enclosed, _, plan_bounds = project_mesh(MESH_PATH, 5000)
    if len(enclosed) < 2:
        raise ValueError("The tabernacle plan projection has fewer than two holes.")
    mounting_holes = enclosed[:2]
    mounting_centers = np.asarray(
        [
            (hole["center_x_raw"], hole["center_z_raw"])
            for hole in mounting_holes
        ]
    )
    mounting_spacing_raw = float(np.linalg.norm(np.diff(mounting_centers, axis=0)))
    mounting_midpoint = mounting_centers.mean(axis=0)

    shoe_spacing_in = float(
        shoe_report["pair_measurements"]["upper_mount__to__lower_mount"][
            "trace_distance_in"
        ]
    )
    base_spacing_in = float(
        base_report["pair_measurements"]["inner_left__to__inner_right"][
            "trace_distance_in"
        ]
    )
    reference_spacings_in = np.asarray((shoe_spacing_in, base_spacing_in))
    scale_candidates = reference_spacings_in / mounting_spacing_raw
    scale_low = float(scale_candidates.min())
    scale_high = float(scale_candidates.max())
    scale_consensus = float(scale_candidates.mean())

    vertices = mesh.vertices
    triangles = vertices[mesh.face_vertices]
    face_centers = triangles.mean(axis=1)
    normal_vectors = np.cross(
        triangles[:, 1] - triangles[:, 0],
        triangles[:, 2] - triangles[:, 0],
    )
    normal_lengths = np.linalg.norm(normal_vectors, axis=1)
    face_areas = normal_lengths / 2.0
    face_normals = normal_vectors / np.maximum(normal_lengths[:, None], 1e-30)

    plane_a, plane_b, plane_c = segmentation_report["desk_detection"][
        "plane_coefficients_a_b_c"
    ]
    vertex_heights = vertices[:, 1] - (
        plane_a * vertices[:, 0] + plane_b * vertices[:, 2] + plane_c
    )
    face_heights = face_centers[:, 1] - (
        plane_a * face_centers[:, 0]
        + plane_b * face_centers[:, 2]
        + plane_c
    )
    base_top_raw = bottom_plate_top_height(
        face_heights, face_normals, face_areas
    )
    overall_height_raw = float(vertex_heights.max())

    vertical_faces = (np.abs(face_normals[:, 2]) > 0.95) & (
        face_heights > base_top_raw + 0.02
    )
    negative = vertical_faces & (face_centers[:, 2] < -0.03)
    positive = vertical_faces & (face_centers[:, 2] > 0.03)
    negative_planes = weighted_two_cluster(
        face_centers[negative, 2], face_areas[negative]
    )
    positive_planes = weighted_two_cluster(
        face_centers[positive, 2], face_areas[positive]
    )

    negative_plate_faces = face_centers[:, 2] < -0.035
    positive_plate_faces = face_centers[:, 2] > 0.035
    negative_mask, negative_slot = project_side_plate(
        mesh, negative_plate_faces, float(mounting_midpoint[0])
    )
    positive_mask, positive_slot = project_side_plate(
        mesh, positive_plate_faces, float(mounting_midpoint[0])
    )

    negative_plate_z = float(negative_planes.mean())
    positive_plate_z = float(positive_planes.mean())
    for slot, plate_z in (
        (negative_slot, negative_plate_z),
        (positive_slot, positive_plate_z),
    ):
        slot["center_height_above_mounting_plane_raw"] = float(
            slot["center_y_raw"]
            - (
                plane_a * slot["center_x_raw"]
                + plane_b * plate_z
                + plane_c
            )
        )

    qa_path = OUTPUT_DIR / "inferred_dimensions_qa.png"
    make_qa(
        negative_mask,
        negative_slot,
        positive_mask,
        positive_slot,
        qa_path,
    )

    dimensions = {
        "overall_OBJ_X_envelope": scaled_dimension(
            plan_bounds["size_x_z_raw"][0], scale_low, scale_high, scale_consensus
        ),
        "overall_OBJ_Z_envelope": scaled_dimension(
            plan_bounds["size_x_z_raw"][1], scale_low, scale_high, scale_consensus
        ),
        "mounting_plane_to_highest_point": scaled_dimension(
            overall_height_raw, scale_low, scale_high, scale_consensus
        ),
        "bottom_plate_top_above_mounting_plane": scaled_dimension(
            base_top_raw, scale_low, scale_high, scale_consensus
        ),
        "vertical_plate_height_above_bottom_plate_top": scaled_dimension(
            overall_height_raw - base_top_raw,
            scale_low,
            scale_high,
            scale_consensus,
        ),
        "negative_Z_plate_thickness": scaled_dimension(
            negative_planes[1] - negative_planes[0],
            scale_low,
            scale_high,
            scale_consensus,
        ),
        "positive_Z_plate_thickness": scaled_dimension(
            positive_planes[1] - positive_planes[0],
            scale_low,
            scale_high,
            scale_consensus,
        ),
        "clear_width_between_vertical_plates": scaled_dimension(
            positive_planes[0] - negative_planes[1],
            scale_low,
            scale_high,
            scale_consensus,
        ),
        "outside_width_across_vertical_plates": scaled_dimension(
            positive_planes[1] - negative_planes[0],
            scale_low,
            scale_high,
            scale_consensus,
        ),
    }
    slot_dimensions = {}
    for name, slot in (
        ("negative_OBJ_Z_plate", negative_slot),
        ("positive_OBJ_Z_plate", positive_slot),
    ):
        slot_dimensions[name] = {
            "width": scaled_dimension(
                slot["width_raw"], scale_low, scale_high, scale_consensus
            ),
            "overall_length": scaled_dimension(
                slot["length_raw"], scale_low, scale_high, scale_consensus
            ),
            "center_height_above_mounting_plane": scaled_dimension(
                slot["center_height_above_mounting_plane_raw"],
                scale_low,
                scale_high,
                scale_consensus,
            ),
            "center_OBJ_X_from_mounting_hole_midpoint": scaled_dimension(
                abs(slot["center_x_raw"] - mounting_midpoint[0]),
                scale_low,
                scale_high,
                scale_consensus,
            ),
        }

    report = {
        "status": "REFERENCE_ONLY_INFERRED_FROM_TRACED_HOLE_SCALE",
        "source": {
            "segmented_mesh": str(MESH_PATH),
            "segmented_mesh_sha256": file_sha256(MESH_PATH),
            "segmentation_report": str(SEGMENTATION_REPORT_PATH),
            "shoe_trace_report": str(SHOE_REPORT_PATH),
            "base_plate_trace_report": str(BASE_REPORT_PATH),
        },
        "scale_inference": {
            "tabernacle_mounting_hole_centers_OBJ_X_Z_raw": mounting_centers.tolist(),
            "tabernacle_mounting_hole_spacing_raw": mounting_spacing_raw,
            "shoe_tracing_reference_spacing_in": shoe_spacing_in,
            "base_plate_tracing_reference_spacing_in": base_spacing_in,
            "implied_scale_candidates_in_per_raw_unit": scale_candidates.tolist(),
            "consensus_scale_in_per_raw_unit": scale_consensus,
            "consensus_scale_mm_per_raw_unit": scale_consensus * 25.4,
            "scale_range_in_per_raw_unit": [scale_low, scale_high],
            "scale_range_mm_per_raw_unit": [
                scale_low * 25.4,
                scale_high * 25.4,
            ],
        },
        "inferred_dimensions": dimensions,
        "inferred_slots": slot_dimensions,
        "raw_fitted_vertical_face_planes_OBJ_Z": {
            "negative_plate": negative_planes.tolist(),
            "positive_plate": positive_planes.tolist(),
        },
        "limitations": [
            "Values are inferred references, not released fabrication dimensions.",
            "The scale interval reflects only disagreement between two tracings.",
            "Graph calibration, pencil fidelity, and local scan error are additional.",
            "OBJ axes are not assigned to boat X/Y until orientation is confirmed.",
            "Slot envelopes are projection fits to rough and locally incomplete mesh data.",
            "Direct caliper, height-gauge, and CMM checks remain required for release.",
        ],
    }
    report_path = OUTPUT_DIR / "inferred_dimensions_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps(report["scale_inference"], indent=2))
    print(json.dumps(report["inferred_dimensions"], indent=2))
    print(json.dumps(report["inferred_slots"], indent=2))
    print(f"Wrote {qa_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
