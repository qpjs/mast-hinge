#!/usr/bin/env python3
"""Inspect and segment the mast-shoe scene mesh without assuming OBJ units."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


@dataclass
class ObjMesh:
    vertices: np.ndarray
    texcoords: np.ndarray
    normals: np.ndarray
    face_vertices: np.ndarray
    face_texcoords: np.ndarray
    face_normals: np.ndarray


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Fit the green-paper plane and extract the raised shoe surface from "
            "the combined RealityCapture OBJ scene. OBJ units remain raw."
        )
    )
    parser.add_argument("--obj", type=Path, required=True)
    parser.add_argument("--texture", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--clearance-ratio",
        type=float,
        default=0.01,
        help="Paper-plane clearance as a fraction of the scene height range.",
    )
    parser.add_argument(
        "--green-red-ratio",
        type=float,
        default=1.12,
        help="Minimum G/R ratio for a texture sample to be classified as paper.",
    )
    parser.add_argument(
        "--green-blue-ratio",
        type=float,
        default=1.08,
        help="Minimum G/B ratio for a texture sample to be classified as paper.",
    )
    parser.add_argument(
        "--green-minimum",
        type=float,
        default=70.0,
        help="Minimum green channel value for a paper texture sample.",
    )
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _parse_face_token(token: str) -> tuple[int, int, int]:
    fields = token.split("/")
    vertex = int(fields[0]) - 1
    texcoord = int(fields[1]) - 1 if len(fields) > 1 and fields[1] else -1
    normal = int(fields[2]) - 1 if len(fields) > 2 and fields[2] else -1
    return vertex, texcoord, normal


def load_obj(path: Path) -> ObjMesh:
    vertices: list[tuple[float, float, float]] = []
    texcoords: list[tuple[float, float]] = []
    normals: list[tuple[float, float, float]] = []
    face_vertices: list[tuple[int, int, int]] = []
    face_texcoords: list[tuple[int, int, int]] = []
    face_normals: list[tuple[int, int, int]] = []

    with path.open("r", encoding="utf-8", errors="replace") as source:
        for line_number, line in enumerate(source, start=1):
            if line.startswith("v "):
                vertices.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("vt "):
                texcoords.append(tuple(map(float, line.split()[1:3])))
            elif line.startswith("vn "):
                normals.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("f "):
                tokens = line.split()[1:]
                if len(tokens) != 3:
                    raise ValueError(
                        f"Only triangular faces are supported; line {line_number} "
                        f"has {len(tokens)} vertices."
                    )
                parsed = [_parse_face_token(token) for token in tokens]
                face_vertices.append(tuple(item[0] for item in parsed))
                face_texcoords.append(tuple(item[1] for item in parsed))
                face_normals.append(tuple(item[2] for item in parsed))

    return ObjMesh(
        vertices=np.asarray(vertices, dtype=np.float64),
        texcoords=np.asarray(texcoords, dtype=np.float64),
        normals=np.asarray(normals, dtype=np.float64),
        face_vertices=np.asarray(face_vertices, dtype=np.int32),
        face_texcoords=np.asarray(face_texcoords, dtype=np.int32),
        face_normals=np.asarray(face_normals, dtype=np.int32),
    )


def face_texture_colors(mesh: ObjMesh, texture: np.ndarray) -> np.ndarray:
    if np.any(mesh.face_texcoords < 0):
        raise ValueError("Every face corner must have a texture coordinate.")
    image_height, image_width = texture.shape[:2]
    uv = mesh.texcoords[mesh.face_texcoords].mean(axis=1)
    pixel_x = np.clip(
        np.rint(uv[:, 0] * (image_width - 1)).astype(np.int32),
        0,
        image_width - 1,
    )
    pixel_y = np.clip(
        np.rint((1.0 - uv[:, 1]) * (image_height - 1)).astype(np.int32),
        0,
        image_height - 1,
    )
    return texture[pixel_y, pixel_x]


def fit_background_plane(
    face_centers: np.ndarray,
    paper_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, float]:
    paper_centers = face_centers[paper_mask]
    design = np.column_stack(
        (paper_centers[:, 0], paper_centers[:, 2], np.ones(len(paper_centers)))
    )
    observed_y = paper_centers[:, 1]
    inliers = np.ones(len(paper_centers), dtype=bool)
    residual_median = 0.0
    residual_mad = 0.0

    for _ in range(10):
        coefficients = np.linalg.lstsq(
            design[inliers], observed_y[inliers], rcond=None
        )[0]
        residuals = observed_y - design @ coefficients
        residual_median = float(np.median(residuals[inliers]))
        residual_mad = float(
            np.median(np.abs(residuals[inliers] - residual_median))
        )
        tolerance = max(3.0 * 1.4826 * residual_mad, 0.0002)
        updated = np.abs(residuals - residual_median) < tolerance
        if np.array_equal(updated, inliers):
            break
        inliers = updated

    return coefficients, inliers, residual_mad


def face_heights(face_centers: np.ndarray, plane: np.ndarray) -> np.ndarray:
    plane_y = (
        plane[0] * face_centers[:, 0]
        + plane[1] * face_centers[:, 2]
        + plane[2]
    )
    return face_centers[:, 1] - plane_y


def seeded_component(
    mesh: ObjMesh,
    candidate_faces: np.ndarray,
    seed_face: int,
) -> np.ndarray:
    vertex_count = len(mesh.vertices)
    parent = np.arange(vertex_count, dtype=np.int32)
    component_size = np.ones(vertex_count, dtype=np.int32)

    def find(vertex: int) -> int:
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = int(parent[vertex])
        return vertex

    def union(first: int, second: int) -> None:
        first_root = find(first)
        second_root = find(second)
        if first_root == second_root:
            return
        if component_size[first_root] < component_size[second_root]:
            first_root, second_root = second_root, first_root
        parent[second_root] = first_root
        component_size[first_root] += component_size[second_root]

    candidate_indices = np.flatnonzero(candidate_faces)
    for face_index in candidate_indices:
        first, second, third = map(int, mesh.face_vertices[face_index])
        union(first, second)
        union(first, third)

    seed_root = find(int(mesh.face_vertices[seed_face, 0]))
    selected = np.zeros(len(mesh.face_vertices), dtype=bool)
    for face_index in candidate_indices:
        selected[face_index] = (
            find(int(mesh.face_vertices[face_index, 0])) == seed_root
        )
    return selected


def _index_map(indices: np.ndarray, full_count: int) -> np.ndarray:
    mapping = np.full(full_count, -1, dtype=np.int32)
    mapping[indices] = np.arange(len(indices), dtype=np.int32)
    return mapping


def export_obj(
    mesh: ObjMesh,
    selected_faces: np.ndarray,
    output_path: Path,
    *,
    source_name: str,
    material_library: str,
    group_name: str,
) -> None:
    face_vertices = mesh.face_vertices[selected_faces]
    face_texcoords = mesh.face_texcoords[selected_faces]
    face_normals = mesh.face_normals[selected_faces]

    used_vertices = np.unique(face_vertices)
    used_texcoords = np.unique(face_texcoords[face_texcoords >= 0])
    used_normals = np.unique(face_normals[face_normals >= 0])
    vertex_map = _index_map(used_vertices, len(mesh.vertices))
    texcoord_map = _index_map(used_texcoords, len(mesh.texcoords))
    normal_map = _index_map(used_normals, len(mesh.normals))

    with output_path.open("w", encoding="ascii", newline="\n") as output:
        output.write(f"# Open reference surface derived from {source_name}\n")
        output.write("# Raw OBJ units are undeclared and scale is not verified.\n")
        output.write(f"mtllib {material_library}\n")
        output.write(f"g {group_name}\n")
        for vertex in mesh.vertices[used_vertices]:
            output.write(f"v {vertex[0]:.9g} {vertex[1]:.9g} {vertex[2]:.9g}\n")
        for texcoord in mesh.texcoords[used_texcoords]:
            output.write(f"vt {texcoord[0]:.9g} {texcoord[1]:.9g}\n")
        for normal in mesh.normals[used_normals]:
            output.write(f"vn {normal[0]:.9g} {normal[1]:.9g} {normal[2]:.9g}\n")
        output.write("usemtl material\n")
        output.write("s off\n")
        for vertex_face, texcoord_face, normal_face in zip(
            face_vertices, face_texcoords, face_normals
        ):
            tokens = []
            for vertex, texcoord, normal in zip(
                vertex_face, texcoord_face, normal_face
            ):
                vertex_out = int(vertex_map[vertex]) + 1
                texcoord_out = int(texcoord_map[texcoord]) + 1
                normal_out = int(normal_map[normal]) + 1
                tokens.append(f"{vertex_out}/{texcoord_out}/{normal_out}")
            output.write("f " + " ".join(tokens) + "\n")


def bounds(points: np.ndarray) -> dict[str, list[float]]:
    minimum = points.min(axis=0)
    maximum = points.max(axis=0)
    return {
        "minimum": minimum.tolist(),
        "maximum": maximum.tolist(),
        "size": (maximum - minimum).tolist(),
    }


def render_plan_preview(
    mesh: ObjMesh,
    texture_colors: np.ndarray,
    selected_faces: np.ndarray,
    face_heights_raw: np.ndarray,
    output_path: Path,
) -> None:
    selected_vertices = np.unique(mesh.face_vertices[selected_faces])
    selected_points = mesh.vertices[selected_vertices]
    selected_bounds_min = selected_points[:, (0, 2)].min(axis=0)
    selected_bounds_max = selected_points[:, (0, 2)].max(axis=0)
    selected_size = selected_bounds_max - selected_bounds_min
    margin = 0.15 * max(selected_size)
    view_min = selected_bounds_min - margin
    view_max = selected_bounds_max + margin

    width = 1400
    view_ratio = (view_max[1] - view_min[1]) / (view_max[0] - view_min[0])
    height = max(700, int(math.ceil(width * view_ratio)))
    scale_x = (width - 1) / (view_max[0] - view_min[0])
    scale_z = (height - 1) / (view_max[1] - view_min[1])

    face_centers = mesh.vertices[mesh.face_vertices].mean(axis=1)
    in_view = (
        (face_centers[:, 0] >= view_min[0])
        & (face_centers[:, 0] <= view_max[0])
        & (face_centers[:, 2] >= view_min[1])
        & (face_centers[:, 2] <= view_max[1])
    )
    face_indices = np.flatnonzero(in_view)
    face_indices = face_indices[np.argsort(face_heights_raw[face_indices])]

    texture_view = Image.new("RGB", (width, height), (28, 30, 31))
    mask_view = Image.new("RGB", (width, height), (28, 30, 31))
    texture_draw = ImageDraw.Draw(texture_view)
    mask_draw = ImageDraw.Draw(mask_view)

    for face_index in face_indices:
        points = mesh.vertices[mesh.face_vertices[face_index]][:, (0, 2)]
        pixels = [
            (
                int(round((point[0] - view_min[0]) * scale_x)),
                int(round((view_max[1] - point[1]) * scale_z)),
            )
            for point in points
        ]
        rgb = tuple(int(channel) for channel in texture_colors[face_index])
        texture_draw.polygon(pixels, fill=rgb)
        mask_color = (232, 164, 58) if selected_faces[face_index] else (57, 71, 67)
        mask_draw.polygon(pixels, fill=mask_color)

    separator = Image.new("RGB", (8, height), (235, 235, 230))
    combined = Image.new("RGB", (2 * width + 8, height), (235, 235, 230))
    combined.paste(texture_view, (0, 0))
    combined.paste(separator, (width, 0))
    combined.paste(mask_view, (width + 8, 0))
    combined.save(output_path)


def render_oblique_preview(
    mesh: ObjMesh,
    texture_colors: np.ndarray,
    selected_faces: np.ndarray,
    output_path: Path,
) -> None:
    face_indices = np.flatnonzero(selected_faces)
    triangles = mesh.vertices[mesh.face_vertices[face_indices]]
    used_points = triangles.reshape(-1, 3)
    center = 0.5 * (used_points.min(axis=0) + used_points.max(axis=0))
    centered = triangles - center

    screen_x = centered[:, :, 0] + 0.34 * centered[:, :, 2]
    screen_y = -0.62 * centered[:, :, 2] - 1.85 * centered[:, :, 1]
    camera_direction = np.asarray((0.34, 1.0, -0.34), dtype=np.float64)
    camera_direction /= np.linalg.norm(camera_direction)
    depth = centered.mean(axis=1) @ camera_direction
    draw_order = np.argsort(depth)

    all_x = screen_x.reshape(-1)
    all_y = screen_y.reshape(-1)
    view_min = np.asarray((all_x.min(), all_y.min()))
    view_max = np.asarray((all_x.max(), all_y.max()))
    size = view_max - view_min
    margin = 0.08 * max(size)
    view_min -= margin
    view_max += margin

    width = 1600
    height = max(900, int(math.ceil(width * (view_max[1] - view_min[1]) / (view_max[0] - view_min[0]))))
    scale_x = (width - 1) / (view_max[0] - view_min[0])
    scale_y = (height - 1) / (view_max[1] - view_min[1])

    edge_one = triangles[:, 1] - triangles[:, 0]
    edge_two = triangles[:, 2] - triangles[:, 0]
    face_normals = np.cross(edge_one, edge_two)
    normal_lengths = np.linalg.norm(face_normals, axis=1)
    nonzero = normal_lengths > 1e-12
    face_normals[nonzero] /= normal_lengths[nonzero, None]
    light_direction = np.asarray((-0.3, 0.9, 0.25), dtype=np.float64)
    light_direction /= np.linalg.norm(light_direction)
    illumination = np.clip(
        0.58 + 0.42 * np.abs(face_normals @ light_direction), 0.45, 1.0
    )

    image = Image.new("RGB", (width, height), (31, 34, 35))
    draw = ImageDraw.Draw(image)
    selected_colors = texture_colors[face_indices].astype(np.float64)
    selected_colors *= illumination[:, None]
    selected_colors = np.clip(selected_colors, 0, 255).astype(np.uint8)

    for local_index in draw_order:
        pixels = [
            (
                int(round((x - view_min[0]) * scale_x)),
                int(round((y - view_min[1]) * scale_y)),
            )
            for x, y in zip(screen_x[local_index], screen_y[local_index])
        ]
        color = tuple(int(channel) for channel in selected_colors[local_index])
        draw.polygon(pixels, fill=color)
    image.save(output_path)


def main() -> None:
    args = parse_args()
    if not 0.0 <= args.clearance_ratio <= 0.25:
        raise ValueError("--clearance-ratio must be between 0 and 0.25.")

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    mesh = load_obj(args.obj)
    texture_image = Image.open(args.texture).convert("RGB")
    texture = np.asarray(texture_image)
    texture_colors = face_texture_colors(mesh, texture)

    face_centers = mesh.vertices[mesh.face_vertices].mean(axis=1)
    red, green, blue = texture_colors.astype(np.float64).T
    paper_mask = (
        (green > red * args.green_red_ratio)
        & (green > blue * args.green_blue_ratio)
        & (green > args.green_minimum)
    )
    if np.count_nonzero(paper_mask) < 1000:
        raise ValueError("Too few texture samples were classified as green paper.")

    paper_plane, plane_inliers, residual_mad = fit_background_plane(
        face_centers, paper_mask
    )
    heights = face_heights(face_centers, paper_plane)
    scene_height_range = float(np.ptp(heights))
    clearance = args.clearance_ratio * scene_height_range
    candidate_faces = heights > clearance
    seed_face = int(np.argmax(heights))
    selected_faces = seeded_component(mesh, candidate_faces, seed_face)
    if not np.any(selected_faces):
        raise ValueError("The seeded shoe component is empty.")

    segmented_obj = output_dir / "Mast_Shoe_segmented_open_surface.obj"
    export_obj(
        mesh,
        selected_faces,
        segmented_obj,
        source_name=args.obj.name,
        material_library="Mast_Shoe.mtl",
        group_name="Mast_Shoe_Segmented_Open_Surface",
    )
    shutil.copy2(args.texture, output_dir / args.texture.name)
    mtl_source = args.obj.with_suffix(".mtl")
    if mtl_source.exists():
        shutil.copy2(mtl_source, output_dir / mtl_source.name)

    preview_path = output_dir / "segmentation_preview.png"
    render_plan_preview(
        mesh,
        texture_colors,
        selected_faces,
        heights,
        preview_path,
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
        "paper_detection": {
            "green_red_ratio": args.green_red_ratio,
            "green_blue_ratio": args.green_blue_ratio,
            "green_minimum": args.green_minimum,
            "paper_face_count": int(np.count_nonzero(paper_mask)),
            "plane_inlier_count": int(np.count_nonzero(plane_inliers)),
            "plane_equation": "y = a*x + b*z + c",
            "plane_coefficients_a_b_c": paper_plane.tolist(),
            "inlier_residual_mad_raw": residual_mad,
        },
        "segmentation": {
            "method": "seed_connected_component_above_fitted_paper_plane",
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
    print(f"Wrote {preview_path}")
    print(f"Wrote {oblique_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
