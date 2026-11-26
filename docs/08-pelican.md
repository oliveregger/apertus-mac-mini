# 08 Pelican on a bicycle

Status: **done on 2026-11-25**, including a follow-up with temperature 0.2 and Qwen3 8B. Gallery: [pelican/gallery.html](../pelican/gallery.html).

Simon Willison's informal test: `Generate an SVG of a pelican riding a bicycle`. Nine runs against the local server, three per thinking level, temperature 0.8, top_p 0.9, seeds 1001 to 1003.

Apertus has only an on/off thinking switch (`chat_template_kwargs.enable_thinking`), with no effort or budget setting, so the three levels are:

| Level | Setting | Avg time | Avg tokens | Valid SVG |
|---|---|---:|---:|---:|
| off | thinking off | 24 s | 780 | 2 of 3 |
| on | thinking on | 116 s | 3,677 | 1 of 3 |
| deep | thinking on + system prompt asking to plan parts and coordinates first | 163 s | 5,069 | 0 of 3 |

## Findings

- No run drew a recognisable pelican riding a bicycle. Thinking costs 4 to 7 times the tokens and does not improve the picture.
- The SVG follows the reasoning: every coordinate in the final SVG also appears in the plan. The plan itself is spatially wrong. In `deep-1` the head goes "above" the body at a larger y, which in SVG is lower, and the handlebars end up below the wheel hubs.
- More thinking gave more invalid XML. The recurring error is `<line x= y= x= y=>` instead of `x1 y1 x2 y2`; runs also leave quotes unclosed and omit fill and stroke colours. `render.py` repairs the XML the way a browser would (first attribute wins) so it can be rendered.
- Speed was 31 to 33 tokens/s at every level.
- A custom system prompt replaces the built-in "You are Apertus 1.5 Omni…" prompt instead of being added to it.

## Follow-up: lower temperature and Qwen3 8B

To separate the causes, the same nine prompts were run twice more (2026-11-25):

- **Apertus at temperature 0.2**, to test whether sampling noise causes the bad syntax.
- **Qwen3 8B** (`mlx-community/Qwen3-8B-8bit`, same size and quantization) via `mlx_lm.server` on port 8081, at Qwen's recommended temperature 0.6 and top_p 0.95, to test whether the problem is Apertus or 8B models in general.

| Experiment | Level | Avg time | Avg tokens | SVG produced | Valid SVG |
|---|---|---:|---:|---:|---:|
| Apertus, t=0.8 | off | 24 s | 780 | 3 of 3 | 2 of 3 |
| Apertus, t=0.8 | on | 116 s | 3,677 | 3 of 3 | 1 of 3 |
| Apertus, t=0.8 | deep | 163 s | 5,069 | 3 of 3 | 0 of 3 |
| Apertus, t=0.2 | off | 17 s | 570 | 1 of 3 | 0 of 3 |
| Apertus, t=0.2 | on | 175 s | 5,423 | 2 of 3 | 0 of 3 |
| Apertus, t=0.2 | deep | 219 s | 6,803 | 1 of 3 | 0 of 3 |
| Qwen3 8B, t=0.6 | off | 27 s | 859 | 3 of 3 | 3 of 3 |
| Qwen3 8B, t=0.6 | on | 57 s | 1,807 | 3 of 3 | 3 of 3 |
| Qwen3 8B, t=0.6 | deep | 91 s | 2,807 | 3 of 3 | 3 of 3 |

- **Lower temperature made Apertus worse.** Two answers without thinking said SVG cannot be created in a text interface and gave drawing instructions instead. Three thinking runs looped (for example, one `<rect>` row after another) until the 8,192-token limit. None of the four SVGs produced was valid. Sampling noise is not the cause.
- **Qwen3 8B is clearly better at the same size and speed.** All 9 answers are valid, coloured SVG, and several put a bird-like figure on the bike. It still does not draw a convincing pelican. It thinks for about half as many tokens as Apertus.
- **Conclusion:** the main gap is Apertus itself, mainly SVG and code knowledge, not the 8B size, the quantization or the sampling settings. Spatial layout is hard for both 8B models.

## Fixed seed in mlx-vlm

mlx-vlm 0.8.0 derives the sampling key from a fixed default seed (`DEFAULT_SEED` in `mlx_vlm/server/generation.py`). Identical requests therefore return byte-identical answers even at temperature 0.8. This also applies to Pi. Pass `"seed"` in the request to get different samples.

## Rerun

```sh
cd pelican
~/apertus/.venv/bin/python run.py                                   # Apertus t=0.8 -> results/
~/apertus/.venv/bin/python run.py --temp 0.2 --out results-apertus-t02
~/apertus/.venv/bin/mlx_lm.server --model mlx-community/Qwen3-8B-8bit --port 8081 &
~/apertus/.venv/bin/python run.py --temp 0.6 --top-p 0.95 --out results-qwen3 \
  --url http://127.0.0.1:8081/v1/chat/completions --model mlx-community/Qwen3-8B-8bit
~/apertus/.venv/bin/python render.py <dir>   # PNGs via rsvg-convert, records XML validity
python3 gallery.py                           # builds gallery.html from all three folders
```

The Qwen3 weights (8.1 GB) are in the Hugging Face cache and are kept so the comparison server starts without a new download.
