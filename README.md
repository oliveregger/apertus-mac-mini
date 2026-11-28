# Apertus 1.5 on a Mac mini

Setup notes for running the quantized [Apertus 1.5](https://huggingface.co/swiss-ai/Apertus-v1.5-8B) model (ETH Zurich / EPFL / CSCS, Apache 2.0) locally on a Mac mini, and comparing it with Qwen3.6 35B-A3B.

> **Status (2026-11-28):** Apertus 1.5 8B at 8-bit runs on this machine, is served on `http://127.0.0.1:8080/v1`, and is usable for chat and tool calling from Pi inside herdr. Image and audio input work on the command line and over the API. Qwen3.6 35B-A3B (4-bit) runs next to it on port 8081 and is the model for coding in Pi. Both were compared on a pelican SVG test, Pi tool tests and Flexpa's FHIR extraction eval, where Qwen scored 87.5% and Apertus 76.4%. The systematic benchmarks and the 70B model are still open.

## Models in use

| Model | Port | Server | Memory | Role |
|---|---|---|---|---|
| [Apertus 1.5 8B, 8-bit](https://huggingface.co/m1rkocasu/Apertus-v1.5-8B-MLX-8bit) | 8080 | `mlx_vlm.server`, launchd service `ch.apertus.mlx-server` | ~10 GB | general use, image and audio input, thinking off |
| [Qwen3.6 35B-A3B, 4-bit](https://huggingface.co/mlx-community/Qwen3.6-35B-A3B-4bit) | 8081 | `mlx_lm.server`, started by hand ([10-tutorial-pi-qwen](docs/10-tutorial-pi-qwen.md#1-start-the-qwen-server)) | ~20 GB | coding in Pi |

Both are providers in [`pi/models.json`](pi/models.json); Apertus is Pi's default. Forcing Apertus to reason in Pi was considered and dropped ([09-pi-qwen](docs/09-pi-qwen.md#decision-no-forced-reasoning-for-apertus)).

## Results so far

| Test | Apertus 1.5 8B | Qwen3.6 35B-A3B | Doc |
|---|---|---|---|
| Pelican on a bicycle SVG | no recognisable pelican, 31–33 tokens/s | pelican on a bike in every run, ~85 tokens/s | [08-pelican](docs/08-pelican.md) |
| Pi tool tests (36 runs) | all answers correct; with thinking on, the chat prompt failed 3/3 | all correct, faster, no leaked tool calls | [09-pi-qwen](docs/09-pi-qwen.md) |
| Flexpa FHIR extraction, Specialist / Minimalist | 76.4% / 72.2% | 87.5% / 86.1% | [11-fhir-eval](docs/11-fhir-eval.md) |

## Machine

| | |
|---|---|
| Model | Mac mini, Apple M5 Pro (18 cores) |
| Memory | 64 GB unified |
| Disk | 926 GB, ~849 GB free |
| OS | macOS 27.2.1 |
| Tools | Homebrew, git, gh, uv, Python 3.12 (mise), herdr 0.9.5, Pi 1.5.2, Ollama 0.40.16 (not used) |
| Model runtime | mlx-vlm 0.8.0 (Apertus) and mlx-lm 0.32.2 (Qwen) in `~/apertus/.venv` |
| Eval tooling | promptfoo 0.113.3 under Node 22 in `~/apertus/promptfoo` (for [11-fhir-eval](docs/11-fhir-eval.md)) |

## Decision

Start with **Apertus 1.5 8B at 8-bit on MLX**. It is a 10 GB download, needs no Hugging Face account, uses about 9 GB of the 64 GB, and is the closest quantization to the original weights. The 70B model is a later, optional phase because no ready-made quantization fits this machine.

Added on 2026-11-26: **Qwen3.6 35B-A3B at 4-bit** as the second model, after it clearly beat Apertus and Qwen3.8 27B on speed and quality in the [pelican test](docs/08-pelican.md#follow-up-larger-qwen-models). It is used for coding; Apertus stays the general-purpose model.

Details and alternatives: [docs/01-model-selection.md](docs/01-model-selection.md).

## Plan

| # | Step | Doc | Status |
|---|---|---|---|
| 1 | Pick model, quantization and runtime | [01-model-selection](docs/01-model-selection.md) | decided |
| 2 | Install MLX runtime, download 8B 8-bit, first text prompt | [02-setup-mlx](docs/02-setup-mlx.md) | done |
| 3 | Thinking mode on/off | [02-setup-mlx](docs/02-setup-mlx.md) | done |
| 3b | Image and audio input | [02-setup-mlx](docs/02-setup-mlx.md) | done, synthetic inputs only |
| 4 | Serve an API, start at login, tool calling, Pi in herdr | [03-serving-and-herdr](docs/03-serving-and-herdr.md) | done, reboot test open |
| 4b | Demo video: chat and web search tool call in Pi | [07-demo](docs/07-demo.md) | done |
| 4c | Pelican on a bicycle SVG test by thinking level, vs Qwen 8B to 35B, with memory | [08-pelican](docs/08-pelican.md) | done |
| 4d | Qwen3.6 35B-A3B in Pi, same tool tests as Apertus | [09-pi-qwen](docs/09-pi-qwen.md) | done |
| 4e | Tutorial and video: coding with Pi and Qwen3.6 in herdr | [10-tutorial-pi-qwen](docs/10-tutorial-pi-qwen.md) | done |
| 4f | Flexpa LLM FHIR eval (extraction): Apertus vs Qwen3.6 | [11-fhir-eval](docs/11-fhir-eval.md) | done |
| 5 | Measure tokens/s and memory, record results | [04-benchmarks](docs/04-benchmarks.md) | first numbers only |
| 6 | Optional: GGUF route with llama.cpp or Ollama | [05-gguf-llama-cpp-ollama](docs/05-gguf-llama-cpp-ollama.md) | planned |
| 7 | Optional: Apertus 1.5 70B, self-quantized to 4-bit | [06-apertus-70b](docs/06-apertus-70b.md) | planned |

## Known issues

- mlx-vlm 0.8.0 samples from a fixed default seed, so identical requests give identical answers at any temperature. Pass `seed` to vary them. Details in [08-pelican](docs/08-pelican.md#fixed-seed-in-mlx-vlm).
- mlx-vlm 0.8.0 loses a closing brace in tool-call JSON, which breaks tool calls. A local parser patch works around it; the root cause is not found. Details in [03-serving-and-herdr](docs/03-serving-and-herdr.md#33-tool-calling).
- In Pi, Apertus does not reason when tools are enabled, even with thinking on: its template only acts on `enable_thinking: false`. Details in [09-pi-qwen](docs/09-pi-qwen.md#apertus-does-not-think-when-tools-are-present).
- Long prompts need a lot of memory with both models running. At about 90,000 tokens Apertus grew to 35.6 GB (its cache grows in every layer) and Qwen to 30 GB. Run one request at a time, and start Qwen with `--prompt-cache-size 1`, since `mlx_lm.server` otherwise keeps 10 conversation caches. Details in [11-fhir-eval](docs/11-fhir-eval.md#time-and-memory).
- The `web_search` tool searches Wikipedia only unless a Brave Search API key is set.
- Image and audio requests to the server fail with a threading error unless the processor patch is applied. Details in [03-serving-and-herdr](docs/03-serving-and-herdr.md#34-image-and-audio-over-the-api).
- The `apertus1p5` architecture code and both patches have to be copied into mlx-vlm again after every mlx-vlm upgrade. [`apply-patches.sh`](apply-patches.sh) does all three copies and restarts the server.
- None of the mlx-vlm bugs is reported upstream yet. A draft report for the image and audio bug is in [upstream/hf-processor-thread-report.md](upstream/hf-processor-thread-report.md).

## Open questions

- Is the 70B model wanted? It needs a Hugging Face account with the gate accepted and a 145 GB download.
- Other coding models worth comparing with Qwen3.6 in Pi, e.g. Devstral Small 2 or KAT-Coder.
- The Flexpa eval's generation suite (needs the HL7 FHIR validator) was not run.

## Sources

- [Apertus 1.5 announcement (CSCS)](https://www.cscs.ch/science/computer-science-hpc/2026/apertus-15-building-the-next-generation-of-open-ai-infrastructure)
- [swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B) and [swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B)
- [m1rkocasu/Apertus-v1.5-8B-MLX-8bit](https://huggingface.co/m1rkocasu/Apertus-v1.5-8B-MLX-8bit)
- [mlx-community/Qwen3.6-35B-A3B-4bit](https://huggingface.co/mlx-community/Qwen3.6-35B-A3B-4bit)
- [Flexpa LLM FHIR eval](https://www.flexpa.com/eval) ([code](https://github.com/flexpa/llm-fhir-eval))
- [faruk-zahiragic/Apertus-v1.5-8B-GGUF](https://huggingface.co/faruk-zahiragic/Apertus-v1.5-8B-GGUF)
- [Liip: 6 ways to try Apertus 1.5](https://www.liip.ch/en/blog/apertus-1-5-6-ways-to-try-out-switzerland-s-updated-ai-model)
