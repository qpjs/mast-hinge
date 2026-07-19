#!/usr/bin/env python3
"""Cross-check reported physical shoe dimensions against the segmented scan."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


REPORT_PATH = Path(
    "reference/scans/Mast_Shoe/registered/planar_registration_report.json"
)
OUTPUT_PATH = Path(
    "reference/scans/Mast_Shoe/measurement_checks/"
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
    parser.add_argument("--hole-spacing-in", type=float, required=True)
    parser.add_argument("--overall-length-in", type=float, required=True)
    parser.add_argument("--overall-width-in", type=float, required=True)
    parser.add_argument("--registration-report", type=Path, default=REPORT_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    supplied = {
        "mounting_hole_center_spacing": args.hole_spacing_in,
        "overall_length": args.overall_length_in,
        "overall_width": args.overall_width_in,
    }
    if any(value <= 0.0 for value in supplied.values()):
        raise ValueError("All supplied dimensions must be positive.")

    registration = json.loads(
        args.registration_report.read_text(encoding="ascii")
    )
    bounds = registration["mesh_projection"]["bounds"]["size_x_z_raw"]
    raw_features = {
        "mounting_hole_center_spacing": registration["pair_measurements"]
        ["upper_mount__to__lower_mount"]["mesh_distance_raw"],
        "overall_length": max(bounds),
        "overall_width": min(bounds),
    }
    candidate_scales = {
        name: supplied[name] / raw_features[name] for name in supplied
    }
    scale_values = list(candidate_scales.values())

    projections = {}
    for scale_name, scale in candidate_scales.items():
        predicted = {
            name: raw_value * scale for name, raw_value in raw_features.items()
        }
        projections[scale_name] = {
            "scale_in_per_raw_unit": scale,
            "scale_mm_per_raw_unit": scale * 25.4,
            "predicted_dimensions": {
                name: {
                    **dimension(value),
                    "residual_from_reported_in": value - supplied[name],
                    "residual_from_reported_mm": (
                        value - supplied[name]
                    )
                    * 25.4,
                }
                for name, value in predicted.items()
            },
        }

    report = {
        "status": "REPORTED_PHYSICAL_MEASUREMENTS_UNCERTAINTY_PENDING",
        "source": {
            "registration_report": str(args.registration_report),
            "registration_report_sha256": file_sha256(
                args.registration_report
            ),
            "measurement_source": "user statement dated 2026-07-18",
            "measurement_instrument": "ruler",
            "minimum_graduation_in": 0.0625,
            "hole_spacing_convention": "center-to-center unless otherwise stated",
        },
        "reported_measurements": {
            name: dimension(value) for name, value in supplied.items()
        },
        "scan_features_raw": raw_features,
        "implied_uniform_scales": {
            name: {
                "in_per_raw_unit": value,
                "mm_per_raw_unit": value * 25.4,
            }
            for name, value in candidate_scales.items()
        },
        "candidate_scale_spread_percent_of_minimum": (
            max(scale_values) / min(scale_values) - 1.0
        )
        * 100.0,
        "projections_from_each_candidate_scale": projections,
        "disposition": "NO_CONSENSUS_SCALE_SELECTED",
        "limitations": [
            "Measurements used a ruler with 1/16 in minimum graduation.",
            "Reading uncertainty and endpoint repeatability were not supplied.",
            "Scan envelopes include rough casting edges and reconstruction error.",
            "The three scale candidates disagree beyond the graph-fit residual.",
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
