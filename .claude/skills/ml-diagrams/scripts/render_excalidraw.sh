#!/usr/bin/env bash
# Render .excalidraw files to PNG (and SVG) with headless Chrome + @excalidraw/utils.
#   render.sh diagram1.excalidraw [diagram2.excalidraw ...]
# Writes <name>.png and <name>.svg beside each input. Needs network (esm.sh CDN)
# and Google Chrome. No Playwright needed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$CHROME" ] || { echo "Chrome not found at $CHROME (set CHROME=...)" >&2; exit 1; }
SCALE="${SCALE:-2}"

for IN in "$@"; do
  IN_ABS="$(cd "$(dirname "$IN")" && pwd)/$(basename "$IN")"
  DIR="$(dirname "$IN_ABS")"; BASE="$(basename "$IN_ABS" .excalidraw)"
  WORK="$(mktemp -d)"
  cp "$HERE/render.html" "$WORK/index.html"
  cp "$IN_ABS" "$WORK/diagram.json"
  PORT=$(( 20000 + RANDOM % 20000 ))
  ( cd "$WORK" && python3 -m http.server "$PORT" >/dev/null 2>&1 ) &
  SRV=$!
  trap 'kill $SRV 2>/dev/null || true' EXIT
  sleep 0.6
  # Canvas size from the diagram bounds (+ padding), so the screenshot fits.
  read -r W H < <(python3 - "$IN_ABS" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
xs=[];ys=[];xe=[];ye=[]
for e in d["elements"]:
    xs.append(e["x"]); ys.append(e["y"])
    if e["type"] in ("arrow","line"):
        xe.append(e["x"]+max(p[0] for p in e["points"])); ye.append(e["y"]+max(p[1] for p in e["points"]))
    else:
        xe.append(e["x"]+e["width"]); ye.append(e["y"]+e["height"])
print(int(max(xe)-min(xs)+70), int(max(ye)-min(ys)+70))
PY
)
  URL="http://127.0.0.1:$PORT/index.html?scale=$SCALE"
  # 1) SVG: dump the DOM after scripts finish, then pull out the <svg>.
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=30000 \
    --dump-dom "$URL" 2>/dev/null > "$WORK/dom.html"
  python3 - "$WORK/dom.html" "$DIR/$BASE.svg" <<'PY'
import re,sys
html=open(sys.argv[1]).read()
err=re.search(r'<pre id="err">(RENDER_ERROR[^<]*)',html)
if err: sys.exit(err.group(1))
m=re.search(r'<div id="out">(<svg[\s\S]*?</svg>)</div>',html)
if not m: sys.exit("render failed: no diagram <svg> in DOM (CDN unreachable or timed out?)")
open(sys.argv[2],"w").write(m.group(1))
PY
  # 2) PNG: screenshot at device scale for crisp text.
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=30000 \
    --window-size="$((W*SCALE)),$((H*SCALE))" \
    --screenshot="$DIR/$BASE.png" "$URL" 2>/dev/null
  kill $SRV 2>/dev/null || true; trap - EXIT
  rm -rf "$WORK"
  echo "rendered $DIR/$BASE.png ($W x $H @${SCALE}x) and $BASE.svg"
done
