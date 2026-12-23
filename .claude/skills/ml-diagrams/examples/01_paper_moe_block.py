"""Paper-style architecture: a pre-norm Transformer block whose FFN zooms into an MoE layer.

    python3 01_paper_moe_block.py [out_dir]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # find the repo root from anywhere
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
from paper import Paper  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/figures/_examples")
d = Paper(1400, 800)

# ---- left: Transformer block x L (flow is bottom -> top) -----------------
d.region("blk", 40, 120, 470, 600, r"Transformer Block $\times L$")
CX = 330
n1 = d.block("n1", 180, 580, 300, 80, "RMSNorm")
at = d.block("attn", 180, 460, 300, 80, "Attention")
r1 = d.add_node("r1", CX, 415)
n2 = d.block("n2", 180, 300, 300, 80, "RMSNorm")
ffn = d.block("ffn", 180, 190, 300, 80, "Feed-Forward Network")
r2 = d.add_node("r2", CX, 150)

d.arrow((CX, 770), n1, dst_side="bottom")
d.arrow(n1, at)
d.arrow(at, r1)
d.arrow(r1, n2)
d.arrow(n2, ffn)
d.arrow(ffn, r2)
d.arrow(r2, (CX, 80), src_side="top")
# residual skips
d.arrow((CX, 690), r1, dst_side="left", via=[(80, 690), (80, 415)])
d.arrow((CX, 392), r2, dst_side="left", via=[(80, 392), (80, 150)])

# ---- right: the FFN zoomed in as a Mixture-of-Experts --------------------
moe = d.region("moe", 540, 70, 820, 430, "Mixture-of-Experts FFN")
d.zoom(ffn, moe)
d.legend(1150, 90, [("routed", "Routed Expert"), ("shared", "Shared Expert")], size=15, sw=44, sh=26, gap=10)

out = d.vector("out", 775, 95, label=r"Output Hidden $\mathbf{h}'_t$", label_side="left")
add = d.add_node("add", 901, 165)
d.arrow(add, out, src_side="top", dst_side="bottom")

EY, EH, EW = 245, 56, 60
shared = [d.block("s1", 580, EY, EW, EH, "1", "shared"), d.block("sN", 700, EY, EW, EH, "$N_s$", "shared")]
d.text(670, EY + EH / 2, "…", size=16)
xs = [820, 900, 980, 1060, 1180]
names = ["1", "2", "3", "4", "$N_r$"]
routed = [d.block(f"e{i}", x, EY, EW, EH, n, "routed") for i, (x, n) in enumerate(zip(xs, names))]
d.text(1150, EY + EH / 2, "…", size=16)

router = d.block("router", 850, 360, 110, 44, "Router")
d.mini_bars(985, 366, [0.35, 0.8, 0.45, 0.3, 0.55, 0.95, 0.4], label="Top-$K_r$")
inp = d.vector("in", 775, 440, label=r"Input Hidden $\mathbf{u}_t$")

# input -> shared experts (always on) and -> router
for i, s in enumerate(shared):
    d.arrow(inp.at("top", 0.45), s, dst_side="bottom", curve=-0.25 + 0.1 * i)
d.arrow(inp, router)
# router -> the selected experts; gate values multiply their outputs
gate = "#E0A800"
for e in (routed[1], routed[4]):
    d.arrow(router, e, dst_side="bottom", curve=-0.2 if e is routed[1] else -0.15)
    g = d.mul_node(f"g{e.id}", e.x + EW / 2, EY - 28)
    d.arrow(e, g, dst_side="bottom")
    # straight dashed gate lines, aimed to pass through the gaps between experts
    d.arrow((990, 368) if e is routed[1] else (1040, 368), g,
            dst_side="bottom" if e is routed[1] else "left", dashed=True, color=gate)
    d.arrow(g, add, src_side="top", dst_side="right", curve=0.1)
for s in shared:
    d.arrow(s, add, dst_side="left", curve=-0.1)

d.save(OUT / "01_paper_moe_block")
