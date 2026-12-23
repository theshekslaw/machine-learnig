"""paper: research-paper style model architecture diagrams (matplotlib).

The look of the DeepSeek-V3 / "Attention is all you need" figures: rounded
cream blocks with dark borders, thin black arrows, (+) residual nodes, token
vectors drawn as rows of circles, dashed blue "zoom" regions that expand a
block into its internals, and LaTeX-style math labels ($\\mathbf{h}_t$).

    import sys; sys.path.insert(0, "<repo>/.claude/skills/ml-diagrams/lib")
    from paper import Paper
    d = Paper(900, 700)                                   # canvas units, y grows DOWN
    n = d.block("norm", 100, 500, 260, 70, "RMSNorm")
    a = d.block("attn", 100, 380, 260, 70, "Attention")
    d.arrow(n, a)                                         # bottom->top by default
    p = d.add_node("res", 230, 330)
    d.arrow(a, p)
    d.save("reports/figures/arch/block")                  # .png .svg .pdf

Coordinates are canvas units (100 units = 1 inch at the default scale), origin
top-left, like the Excalidraw builder. ``save`` checks that every block label
fits inside its block and raises if one overflows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

INK = "#1A1A1A"
ZOOM = "#2E6DA4"  # dashed region / zoom lines
# kind -> (fill, border)
KINDS: dict[str, tuple[str, str]] = {
    "block": ("#FDF0C8", "#1F2A44"),    # standard layer (cream)
    "routed": ("#DCE8F5", "#1F2A44"),   # routed expert / variant A (light blue)
    "shared": ("#C8E6B8", "#1F2A44"),   # shared expert / variant B (green)
    "plain": ("#FFFFFF", "#1F2A44"),    # vector frames, neutral boxes
    "accent": ("#F8D7DA", "#1F2A44"),   # loss / head / something to call out (pink)
    "grey": ("#ECEDEF", "#1F2A44"),     # frozen / inactive
}


@dataclass
class Node:
    id: str
    x: float
    y: float
    w: float
    h: float

    def at(self, side: str, t: float = 0.5) -> tuple[float, float]:
        """Point on an edge. ``t`` runs left->right on top/bottom, top->bottom on left/right."""
        if side == "top":
            return (self.x + t * self.w, self.y)
        if side == "bottom":
            return (self.x + t * self.w, self.y + self.h)
        if side == "left":
            return (self.x, self.y + t * self.h)
        if side == "right":
            return (self.x + self.w, self.y + t * self.h)
        if side == "center":
            return (self.x + self.w / 2, self.y + self.h / 2)
        raise ValueError(side)


class Paper:
    def __init__(self, width: float, height: float, *, scale: float = 100.0, font: str = "sans-serif"):
        plt.rcParams.update({
            "font.family": font,
            "font.sans-serif": ["Calibri", "Carlito", "Arial", "Liberation Sans", "DejaVu Sans"],
            "mathtext.fontset": "stix",
        })
        self.W, self.H = width, height
        self.fig = plt.figure(figsize=(width / scale, height / scale))
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.set_xlim(0, width)
        self.ax.set_ylim(height, 0)
        self.ax.axis("off")
        self.nodes: dict[str, Node] = {}
        self._fit: list[tuple[str, object, Node]] = []
        # 1 pt in canvas units, for font sizes that scale with the canvas
        self.pt = scale / 72.0

    # ---- shapes ------------------------------------------------------------
    def block(self, id_, x, y, w, h, label="", kind="block", *, size=15, bold=False,
              italic=False, radius=10, dashed=False, lw=1.6) -> Node:
        fill, edge = KINDS[kind]
        self.ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
            fc=fill, ec=edge, lw=lw, ls=(0, (4, 3)) if dashed else "-", zorder=2))
        n = Node(id_, x, y, w, h)
        if label:
            t = self.ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size,
                             fontweight="bold" if bold else "normal",
                             fontstyle="italic" if italic else "normal", color=INK, zorder=5)
            self._fit.append((id_, t, n))
        self.nodes[id_] = n
        return n

    def op(self, id_, cx, cy, symbol="+", r=11) -> Node:
        """Circle operator node: "+" (residual add) or "x" (gating multiply)."""
        self.ax.add_patch(Circle((cx, cy), r, fc="white", ec=INK, lw=1.4, zorder=6))
        k = r * 0.62
        if symbol == "+":
            segs = [((cx - r, cy), (cx + r, cy)), ((cx, cy - r), (cx, cy + r))]
        else:
            segs = [((cx - k, cy - k), (cx + k, cy + k)), ((cx - k, cy + k), (cx + k, cy - k))]
        for a, b in segs:
            self.ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=1.3, zorder=7, solid_capstyle="butt")
        n = Node(id_, cx - r, cy - r, 2 * r, 2 * r)
        self.nodes[id_] = n
        return n

    def add_node(self, id_, cx, cy, r=11) -> Node:
        return self.op(id_, cx, cy, "+", r)

    def mul_node(self, id_, cx, cy, r=11) -> Node:
        return self.op(id_, cx, cy, "x", r)

    def vector(self, id_, x, y, *, left=4, right=4, r=12, gap=5, hatched: Sequence[int] = (),
               all_hatched=False, stack=1, label=None, label_side="right", label_size=16,
               fill="white") -> Node:
        """A token vector: ``left`` circles, "... ...", ``right`` circles in a rounded frame.

        ``right=0`` drops the ellipsis. ``hatched`` = indices to hatch (cached
        values); ``stack>1`` draws offset copies behind (multi-head).
        """
        n_circ = left + right
        dots_w = 2.4 * r if right else 0
        w = gap * 2 + n_circ * 2 * r + (n_circ - 1) * gap * 0.6 + dots_w
        h = 2 * r + gap * 2
        for s in range(stack - 1, -1, -1):
            ox, oy = -s * 6, -s * 6
            self.ax.add_patch(FancyBboxPatch((x + ox, y + oy), w, h, boxstyle="round,pad=0,rounding_size=7",
                                             fc=fill, ec=INK, lw=1.4, zorder=3 + (stack - s) * 0.01))
        cx = x + gap + r
        for i in range(n_circ):
            if i == left and right:
                self.ax.text(cx - r + dots_w / 2, y + h / 2, "\u2026 \u2026", ha="center", va="center",
                             fontsize=10, color=INK, zorder=5)
                cx += dots_w
            hatch = all_hatched or i in hatched
            self.ax.add_patch(Circle((cx, y + h / 2), r, fc="white", ec=INK, lw=1.3,
                                     hatch="//////" if hatch else None, zorder=5))
            cx += 2 * r + gap * 0.6
        n = Node(id_, x, y, w, h)
        self.nodes[id_] = n
        if label:
            if label_side == "right":
                self.text(x + w + 12, y + h / 2, label, size=label_size, ha="left")
            elif label_side == "left":
                self.text(x - 12, y + h / 2, label, size=label_size, ha="right")
            elif label_side == "top":
                self.text(x + w / 2, y - 12 - (stack - 1) * 6, label, size=label_size, va="bottom")
            else:
                self.text(x + w / 2, y + h + 12, label, size=label_size, va="top")
        return n

    def mini_bars(self, x, y, heights: Sequence[float], *, w=7, hmax=28, color="#F2C94C", label=None):
        """Tiny bar chart glyph (router scores, top-k). ``heights`` in 0..1."""
        for i, hgt in enumerate(heights):
            self.ax.add_patch(Rectangle((x + i * (w + 1), y + hmax * (1 - hgt)), w, hmax * hgt,
                                        fc=color, ec="#8A6D00", lw=0.6, zorder=4))
        self.ax.plot([x - 2, x + len(heights) * (w + 1) + 1], [y + hmax, y + hmax], color=INK, lw=1, zorder=4)
        if label:
            self.text(x + len(heights) * (w + 1) + 8, y + hmax / 2, label, size=16, ha="left")

    def region(self, id_, x, y, w, h, title=None, *, color=ZOOM, title_size=17) -> Node:
        """Dashed boundary (a repeated block "x L", or a zoomed-in sub-module)."""
        self.ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=color, lw=1.8, ls=(0, (5, 4)), zorder=1))
        if title:
            self.text(x, y - 6, title, size=title_size, bold=True, ha="left", va="bottom")
        n = Node(id_, x, y, w, h)
        self.nodes[id_] = n
        return n

    def zoom(self, src: Node, dst: Node, *, color=ZOOM):
        """Dashed lines from ``src``'s right corners to ``dst``'s left corners."""
        for a, b in ((src.at("right", 0.5), dst.at("left", 0.0)), (src.at("right", 0.5), dst.at("left", 1.0))):
            self.ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=1.8, ls=(0, (5, 4)), zorder=1)

    def text(self, x, y, s, *, size=15, bold=False, italic=False, ha="center", va="center", color=INK):
        return self.ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=color, zorder=8,
                            fontweight="bold" if bold else "normal",
                            fontstyle="italic" if italic else "normal")

    def legend(self, x, y, items: Sequence[tuple[str, str]], *, size=16, sw=52, sh=30, gap=14):
        """``items = [(kind, label), ...]`` stacked swatches, top-left at (x, y)."""
        for i, (kind, label) in enumerate(items):
            yy = y + i * (sh + gap)
            self.block(f"_lg{i}", x, yy, sw, sh, kind=kind, radius=6)
            self.text(x + sw + 14, yy + sh / 2, label, size=size, ha="left")

    # ---- arrows ------------------------------------------------------------
    def arrow(self, src, dst, src_side="top", dst_side="bottom", *, src_at=0.5, dst_at=0.5,
              via: Sequence[tuple[float, float]] = (), curve: float = 0.0, dashed=False,
              color=INK, lw=1.4, head=True):
        """Arrow between nodes or raw (x, y) points (flow defaults to bottom -> top).

        ``via`` = absolute bend points (right-angle routes, residual skips).
        ``curve`` != 0 draws a single arc (fan-outs to experts); ignores ``via``.
        """
        a = src.at(src_side, src_at) if isinstance(src, Node) else tuple(src)
        b = dst.at(dst_side, dst_at) if isinstance(dst, Node) else tuple(dst)
        ls = (0, (4, 3)) if dashed else "-"
        style = "-|>,head_length=7,head_width=3.5" if head else "-"
        if curve:
            p = FancyArrowPatch(a, b, connectionstyle=f"arc3,rad={curve}", arrowstyle=style,
                                color=color, lw=lw, ls=ls, zorder=4, shrinkA=0, shrinkB=0)
            self.ax.add_patch(p)
            return
        pts = [a, *via, b]
        if len(pts) > 2:
            self.ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=color, lw=lw, ls=ls,
                         zorder=4, solid_joinstyle="miter")
        self.ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle=style, color=color, lw=lw, ls=ls,
                                          zorder=4, shrinkA=0, shrinkB=0))

    def line(self, pts: Sequence[tuple[float, float]], *, dashed=False, color=INK, lw=1.4):
        self.ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw,
                     ls=(0, (4, 3)) if dashed else "-", zorder=4)

    # ---- output --------------------------------------------------------------
    def check(self) -> list[str]:
        """Labels that spill out of their block (checked on the rendered text)."""
        self.fig.canvas.draw()
        r = self.fig.canvas.get_renderer()
        inv = self.ax.transData.inverted()
        bad = []
        for id_, t, n in self._fit:
            bb = t.get_window_extent(r).transformed(inv)
            x0, x1 = sorted((bb.x0, bb.x1))
            y0, y1 = sorted((bb.y0, bb.y1))
            if x0 < n.x + 3 or x1 > n.x + n.w - 3 or y0 < n.y + 1 or y1 > n.y + n.h - 1:
                bad.append(f"{id_}: label {t.get_text()!r} ({x1 - x0:.0f}x{y1 - y0:.0f}) > box ({n.w:.0f}x{n.h:.0f})")
        return bad

    def save(self, path, formats=("png", "svg", "pdf"), dpi=200, strict=True) -> list[Path]:
        bad = self.check()
        if bad and strict:
            raise ValueError("labels overflow their blocks (widen the block or add \\n):\n  " + "\n  ".join(bad))
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        out = []
        for ext in formats:
            p = path.with_suffix("." + ext)
            self.fig.savefig(p, dpi=dpi, facecolor="white")
            out.append(p)
            print("wrote", p)
        plt.close(self.fig)
        return out
