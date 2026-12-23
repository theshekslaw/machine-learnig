"""Accuracy vs cost trade-off, one panel per dataset. DEMO numbers.

    python3 04_tradeoff.py [out_dir]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # find the repo root from anywhere
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
import mlfig as mf  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/figures/_examples")
panels = {
    "CIFAR-10": {
        "TinyCNN v2": [(0.21, 84.1, "Small", "left"), (0.33, 88.4, "Base", "above"), (0.52, 89.0, "Large", "below")],
        "TinyCNN v1": [(0.40, 79.5, "Small", "below"), (0.61, 82.2, "Base", "above"), (0.88, 85.3, "Large", "above")],
    },
    "CIFAR-100": {
        "TinyCNN v2": [(0.21, 52.0, "Small", "left"), (0.33, 61.7, "Base", "above"), (0.52, 64.9, "Large", "above")],
        "TinyCNN v1": [(0.40, 44.1, "Small", "below"), (0.61, 49.8, "Base", "above"), (0.88, 55.2, "Large", "above")],
    },
}
fig = mf.tradeoff(panels, xlabel="Training time (h)", ylabel="Top-1 accuracy (%)")
mf.save(fig, OUT / "04_tradeoff")
