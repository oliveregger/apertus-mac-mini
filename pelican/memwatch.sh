#!/bin/zsh
# Sample memory of a model server process every $INTERVAL seconds until it exits.
#   memwatch.sh <pid> <out.csv>
# footprint counts MLX's GPU (IOAccelerator) buffers, which plain RSS can under-report.
# Columns: unix time, server footprint bytes, server RSS bytes, system free memory % (memory_pressure).
pid=$1; out=$2; INTERVAL=${INTERVAL:-5}
echo "time,footprint_bytes,rss_bytes,system_free_pct" > "$out"
while kill -0 $pid 2>/dev/null; do
  fp=$(/usr/bin/footprint -p $pid -f bytes 2>/dev/null | sed -n 's/.*Footprint: \([0-9]*\) B.*/\1/p')
  rss=$(( $(ps -o rss= -p $pid 2>/dev/null || echo 0) * 1024 ))
  free=$(memory_pressure -Q 2>/dev/null | sed -n 's/.*free percentage: \([0-9]*\)%.*/\1/p')
  echo "$(date +%s),$fp,$rss,$free" >> "$out"
  sleep $INTERVAL
done
