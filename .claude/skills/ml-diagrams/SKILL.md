---
name: ml-diagrams
description: Make publication-quality figures for ML work in this repo - model architecture diagrams (research-paper style or hand-drawn Excalidraw style), benchmark comparison bar grids, accuracy-vs-cost trade-off plots, training curves and confusion matrices - as PNG/SVG/PDF from a re-runnable Python script. Use whenever we train, test or compare a model, write a report or notes, or the user asks for a diagram, chart, graph, plot or "a figure like this".
---

# ml-diagrams

Every model we build, train or evaluate in this repo gets figures that look like
they came out of a paper or a lab blog post. Four looks, one tool each:

| Need | Look | Tool | Example |
|---|---|---|---|
| Model architecture, precise | Research paper (DeepSeek-V3 / Transformer figure): cream blocks, (+) residuals, token vectors as circle rows, dashed blue zoom regions, LaTeX labels | `lib/paper.py` (matplotlib) | `examples/01_paper_moe_block.py` |
| Model / pipeline overview, friendly | Hand-drawn Excalidraw (Qwen blog): panels with a title + one-line explanation, pastel boxes, editable on excalidraw.com | `lib/excal.py` + `scripts/render_excalidraw.sh` | `examples/02_sketch_model_overview.py` |
| Compare models across benchmarks | Small multiples: one bar panel per benchmark, ours = strong blue, baselines lighter / grey, bold value on ours | `mlfig.bench_grid` | `examples/03_benchmark_grid.py` |
| Score vs cost (time, params, FLOPs, effort levels) | Line + marker per model version, labelled points (Low/High/Max), legend lower-right | `mlfig.tradeoff` | `examples/04_tradeoff.py` |
| Training run report | Loss/metric curves (EMA over faint raw), best point starred; confusion matrix | `mlfig.training_curves`, `mlfig.confusion_matrix` | `examples/05_training_report.py` |

Pick the paper look for anything going into a report or write-up about *how the
model works*; the Excalidraw look for learning notes and "big picture" overviews.
Often do both: one overview sketch, then a paper figure zooming into the new part.

## Workflow

1. **Get the facts.** Read the model code (layer sizes, number of blocks, heads,
   experts) and the result files (metrics JSON/CSV, eval logs). Every box and
   every number must come from code or a result file, never from memory.
   Note the source (file:line or result path) in the build script's docstring.
2. **Decide the set** in one line each: what question does each figure answer?
   Title states the point ("v2 is 2x faster at equal accuracy"), not just the topic.
3. **Write one build script per figure** in `reports/figures/<topic>/NN_name.py`
   (copy the closest example). The script loads numbers from the result files,
   so re-running it after a new experiment updates the figure.
4. **Render.**
   - matplotlib figures: `python3 reports/figures/<topic>/NN_name.py reports/figures/<topic>`
     writes `.png` (200 dpi), `.svg`, `.pdf`.
   - Excalidraw: run the script, then
     `.claude/skills/ml-diagrams/scripts/render_excalidraw.sh reports/figures/<topic>/NN_name.excalidraw`
     (headless Chrome + CDN; needs network). `SCALE=3` for sharper PNGs.
5. **Look at every PNG with the Read tool** and fix what you see before handing it over:
   text overlapping arrows or titles, arrows passing through boxes, labels
   colliding with markers, clipped legends, misleading axes. Re-render until clean.
6. **Deliver**: list the files, embed the PNG in the report/notes (`![](figures/...png)`),
   say which numbers are real and from where.

## Rules

- **No invented numbers.** Demo data is allowed only in `examples/`, and its title
  says "(demo)". Missing results are `None` (bar shows "n/a"), not guesses.
- **Colour means something and stays fixed:** first series = the model the figure
  is about (strong blue `#3B4BE0`); baselines in order lighter blue, pale blue,
  grey. Use the same model order in every figure of a report.
- Mark direction when it isn't obvious: `lower_is_better={...}` adds a down-arrow.
- Bar charts start at 0. Trade-off/curve axes may zoom; say so if it exaggerates.
- Architecture figures: flow bottom -> top (paper convention), residuals as
  (+) nodes with right-angle skip lines, repeated blocks in a dashed region
  titled `... $\times L$`, sub-modules expanded with `zoom()`.

## `lib/paper.py` (architecture, paper style)

Every build script starts with this import block (the examples already have it):

```python
import sys
from pathlib import Path
ROOT = Path(__file__).resolve()
while not (ROOT / ".claude" / "skills" / "ml-diagrams").is_dir():  # works from any folder/cwd
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / ".claude/skills/ml-diagrams/lib"))
```

