#!/usr/bin/env python3
"""Cross-check reported physical base-plate dimensions against its scan."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from infer_tabernacle_dimensions import bottom_plate_top_height
from inspect_shoe_scan import load_obj


REGISTRATION_PATH = Path(
    "reference/scans/Base_Plate/registered/planar_registration_report.json"
)
SEGMENTATION_PATH = Path(
    "reference/scans/Base_Plate/processed/segmentation_report.json"
)
MESH_PATH = Path(
    "reference/scans/Base_Plate/processed/Base_Plate_segmented_open_surface.obj"
)
OUTPUT_PATH = Path(
    "reference/scans/Base_Plate/measurement_checks/"
    "physical_dimension_crosscheck.json"
)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dimension(value_in: float) -> dict[str, float]:
    return {"in": value_in, "mm": value_in * 25.4}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overall-length-in", type=float, required=True)
    parser.add_argument("--overall-width-in", type=float, required=True)
    parser.add_argument("--thickness-in", type=float, required=True)
    parser.add_argument("--hole-length-spacing-in", type=float, required=True)
    parser.add_argument("--hole-width-spacing-in", type=float, required=True)
    parser.add_argument("--registration-report", type=Path, default=REGISTRATION_PATH)
    parser.add_argument("--segmentation-report", type=Path, default=SEGMENTATION_PATH)
    parser.add_argument("--mesh", type=Path, default=MESH_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    return parser.parse_args()


def robust_plate_height_raw(mesh, segmentation: dict) -> float:
    vertices = mesh.vertices
    triangles = vertices[mesh.face_vertices]
    centers = triangles.mean(axis=1)
    normal_vectors = np.cross(
        triangles[:, 1] - triangles[:, 0],
        triangles[:, 2] - triangles[:, 0],
    )
    normal_lengths = np.linalg.norm(normal_vectors, axis=1)
    normals = normal_vectors / np.maximum(normal_lengths[:, None], 1e-30)
    areas = normal_lengths / 2.0
    plane_a, plane_b, plane_c = segmentation["desk_detection"][
        "plane_coefficients_a_b_c"
    ]
    heights = centers[:, 1] - (
        plane_a * centers[:, 0] + plane_b * centers[:, 2] + plane_c
    )
    return bottom_plate_top_height(heights, normals, areas)


def point_distance(points: dict, first: str, second: str) -> float:
    return math.dist(points[first], points[second])


def main() -> None:
    args = parse_args()
    reported_groups = {
        "overall_length": args.overall_length_in,
        "overall_width": args.overall_width_in,
        "plate_thickness": args.thickness_in,
        "outer_hole_lengthwise_spacing": args.hole_length_spacing_in,
        "outer_hole_widthwise_spacing": args.hole_width_spacing_in,
    }
    if any(value <= 0.0 for value in reported_groups.values()):
        raise ValueError("All supplied dimensions must be positive.")

    registration = json.loads(
        args.registration_report.read_text(encoding="ascii")
    )
    segmentation = json.loads(
        args.segmentation_report.read_text(encoding="ascii")
    )
    mesh = load_obj(args.mesh)
    bounds = registration["mesh_projection"]["bounds"]["size_x_z_raw"]
    points = registration["mesh_projection"]["ordered_hole_centers_raw"]

    raw_features = {
        "overall_length": max(bounds),
        "overall_width": min(bounds),
        "plate_thickness": robust_plate_height_raw(mesh, segmentation),
        "outer_hole_lengthwise_spacing_side_1": point_distance(
            points, "outer_top_left", "outer_top_right"
        ),
        "outer_hole_lengthwise_spacing_side_2": point_distance(
            points, "outer_bottom_left", "outer_bottom_right"
        ),
        "outer_hole_widthwise_spacing_end_1": point_distance(
            points, "outer_top_left", "outer_bottom_left"
        ),
        "outer_hole_widthwise_spacing_end_2": point_distance(
            points, "outer_top_right", "outer_bottom_right"
        ),
    }
    reported_feature_values = {
        "overall_length": reported_groups["overall_length"],
        "overall_width": reported_groups["overall_width"],
        "plate_thickness": reported_groups["plate_thickness"],
        "outer_hole_lengthwise_spacing_side_1": reported_groups[
            "outer_hole_lengthwise_spacing"
        ],
        "outer_hole_lengthwise_spacing_side_2": reported_groups[
            "outer_hole_lengthwise_spacing"
        ],
        "outer_hole_widthwise_spacing_end_1": reported_groups[
            "outer_hole_widthwise_spacing"
        ],
        "outer_hole_widthwise_spacing_end_2": reported_groups[
            "outer_hole_widthwise_spacing"
        ],
    }
    candidate_scales = {
        name: reported_feature_values[name] / raw_value
        for name, raw_value in raw_features.items()
    }
    planar_names = [name for name in candidate_scales if name != "plate_thickness"]
    planar_scales = [candidate_scales[name] for name in planar_names]
    all_scales = list(candidate_scales.values())

    report = {
        "status": "REPORTED_PHYSICAL_MEASUREMENTS_UNCERTAINTY_PENDING",
        "source": {
            "registration_report": str(args.registration_report),
            "registration_report_sha256": file_sha256(args.registration_report),
            "segmentation_report": str(args.segmentation_report),
            "segmentation_report_sha256": file_sha256(args.segmentation_report),
            "segmented_mesh": str(args.mesh),
            "segmented_mesh_sha256": file_sha256(args.mesh),
            "measurement_source": "user statement dated 2026-07-18",
            "measurement_instrument": "ruler",
            "minimum_graduation_in": 0.0625,
            "hole_spacing_convention": "center-to-center unless otherwise stated",
        },
        "reported_measurements": {
            name: dimension(value) for name, value in reported_groups.items()
        },
        "scan_features_raw": raw_features,
        "implied_uniform_scales": {
            name: {
                "in_per_raw_unit": value,
                "mm_per_raw_unit": value * 25.4,
            }
            for name, value in candidate_scales.items()
        },
        "planar_candidate_scale_range_in_per_raw_unit": [
            min(planar_scales),
            max(planar_scales),
        ],
        "planar_candidate_scale_spread_percent_of_minimum": (
            max(planar_scales) / min(planar_scales) - 1.0
        )
        * 100.0,
        "all_candidate_scale_range_in_per_raw_unit": [
            min(all_scales),
            max(all_scales),
        ],
        "all_candidate_scale_spread_percent_of_minimum": (
            max(all_scales) / min(all_scales) - 1.0
        )
        * 100.0,
        "disposition": "NO_CONSENSUS_SCALE_SELECTED",
        "limitations": [
            "Measurements used a ruler with 1/16 in minimum graduation.",
            "Reading uncertainty and endpoint repeatability were not supplied.",
            "Outer-hole spacings are confirmed center-to-center.",
            "Overall endpoints and boat-axis orientation require confirmation.",
            "Scan envelopes include rough edges and reconstruction error.",
            "Desk-plane-to-top-face height may include vertical scan distortion.",
            "No candidate may be used as a fabrication scale until resolved.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps(report["implied_uniform_scales"], indent=2))
    print(
        "Planar candidate scale spread: "
        f"{report['planar_candidate_scale_spread_percent_of_minimum']:.3f}%"
    )
    print(
        "All candidate scale spread: "
        f"{report['all_candidate_scale_spread_percent_of_minimum']:.3f}%"
    )
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
