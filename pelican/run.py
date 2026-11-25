"""Simon Willison's pelican benchmark against the local Apertus server, at several thinking levels."""
import json, re, sys, time, urllib.request, pathlib

URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "m1rkocasu/Apertus-v1.5-8B-MLX-8bit"
PROMPT = "Generate an SVG of a pelican riding a bicycle"
DEEP = ("Before writing any SVG, think carefully: list every part of the pelican and the bicycle, "
        "choose coordinates for each, and check that the pelican actually sits on the bike with its feet "
        "on the pedals and wings on the handlebars. Then output the SVG.")
LEVELS = {
    "off":  dict(thinking=False, system=None),
    "on":   dict(thinking=True,  system=None),
    "deep": dict(thinking=True,  system=DEEP),
}
OUT = pathlib.Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)
runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3

for level, cfg in LEVELS.items():
    for i in range(1, runs + 1):
        msgs = ([{"role": "system", "content": cfg["system"]}] if cfg["system"] else []) + \
               [{"role": "user", "content": PROMPT}]
        body = {"model": MODEL, "messages": msgs, "max_tokens": 8192,
                "temperature": 0.8, "top_p": 0.9, "seed": 1000 + i,
                "chat_template_kwargs": {"enable_thinking": cfg["thinking"]}}
        req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
        t = time.time()
        r = json.load(urllib.request.urlopen(req, timeout=1800))
        secs = time.time() - t
        m = r["choices"][0]["message"]
        content, reasoning = m.get("content") or "", m.get("reasoning") or ""
        svgs = re.findall(r"<svg\s[^>]*?(?:xmlns|width|viewBox)[^>]*>.*?</svg>", content, re.S)
        svg = svgs[-1] if svgs else None
        name = f"{level}-{i}"
        if svg:
            (OUT / f"{name}.svg").write_text(svg)
        meta = {"level": level, "run": i, "seconds": round(secs, 1), "usage": r.get("usage"),
                "seed": 1000 + i, "finish_reason": r["choices"][0].get("finish_reason"),
                "svg_found": bool(svg), "reasoning_chars": len(reasoning), "content": content,
                "reasoning": reasoning}
        (OUT / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(f"{name}: {secs:.0f}s usage={r.get('usage')} svg={bool(svg)} reasoning={len(reasoning)} chars", flush=True)
