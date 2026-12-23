"""Tiny builder for hand-drawn architecture diagrams in Excalidraw JSON.

Write a diagram as a short Python script; this module emits a valid
``.excalidraw`` file. It handles the parts that are easy to get wrong in raw
JSON: bound labels, edge-attached elbow arrows with bindings, dashed group
boundaries, a legend, and validation.

    import sys; sys.path.insert(0, "<skill>/lib")
    from excal import Diagram
    d = Diagram("Title")
    g = d.group("cluster", 20, 60, 900, 500, "MicroK8s cluster", "blue")
    a = d.box("api", 60, 120, 180, 70, "Platform API\\nFastAPI", "backend")
    b = d.box("pg", 320, 120, 180, 70, "PostgreSQL", "database")
    d.arrow(a, b, "right", "left", label="SQL")
    d.legend(700, 420)
    d.save("out.excalidraw")

Coordinates are absolute canvas pixels. Shapes never move after creation, so
arrows can be computed from their edges.
"""

from __future__ import annotations

import json
import os
import random
import re
from dataclasses import dataclass, field

# Palette: (background, stroke). Same family as excalidraw.com's swatches.
PALETTE: dict[str, tuple[str, str]] = {
    "frontend": ("#a5d8ff", "#1971c2"),
    "backend": ("#d0bfff", "#7048e8"),
    "database": ("#b2f2bb", "#2f9e44"),
    "storage": ("#ffec99", "#f08c00"),
    "ai": ("#e599f7", "#9c36b5"),
    "external": ("#ffc9c9", "#e03131"),
    "orchestration": ("#ffa8a8", "#c92a2a"),
    "security": ("#ffd8a8", "#e8590c"),
    "network": ("#dee2e6", "#495057"),
    "queue": ("#fff3bf", "#fab005"),
    "cache": ("#ffe8cc", "#fd7e14"),
    "monitoring": ("#d3f9d8", "#2b8a3e"),
    "user": ("#e7f5ff", "#1971c2"),
    "neutral": ("#f1f3f5", "#495057"),
    "cyan": ("#99e9f2", "#0c8599"),
}

# Group boundary colours: (stroke, tint background or "transparent").
GROUP: dict[str, tuple[str, str]] = {
    "orange": ("#f08c00", "transparent"),
    "blue": ("#1971c2", "transparent"),
    "green": ("#2f9e44", "transparent"),
    "purple": ("#7048e8", "#f3f0ff"),
    "peach": ("#e8590c", "#fff4e6"),
    "red": ("#c92a2a", "#fff5f5"),
    "yellow": ("#f08c00", "#fff9db"),
    "grey": ("#868e96", "#f8f9fa"),
    "teal": ("#0c8599", "#e3fafc"),
}

FONT_HAND = 1  # Virgil, the hand-drawn look

# EXCAL_HIDE_KEYS=<PREFIX> (e.g. AIG) renders a ticket-free copy: drops "(AIG-14)",
# bare "AIG-20", "AIG-32 / 34" and "(Jira key)" from every label, and empty lines left behind.
HIDE_KEYS = os.environ.get("EXCAL_HIDE_KEYS", "").strip()


def scrub(text: str) -> str:
    if not HIDE_KEYS or not text:
        return text
    k = re.escape(HIDE_KEYS)
    text = re.sub(r"[ \t]*\([^()]*\b" + k + r"-\d+[^()]*\)", "", text)
    text = re.sub(r"[ \t]*\b" + k + r"-\d+(?:\s*/\s*\d+)*", "", text)
    text = re.sub(r"[ \t]*\(Jira key[^)]*\)", "", text)
    lines = [l.strip(" ,;:") if l.strip() else l for l in text.split("\n")]
    return "\n".join(l for l in lines if l.strip())
CHAR_W = 0.55  # approx glyph width / font size for layout estimates


@dataclass
class Shape:
    id: str
    x: float
    y: float
    w: float
    h: float
    el: dict = field(repr=False)

    def edge(self, side: str, at: float = 0.5) -> tuple[float, float]:
        """Point on an edge; ``at`` is 0..1 along that edge."""
        if side == "top":
            return (self.x + self.w * at, self.y)
        if side == "bottom":
            return (self.x + self.w * at, self.y + self.h)
        if side == "left":
            return (self.x, self.y + self.h * at)
        if side == "right":
            return (self.x + self.w, self.y + self.h * at)
        raise ValueError(side)


_FIXED = {"top": (0.5, 0), "bottom": (0.5, 1), "left": (0, 0.5), "right": (1, 0.5)}


