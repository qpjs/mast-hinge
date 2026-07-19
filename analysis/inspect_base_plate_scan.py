#!/usr/bin/env python3
"""Inspect and segment the base-plate scene mesh from its wooden desk."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from inspect_shoe_scan import (
    ObjMesh,
    bounds,
    export_obj,
    face_heights,
    face_texture_colors,
    file_sha256,
    fit_background_plane,
    load_obj,
    render_oblique_preview,
    render_plan_preview,
    seeded_component,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Fit the wooden desk plane and extract the raised base plate from "
            "the combined RealityCapture OBJ scene. OBJ units remain raw."
        )
    )
    parser.add_argument("--obj", type=Path, required=True)
    parser.add_argument("--texture", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--clearance-ratio",
        type=float,
        default=0.015,
        help="Desk-plane clearance as a fraction of the scene height range.",
    )
    parser.add_argument(
        "--wood-red-green-ratio",
        type=float,
        default=1.45,
        help="Minimum R/G ratio for a texture sample to be classified as wood.",
    )
    parser.add_argument(
        "--wood-red-blue-ratio",
        type=float,
        default=1.70,
        help="Minimum R/B ratio for a texture sample to be classified as wood.",
    )
    parser.add_argument(
        "--wood-minimum-saturation",
        type=float,
        default=0.40,
        help="Minimum RGB saturation for a texture sample to be classified as wood.",
    )
    parser.add_argument(
        "--minimum-plane-normal-y",
        type=float,
        default=0.90,
        help="Minimum absolute Y component of a desk-plane face normal.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not 0.0 <= args.clearance_ratio <= 0.25:
        raise ValueError("--clearance-ratio must be between 0 and 0.25.")
    if not 0.0 <= args.wood_minimum_saturation <= 1.0:
        raise ValueError("--wood-minimum-saturation must be between 0 and 1.")
    if not 0.0 <= args.minimum_plane_normal_y <= 1.0:
        raise ValueError("--minimum-plane-normal-y must be between 0 and 1.")

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    mesh = load_obj(args.obj)
    texture_image = Image.open(args.texture).convert("RGB")
    texture = np.asarray(texture_image)
    texture_colors = face_texture_colors(mesh, texture)

    triangles = mesh.vertices[mesh.face_vertices]
    face_centers = triangles.mean(axis=1)
    face_normal_vectors = np.cross(
        triangles[:, 1] - triangles[:, 0],
        triangles[:, 2] - triangles[:, 0],
    )
    face_normal_lengths = np.linalg.norm(face_normal_vectors, axis=1)
    normal_y = np.abs(face_normal_vectors[:, 1]) / np.maximum(
        face_normal_lengths, 1e-30
    )

    red, green, blue = texture_colors.astype(np.float64).T
    maximum_channel = np.maximum.reduce((red, green, blue))
    minimum_channel = np.minimum.reduce((red, green, blue))
    saturation = (maximum_channel - minimum_channel) / np.maximum(
        maximum_channel, 1.0
    )
    wood_mask = (
        (red > green * args.wood_red_green_ratio)
        & (red > blue * args.wood_red_blue_ratio)
        & (saturation > args.wood_minimum_saturation)
        & (normal_y > args.minimum_plane_normal_y)
    )
    if np.count_nonzero(wood_mask) < 1000:
        raise ValueError("Too few faces were classified as the wooden desk.")

    desk_plane, plane_inliers, residual_mad = fit_background_plane(
        face_centers, wood_mask
    )
    signed_heights = face_heights(face_centers, desk_plane)
    scene_height_range = float(np.ptp(mesh.vertices[:, 1]))
    clearance = args.clearance_ratio * scene_height_range
    candidate_faces = signed_heights > clearance
    seed_face = int(np.argmax(signed_heights))
    selected_faces = seeded_component(mesh, candidate_faces, seed_face)
    if not np.any(selected_faces):
        raise ValueError("The seeded base-plate component is empty.")

    segmented_obj = output_dir / "Base_Plate_segmented_open_surface.obj"
    export_obj(
        mesh,
        selected_faces,
        segmented_obj,
        source_name=args.obj.name,
        material_library="Base_Plate.mtl",
        group_name="Base_Plate_Segmented_Open_Surface",
    )
    shutil.copy2(args.texture, output_dir / args.texture.name)
    mtl_source = args.obj.with_suffix(".mtl")
    if mtl_source.exists():
        shutil.copy2(mtl_source, output_dir / mtl_source.name)

    # Omit the synthetic closure cap from scene QA rendering. Its few triangles
    # have anomalously large area compared with the reconstructed surfaces.
    median_face_area = float(np.median(face_normal_lengths / 2.0))
    visible_faces = (face_normal_lengths / 2.0) < 1000.0 * median_face_area
    visible_mesh = ObjMesh(
        vertices=mesh.vertices,
        texcoords=mesh.texcoords,
        normals=mesh.normals,
        face_vertices=mesh.face_vertices[visible_faces],
        face_texcoords=mesh.face_texcoords[visible_faces],
        face_normals=mesh.face_normals[visible_faces],
    )
    plan_path = output_dir / "segmentation_preview.png"
    render_plan_preview(
        visible_mesh,
        texture_colors[visible_faces],
        selected_faces[visible_faces],
        signed_heights[visible_faces],
        plan_path,
    )
    oblique_path = output_dir / "segmentation_oblique.png"
    render_oblique_preview(
        mesh,
        texture_colors,
        selected_faces,
        oblique_path,
    )

    selected_vertex_indices = np.unique(mesh.face_vertices[selected_faces])
    selected_points = mesh.vertices[selected_vertex_indices]
    report = {
        "status": "REFERENCE_ONLY_UNSCALED_OPEN_SURFACE",
        "source": {
            "obj": str(args.obj),
            "obj_sha256": file_sha256(args.obj),
            "texture": str(args.texture),
            "texture_sha256": file_sha256(args.texture),
        },
        "scene": {
            "units": "undeclared_obj_units",
            "vertex_count": int(len(mesh.vertices)),
            "face_count": int(len(mesh.face_vertices)),
            "bounds": bounds(mesh.vertices),
        },
        "desk_detection": {
            "wood_red_green_ratio": args.wood_red_green_ratio,
            "wood_red_blue_ratio": args.wood_red_blue_ratio,
            "wood_minimum_saturation": args.wood_minimum_saturation,
            "minimum_plane_normal_y": args.minimum_plane_normal_y,
            "wood_face_count": int(np.count_nonzero(wood_mask)),
            "plane_inlier_count": int(np.count_nonzero(plane_inliers)),
            "plane_equation": "y = a*x + b*z + c",
            "plane_coefficients_a_b_c": desk_plane.tolist(),
            "inlier_residual_mad_raw": residual_mad,
        },
        "segmentation": {
            "method": "seed_connected_component_above_fitted_wood_desk_plane",
            "seed_face": seed_face,
            "clearance_ratio": args.clearance_ratio,
            "clearance_raw": clearance,
            "selected_vertex_count": int(len(selected_vertex_indices)),
            "selected_face_count": int(np.count_nonzero(selected_faces)),
            "bounds_raw": bounds(selected_points),
            "watertight": False,
            "scale_verified": False,
        },
    }
    report_path = output_dir / "segmentation_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")

    print(json.dumps(report, indent=2))
    print(f"Wrote {segmented_obj}")
    print(f"Wrote {plan_path}")
    print(f"Wrote {oblique_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