```python
from paper import Paper
d = Paper(1400, 800)                       # canvas units, origin top-left, y DOWN
d.region("blk", 40, 120, 470, 600, r"Transformer Block $\times L$")   # dashed blue box + bold title
n = d.block("norm", 180, 580, 300, 80, "RMSNorm")          # kinds: block (cream), routed (blue),
a = d.block("attn", 180, 460, 300, 80, "Attention")        #   shared (green), plain, accent (pink), grey
r = d.add_node("res", 330, 415)                            # (+); d.mul_node(...) for (x) gating
d.arrow(n, a); d.arrow(a, r)                               # default bottom->top; sides via src_side/dst_side
d.arrow((330, 690), r, dst_side="left", via=[(80, 690), (80, 415)])  # residual skip, right angles
v = d.vector("h", 775, 440, left=4, right=4, label=r"Input Hidden $\mathbf{u}_t$")  # circle-row token vector
#   hatched=(0, 1) / all_hatched=True for cached values, stack=3 for multi-head
d.arrow(v, a, curve=-0.25)                                 # curved fan-out
d.mini_bars(985, 366, [.3, .8, .5], label="Top-$K_r$")     # router-score glyph
ffn = d.block("ffn", 180, 190, 300, 80, "Feed-Forward Network")
moe = d.region("moe", 540, 70, 820, 430, "Mixture-of-Experts FFN")
d.zoom(ffn, moe)                                           # dashed zoom lines block -> region (full demo: example 01)
d.legend(1150, 90, [("routed", "Routed Expert"), ("shared", "Shared Expert")])
d.save("reports/figures/arch/01_block")                    # raises if a label overflows its block
```
Layout habits: blocks 80 tall, 300 wide for one-line labels at 15 pt; keep the
upward output arrow clear of the region title (title text is ~9 units/char at 17 pt);
route dashed gate lines through the gaps between boxes.

## `lib/mlfig.py` (charts)

```python
import mlfig as mf
fig = mf.bench_grid({"MMLU": {"ours": 61.2, "base": 55.0}, ...}, models=[...], title="...",
                    ncols=4, lower_is_better={"Latency (ms)"})
fig = mf.tradeoff({"CIFAR-10": {"v2": [(0.21, 84.1, "Small", "left"), ...], "v1": [...]}},
                  xlabel="Training time (h)", ylabel="Top-1 accuracy (%)")
fig = mf.training_curves({"train": {"loss": (steps, vals)}, "val": {...}}, smooth=0.9,
                         best={"val acc": "max"}, logy={"loss"})
fig = mf.confusion_matrix(cm, labels, normalize=True, title="...")
mf.save(fig, "reports/figures/run1/bench")   # -> .png .svg .pdf
```
Point label positions in `tradeoff` are `"above" | "below" | "left" | "right"`;
choose them so labels don't sit on the line (check the PNG).

## `lib/excal.py` (Excalidraw sketch)

`Diagram(title)`, `group(id, x, y, w, h, label, color, dashed=False)` for panels
(`grey` panel + `purple` for an "x N" repeat), `note(...)` for the one-line
explanation under a panel title, `box(id, x, y, w, h, "label\nsub", kind)` with kinds
`frontend` (blue), `backend` (purple), `storage` (yellow), `external` (red),
`monitoring` (green), `user` (light blue), `security` (orange), `neutral`,
`arrow(a, b, "right", "left", via=[...], dashed=True, label=...)`,
`legend_item(...)` + `legend(x, y)`, `save(path.excalidraw)`.
Labels that don't fit raise an error: widen the box or add `\n`. ~8.5 px per char at 16 px.
The `.excalidraw` file opens at https://excalidraw.com (File > Open) for hand edits.

## References

`references/` holds the target look for each style. **Read the matching image
before drawing** and match its proportions, colours and typography:

- `paper-architecture.png`: DeepSeek-V3 Transformer block + MoE + MLA (paper look)
- `excalidraw-sketch.png`: Qwen blog "what's new" panels (Excalidraw look)
- `benchmark-grid.png`: 2x4 small-multiples benchmark bars
- `tradeoff-plot.png`: Pass@1 vs wall-clock, two versions, Low/High/Max points

## Output location

`reports/figures/<topic>/` in this repo: the build script, its `.png/.svg/.pdf`
(or `.excalidraw/.png/.svg`) side by side. Examples default to
`reports/figures/_examples/` when run without an argument.