class Diagram:
    def __init__(self, title: str | None = None, *, title_xy=(20, 10), title_size=36, seed=7):
        self.elements: list[dict] = []
        self.shapes: dict[str, Shape] = {}
        self._rng = random.Random(seed)
        self._legend: list[tuple[str, str, str, bool]] = []
        if title:
            self.text("title", title_xy[0], title_xy[1], title, size=title_size)

    # ---- low level -------------------------------------------------------
    def _base(self, id_: str, type_: str, x, y, w, h, **kw) -> dict:
        el = {
            "id": id_, "type": type_, "x": x, "y": y, "width": w, "height": h,
            "angle": 0, "strokeColor": "#1e1e1e", "backgroundColor": "transparent",
            "fillStyle": "solid", "strokeWidth": 2, "strokeStyle": "solid",
            "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None,
            "roundness": {"type": 3}, "seed": self._rng.randint(1, 2**31),
            "version": 1, "versionNonce": self._rng.randint(1, 2**31),
            "isDeleted": False, "boundElements": None, "updated": 1,
            "link": None, "locked": False,
        }
        el.update(kw)
        if any(e["id"] == id_ for e in self.elements):
            raise ValueError(f"duplicate id {id_}")
        self.elements.append(el)
        return el

    @staticmethod
    def _lines(text: str) -> list[str]:
        return text.split("\n")

    def text(self, id_, x, y, text, *, size=16, color="#1e1e1e", align="left", bg="transparent"):
        text = scrub(text)
        lines = self._lines(text)
        w = max(len(l) for l in lines) * size * CHAR_W
        h = len(lines) * size * 1.25
        return self._base(
            id_, "text", x, y, w, h, strokeColor=color, backgroundColor=bg,
            text=text, originalText=text, fontSize=size, fontFamily=FONT_HAND,
            textAlign=align, verticalAlign="top", containerId=None,
            lineHeight=1.25, baseline=round(size * 0.9), roundness=None,
        )

    def _bound_text(self, shape: dict, text: str, size: int, color: str):
        text = scrub(text)
        lines = self._lines(text)
        th = len(lines) * size * 1.25
        need_w = max(len(l) for l in lines) * size * CHAR_W
        if need_w > shape["width"] - 10:
            raise ValueError(
                f"label too wide for {shape['id']}: needs ~{need_w:.0f}px, "
                f"box has {shape['width'] - 10:.0f}px. Widen the box or break the line."
            )
        if th > shape["height"] - 6:
            raise ValueError(f"label too tall for {shape['id']}: {th:.0f}px in {shape['height']}px box")
        tid = f"{shape['id']}-text"
        self._base(
            tid, "text", shape["x"] + 5, shape["y"] + (shape["height"] - th) / 2,
            shape["width"] - 10, th, strokeColor=color, text=text, originalText=text,
            fontSize=size, fontFamily=FONT_HAND, textAlign="center",
            verticalAlign="middle", containerId=shape["id"], lineHeight=1.25,
            baseline=round(size * 0.9), roundness=None,
        )
        shape["boundElements"] = (shape["boundElements"] or []) + [{"type": "text", "id": tid}]

    # ---- shapes ----------------------------------------------------------
    def box(self, id_, x, y, w, h, label, kind="neutral", *, planned=False, size=16,
            rounded=True, stroke_width=2, ellipse=False) -> Shape:
        """A component. ``planned=True`` draws it dashed: not built yet."""
        bg, stroke = PALETTE[kind]
        el = self._base(
            id_, "ellipse" if ellipse else "rectangle", x, y, w, h,
            strokeColor=stroke, backgroundColor=bg, strokeWidth=stroke_width,
            strokeStyle="dashed" if planned else "solid",
            roundness={"type": 3} if rounded else None,
            opacity=100,
        )
        self._bound_text(el, label, size, "#1e1e1e")
        s = Shape(id_, x, y, w, h, el)
        self.shapes[id_] = s
        return s

    def group(self, id_, x, y, w, h, label, color="blue", *, dashed=True, size=20,
              label_color=None, planned=False) -> Shape:
        """A boundary (cluster, namespace, layer). Label sits top-left inside."""
        stroke, bg = GROUP[color]
        el = self._base(
            id_, "rectangle", x, y, w, h, strokeColor=stroke, backgroundColor=bg,
            strokeStyle="dashed" if (dashed or planned) else "solid", roughness=1,
            roundness={"type": 3}, strokeWidth=2, fillStyle="solid",
        )
        self.text(f"{id_}-label", x + 14, y + 8, label, size=size, color=label_color or stroke)
        s = Shape(id_, x, y, w, h, el)
        self.shapes[id_] = s
        return s

    def note(self, id_, x, y, text, *, size=14, color="#495057"):
        return self.text(id_, x, y, text, size=size, color=color)

    # ---- arrows ----------------------------------------------------------
    def arrow(self, src: Shape, dst: Shape, src_side="right", dst_side="left", *,
              label=None, color="#495057", dashed=False, src_at=0.5, dst_at=0.5,
              via: list[tuple[float, float]] | None = None, both=False,
              label_at: tuple[float, float] | None = None, width=2) -> dict:
        """Elbow arrow from an edge of ``src`` to an edge of ``dst``.

        Route: straight if aligned, otherwise one L or Z bend chosen from the
        sides. Pass ``via`` (absolute points) to route around obstacles, and
        ``label_at`` (absolute x, y) to place a label by hand.
        """
        sx, sy = src.edge(src_side, src_at)
        ex, ey = dst.edge(dst_side, dst_at)
        pts = [(sx, sy)]
        if via:
            pts += via
        else:
            horiz_src = src_side in ("left", "right")
            horiz_dst = dst_side in ("left", "right")
            if abs(sx - ex) < 2 or abs(sy - ey) < 2:
                pass
            elif horiz_src and horiz_dst:
                mx = (sx + ex) / 2
                pts += [(mx, sy), (mx, ey)]
            elif not horiz_src and not horiz_dst:
                my = (sy + ey) / 2
                pts += [(sx, my), (ex, my)]
            elif horiz_src:
                pts += [(ex, sy)]
            else:
                pts += [(sx, ey)]
        pts.append((ex, ey))
        rel = [[round(px - sx, 1), round(py - sy, 1)] for px, py in pts]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        aid = f"arrow-{src.id}-{dst.id}-{len(self.elements)}"
        el = self._base(
            aid, "arrow", sx, sy, max(xs) - min(xs), max(ys) - min(ys),
            strokeColor=color, strokeStyle="dashed" if dashed else "solid",
            strokeWidth=width, roughness=0, roundness=None, points=rel,
            lastCommittedPoint=None, elbowed=True,
            startBinding={"elementId": src.id, "focus": 0, "gap": 1,
                          "fixedPoint": list(_FIXED[src_side])},
            endBinding={"elementId": dst.id, "focus": 0, "gap": 1,
                        "fixedPoint": list(_FIXED[dst_side])},
            startArrowhead="arrow" if both else None, endArrowhead="arrow",
        )
        for s in (src, dst):
            s.el["boundElements"] = (s.el["boundElements"] or []) + [{"type": "arrow", "id": aid}]
        if label:
            if label_at is not None:
                lx, ly = label_at
            else:
                # beside the longest segment: centred above a horizontal run,
                # to the right of a vertical one
                best = max(range(len(pts) - 1),
                           key=lambda i: abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1]))
                (ax, ay), (bx, by) = pts[best], pts[best + 1]
                tw = max(len(l) for l in label.split("\n")) * 13 * CHAR_W
                th = len(label.split("\n")) * 13 * 1.25
                if abs(by - ay) < abs(bx - ax):  # horizontal
                    lx, ly = (ax + bx) / 2 - tw / 2, ay - th - 4
                else:
                    lx, ly = ax + 8, (ay + by) / 2 - th / 2
            self.text(f"{aid}-label", lx, ly, label, size=13, color=color, bg="#ffffff")
        return el

    # ---- legend ----------------------------------------------------------
    def legend_item(self, label, kind="neutral", *, planned=False, line=False, dashed=False):
        self._legend.append((scrub(label), kind, "line" if line else "box", planned or dashed))

    def legend(self, x, y, title="Legend:"):
        self.text("legend-title", x, y, title, size=16)
        cy = y + 30
        for i, (label, kind, form, dashed) in enumerate(self._legend):
            if form == "box":
                bg, stroke = PALETTE[kind]
                self._base(f"legend-sw-{i}", "rectangle", x, cy, 26, 18, strokeColor=stroke,
                           backgroundColor=bg, strokeStyle="dashed" if dashed else "solid",
                           roundness={"type": 3})
            else:
                self._base(f"legend-sw-{i}", "line", x, cy + 9, 26, 0, strokeColor=PALETTE[kind][1],
                           strokeStyle="dashed" if dashed else "solid", roughness=0,
                           roundness=None, points=[[0, 0], [26, 0]], lastCommittedPoint=None,
                           startArrowhead=None, endArrowhead=None)
            self.text(f"legend-t-{i}", x + 36, cy, label, size=14)
            cy += 26

    # ---- output ----------------------------------------------------------
    def validate(self):
        ids = {e["id"] for e in self.elements}
        for e in self.elements:
            if e["type"] == "text" and e.get("containerId") and e["containerId"] not in ids:
                raise ValueError(f"{e['id']}: container missing")
            for b in e.get("boundElements") or []:
                if b["id"] not in ids:
                    raise ValueError(f"{e['id']}: bound element {b['id']} missing")
            if e["type"] == "diamond":
                raise ValueError("diamonds break arrow bindings; use a dashed orange rectangle")

    def bounds(self):
        xs, ys, xe, ye = [], [], [], []
        for e in self.elements:
            xs.append(e["x"]); ys.append(e["y"])
            if e["type"] == "arrow":
                xe.append(e["x"] + max(p[0] for p in e["points"]))
                ye.append(e["y"] + max(p[1] for p in e["points"]))
            else:
                xe.append(e["x"] + e["width"]); ye.append(e["y"] + e["height"])
        return min(xs), min(ys), max(xe), max(ye)

    def save(self, path):
        self.validate()
        doc = {
            "type": "excalidraw", "version": 2, "source": "claude-code-arch-diagram",
            "elements": self.elements,
            "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"},
            "files": {},
        }
        with open(path, "w") as f:
            json.dump(doc, f, indent=1)
        return path
