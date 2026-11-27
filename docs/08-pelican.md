# 08 Pelican on a bicycle

Status: **done on 2026-11-26**, including follow-ups with temperature 0.2, Qwen3 8B, and the larger Qwen3.6 35B-A3B and Qwen3.8 27B with memory measurements. Gallery: [pelican/gallery.html](../pelican/gallery.html).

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

## Follow-up: larger Qwen models

Tested 2026-11-26 with the two largest Qwen models that fit in 64 GB, both served with `mlx_lm.server` on port 8081 by [`pelican/run-qwen-big.sh`](../pelican/run-qwen-big.sh). Sampling follows the Qwen model cards: thinking runs temperature 0.6, top_p 0.95, top_k 20; non-thinking runs 0.7, 0.8, top_k 20, presence_penalty 1.5. Token limit 16,384.

Qwen3.8's chat template has `reasoning_effort` (`low`, `medium`, `xhigh`, default `xhigh`), passed in `chat_template_kwargs`. Its levels are therefore off, low, medium and xhigh rather than on and deep.

| Model | Level | Avg time | Avg tokens | Valid SVG | Tokens/s |
|---|---|---:|---:|---:|---:|
| Qwen3.6 35B-A3B 4-bit | off | 19 s | 1,647 | 3 of 3 | 86 |
| Qwen3.6 35B-A3B 4-bit | on | 41 s | 3,605 | 3 of 3 | 88 |
| Qwen3.6 35B-A3B 4-bit | deep | 117 s | 9,967 | 3 of 3 | 85 |
| Qwen3.8 27B 8-bit | off | 304 s | 2,935 | 3 of 3 | 9.6 |
| Qwen3.8 27B 8-bit | low | 366 s | 3,540 | 3 of 3 | 9.7 |
| Qwen3.8 27B 8-bit | medium | 376 s | 3,641 | 3 of 3 | 9.7 |
| Qwen3.8 27B 8-bit | xhigh | 1,719 s | 16,384 | 0 of 3 | 9.5 |

- **Both draw a pelican riding a bicycle** in every finished run: a pelican with its beak pouch on a diamond-frame bike, legs to the pedals, often wings on the handlebars, plus sky, sun and road.
- **Qwen3.6 35B-A3B is the practical choice.** It has 3B active parameters per token, so it runs at about 85 tokens/s, more than twice as fast as the 8B models, and needs about 20 GB.
- **Qwen3.8 27B draws slightly cleaner pelicans** and medium effort gives the best poses, but at 9.5 tokens/s one drawing takes 5 to 6 minutes.
- **Qwen3.8 at xhigh ran out of tokens** in all three runs after about 29 minutes. Its reasoning was productive rather than looping (it checked, for example, whether the body hides the saddle by comparing y values), but it never reached the SVG. xhigh needs a much larger limit for this task.

### Memory

Measured with [`pelican/memwatch.sh`](../pelican/memwatch.sh), which samples the server's `footprint` (including MLX's GPU buffers), its RSS and the system free-memory percentage every 2 to 5 seconds. The Apertus server stayed loaded alongside at a steady 10 GB.

| Model | Loaded | Peak, one run | Peak, whole batch |
|---|---:|---:|---:|
| Qwen3.6 35B-A3B 4-bit | 20.2 GB | 20.7 GB at 11.5k tokens | not measured (rerun of 2 runs only) |
| Qwen3.8 27B 8-bit | 29.4 GB | about 31.6 GB at 16k tokens (load plus 2.2 GB growth) | 37.1 GB after 12 runs |

- Within one run, memory grows with length: about 0.4 GB for 3,500 tokens and 2.2 GB for 16,384 tokens on Qwen3.8. In both models three of every four layers use linear attention, which keeps a fixed-size state instead of a growing cache, so the cache stays small.
- The batch peak is higher because `mlx_lm.server` keeps the caches of the last 10 conversations by default (`--prompt-cache-size 10`). Set `--prompt-cache-size` or `--prompt-cache-bytes` to cap it.
- Free system memory never fell below 21% and swap stayed unused. Both models fit next to Apertus without stopping it.
- The Qwen3.6 numbers come from a rerun of off-1 and deep-1 on a fresh server. With the same seeds both reproduced the original SVGs byte for byte.

Port 8082 is taken by an SSH tunnel on this machine; the batch script checks the port and refuses to start on a busy one.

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

The Qwen weights are kept in the Hugging Face cache so the comparison servers start without a new download: Qwen3-8B 8.1 GB, Qwen3.6-35B-A3B-4bit 19 GB, Qwen3.8-27B-8bit 28 GB.

The larger models: `./run-qwen-big.sh` (set `PORT` if 8081 is busy).
