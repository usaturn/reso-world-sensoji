"""UV atlas of one triangle mesh with open3d's UVAtlas (``compute_uvatlas``), for ``finish.py`` (#87).

Run (project directory; finish.py runs it from Blender):
  uv run --group meshy python assets/meshy/tools/uvatlas_uv.py <in.npz> <out.npz> --size 2048 --gutter 4

``in.npz`` holds ``positions`` (V x 3 float32) and ``faces`` (F x 3 integers). ``out.npz`` gets ``uv`` (F x 3 x 2,
one UV per face corner in the faces' order, 0..1), ``charts``, ``stretch`` (the largest stretch reached), ``cover``
(the share of the texture the UV triangles cover, as ``artifacts/asakusa01/meshy-texel/texel.py`` measures it) and the
open3d ``version``. B3's Smart UV Project cut the decimated meshes into hundreds to thousands of islands and used
5-47 % of the texture; UVAtlas grows far fewer charts within ``max_stretch`` and packs them into ``size`` px with
``gutter`` px between them. UVAtlas rejects a non-manifold mesh, so ``manifold`` first gives the faces round a
non-manifold edge or vertex their own vertices (the UVs are per face corner, so the mesh itself is not changed);
``split`` counts the vertices it added.
"""
from __future__ import annotations

import argparse

import numpy as np


def manifold(positions: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """A manifold copy of the faces for UVAtlas, with new vertices where needed; the faces keep their order.

    A face on the same three vertices as an earlier one (a two-sided sliver, left by Voxel Remesh and the collapse on
    ningyoyaki-display) gets three vertices of its own: UVAtlas rejects the closed two-face piece. An edge is manifold
    when at most one face runs it each way; every further face running it the same way also gets three vertices of
    its own. Then every vertex whose faces form more than one fan (joined through edges at that
    vertex) gets a new vertex for each fan after the first. Returns positions, faces and the number of vertices added
    (0 for a manifold mesh, whose arrays come back unchanged)."""
    faces = faces.astype(np.int64).copy()
    pos = [positions]
    count = len(positions)
    seen: set[tuple[int, ...]] = set()
    detach = set()
    for f, tri in enumerate(faces):
        key = tuple(sorted(int(v) for v in tri))
        if key in seen:
            detach.add(f)
        seen.add(key)
    halves: dict[tuple[int, int], list[int]] = {}
    for f, (a, b, c) in enumerate(faces):
        if f not in detach:
            for u, v in ((a, b), (b, c), (c, a)):
                halves.setdefault((int(u), int(v)), []).append(f)
    for fs in halves.values():                # keep the first face each way round an edge
        detach.update(fs[1:])
    for f in sorted(detach):
        pos.append(positions[faces[f]])
        faces[f] = np.arange(count, count + 3)
        count += 3
    positions = np.concatenate(pos) if len(pos) > 1 else positions
    corners: dict[int, list[int]] = {}
    for f, tri in enumerate(faces):
        for v in tri:
            corners.setdefault(int(v), []).append(f)
    extra = []
    for v, fs in corners.items():
        if len(fs) < 2:
            continue
        parent = {f: f for f in fs}

        def root(f: int) -> int:
            while parent[f] != f:
                parent[f] = parent[parent[f]]
                f = parent[f]
            return f
        by_edge: dict[int, int] = {}
        for f in fs:
            for w in faces[f]:
                w = int(w)
                if w != v:
                    if w in by_edge:
                        parent[root(f)] = root(by_edge[w])
                    else:
                        by_edge[w] = f
        fans: dict[int, list[int]] = {}
        for f in fs:
            fans.setdefault(root(f), []).append(f)
        for fan in list(fans.values())[1:]:
            for f in fan:
                faces[f][faces[f] == v] = count
            extra.append(positions[v])
            count += 1
    if extra:
        positions = np.concatenate([positions, np.array(extra, dtype=positions.dtype)])
    return positions, faces, count - len(pos[0])


def atlas(positions: np.ndarray, faces: np.ndarray, size: int, gutter: float, max_stretch: float) -> dict:
    import open3d as o3d                     # only here: ``manifold`` (and its tests) need NumPy alone

    positions, faces, split = manifold(positions, faces)
    mesh = o3d.t.geometry.TriangleMesh()
    mesh.vertex.positions = o3d.core.Tensor(positions.astype(np.float32))
    mesh.triangle.indices = o3d.core.Tensor(faces.astype(np.int64))
    stretch, charts, _ = mesh.compute_uvatlas(size=size, gutter=gutter, max_stretch=max_stretch)
    uv = mesh.triangle.texture_uvs.numpy().astype(np.float32)
    if uv.shape != (len(faces), 3, 2):
        raise SystemExit(f"UVAtlas returned {uv.shape} UVs for {len(faces)} faces")
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    cover = float(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2)
    return {"uv": uv, "charts": charts, "stretch": stretch, "cover": cover, "split": split,
            "version": o3d.__version__}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--size", type=int, required=True)
    p.add_argument("--gutter", type=float, required=True)
    p.add_argument("--max-stretch", type=float, default=1 / 6)
    args = p.parse_args()
    data = np.load(args.input)
    out = atlas(data["positions"], data["faces"], args.size, args.gutter, args.max_stretch)
    np.savez(args.output, **out)
    print(f"uvatlas charts={out['charts']} cover={out['cover']:.3f} stretch={out['stretch']:.3f} split={out['split']}")


if __name__ == "__main__":
    main()
