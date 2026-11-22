#!/bin/sh
# Re-apply the local changes to mlx-vlm. Run after every mlx-vlm install or upgrade.
#
#   1. apertus1p5 architecture code, from the downloaded model snapshot
#   2. patches/processing_apertus1p5.py  (image and audio over the server)
#   3. patches/json_tools.py             (tool-call JSON with a missing brace)
#
# Then restarts the launchd service, if it is installed.
set -eu

REPO=$(cd "$(dirname "$0")" && pwd)
VENV=${APERTUS_VENV:-$HOME/apertus/.venv}
MODEL_DIR=$HOME/.cache/huggingface/hub/models--m1rkocasu--Apertus-v1.5-8B-MLX-8bit
LABEL=ch.apertus.mlx-server

PKG=$("$VENV/bin/python" -c "import mlx_vlm, os; print(os.path.dirname(mlx_vlm.__file__))")
VERSION=$("$VENV/bin/python" -c "from importlib.metadata import version; print(version('mlx-vlm'))")
SNAPSHOT=$(ls -d "$MODEL_DIR"/snapshots/* | tail -1)

echo "mlx-vlm $VERSION at $PKG"
if [ "$VERSION" != "0.8.0" ]; then
  echo "warning: patches were written for mlx-vlm 0.8.0; check that they are still needed"
fi

mkdir -p "$PKG/models/apertus1p5"
cp -L "$SNAPSHOT"/apertus1p5/*.py "$PKG/models/apertus1p5/"
echo "1. architecture code copied from $(basename "$SNAPSHOT")"

cp "$REPO/patches/processing_apertus1p5.py" "$PKG/models/apertus1p5/processing_apertus1p5.py"
echo "2. processor patch applied"

cp "$REPO/patches/json_tools.py" "$PKG/tools/parsers/json_tools.py"
echo "3. tool-call parser patch applied"

"$VENV/bin/python" -c "import mlx_vlm.models.apertus1p5 as m; print('import ok:', m.Model.__name__)"

if launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1; then
  launchctl kickstart -k "gui/$(id -u)/$LABEL"
  echo "service $LABEL restarted; the model takes a few seconds to load"
else
  echo "service $LABEL is not installed; restart the server by hand"
fi
