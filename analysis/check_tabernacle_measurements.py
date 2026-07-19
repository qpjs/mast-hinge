#!/usr/bin/env python3
"""Cross-check reported tabernacle dimensions against inferred raw scan features."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


INFERENCE_PATH = Path(
    "reference/scans/Tabernacle/inferred/inferred_dimensions_report.json"
)
OUTPUT_PATH = Path(
    "reference/scans/Tabernacle/measurement_checks/"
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
    parser.add_argument("--side-height-in", type=float, required=True)
    parser.add_argument("--plate-thickness-in", type=float, required=True)
    parser.add_argument("--shared-hole-spacing-in", type=float, required=True)
    parser.add_argument("--slot-length-in", type=float, required=True)
    parser.add_argument("--slot-lower-height-above-base-in", type=float, required=True)
    parser.add_argument("--inference-report", type=Path, default=INFERENCE_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    reported_groups = {
        "overall_length": args.overall_length_in,
        "overall_width": args.overall_width_in,
        "side_height_above_base_top": args.side_height_in,
        "plate_thickness": args.plate_thickness_in,
        "shared_mounting_hole_spacing": args.shared_hole_spacing_in,
        "side_slot_length": args.slot_length_in,
        "side_slot_lower_height_above_base_top": (
            args.slot_lower_height_above_base_in
        ),
    }
    if any(value <= 0.0 for value in reported_groups.values()):
        raise ValueError("All supplied dimensions must be positive.")

    inference = json.loads(args.inference_report.read_text(encoding="ascii"))
    dimensions = inference["inferred_dimensions"]
    scale = inference["scale_inference"]
    plan_raw = sorted(
        (
            dimensions["overall_OBJ_X_envelope"]["raw_scan_units"],
            dimensions["overall_OBJ_Z_envelope"]["raw_scan_units"],
        )
    )
    raw_features = {
        "overall_length": plan_raw[1],
        "overall_width": plan_raw[0],
        "side_height_above_base_top": dimensions[
            "vertical_plate_height_above_bottom_plate_top"
        ]["raw_scan_units"],
        "bottom_plate_thickness": dimensions[
            "bottom_plate_top_above_mounting_plane"
        ]["raw_scan_units"],
        "negative_OBJ_Z_side_plate_thickness": dimensions[
            "negative_Z_plate_thickness"
        ]["raw_scan_units"],
        "positive_OBJ_Z_side_plate_thickness": dimensions[
            "positive_Z_plate_thickness"
        ]["raw_scan_units"],
        "shared_mounting_hole_spacing": scale[
            "tabernacle_mounting_hole_spacing_raw"
        ],
        "negative_OBJ_Z_side_slot_length": inference["inferred_slots"][
            "negative_OBJ_Z_plate"
        ]["overall_length"]["raw_scan_units"],
        "positive_OBJ_Z_side_slot_length": inference["inferred_slots"][
            "positive_OBJ_Z_plate"
        ]["overall_length"]["raw_scan_units"],
        "negative_OBJ_Z_side_slot_center_height_above_mounting_plane": (
            inference["inferred_slots"]["negative_OBJ_Z_plate"]
            ["center_height_above_mounting_plane"]["raw_scan_units"]
        ),
        "positive_OBJ_Z_side_slot_center_height_above_mounting_plane": (
            inference["inferred_slots"]["positive_OBJ_Z_plate"]
            ["center_height_above_mounting_plane"]["raw_scan_units"]
        ),
    }
    slot_center_above_mounting_plane = (
        reported_groups["plate_thickness"]
        + reported_groups["side_slot_lower_height_above_base_top"]
        + reported_groups["side_slot_length"] / 2.0
    )
    reported_feature_values = {
        "overall_length": reported_groups["overall_length"],
        "overall_width": reported_groups["overall_width"],
        "side_height_above_base_top": reported_groups[
            "side_height_above_base_top"
        ],
        "bottom_plate_thickness": reported_groups["plate_thickness"],
        "negative_OBJ_Z_side_plate_thickness": reported_groups[
            "plate_thickness"
        ],
        "positive_OBJ_Z_side_plate_thickness": reported_groups[
            "plate_thickness"
        ],
        "shared_mounting_hole_spacing": reported_groups[
            "shared_mounting_hole_spacing"
        ],
        "negative_OBJ_Z_side_slot_length": reported_groups["side_slot_length"],
        "positive_OBJ_Z_side_slot_length": reported_groups["side_slot_length"],
        "negative_OBJ_Z_side_slot_center_height_above_mounting_plane": (
            slot_center_above_mounting_plane
        ),
        "positive_OBJ_Z_side_slot_center_height_above_mounting_plane": (
            slot_center_above_mounting_plane
        ),
    }
    candidate_scales = {
        name: reported_feature_values[name] / raw_value
        for name, raw_value in raw_features.items()
    }
    scale_values = list(candidate_scales.values())

    report = {
        "status": "REPORTED_PHYSICAL_MEASUREMENTS_UNCERTAINTY_PENDING",
        "source": {
            "inference_report": str(args.inference_report),
            "inference_report_sha256": file_sha256(args.inference_report),
            "measurement_source": "user statements dated 2026-07-18",
            "shared_hole_spacing_source": "reported mast-shoe measurement",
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
        "candidate_scale_range_in_per_raw_unit": [
            min(scale_values),
            max(scale_values),
        ],
        "candidate_scale_spread_percent_of_minimum": (
            max(scale_values) / min(scale_values) - 1.0
        )
        * 100.0,
        "disposition": "NO_CONSENSUS_SCALE_SELECTED",
        "confirmed_reported_slot_observations": {
            "distance_from_front_on_center_in": 2.375,
            "overall_slot_length_in": 3.75,
            "lower_end_above_base_top_in": reported_groups[
                "side_slot_lower_height_above_base_top"
            ],
            "derived_center_above_base_top_in": (
                reported_groups["side_slot_lower_height_above_base_top"]
                + reported_groups["side_slot_length"] / 2.0
            ),
            "derived_upper_end_above_base_top_in": (
                reported_groups["side_slot_lower_height_above_base_top"]
                + reported_groups["side_slot_length"]
            ),
            "derived_clearance_to_side_top_in": (
                reported_groups["side_height_above_base_top"]
                - reported_groups["side_slot_lower_height_above_base_top"]
                - reported_groups["side_slot_length"]
            ),
            "derived_center_above_mounting_plane_in": (
                slot_center_above_mounting_plane
            ),
        },
        "limitations": [
            "Measurements used a ruler with 1/16 in minimum graduation.",
            "Reading uncertainty and endpoint repeatability were not supplied.",
            "Plate thickness is provisionally applied to the base and both sides.",
            "Shared hole spacing comes from the shoe, not a direct tabernacle reading.",
            "Overall long/short axes are not yet assigned to boat coordinates.",
            "Slot center-height checks depend on the reported 1/4 in bottom plate thickness.",
            "Slot front offset is not fitted until scan fore/aft orientation is assigned.",
            "No candidate may be used as a fabrication scale until resolved.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    print(json.dumps(report["implied_uniform_scales"], indent=2))
    print(
        "Candidate scale spread: "
        f"{report['candidate_scale_spread_percent_of_minimum']:.3f}%"
    )
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
