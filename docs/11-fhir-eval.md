# 11. Flexpa LLM FHIR eval: Apertus and Qwen

Status: **done on 2026-11-27**, extraction part only.

[Flexpa's LLM FHIR eval](https://www.flexpa.com/eval) ([code](https://github.com/flexpa/llm-fhir-eval)) tests whether a model can answer questions from FHIR resources. This runs its v1 **extraction** suite against the two local models:

- Apertus 1.5 8B, 8-bit
- Qwen3.6 35B-A3B, 4-bit

## What was run

- **Cases:** 72 extraction cases. 62 use small FHIR resources (Patient, Condition, Observation, ExplanationOfBenefit, MedicationRequest). 10 use one large patient record of about 87,000–93,000 tokens.
- **Prompts:** Flexpa's two prompts:
  - *Specialist*: detailed rules, "return only the value".
  - *Minimalist*: one terse instruction.
- **Scoring:** pass/fail, one attempt each.
  - 43 cases compare the answer exactly.
  - 15 check that it contains given strings.
  - 14 are graded by GPT-4.1 ("factuality"), as on Flexpa's leaderboard.
- **Models:** thinking off, same sampling as in Pi.
  - Apertus: temperature 0.8, top_p 0.9.
  - Qwen: 0.7, 0.8, top_k 20, presence_penalty 1.5.
- **Context:** full context. Flexpa's own runs of open models used a 32k-token limit, which made the 10 large-record cases fail for them.
- **Not run:** the generation suite (needs the HL7 FHIR validator) and v2 (its harness does not seem to be public).

## Results

| Model | Specialist | Minimalist | 62 small cases (Specialist) | 10 large-record cases (Specialist) |
|---|---:|---:|---:|---:|
| Qwen3.6 35B-A3B 4-bit | **63/72 (87.5%)** | 62/72 (86.1%) | 54 | 9 |
| Apertus 1.5 8B 8-bit | 55/72 (76.4%) | 52/72 (72.2%) | 51 | 4 |

For comparison, Flexpa's leaderboard (Nov 2026, Specialist / Minimalist):

| Model | Specialist | Minimalist |
|---|---:|---:|
| Claude Fable 5.2 | 100.0% | 41.7% |
| Claude Haiku 5.5 | 97.2% | 36.1% |
| GPT-6 Luna | 93.1% | 75.0% |
| Gemini 3.8 Flash | 88.9% | 47.2% |
| MedGemma-27B-text-it | 76.4% | 58.3% |
| II-Medical-8B-1706 | 70.8% | 25.0% |

The leaderboard numbers come from Flexpa's page and were not reproduced here.

- **Qwen3.6 lands between Gemini 3.8 Flash and MedGemma-27B.** It is also steady across both prompts. Most frontier models drop sharply with the Minimalist prompt, because they answer in full sentences and fail the exact-match checks.
- **Apertus ties MedGemma-27B on Specialist (76.4%), but gets there differently.**
  - Apertus wins 4 of the 10 large-record cases, which MedGemma could not attempt at 32k context.
  - MedGemma did better on the small cases: its 55 must all come from them, against 51 for Apertus.
- **Many Apertus misses are formatting, not reading errors:**
  - "Yes" instead of "True";
  - "7.0 × 10^3/uL" instead of "7.0 10^3/uL";
  - a narrow no-break space in "6.1 %";
  - an en dash in "180–200";
  - leaving out "Dr." and "Jr." from the full name.
- **Apertus's real failures are on the large record.** It gave a wrong first coverage date, a wrong age calculation, and listed the wrong screenings. Qwen got 9 of those 10 right.
- **Qwen's misses with the Minimalist prompt are mostly full sentences** ("The patient's date of birth is 1990-01-15."). It is wrong on content in only a few cases, e.g. it picked the wrong glucose value as the most recent.

The per-case answers are in [`fhir/results/summary.csv`](../fhir/results/summary.csv).

## Time and memory

| Model | Time for 72 cases | Server peak | Lowest system free memory |
|---|---:|---:|---:|
| Qwen3.6 | 13–15 min | 30.3 GB | 18% |
| Apertus | 27–28 min | 35.6 GB | 17% |

- Almost all the time goes into the 10 large-record cases. Reading about 90,000 tokens takes Qwen about 75 seconds and Apertus about 2.5 minutes.
- Apertus needs much more memory for long prompts, because every layer keeps a cache that grows with the prompt. Qwen's hybrid layers keep most of theirs at a fixed size.
- **The first attempt ran two requests at a time and pushed the Mac into 13 GB of swap.** Claude Code stopped it.
  - Apertus had reached 34 GB and the old Qwen server, with its 10 prompt caches, 26 GB.
  - That run also produced HTTP 404s from the Qwen server, which did not come back after a restart.
- **The working run used four safeguards:**
  - one request at a time;
  - Qwen restarted with `--prompt-cache-size 1`;
  - both servers restarted beforehand;
  - a guard in `run.sh` that stops the eval if free memory falls below 15%. It never triggered.

## Cost

The GPT-4.1 grader read about 2.3 million tokens, roughly USD 4.60. That is more than expected: the factuality check sends the whole prompt, including the large patient record, to the grader.

## How to run it again

1. Clone the eval next to the project. It is kept out of this repo because it states no licence.

   ```sh
   git clone https://github.com/flexpa/llm-fhir-eval ~/apertus/llm-fhir-eval
   cd ~/apertus/llm-fhir-eval && git checkout 6d8d63d
   cp ~/apertus-mac-mini/fhir/config/*.yaml evals/extraction/
   cp .env.template .env      # then set OPENAI_API_KEY for the grader
   ```

2. Install promptfoo 0.113.3 (the version the eval pins) under Node 22. It does not build under Node 26, and the repo's own Yarn setup did not install cleanly.

   ```sh
   mkdir -p ~/apertus/promptfoo && cd ~/apertus/promptfoo
   mise exec node@22 -- npm install promptfoo@0.113.3
   ```

3. Make sure Apertus (8080) and Qwen (8081, preferably with `--prompt-cache-size 1`) are running, then:

   ```sh
   ~/apertus-mac-mini/fhir/run.sh
   python3 ~/apertus-mac-mini/fhir/summarize.py
   ```

`fhir/config/` holds our providers file and the configs: `-local` runs all cases, `-local-small` the 62 small ones, `-local-large` the 10 large-record ones. The raw `results/*.json` and `*.log` files contain Flexpa's test data and are not committed.
