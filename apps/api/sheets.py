"""Non-destructive camera correction and geometric correspondence for repeat reviews."""

import math
from dataclasses import dataclass, replace
from hashlib import sha256
from typing import Literal

import cv2 as cv
import numpy as np
from numpy.typing import NDArray

from photos import Photo

type Matrix = NDArray[np.float64]
type Image = NDArray[np.uint8]
type Alignment = Literal["perspective", "rotation", "unchanged", "off"]


@dataclass
class Edge:
    line: Matrix
    tilt: float
    span: float


def boundaries(gray: Image) -> dict[str, Edge]:
    h, w = gray.shape
    scale = 800 / max(h, w)
    img = cv.resize(gray, None, fx=scale, fy=scale, interpolation=cv.INTER_LINEAR)
    lines = cv.createLineSegmentDetector().detect(cv.GaussianBlur(img, (5, 5), 1))[0]
    edges: dict[str, Edge] = {}
    if lines is None:
        return edges
    for start, end in np.asarray(lines, dtype=float).reshape(-1, 2, 2) / scale:
        v = end - start
        length = float(np.linalg.norm(v))
        vertical = abs(v[1]) > abs(v[0])
        span = length / (h if vertical else w)
        if span < 0.18:
            continue
        x, y = (start + end) / 2
        position = x / w if vertical else y / h
        if 0.27 < position < 0.73:
            continue
        side = (
            ("left" if position < 0.5 else "right")
            if vertical
            else ("top" if position < 0.5 else "bottom")
        )
        if side in edges and edges[side].span >= span:
            continue
        normal = np.array([-v[1], v[0]]) / length
        if normal @ ([w / 2, h / 2] - start) < 0:
            normal *= -1
        samples = np.linspace(start, end, 60)

        # Paper must be brighter on the *inside* of the candidate border.
        def brightness(offset: float, samples: Matrix = samples, normal: Matrix = normal) -> Matrix:
            xx, yy = np.rint(samples + offset * normal * min(w, h)).astype(int).T
            return np.asarray(gray[yy.clip(0, h - 1), xx.clip(0, w - 1)], dtype=float)

        inside, outside = brightness(0.014), brightness(-0.012)
        if np.mean((inside > 95) & (outside < 120) & (inside - outside > 48)) < 0.68:
            continue
        # A narrow, perfectly flat band along the sensor edge is often padding
        # from a scanner or resampling, not the edge of the paper.
        if (
            min(position, 1 - position) < 0.045
            and np.percentile(abs(outside - np.median(outside)), 85) < 3
        ):
            continue
        tilt = (math.degrees(math.atan2(v[1], v[0])) + 45) % 90 - 45
        if abs(tilt) > 33:
            continue
        edges[side] = Edge(np.array([*normal, -normal @ start]), tilt, span)
    return edges


def quadrilateral(edges: dict[str, Edge], w: int, h: int) -> Matrix | None:
    if len(edges) < 4:
        return None
    corners = []
    for a, b in [("left", "top"), ("top", "right"), ("right", "bottom"), ("bottom", "left")]:
        pt = np.cross(edges[a].line, edges[b].line)
        if abs(pt[2]) < 0.66:
            return None
        corners.append(pt[:2] / pt[2])
    quad = np.array(corners)
    norm = quad / [w, h]
    if norm.min() < -0.13 or norm.max() > 1.13:
        return None
    polygon = quad.astype(np.float32)
    if not cv.isContourConvex(polygon) or cv.contourArea(polygon) < 0.42 * w * h:
        return None
    sides = np.linalg.norm(np.roll(quad, -1, axis=0) - quad, axis=1)
    if min(sides) < min(w, h) * 0.4 or max(sides / np.roll(sides, 2)) > 1.55:
        return None
    return quad


