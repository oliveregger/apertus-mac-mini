"""Build gallery.html from the result folders: summary table, then the drawings per experiment and thinking level."""
import base64, html, json, pathlib

HERE = pathlib.Path(__file__).parent
EXPERIMENTS = [
    ("results", "apertus", "Apertus 1.5 8B, temperature 0.8",
     "The baseline: the sampling values Pi uses with this model."),
    ("results-apertus-t02", "apertus-t02", "Apertus 1.5 8B, temperature 0.2",
     "Same prompts and seeds with much less sampling noise."),
    ("results-qwen3", "qwen3", "Qwen3 8B, temperature 0.6",
     "A code-heavy model of the same size and quantization (mlx-community/Qwen3-8B-8bit) via mlx-lm, "
     "at Qwen's recommended thinking settings: temperature 0.6, top_p 0.95."),
    ("results-qwen36-35b-a3b", "qwen36", "Qwen3.6 35B-A3B, 4-bit",
     "A mixture-of-experts model with 3B active parameters per token (mlx-community/Qwen3.6-35B-A3B-4bit), "
     "about 80 tokens/s on this machine. Thinking runs use temperature 0.6, top_p 0.95, top_k 20; "
     "non-thinking runs 0.7, 0.8, top_k 20, presence_penalty 1.5. Limit 16,384 tokens."),
    ("results-qwen38-27b", "qwen38", "Qwen3.8 27B, 8-bit",
     "The newest dense Qwen model that fits (mlx-community/Qwen3.8-27B-8bit), about 9.5 tokens/s. "
     "Its chat template has a reasoning_effort setting, so the levels here are off, low, medium and xhigh "
     "(the default). Same sampling as Qwen3.6. Limit 16,384 tokens."),
]
LEVELS = [
    ("off", "Thinking off"),
    ("on", "Thinking on"),
    ("deep", "Thinking on, asked to plan"),
    ("low", "Reasoning effort low"),
    ("medium", "Reasoning effort medium"),
    ("xhigh", "Reasoning effort xhigh"),
]

def load(d, name):
    R = HERE / d
    meta = json.loads((R / f"{name}.json").read_text())
    st = json.loads((R / "render-status.json").read_text()).get(name, {"valid_xml": False, "rendered": False})
    return R, meta, st

def card(d, name):
    R, m, s = load(d, name)
    if (R / f"{name}.png").exists() and s["rendered"]:
        png = base64.b64encode((R / f"{name}.png").read_bytes()).decode()
        img = f'<img src="data:image/png;base64,{png}" alt="Drawing, run {name}">'
    else:
        img = ('<div class="empty">Hit the token limit before writing an SVG</div>' if m.get("finish_reason") == "length"
               else '<div class="empty">No SVG in the answer</div>')
    svg = html.escape((R / f"{name}.svg").read_text()) if (R / f"{name}.svg").exists() else ""
    pill = ('<span class="pill ok">valid SVG</span>' if s["valid_xml"]
            else '<span class="pill bad">invalid XML, repaired to render</span>' if s["rendered"]
            else '<span class="pill bad">no usable SVG</span>')
    u = m["usage"]["completion_tokens"]
    think = f'{m["reasoning_chars"]:,} chars reasoning' if m["reasoning_chars"] else "no reasoning"
    src = f'<details><summary>SVG source</summary><pre>{svg}</pre></details>' if svg else ""
    return f"""
      <figure class="card">
        <div class="canvas">{img}</div>
        <figcaption>
          <div class="row"><strong>{name}</strong>{pill}</div>
          <div class="stats">{m["seconds"]:.0f} s · {u:,} tokens · {think}</div>
          {src}
        </figcaption>
      </figure>"""

rows, sections = [], []
for d, anchor, title, desc in EXPERIMENTS:
    if not (HERE / d / "render-status.json").exists():
        continue
    levels_html = []
    for key, ltitle in LEVELS:
        names = sorted(p.stem for p in (HERE / d).glob(f"{key}-*.json"))
        if not names:
            continue
        metas = [load(d, n) for n in names]
        secs = sum(m["seconds"] for _, m, _ in metas) / len(metas)
        toks = sum(m["usage"]["completion_tokens"] for _, m, _ in metas) / len(metas)
        valid = sum(s["valid_xml"] for _, _, s in metas)
        rows.append(f'<tr><td>{title}</td><td>{ltitle}</td><td class="num">{secs:.0f} s</td>'
                    f'<td class="num">{toks:,.0f}</td><td class="num">{valid} of {len(metas)}</td></tr>')
        levels_html.append(f'<h3>{ltitle}</h3><div class="grid">{"".join(card(d, n) for n in names)}</div>')
    sections.append(f"""
  <section id="{anchor}">
    <h2>{title}</h2>
    <p class="lead">{desc}</p>
    {"".join(levels_html)}
  </section>""")

table = ('<div class="tablewrap"><table><thead><tr><th>Experiment</th><th>Level</th><th class="num">Avg time</th>'
         '<th class="num">Avg tokens</th><th class="num">Valid SVG</th></tr></thead><tbody>'
         + "".join(rows) + "</tbody></table></div>")
page = (HERE / "gallery.template.html").read_text().replace("<!--TABLE-->", table).replace("<!--SECTIONS-->", "".join(sections))
(HERE / "gallery.html").write_text(page)
print("wrote", HERE / "gallery.html", len(page) // 1024, "KB")
