"""Simon Willison's pelican benchmark against a local OpenAI-compatible server, at several thinking levels.

    run.py [--runs 3] [--temp 0.8] [--out results] [--url ...] [--model ...]
"""
import argparse, json, re, time, urllib.request, pathlib

PROMPT = "Generate an SVG of a pelican riding a bicycle"
DEEP = ("Before writing any SVG, think carefully: list every part of the pelican and the bicycle, "
        "choose coordinates for each, and check that the pelican actually sits on the bike with its feet "
        "on the pedals and wings on the handlebars. Then output the SVG.")
LEVELS = {
    "off":  dict(thinking=False, system=None),
    "on":   dict(thinking=True,  system=None),
    "deep": dict(thinking=True,  system=DEEP),
}

ap = argparse.ArgumentParser()
ap.add_argument("--runs", type=int, default=3)
ap.add_argument("--temp", type=float, default=0.8)
ap.add_argument("--top-p", type=float, default=0.9)
ap.add_argument("--out", default="results")
ap.add_argument("--url", default="http://127.0.0.1:8080/v1/chat/completions")
ap.add_argument("--model", default="m1rkocasu/Apertus-v1.5-8B-MLX-8bit")
a = ap.parse_args()

OUT = pathlib.Path(__file__).parent / a.out
OUT.mkdir(exist_ok=True)

for level, cfg in LEVELS.items():
    for i in range(1, a.runs + 1):
        msgs = ([{"role": "system", "content": cfg["system"]}] if cfg["system"] else []) + \
               [{"role": "user", "content": PROMPT}]
        body = {"model": a.model, "messages": msgs, "max_tokens": 8192,
                "temperature": a.temp, "top_p": a.top_p, "seed": 1000 + i,
                "chat_template_kwargs": {"enable_thinking": cfg["thinking"]}}
        req = urllib.request.Request(a.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        t = time.time()
        r = json.load(urllib.request.urlopen(req, timeout=1800))
        secs = time.time() - t
        m = r["choices"][0]["message"]
        content = m.get("content") or ""
        reasoning = m.get("reasoning") or m.get("reasoning_content") or ""
        # servers that leave <think>...</think> inline in the content
        if "</think>" in content:
            think, content = content.split("</think>", 1)
            reasoning = reasoning or think.replace("<think>", "").strip()
        svgs = re.findall(r"<svg\s[^>]*?(?:xmlns|width|viewBox)[^>]*>.*?</svg>", content, re.S)
        svg = svgs[-1] if svgs else None
        name = f"{level}-{i}"
        if svg:
            (OUT / f"{name}.svg").write_text(svg)
        meta = {"level": level, "run": i, "model": a.model, "temperature": a.temp, "top_p": a.top_p,
                "seconds": round(secs, 1), "usage": r.get("usage"),
                "seed": 1000 + i, "finish_reason": r["choices"][0].get("finish_reason"),
                "svg_found": bool(svg), "reasoning_chars": len(reasoning), "content": content,
                "reasoning": reasoning}
        (OUT / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(f"{a.out}/{name}: {secs:.0f}s tokens={(r.get('usage') or {}).get('completion_tokens')} "
              f"svg={bool(svg)} reasoning={len(reasoning)} chars", flush=True)
