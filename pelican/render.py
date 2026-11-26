"""Render results/*.svg to PNG. Invalid XML (e.g. repeated attributes) is repaired the way an HTML
parser would (first attribute wins) so the picture matches what a browser shows inline."""
import pathlib, re, subprocess, json, xml.dom.minidom as md
import sys
R = pathlib.Path(__file__).parent / (sys.argv[1] if len(sys.argv) > 1 else "results")
def dedupe(tag):
    seen, out = set(), []
    for m in re.finditer(r'\s+([\w:-]+)\s*=\s*("[^"]*"|\'[^\']*\')', tag.group(2)):
        if m.group(1) not in seen: seen.add(m.group(1)); out.append(m.group(0))
    return f"<{tag.group(1)}{''.join(out)}{tag.group(3)}>"
status = {}
for svg in sorted(R.glob("*.svg")):
    src = svg.read_text()
    try: md.parseString(src); valid = True
    except Exception: valid = False
    fixed = src
    if not valid:
        # an attribute value missing its closing quote, e.g. r="5/>
        fixed = re.sub(r'="([^"<>\s]*?)\s*(/?>)', r'="\1"\2', fixed)
    if "xmlns=" not in fixed.split(">", 1)[0]:
        fixed = fixed.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    fixed = fixed if valid else re.sub(r"<(\w[\w:-]*)((?:\s+[\w:-]+\s*=\s*(?:\"[^\"]*\"|'[^']*'))*)\s*(/?)>", dedupe, fixed)
    p = subprocess.run(["rsvg-convert", "-w", "600", "-b", "white", "-o", str(svg.with_suffix(".png"))],
                       input=fixed.encode(), capture_output=True)
    status[svg.stem] = {"valid_xml": valid, "rendered": p.returncode == 0, "error": p.stderr.decode().strip()}
    print(svg.stem, status[svg.stem])
(R / "render-status.json").write_text(json.dumps(status, indent=2))
