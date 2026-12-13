"""Find visible contours, keeping pixel-space geometry until final serialization."""

import json
import math
from dataclasses import dataclass

import cv2 as cv
import numpy as np
from numpy.typing import NDArray

from photos import Photo
from schemas import AnalysisResult, Anchor, Annotation, Binding, Point

type Pixels = NDArray[np.uint8]
type FloatArray = NDArray[np.float64]
cv.setNumThreads(1)
VERSION = "contours-2"


def angle(p: FloatArray) -> float:
    x, y = p[1] - p[0]
    return (math.degrees(math.atan2(y, x)) + 90) % 180 - 90


def delta(a: float, b: float) -> float:
    return abs((a - b + 90) % 180 - 90)


def sample(a: Annotation, w: int, h: int) -> FloatArray:
    xy = np.array([(p.x * w, p.y * h) for p in a.points], dtype=float)
    if a.type == "line":
        return np.linspace(xy[0], xy[-1], 96)
    if a.type == "ellipse":
        phase = np.linspace(0, 2 * math.pi, 144, endpoint=False)
        rad = math.radians(a.rotation)
        co, si = math.cos(rad), math.sin(rad)
        xx, yy = a.rx * w * np.cos(phase), a.ry * h * np.sin(phase)
        return np.asarray(
            np.column_stack((xx * co - yy * si, xx * si + yy * co)) + xy[0], dtype=float
        )
    return xy


@dataclass
class Scene:
    width: int
    height: int
    anchors: list[Anchor]

    def context(self) -> str:
        table = {}
        for anchor in self.anchors:
            g = anchor.geometry
            values = [round(v, 4) for p in g.points for v in (p.x, p.y)]
            if g.type == "ellipse":
                values.extend((round(g.rx, 4), round(g.ry, 4)))
            table[anchor.id] = values + [anchor.angle]
        return json.dumps({"width": self.width, "height": self.height, "contours": table})

    def bind(self, r: AnalysisResult) -> list[Binding]:
        bindings = []
        size = min(self.width, self.height)
        for issue in r.issues:
            a = issue.annotation
            requested = issue.anchor_id
            issue.anchor_id = None
            if a.type not in ("line", "ellipse", "point", "box") or (
                a.type != "box"
                and issue.category
                in (
                    "composition",
                    "tone",
                    "cleanliness",
                )
            ):
                continue
            points = sample(a, self.width, self.height)
            candidates = []
            for anchor in self.anchors:
                if a.type == "point" and anchor.geometry.type == "box":
                    continue
                if a.type == "point" and issue.category not in (
                    "line_quality",
                    "perspective",
                    "ellipses",
                ):
                    continue
                if a.type != "point" and anchor.geometry.type != a.type:
                    continue
                xy = sample(anchor.geometry, self.width, self.height)
                chosen = anchor.id == requested
                if a.type == "point":
                    distance = float(np.linalg.norm(xy - points[0], axis=1).min())
                    if distance > size * 0.012:
                        continue
                elif a.type == "box":
                    low, high = points.min(axis=0), points.max(axis=0)
                    inter = float(
                        np.maximum(0, np.minimum(high, xy[1]) - np.maximum(low, xy[0])).prod()
                    )
                    union = float((high - low).prod() + (xy[1] - xy[0]).prod() - inter)
                    threshold = 0.60 if anchor.id.startswith("M") else 0.68
                    if union <= 0 or inter / union < (0.52 if chosen else threshold):
                        continue
                    distance = size * (1 - inter / union)
                elif a.type == "line":
                    if delta(angle(points), anchor.angle) > (12 if chosen else 6):
                        continue
                    if np.dot(points[-1] - points[0], xy[-1] - xy[0]) < 0:
                        xy = xy[::-1]
                    distance = float(np.linalg.norm(points - xy, axis=1).mean())
                    length = float(np.linalg.norm(xy[0] - xy[-1]))
                    budget = (
                        min(0.055 * size, 0.32 * length)
                        if chosen
                        else min(0.026 * size, 0.2 * length)
                    )
                    if distance > budget:
                        continue
                else:
                    # Symmetric shape distance is invariant to swapped semi-axes.
                    d = np.linalg.norm(points[:, None] - xy[None, :], axis=-1)
                    distance = float(max(d.min(axis=0).mean(), d.min(axis=1).mean()))
                    radius = float(np.linalg.norm(xy - xy.mean(axis=0), axis=1).mean())
                    if distance > min(size * 0.04, radius * (0.32 if chosen else 0.18)):
                        continue
                candidates.append((distance, anchor))
            candidates.sort(key=lambda x: x[0])
            if not candidates or (
                len(candidates) > 1 and candidates[1][0] < candidates[0][0] * 1.3 + 1.5
            ):
                continue
            _, best = candidates[0]
            bindings.append(Binding(issue_id=issue.id, anchor_id=best.id, original=a))
            if a.type == "point":
                contour = sample(best.geometry, self.width, self.height)
                q = contour[np.argmin(np.linalg.norm(contour - points[0], axis=1))]
                issue.annotation = Annotation(
                    type="point", points=[Point(x=q[0] / self.width, y=q[1] / self.height)]
                )
            else:
                issue.annotation = best.geometry
            issue.anchor_id = best.id
        return bindings


