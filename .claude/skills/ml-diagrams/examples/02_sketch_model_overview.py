"""Excalidraw sketch (Qwen-blog look): a model overview panel + a training-loop panel.

    python3 02_sketch_model_overview.py [out_dir]
    ../scripts/render_excalidraw.sh <out_dir>/02_sketch_model_overview.excalidraw
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # find the repo root from anywhere
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
from excal import Diagram  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/figures/_examples")
OUT.mkdir(parents=True, exist_ok=True)
d = Diagram("TinyCNN: what each stage does")

# ---- panel 1: the model -------------------------------------------------
d.group("model", 20, 70, 1120, 230, "TinyCNN for CIFAR-10", "grey", dashed=False)
d.note("m-sub", 40, 104, "A 3-stage conv net; every stage halves the image and doubles the channels.")
img = d.box("img", 50, 160, 160, 70, "Image\n32x32x3", "user")
d.group("rep", 260, 140, 400, 120, "x 3", "purple", dashed=False, size=16)
conv = d.box("conv", 280, 175, 170, 70, "Conv3x3 + BN\n+ ReLU", "backend")
pool = d.box("pool", 480, 175, 160, 70, "MaxPool 2x2", "backend")
gap = d.box("gap", 710, 160, 170, 70, "Global avg\npool", "frontend")
head = d.box("head", 930, 160, 180, 70, "Linear -> 10\nsoftmax", "frontend")
d.arrow(img, conv)
d.arrow(conv, pool)
d.arrow(pool, gap)
d.arrow(gap, head)

# ---- panel 2: training loop ---------------------------------------------
d.group("loop", 20, 330, 1120, 240, "One training step", "grey", dashed=False)
d.note("l-sub", 40, 364, "Repeat for every batch; evaluate on the val split after each epoch.")
b = d.box("batch", 50, 420, 160, 70, "Batch\n128 images", "storage")
f = d.box("fwd", 280, 420, 160, 70, "Forward", "backend")
l = d.box("loss", 510, 420, 170, 70, "Cross-entropy\nloss", "external")
bw = d.box("bwd", 750, 420, 160, 70, "Backward", "backend")
opt = d.box("opt", 960, 420, 150, 70, "AdamW\nstep", "monitoring")
d.arrow(b, f)
d.arrow(f, l)
d.arrow(l, bw)
d.arrow(bw, opt)
d.arrow(opt, f, "bottom", "bottom", via=[(1035, 535), (360, 535)], dashed=True, label="updated weights")

d.legend_item("Data", "storage")
d.legend_item("Layer / compute", "backend")
d.legend_item("Head", "frontend")
d.legend_item("Loss", "external")
d.legend(1170, 80)
d.save(OUT / "02_sketch_model_overview.excalidraw")
print("wrote", OUT / "02_sketch_model_overview.excalidraw")
