# 10. Tutorial: coding with Pi and Qwen3.6 in herdr

How to start Qwen3.6 35B-A3B locally and use it from Pi inside a herdr pane. Tried end to end on 2026-11-27; the session below is what happened. Background and the comparison with Apertus are in [09-pi-qwen](09-pi-qwen.md).

Video: [`demo/qwen-pi-tutorial.mp4`](../demo/qwen-pi-tutorial.mp4) (45 seconds, 1280x764), the example session from step 4 in a 120x40 herdr pane. Final frame:

![Final frame of the tutorial video](../demo/qwen-final-frame.png)

## What you need

- The setup from [02](02-setup-mlx.md) and [03](03-serving-and-herdr.md): the venv in `~/apertus/.venv`, Pi 1.5.2, herdr with the Pi integration.
- The model `mlx-community/Qwen3.6-35B-A3B-4bit` in the Hugging Face cache (20 GB, already downloaded on this machine).
- About 21 GB of free memory. It runs next to Apertus (10 GB) without stopping it.

## 1. Start the Qwen server

In a herdr pane (or any terminal):

```sh
HF_HUB_OFFLINE=1 ~/apertus/.venv/bin/mlx_lm.server \
  --model mlx-community/Qwen3.6-35B-A3B-4bit --host 127.0.0.1 --port 8081
```

Wait for `Starting httpd`. Loading takes a few seconds. Leave the pane open; closing it stops the server. Port 8081 is used because 8082 and 8083 are SSH tunnels on this machine.

Check it from another pane:

```sh
curl -s http://127.0.0.1:8081/v1/models | head -c 200
```

## 2. Tell Pi about the model (once)

```sh
cp pi/models.json ~/.pi/agent/models.json
pi --list-models | grep -E "qwen|apertus"
```

Both `apertus-local` and `qwen-local` should be listed. Apertus remains the default model.

## 3. Start Pi with Qwen

Open a new pane in the project folder you want to work on, then:

```sh
pi --model qwen-local/mlx-community/Qwen3.6-35B-A3B-4bit --thinking off
```

The footer shows `(qwen-local) mlx-community/Qwen3.6-35B-A3B-4bit • thinking off`. Inside an already running Pi, `/model` switches between Apertus and Qwen.

From a Claude Code (or other agent) pane, herdr can do the same:

```sh
P=$(herdr pane split --current --direction right --cwd ~/apertus/qwen-demo --no-focus \
    | python3 -c "import sys,json;print(json.load(sys.stdin)['result']['pane']['pane_id'])")
herdr agent start qwen-tutorial --kind pi --pane $P -- \
  --model qwen-local/mlx-community/Qwen3.6-35B-A3B-4bit --thinking off
herdr agent prompt qwen-tutorial "Lies die Datei notiz.txt und sag mir, was der Hauptort ist." --wait
```

## 4. Example session

This ran in `~/apertus/qwen-demo`, which contains only [`notiz.txt`](../pitest/notiz.txt).

**Read a file.** "Lies die Datei notiz.txt und sag mir, was der Hauptort ist."

```
read ~/apertus/qwen-demo/notiz.txt
Der Hauptort ist Bern – er ist der Sitz von Bundesrat und Parlament.
```

**Write and run code.** "Write a Python script wordcount.py that prints the 5 most common words in notiz.txt with their counts. Run it and show me the output."

Qwen used `write` to create a 14-line script with `collections.Counter`, ran it with `bash`, and summarised the output in a table. It replied in German even though this prompt was in English, following the language of the first turn.

**Change the code.** "Change wordcount.py so it ignores German stop words like die, der, und, ist, hat. Run it again."

Qwen used `edit` to add a `STOP_WORDS` set (it added more stop words than the five named) and changed one line to filter them, then ran the script again:

```
schweiz: 2
notiz: 1
zur: 1
26: 1
kantone: 1
```

Each turn took a few seconds.

## How the video was made

The same method as the [Apertus demo](07-demo.md#how-the-video-was-made): screenshots of the pane, not a screen recording.

1. A new herdr tab was split until one pane was 120x40, and Pi was started in it with `herdr agent start qwen-demo --kind pi --pane <pane> -- --model qwen-local/mlx-community/Qwen3.6-35B-A3B-4bit --thinking off --no-session`.
2. [`demo/capture-qwen.sh`](../demo/capture-qwen.sh) types the three prompts word by word, waits for Pi after each, and saves the pane as ANSI text about every 0.3 seconds: 145 frames, 87 distinct.
3. [`demo/build-video.py`](../demo/build-video.py) drops repeated frames, replays each distinct one in vhs with [`demo/show.sh`](../demo/show.sh) to take a screenshot, and joins them with ffmpeg, holding each frame for as long as it was on screen.

The answers in the video differ slightly from the text above (for example the column header), since it is a separate run.

## 5. Tips

- **Thinking:** `/thinking` in Pi, or `--thinking medium` at start. Qwen then reasons before each tool call and answer, which costs a few seconds per turn. For small edits, off is enough.
- **Context:** Pi is told 32,768 tokens (`contextWindow` in `models.json`) and compacts after that. Qwen supports far more and its cache grows slowly (three of every four layers keep a fixed-size state), so this can be raised to 65,536 or more for larger projects.
- **Memory:** `mlx_lm.server` keeps the caches of the last 10 conversations. Add `--prompt-cache-size 2` to the server command if memory gets tight.
- **Pi runs commands without asking.** The `bash` tool executes whatever the model decides. Work in a folder where that is acceptable, ideally under git.
- **Stop the server** with Ctrl+C in its pane. Nothing starts it at login.