def arcs(smooth: Pixels, edges: Pixels) -> list[Annotation]:
    """Find interrupted round contours, e.g. construction lines through a bore."""
    h, w = smooth.shape
    scale = min(1, 540 / max(h, w))
    small = cv.resize(smooth, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    size = min(h, w)
    gx = cv.Sobel(smooth, cv.CV_32F, 1, 0)
    gy = cv.Sobel(smooth, cv.CV_32F, 0, 1)
    t = np.linspace(0, math.tau, 144, endpoint=False)
    co, si = np.cos(t), np.sin(t)
    result = []
    for ratio in [1, 0.72, 1.12, 1.24, 1.42]:
        src = cv.resize(small, None, fx=1, fy=ratio)
        src = cv.GaussianBlur(src, (3, 3), 0.7)
        raw = cv.HoughCircles(
            src,
            cv.HOUGH_GRADIENT_ALT,
            1.5,
            9,
            param1=58,
            param2=0.74,
            minRadius=max(6, int(size * scale * 0.02)),
            maxRadius=int(size * scale * 0.23),
        )
        if raw is None:
            continue
        for x, y, r in raw.reshape(-1, 3)[:55]:
            cx, cy, rx, ry, rot = x / scale, y / scale / ratio, r / scale, r / scale / ratio, 0.0
            if min(cx - rx, cy - ry, w - cx - rx, h - cy - ry) < 0:
                continue
            for it in range(4):
                search = max(3, min(rx, ry) * (0.15, 0.10, 0.055, 0.025)[it])
                offsets = np.arange(-math.ceil(search), math.ceil(search) + 1)[:, None]
                ct, st = math.cos(rot), math.sin(rot)
                xx, yy = (rx + offsets) * co, (ry + offsets) * si
                ix = np.rint(cx + xx * ct - yy * st).astype(int).clip(0, w - 1)
                iy = np.rint(cy + xx * st + yy * ct).astype(int).clip(0, h - 1)
                nx, ny = (
                    co * ct / float(rx) - si * st / float(ry),
                    co * st / float(rx) + si * ct / float(ry),
                )
                ax, ay = gx[iy, ix], gy[iy, ix]
                normal = abs(ax * nx + ay * ny) / (np.hypot(ax, ay) * np.hypot(nx, ny) + 1e-8)
                quality = np.where(
                    (edges[iy, ix] > 0) & (normal > 0.82), normal - 0.25 * abs(offsets) / search, -1
                )
                k = np.argmax(quality, axis=0)
                j = np.flatnonzero(quality.max(axis=0) > 0)
                if len(j) < (68 if it < 3 else 97):
                    break
                pts = np.column_stack((ix[k[j], j], iy[k[j], j])).astype(np.float32)
                (cx, cy), (u, v), theta = cv.fitEllipse(pts)
                rx, ry, rot = v / 2, u / 2, math.radians(theta - 90)
                if not (
                    size * 0.016 < ry <= rx < size * 0.29
                    and rx < 1.85 * ry
                    and 0 < cx < w
                    and 0 < cy < h
                ):
                    break
            else:
                result.append(
                    Annotation(
                        type="ellipse",
                        points=[Point(x=cx / w, y=cy / h)],
                        rx=rx / w,
                        ry=ry / h,
                        rotation=round(math.degrees(rot), 1),
                    )
                )
    return result


def subjects(photo: Photo, scene: Scene) -> None:
    image = cv.imdecode(np.frombuffer(photo.small, np.uint8), cv.IMREAD_COLOR)
    if image is None:
        return
    h, w = scene.height, scene.width
    hsv = cv.cvtColor(image, cv.COLOR_BGR2HSV)
    mask = cv.inRange(hsv, (0, 60, 50), (179, 255, 255))
    radius = max(3, round(min(w, h) * 0.013))
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    boxes = regions(mask, kernel, "B")
    if not boxes:
        # Worksheets of separate graphite/ink studies on the same sheet.
        gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
        _, ink = cv.threshold(gray, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)
        r = max(2, round(min(w, h) * 0.009))
        stroke = cv.getStructuringElement(cv.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        modules = regions(np.asarray(ink, dtype=np.uint8), stroke, "M")
        # Sparse pen work needs neighbours in both axes to count as a grid cell.
        dense = [a for a in modules if a.support >= 0.06]

        def aligned(a: Anchor, axis: str) -> bool:
            p, q = a.geometry.points
            for other in dense:
                u, v = other.geometry.points
                if axis == "row" and max(abs(p.y - u.y), abs(q.y - v.y)) < 0.04:
                    return True
                if axis == "column" and max(abs(p.x - u.x), abs(q.x - v.x)) < 0.04:
                    return True
            return False

        modules = [a for a in modules if a in dense or (aligned(a, "row") and aligned(a, "column"))]
        if len(modules) >= 4:
            # Name rows and columns spatially, never by contour area.
            modules.sort(key=lambda a: a.geometry.points[0].y)
            rows: list[list[Anchor]] = []
            for module in modules:
                top = module.geometry.points[0].y
                if not rows or top - rows[-1][0].geometry.points[0].y > 0.065:
                    rows.append([])
                rows[-1].append(module)
            for row_number, row in enumerate(rows, start=1):
                row.sort(key=lambda a: a.geometry.points[0].x)
                for col_number, module in enumerate(row, start=1):
                    module.id = f"M_row{row_number}_col{col_number}"
                    boxes.append(module)
    scene.anchors.extend(boxes)


def regions(mask: cv.typing.MatLike, kernel: cv.typing.MatLike, prefix: str) -> list[Anchor]:
    h, w = mask.shape
    boxes: list[Anchor] = []
    blobs, _ = cv.findContours(
        cv.morphologyEx(mask, cv.MORPH_CLOSE, kernel), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE
    )
    count = 0
    for blob in sorted(blobs, key=cv.contourArea, reverse=True):
        x, y, bw, bh = cv.boundingRect(blob)
        if (
            not w * h * 0.006 < cv.contourArea(blob) < w * h * 0.64
            or min(x, y, w - x - bw, h - y - bh) < 2
        ):
            continue
        if prefix == "M" and (
            not 0.015 < bw * bh / (w * h) < 0.18 or cv.contourArea(blob) < 0.32 * bw * bh
        ):
            continue
        region = mask[y : y + bh, x : x + bw]
        fraction = float(np.mean(region > 0))
        if fraction < (0.025 if prefix == "M" else 0.09):
            continue
        count += 1
        boxes.append(
            Anchor(
                id=f"{prefix}{count}",
                geometry=Annotation(
                    type="box",
                    points=[Point(x=x / w, y=y / h), Point(x=(x + bw) / w, y=(y + bh) / h)],
                ),
                angle=0,
                support=round(fraction, 3),
            )
        )
        if count >= 12:
            break
    return boxes


def detect(photo: Photo) -> Scene:
    gray = cv.imdecode(np.frombuffer(photo.small, np.uint8), cv.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError("invalid image")
    h, w = gray.shape
    scene = Scene(w, h, [])
    size = min(h, w)
    if photo.dark or size < 120 or gray.std() < 3:
        return scene
    enhanced = cv.createCLAHE(clipLimit=2.4, tileGridSize=(12, 12)).apply(gray)
    smooth = cv.GaussianBlur(enhanced, (5, 5), 1.1)
    edges = cv.Canny(smooth, 22, 59, L2gradient=True)
    field = cv.distanceTransform(255 - edges, cv.DIST_L2, 3)
    tolerance = max(1.6, size * 0.0025)

    def evidence(a: Annotation) -> float:
        points = sample(a, w, h)
        x, y = np.rint(points).astype(int).T
        if x.min() < 0 or x.max() >= w or y.min() < 0 or y.max() >= h:
            return 0.0
        return round(float(np.mean(field[y, x] <= tolerance)), 3)

    def point(x: float, y: float) -> Point:
        return Point(x=round(x / w, 6), y=round(y / h, 6))

    raw = cv.createLineSegmentDetector(cv.LSD_REFINE_STD).detect(smooth)[0]
    segments: list[tuple[FloatArray, float]] = []
    if raw is not None:
        lines = np.array(raw, dtype=float).reshape(-1, 2, 2)
        lengths = np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1)
        for i in np.argsort(-lengths)[:220]:
            if lengths[i] < size * 0.063:
                break
            xy = np.clip(lines[i], 0, [w - 1, h - 1])
            mid = xy.mean(axis=0)
            if not (0.035 * w < mid[0] < 0.965 * w and 0.035 * h < mid[1] < 0.965 * h):
                continue
            if any(
                delta(angle(xy), a) < 4 and np.linalg.norm(center - mid) < 0.02 * size
                for center, a in segments
            ):
                continue
            g = Annotation(type="line", points=[point(x, y) for x, y in xy])
            # Exclude dark table boundaries and tools on light paper.
            ends = sample(g, w, h)
            offset = math.radians(angle(xy) + 90)
            high_contrast = False
            for direction in (-1, 1):
                xp, yp = (
                    np.rint(
                        ends
                        + direction * 0.009 * size * np.array([math.cos(offset), math.sin(offset)])
                    )
                    .astype(int)
                    .T
                )
                if np.mean(gray[yp.clip(0, h - 1), xp.clip(0, w - 1)] < 46) > 0.87:
                    high_contrast = True
            near_margin = min(mid[0] / w, mid[1] / h, 1 - mid[0] / w, 1 - mid[1] / h) < 0.10
            if high_contrast and (lengths[i] > 0.19 * size or near_margin):
                continue
            support = evidence(g)
            if support < 0.74:
                continue
            segments.append((mid, angle(xy)))
            scene.anchors.append(
                Anchor(
                    id=f"L{len(segments)}", geometry=g, support=support, angle=round(angle(xy), 1)
                )
            )
            if len(segments) >= 28:
                break
    # Fit closed or almost closed arcs. Reject rectangles and small texture loops.
    ovals: list[tuple[float, Annotation, float]] = []
    for mask in (edges, cv.morphologyEx(edges, cv.MORPH_CLOSE, np.ones((5, 5), np.uint8))):
        contours, _ = cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_NONE)
        for c in sorted(contours, key=len, reverse=True)[:300]:
            if len(c) < max(30, 0.15 * size):
                break
            x, y, cw, ch = cv.boundingRect(c)
            if min(cw, ch) < size * 0.035 or max(cw, ch) > size * 0.68:
                continue
            if len(cv.approxPolyDP(c, 0.012 * cv.arcLength(c, True), True)) < 7:
                continue
            (cx, cy), (d1, d2), rotation = cv.fitEllipse(c)
            if not (
                0 < cx < w
                and 0 < cy < h
                and size * 0.034 <= d1 <= d2 <= size * 0.7
                and d2 < 4.8 * d1
            ):
                continue
            area = math.pi * d1 * d2 / 4
            if not 0.78 <= cv.contourArea(c) / area <= 1.12:
                continue
            g = Annotation(
                type="ellipse",
                points=[point(cx, cy)],
                rx=round(d2 / (2 * w), 6),
                ry=round(d1 / (2 * h), 6),
                rotation=round(rotation - 90, 1),
            )
            support = evidence(g)
            # Dense hatching can create high edge support for arbitrary shapes.
            rad = math.radians(rotation)
            px, py = c[:, 0, 0].astype(float) - cx, c[:, 0, 1].astype(float) - cy
            rho = np.hypot(
                (px * math.cos(rad) + py * math.sin(rad)) * 2 / d1,
                (py * math.cos(rad) - px * math.sin(rad)) * 2 / d2,
            )
            if np.percentile(abs(rho - 1), 85) > 0.095:
                continue
            if support < 0.80:
                continue
            ovals.append((area * support, g, support))
    for g in arcs(np.asarray(smooth, dtype=np.uint8), np.asarray(edges, dtype=np.uint8)):
        support = evidence(g)
        outer = g.model_copy(update={"rx": g.rx * 1.12, "ry": g.ry * 1.12})
        inner = g.model_copy(update={"rx": g.rx * 0.88, "ry": g.ry * 0.88})
        xy = sample(g, w, h)
        xx, yy = np.rint(xy).astype(int).T
        if not support or np.mean(field[yy, xx].reshape(8, 18) <= tolerance, axis=1).min() < 0.3:
            continue
        if support >= 0.78 and support - (evidence(inner) + evidence(outer)) / 2 > 0.26:
            ovals.append((math.pi * g.rx * w * g.ry * h * support, g, support))
    accepted: list[FloatArray] = []
    for _, g, support in sorted(ovals, key=lambda x: -x[0]):
        vector = np.array([g.points[0].x * w, g.points[0].y * h, g.rx * w, g.ry * h])
        if any(
            np.linalg.norm(vector - v) < 0.016 * size
            or (
                np.linalg.norm(vector[:2] - v[:2]) < 0.32 * v[2]
                and vector[2] * vector[3] > 0.56 * v[2] * v[3]
            )
            for v in accepted
        ):
            continue
        accepted.append(vector)
        scene.anchors.append(
            Anchor(id=f"E{len(accepted)}", geometry=g, support=support, angle=g.rotation)
        )
        if len(accepted) >= 10:
            break
    subjects(photo, scene)
    return scene
