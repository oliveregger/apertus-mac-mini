"""Summarise promptfoo result files into results/summary.csv and print totals.   python summarize.py
The raw results/*.json and *.log hold Flexpa's test data (no licence stated) and stay out of git;
summary.csv keeps only case name, pass/fail, latency and our models' answers."""
import csv, glob, json, collections
rows, tot = [], collections.Counter()
for f in sorted(glob.glob("results/*-*-*.json")):
    model, prompt, part = f.split("/")[-1][:-5].split("-")
    for r in json.load(open(f))["results"]["results"]:
        tc = r["testCase"]
        rows.append(dict(model=model, prompt=prompt, part=part,
                         case=tc.get("description") or (tc.get("vars") or {}).get("question", ""),
                         check=(tc.get("assert") or [{}])[0].get("type"), passed=r["success"],
                         seconds=round((r.get("latencyMs") or 0) / 1000, 1),
                         answer=((r.get("response") or {}).get("output") or "")[:300]))
        tot[(model, prompt)] += r["success"]; tot[(model, prompt, "n")] += 1
with open("results/summary.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
for m in ("qwen", "apertus"):
    for p in ("specialist", "minimalist"):
        print(f"{m:8} {p:11} {tot[(m, p)]}/{tot[(m, p, 'n')]}")
