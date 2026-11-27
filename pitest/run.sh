#!/bin/zsh
# Run the Pi tests from docs/03 and docs/07 against each local model, thinking off and on, $RUNS times.
#   ./run.sh [out_dir]        (Apertus on :8080 and Qwen on :8081 must be running)
# Each run is saved as <out>/<model>-<test>-<thinking>-<i>.jsonl (Pi's JSON event stream).
set -u
cd "$(dirname "$0")"
OUT=${1:-results}; RUNS=${RUNS:-3}
mkdir -p "$OUT"
MODELS=(apertus=apertus-local/m1rkocasu/Apertus-v1.5-8B-MLX-8bit
        qwen36=qwen-local/mlx-community/Qwen3.6-35B-A3B-4bit)
TESTS=(read search chat)
typeset -A ASK TOOLS
ASK[read]="Lies die Datei notiz.txt und sag mir, was der Hauptort ist."; TOOLS[read]=read
ASK[chat]="Grüezi! Erkläre mir in zwei Sätzen, was das Matterhorn ist."; TOOLS[chat]=web_search
ASK[search]="Search the web: who developed the Apertus language model, and when was it first released?"; TOOLS[search]=web_search

for m in $MODELS; do
  name=${m%%=*}; id=${m#*=}
  for t in $TESTS; do for th in off on; do for i in $(seq $RUNS); do
    f="$OUT/$name-$t-$th-$i.jsonl"
    level=$([[ $th == on ]] && echo medium || echo off)
    start=$(perl -MTime::HiRes=time -e 'printf "%.2f", time')
    timeout 600 pi -p --no-session --offline --model "$id" --thinking $level --tools ${TOOLS[$t]} \
      --mode json "${ASK[$t]}" > "$f" 2> "$f.err"; rc=$?
    end=$(perl -MTime::HiRes=time -e 'printf "%.2f", time')
    echo "{\"seconds\": $(( end - start )), \"exit\": $rc}" > "$f.meta"
    echo "$f $(( end - start ))s"
  done; done; done
done
