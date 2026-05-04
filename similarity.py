import imagehash
from pathlib import Path

from loader import load_pil


def compute_phash(path: str) -> imagehash.ImageHash | None:
    try:
        img = load_pil(path, fast=True)
        if img is None:
            return None
        img.thumbnail((512, 512))
        return imagehash.phash(img)
    except Exception:
        return None


def group_similar_images(paths: list[str], threshold: int = 8) -> list[list[str]]:
    """
    Groups images by visual similarity using perceptual hash.
    threshold: hamming distance (0=identical, 8=very similar burst shots, 15=loosely similar)
    Returns list of groups, each group is a list of paths.
    """
    hashes: dict[str, imagehash.ImageHash] = {}
    for path in paths:
        h = compute_phash(path)
        if h is not None:
            hashes[path] = h

    parent = {p: p for p in hashes}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: str, y: str) -> None:
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    paths_with_hash = list(hashes.keys())
    for i in range(len(paths_with_hash)):
        for j in range(i + 1, len(paths_with_hash)):
            p1, p2 = paths_with_hash[i], paths_with_hash[j]
            if hashes[p1] - hashes[p2] <= threshold:
                union(p1, p2)

    groups: dict[str, list[str]] = {}
    for p in hashes:
        root = find(p)
        groups.setdefault(root, []).append(p)

    # Paths that failed hashing become singleton groups
    failed = set(paths) - set(hashes.keys())
    for p in failed:
        groups[p] = [p]

    return list(groups.values())
