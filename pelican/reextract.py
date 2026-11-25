"""Re-extract the SVG from each saved response (same rule as run.py)."""
import json, re, pathlib
R = pathlib.Path(__file__).parent / "results"
for j in sorted(R.glob("*.json")):
    if j.name == "render-status.json": continue
    c = json.loads(j.read_text())["content"]
    svgs = re.findall(r"<svg\s[^>]*?(?:xmlns|width|viewBox)[^>]*>.*?</svg>", c, re.S)
    if svgs: j.with_suffix(".svg").write_text(svgs[-1])
    print(j.stem, len(svgs))
