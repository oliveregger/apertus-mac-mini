#!/bin/bash
# Drive Pi (with Qwen3.6) in a herdr pane through the tutorial prompts and sample the pane as ANSI frames.
# usage: capture-qwen.sh <pane_id> <agent_name> <frames_dir>
PANE=$1; AGENT=$2; OUT=$3
nap() { perl -e "select(undef,undef,undef,$1)"; }
typed() { local w; for w in $1; do herdr pane send-text "$PANE" "$w " >/dev/null; nap 0.13; done; }
ask() {
  typed "$1"; nap 1
  herdr pane send-keys "$PANE" Enter >/dev/null; nap 1.5
  herdr agent wait "$AGENT" --until idle --until done --timeout 300000 >/dev/null; nap 4
}
( i=0; while [ ! -e "$OUT/.stop" ]; do
    printf -v n '%04d' $i
    herdr pane read "$PANE" --source visible --format ansi > "$OUT/f_$n.ansi" 2>/dev/null
    i=$((i+1)); nap 0.25
  done ) &
SAMPLER=$!
nap 2
ask "Lies die Datei notiz.txt und sag mir, was der Hauptort ist."
ask "Write a Python script wordcount.py that prints the 5 most common words in notiz.txt with their counts. Run it and show me the output."
ask "Change wordcount.py so it ignores German stop words like die, der, und, ist, hat. Run it again."
touch "$OUT/.stop"; wait $SAMPLER
ls "$OUT" | wc -l
