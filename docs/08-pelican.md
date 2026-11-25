# 08 Pelican on a bicycle

Status: **done on 2026-11-25**. Gallery: [pelican/gallery.html](../pelican/gallery.html).

Simon Willison's informal test: `Generate an SVG of a pelican riding a bicycle`. Nine runs against the local server, three per thinking level, temperature 0.8, top_p 0.9, seeds 1001 to 1003.

Apertus has only an on/off thinking switch (`chat_template_kwargs.enable_thinking`), with no effort or budget setting, so the three levels are:

| Level | Setting | Avg time | Avg tokens | Valid SVG |
|---|---|---:|---:|---:|
| off | thinking off | 24 s | 780 | 2 of 3 |
| on | thinking on | 116 s | 3,677 | 1 of 3 |
| deep | thinking on + system prompt asking to plan parts and coordinates first | 163 s | 5,069 | 0 of 3 |

## Findings

- No run drew a recognisable pelican riding a bicycle. Thinking costs 4 to 7 times the tokens and does not improve the picture: the reasoning plans parts and coordinates, then the SVG ignores most of the plan.
- More thinking gave more invalid XML. The recurring error is `<line x= y= x= y=>` instead of `x1 y1 x2 y2`; one run also left a quote unclosed. `render.py` repairs these the way a browser would (first attribute wins) so they can be rendered.
- Speed was 31 to 33 tokens/s at every level.
- A custom system prompt replaces the built-in "You are Apertus 1.5 Omni…" prompt instead of being added to it.

## Fixed seed in mlx-vlm

mlx-vlm 0.8.0 derives the sampling key from a fixed default seed (`DEFAULT_SEED` in `mlx_vlm/server/generation.py`). Identical requests therefore return byte-identical answers even at temperature 0.8. This also applies to Pi. Pass `"seed"` in the request to get different samples.

## Rerun

```sh
cd pelican
~/apertus/.venv/bin/python run.py 3      # writes results/<level>-<n>.{json,svg}
~/apertus/.venv/bin/python render.py     # PNGs via rsvg-convert, records XML validity
python3 gallery.py                       # builds gallery.html
```