def correct(photo: Photo, enabled: bool = True) -> tuple[Photo, Alignment]:
    if not enabled:
        return photo, "off"
    img = cv.imdecode(np.frombuffer(photo.small, np.uint8), cv.IMREAD_COLOR)
    if img is None:
        return photo, "unchanged"
    h, w = img.shape[:2]
    if photo.dark or min(h, w) < 120:
        return photo, "unchanged"
    edges = boundaries(np.asarray(cv.cvtColor(img, cv.COLOR_BGR2GRAY), dtype=np.uint8))
    quad = quadrilateral(edges, w, h)
    mode: Alignment
    matrix: Matrix
    if quad is not None:
        lengths = np.linalg.norm(np.roll(quad, -1, axis=0) - quad, axis=1)
        width, height = map(float, (lengths[:2] + lengths[2:]) / 2)
        pad = min(width, height) * 0.009
        target = np.array([[0, 0], [width, 0], [width, height], [0, height]]) + pad
        matrix = np.asarray(
            cv.getPerspectiveTransform(quad.astype(np.float32), target.astype(np.float32)),
            dtype=float,
        )
        width += 2 * pad
        height += 2 * pad
        mode = "perspective"
    else:
        # For a cropped sheet do not invent missing corners. Only level a
        # dominant border when another edge agrees, keeping the entire frame.
        ranked = sorted(edges.values(), key=lambda e: -e.span)
        if len(ranked) < 2 or ranked[0].span < 0.43:
            return photo, "unchanged"
        tilt = ranked[0].tilt
        # Opposite borders can converge under strong camera perspective.
        parallel = any(
            a in edges
            and b in edges
            and (ranked[0] is edges[a] or ranked[0] is edges[b])
            and min(edges[a].span, edges[b].span) > 0.30
            and edges[a].tilt * edges[b].tilt > 0
            and abs(edges[a].tilt - edges[b].tilt) < 13
            for a, b in [("top", "bottom"), ("left", "right")]
        )
        if abs(tilt) < 1.5 or not (parallel or any(abs(e.tilt - tilt) < 6 for e in ranked[1:])):
            return photo, "unchanged"
        rot = np.asarray(cv.getRotationMatrix2D((w / 2, h / 2), tilt, 1.0), dtype=float)
        width, height = abs(rot[:, :2]) @ np.array([w, h])
        rot[:, 2] += np.array([width - w, height - h]) / 2
        matrix = np.vstack([rot, [0, 0, 1]])
        mode = "rotation"
    scale = min(1.0, 1600 / max(width, height))
    matrix[:2] *= scale
    aligned = cv.warpPerspective(
        img,
        matrix,
        (math.ceil(width * scale), math.ceil(height * scale)),
        flags=cv.INTER_CUBIC,
        borderValue=(128, 128, 128),
    )
    ok, buf = cv.imencode(".jpg", aligned, [cv.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        return photo, "unchanged"
    data = buf.tobytes()
    return replace(photo, small=data, digest=sha256(data).hexdigest()), mode


def read_photo(raw: bytes) -> Image:
    img = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_COLOR)
    if img is None:
        raise ValueError("bad image")
    h, w = img.shape[:2]
    scale = min(1.0, 1600 / max(h, w))
    if scale < 1:
        img = cv.resize(img, (round(w * scale), round(h * scale)), interpolation=cv.INTER_AREA)
    return np.asarray(img, dtype=np.uint8)


def register(before: bytes, after: bytes) -> tuple[list[list[float]] | None, bool]:
    """Estimate the old frame in the coordinates of the latest photograph."""
    sift = cv.SIFT.create(nfeatures=1800, contrastThreshold=0.02)
    left = cv.cvtColor(read_photo(before), cv.COLOR_BGR2GRAY)
    right = cv.cvtColor(read_photo(after), cv.COLOR_BGR2GRAY)
    a, da = sift.detectAndCompute(left, None)
    b, db = sift.detectAndCompute(right, None)
    if min(len(a), len(b)) < 16:
        return None, False
    pairs = cv.BFMatcher().knnMatch(da, db, k=2)
    good = [m for m, n in pairs if m.distance < 0.73 * n.distance]
    if len(good) < 14:
        return None, False
    x = np.array([a[m.queryIdx].pt for m in good], np.float32)
    y = np.array([b[m.trainIdx].pt for m in good], np.float32)
    matrix, mask = cv.findHomography(x, y, cv.RANSAC, 4.0)
    if matrix is None or mask is None or mask.sum() < max(12, len(good) * 0.42):
        return None, False
    inliers = mask.ravel().astype(bool)
    h, w = left.shape
    hh, ww = right.shape
    for xy, area in [(x, w * h), (y, ww * hh)]:
        if cv.contourArea(cv.convexHull(xy[inliers])) < 0.06 * area:
            return None, False
    corners = np.array([[[0, 0], [w, 0], [w, h], [0, h]]], np.float32)
    mapped = cv.perspectiveTransform(corners, matrix)[0]
    if (
        not cv.isContourConvex(mapped)
        or not 0.32 < cv.contourArea(mapped, oriented=True) / (ww * hh) < 3
    ):
        return None, False
    # Require overlap across the page, not just a repeated ornament.
    overlap, _ = cv.intersectConvexConvex(
        mapped, np.array([[0, 0], [ww, 0], [ww, hh], [0, hh]], np.float32)
    )
    if overlap < ww * hh * 0.55:
        return None, False
    warped = cv.warpPerspective(left, matrix, (ww, hh), borderValue=128)
    valid = cv.warpPerspective(np.full((h, w), 255, np.uint8), matrix, (ww, hh))
    interior = cv.erode(valid, np.ones((9, 9), np.uint8)) > 254
    diff = cv.absdiff(cv.GaussianBlur(warped, (5, 5), 1.0), cv.GaussianBlur(right, (5, 5), 1.0))
    # Suppress score deltas on near-identical retakes, including recompression.
    same = bool(np.mean(diff[interior] > 22) < 0.001 and np.median(diff[interior]) < 3)
    return np.asarray(matrix, dtype=float).tolist(), same


def registered_photo(before: bytes, after: bytes, matrix: list[list[float]]) -> bytes:
    h, w = read_photo(after).shape[:2]
    warped = cv.warpPerspective(
        read_photo(before), np.asarray(matrix), (w, h), borderValue=(128, 128, 128)
    )
    return cv.imencode(".jpg", warped, [cv.IMWRITE_JPEG_QUALITY, 94])[1].tobytes()


def preview(raw: bytes) -> bytes:
    return cv.imencode(".jpg", read_photo(raw), [cv.IMWRITE_JPEG_QUALITY, 94])[1].tobytes()
