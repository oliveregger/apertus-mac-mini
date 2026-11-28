#!/bin/zsh
# Flexpa LLM FHIR eval (v1 extraction) against the local Apertus (:8080) and Qwen (:8081) servers.
#   ./run.sh            needs the clone in $EVAL (see docs/11-fhir-eval.md) with OPENAI_API_KEY in its .env
# One model and one request at a time. Small cases first, then the 10 large-record cases.
# Server memory is sampled into results/<server>-memory.csv. If system free memory falls below
# $MIN_FREE % the running eval is stopped, so a long prompt cannot push the Mac into heavy swapping.
set -u
cd "$(dirname "$0")"
EVAL=${EVAL:-$HOME/apertus/llm-fhir-eval}
PF=${PF:-$HOME/apertus/promptfoo/node_modules/.bin/promptfoo}
MIN_FREE=${MIN_FREE:-15}
OUT=results; mkdir -p $OUT; RES=$PWD/$OUT
export REQUEST_TIMEOUT_MS=1800000 PROMPTFOO_DISABLE_TELEMETRY=1

for p in 8080 8081; do
  pid=$(lsof -tiTCP:$p -sTCP:LISTEN) || { echo "no server on $p"; exit 1; }
  INTERVAL=5 ../pelican/memwatch.sh $pid $OUT/server-$p-memory.csv &
done

run() {  # config provider-regex name
  echo "== $3 $(date +%T)"
  (cd $EVAL && mise exec node@22 -- $PF eval -c evals/extraction/$1.yaml --no-cache -j 1 \
     --filter-providers "$2" --no-progress-bar -o $RES/$3.json) > $OUT/$3.log 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    free=$(memory_pressure -Q | sed -n 's/.*percentage: \([0-9]*\)%.*/\1/p')
    if (( free < MIN_FREE )); then
      echo "   free memory $free% < $MIN_FREE%: stopping $3"; pkill -f "promptfoo eval -c evals/extraction/$1"; break
    fi
    sleep 5
  done
  wait $pid 2>/dev/null
  grep -E "Successes|Failures|Errors|Pass Rate|Duration" $OUT/$3.log | tr '\n' ' '; echo
}

for model in qwen apertus; do
  for prompt in specialist minimalist; do
    run config-$prompt-local-small $model $model-$prompt-small
  done
done
for model in qwen apertus; do
  for prompt in specialist minimalist; do
    run config-$prompt-local-large $model $model-$prompt-large
  done
done
echo "== done $(date +%T)"
