"""Build gallery.html from results/: the drawings, run stats and SVG sources, grouped by thinking level."""
import base64, html, json, pathlib

HERE = pathlib.Path(__file__).parent
R = HERE / "results"
status = json.loads((R / "render-status.json").read_text())

LEVELS = [
    ("off", "Thinking off", '<code>enable_thinking: false</code>. The model writes the SVG straight away.'),
    ("on", "Thinking on", '<code>enable_thinking: true</code>. The model reasons first, then writes the SVG.'),
    ("deep", "Thinking on, asked to plan", '<code>enable_thinking: true</code> plus a system prompt asking it to list every part, choose coordinates and check that the pelican sits on the bike before drawing.'),
]

def card(name):
    d = json.loads((R / f"{name}.json").read_text())
    s = status[name]
    png = base64.b64encode((R / f"{name}.png").read_bytes()).decode()
    svg = html.escape((R / f"{name}.svg").read_text())
    pill = ('<span class="pill ok">valid SVG</span>' if s["valid_xml"]
            else '<span class="pill bad">invalid XML, repaired to render</span>')
    u = d["usage"]["completion_tokens"]
    think = f'{d["reasoning_chars"]:,} chars reasoning' if d["reasoning_chars"] else "no reasoning"
    return f"""
    <figure class="card">
      <div class="canvas"><img src="data:image/png;base64,{png}" alt="Apertus drawing, run {name}"></div>
      <figcaption>
        <div class="row"><strong>{name}</strong>{pill}</div>
        <div class="stats">{d["seconds"]:.0f} s · {u:,} tokens · {think} · seed {d["seed"]}</div>
        <details><summary>SVG source</summary><pre>{svg}</pre></details>
      </figcaption>
    </figure>"""

sections = []
for key, title, desc in LEVELS:
    names = sorted(p.stem for p in R.glob(f"{key}-*.json"))
    sections.append(f"""
  <section>
    <h2>{title}</h2>
    <p class="lead">{desc}</p>
    <div class="grid">{''.join(card(n) for n in names)}</div>
  </section>""")

page = (HERE / "gallery.template.html").read_text().replace("<!--SECTIONS-->", "".join(sections))
(HERE / "gallery.html").write_text(page)
print("wrote", HERE / "gallery.html", len(page) // 1024, "KB")
