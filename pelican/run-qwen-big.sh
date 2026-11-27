#!/bin/zsh
# Pelican test on the two larger Qwen models, one at a time on $PORT (default 8081).
# Each model's server is stopped before the next one loads, so they never share memory.
# Server memory is sampled into <out>-memory.csv (see memwatch.sh).
set -u
cd "$(dirname "$0")"
PY=~/apertus/.venv/bin/python
SERVER=~/apertus/.venv/bin/mlx_lm.server
PORT=${PORT:-8081}
URL=http://127.0.0.1:$PORT/v1/chat/completions
LOG=${LOG_DIR:-/tmp}/qwen-big-server.log

if lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null; then
  echo "port $PORT is already in use; set PORT to a free one"; exit 1
fi

run_model() {  # model out levels
  echo "== starting $1"
  $SERVER --model "$1" --port $PORT --host 127.0.0.1 > "$LOG" 2>&1 &
  local pid=$!
  ./memwatch.sh $pid "$2-memory.csv" &   # samples until the server exits
  until grep -q "Starting httpd" "$LOG"; do
    kill -0 $pid 2>/dev/null || { echo "server for $1 exited:"; tail -5 "$LOG"; return 1; }
    sleep 2
  done
  $PY run.py --profile qwen --max-tokens 16384 --out "$2" --levels "$3" --url $URL --model "$1"
  echo "== exit $? for $1"
  kill $pid; wait $pid 2>/dev/null
  $PY render.py "$2" | grep -c "rendered': True" | sed "s/^/rendered: /"
}

run_model mlx-community/Qwen3.6-35B-A3B-4bit results-qwen36-35b-a3b off,on,deep
run_model mlx-community/Qwen3.8-27B-8bit     results-qwen38-27b     off,low,medium,xhigh
echo "== all done"
