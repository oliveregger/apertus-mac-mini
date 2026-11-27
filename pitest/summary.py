"""Summarise Pi runs: time, tool calls, calls leaked as text, final answer.   python summary.py [results]"""
import json, pathlib, re, sys
from collections import defaultdict

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "results")
LEAK = re.compile(r"<tool_call>|<\|tools_prefix\|>|\"arguments\"\s*:")
rows = []
for f in sorted(R.glob("*.jsonl")):
    model, test, th, i = f.stem.split("-")
    msgs = []
    for line in f.read_text().splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get("type") == "agent_end": msgs = e["messages"]
    asst = [m for m in msgs if m.get("role") == "assistant"]
    calls = [c for m in asst for c in m["content"] if c.get("type") == "toolCall"]
    texts = [c["text"] for m in asst for c in m["content"] if c.get("type") == "text"]
    final = texts[-1].strip() if texts and not (asst and asst[-1]["content"] and asst[-1]["content"][-1].get("type") == "toolCall") else ""
    rows.append(dict(model=model, test=test, thinking=th, run=i,
                     seconds=json.loads(f.with_suffix(".jsonl.meta").read_text())["seconds"],
                     calls=[(c["name"], c["arguments"]) for c in calls],
                     leaked=any(LEAK.search(t) for t in texts),
                     out_tokens=sum(m["usage"]["output"] for m in asst),
                     error=next((m.get("errorMessage") for m in asst if m.get("stopReason") == "error"), None),
                     final=final))

for r in rows:
    calls = "; ".join(f'{n}({json.dumps(a, ensure_ascii=False)})' for n, a in r["calls"]) or "-"
    print(f'{r["model"]:8} {r["test"]:6} {r["thinking"]:3} #{r["run"]}  {r["seconds"]:5.1f}s  {r["out_tokens"]:5} tok'
          f'  leaked={r["leaked"]!s:5}  calls: {calls[:110]}')
    print(f'      -> {(r["error"] or r["final"]).replace(chr(10), " ")[:200]}')
json.dump(rows, open(R / "summary.json", "w"), ensure_ascii=False, indent=1)
