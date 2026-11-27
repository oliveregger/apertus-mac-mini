# 9. Qwen3.6 in Pi, compared with Apertus

Status: **done on 2026-11-27**.

Qwen3.6 35B-A3B (4-bit) is added to Pi as a second provider, next to Apertus. It then ran the same prompts as the Apertus tests: the `read` test from [03](03-serving-and-herdr.md#35-pi) and the two prompts of the [demo](07-demo.md).

## Setup

1. Start the server on port 8081 (8082 and 8083 are SSH tunnels on this machine):

   ```sh
   HF_HUB_OFFLINE=1 ~/apertus/.venv/bin/mlx_lm.server \
     --model mlx-community/Qwen3.6-35B-A3B-4bit --host 127.0.0.1 --port 8081
   ```

   It uses about 21 GB, next to Apertus's 10 GB. It is started by hand; there is no login service for it.
2. [`pi/models.json`](../pi/models.json) has a second provider, `qwen-local`. It uses the same thinking switch as Apertus (`chat_template_kwargs.enable_thinking`), Qwen's recommended sampling for thinking mode (temperature 0.6, top_p 0.95, top_k 20), a context of 32,768 and at most 16,384 output tokens. Copy it to `~/.pi/agent/`. Apertus stays the default.
3. In Pi, `/model` switches between them, or start Pi with `--model qwen-local/mlx-community/Qwen3.6-35B-A3B-4bit`.

Tool calls worked without a patch: mlx-lm parses Qwen's tool-call format natively.

## Test

[`pitest/run.sh`](../pitest/run.sh) runs each prompt through `pi -p --mode json` on both models, thinking off and on (`--thinking medium`), three times each: 36 runs. [`pitest/summary.py`](../pitest/summary.py) reads the event streams. `notiz.txt` was recreated for this test, since the original was not kept.

| Prompt | Tools enabled |
|---|---|
| read: "Lies die Datei notiz.txt und sag mir, was der Hauptort ist." | `read` |
| chat: "Grüezi! Erkläre mir in zwei Sätzen, was das Matterhorn ist." | `web_search` |
| search: "Search the web: who developed the Apertus language model, and when was it first released?" | `web_search` |

## Results

Average time per run, in seconds, from Pi's start to its exit:

| Prompt | Apertus off | Apertus on | Qwen off | Qwen on |
|---|---:|---:|---:|---:|
| read | 3.2 | 2.9 | 1.0 | 2.1 |
| chat | 2.1 | 6.7 | 0.9 | 5.6 |
| search | 4.8 | 4.8 | 2.5 | 5.7 |

- **All answers were correct.** Every run named Bern from the file and found that the Swiss AI Initiative (EPFL, ETH Zurich, CSCS) released Apertus on 2 September 2025.
- **Qwen was faster and cleaner.** It used the tools only where needed, never searched for the Matterhorn, always answered in German when asked in German, and never leaked a tool call as text. Its search answers are longer and use Markdown lists.
- **Apertus with thinking on failed the chat prompt in all three runs.** It searched the web for a knowledge question, answered in English, and printed a second call in its native format (`<|tools_prefix|>[…]`) as text. This is the same weakness noted in [07-demo](07-demo.md#what-it-took-to-get-a-clean-take).
- **The three Apertus runs were byte-identical**, because of the fixed seed in mlx-vlm ([08](08-pelican.md#fixed-seed-in-mlx-vlm)). Pi does not send a seed, so each Apertus row is effectively one sample. Qwen's runs varied.

## Apertus does not think when tools are present

With thinking on, Apertus produced no reasoning in any Pi run, and its read and search answers were identical to thinking off. The cause is in its chat template: `enable_thinking` changes the prompt only when it is false. When true, the model decides for itself, and with tools in the request it goes straight to the tool call. A direct request with the same tool and `enable_thinking: true` reproduced this; the same request without tools does reason. So in Pi, "thinking on" for Apertus mostly means "the model may think", and in these tests it did not.

Qwen did reason with thinking on, before the tool call and before the answer, which is where its extra seconds go.

## Not tested

- A real coding task with `edit` and `bash` over many turns. These prompts only check tool round trips and language.
- Qwen in an interactive herdr pane (it should behave the same, since herdr only wraps Pi).

## Decision: no forced reasoning for Apertus

Reasoning could be forced by ending the prompt with `<think>` when thinking is on (a small template patch; mlx-vlm already handles a prompt that ends with an open `<think>`). This was not pursued on 2026-11-27: Apertus is not built for coding, and in the [pelican test](08-pelican.md) thinking made it slower without making it better. Coding goes to Qwen; Apertus stays the general-purpose model with thinking off.
