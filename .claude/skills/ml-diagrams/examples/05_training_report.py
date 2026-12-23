"""Training curves + confusion matrix: the two figures every training run report needs.
DEMO data generated here; in real use, read your run's metrics log (CSV/JSON).

    python3 05_training_report.py [out_dir]
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # find the repo root from anywhere
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
import mlfig as mf  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/figures/_examples")
rng = np.random.default_rng(0)
steps = np.arange(0, 5000, 25)
train_loss = 2.3 * np.exp(-steps / 1200) + 0.25 + rng.normal(0, 0.06, steps.size)
val_steps = np.arange(0, 5000, 500)
val_loss = 2.3 * np.exp(-val_steps / 1300) + 0.42 + 0.00004 * val_steps
val_acc = 88 * (1 - np.exp(-val_steps / 1100)) + 10
runs = {
    "train": {"loss": (steps, train_loss)},
    "val": {"loss": (val_steps, val_loss), "accuracy (%)": (val_steps, val_acc)},
}
fig = mf.training_curves(runs, smooth=0.9, best={"accuracy (%)": "max"})
mf.save(fig, OUT / "05_training_curves")

labels = ["plane", "car", "bird", "cat", "deer"]
cm = np.diag([90, 94, 80, 71, 85]) + rng.integers(0, 8, (5, 5)) * (1 - np.eye(5, dtype=int))
fig = mf.confusion_matrix(cm, labels, title="Validation confusion matrix (demo)")
mf.save(fig, OUT / "05_confusion_matrix")
