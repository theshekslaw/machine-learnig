"""Benchmark comparison grid (small multiples). DEMO numbers; in real use, load
them from your eval result files (e.g. reports/results/*.json).

    python3 03_benchmark_grid.py [out_dir]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # find the repo root from anywhere
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
import mlfig as mf  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/figures/_examples")
models = ["TinyCNN (ours)", "ResNet-18", "MobileNetV2", "Logistic reg."]
results = {
    "CIFAR-10 acc (%)": dict(zip(models, [88.4, 93.1, 90.2, 39.8])),
    "CIFAR-100 acc (%)": dict(zip(models, [61.7, 75.6, 68.1, 16.2])),
    "Params (M)": dict(zip(models, [0.9, 11.2, 3.5, 0.03])),
    "Latency (ms)": dict(zip(models, [1.8, 6.4, 3.9, None])),
}
fig = mf.bench_grid(results, models=models, title="Image classifiers on CIFAR (demo data)",
                    lower_is_better={"Params (M)", "Latency (ms)"})
mf.save(fig, OUT / "03_benchmark_grid")
