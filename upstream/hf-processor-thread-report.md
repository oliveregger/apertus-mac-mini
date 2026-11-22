# Draft report: image and audio requests fail in mlx_vlm.server

Status: **draft, not posted**. Target: a discussion on <https://huggingface.co/m1rkocasu/Apertus-v1.5-8B-MLX-8bit/discussions>.

---

**Title:** Image and audio requests fail in `mlx_vlm.server`: "There is no Stream(gpu, 3) in current thread"

Thank you for this build. Text, image and audio all work for me with `mlx_vlm.generate`. Through `mlx_vlm.server`, text works, but every request with an image or audio fails.

**Environment**

- Mac mini, Apple M5 Pro, 64 GB, macOS 27.2.1
- mlx 0.32.4, mlx-vlm 0.8.0, mlx-lm 0.32.2, transformers 5.23.0, torch 2.15.0, torchvision 0.29.2
- Model snapshot `1050141cd58ca49ec3ce43db2a9c700720c866f3`, `apertus1p5/*.py` copied into `mlx_vlm/models/apertus1p5/`

**Reproduce**

```sh
mlx_vlm.server --model m1rkocasu/Apertus-v1.5-8B-MLX-8bit --host 127.0.0.1 --port 8080
```

Then POST to `/v1/chat/completions` with a user message containing an `image_url` data URL (or an `input_audio` part).

**Result**

HTTP 500:

```
{"detail":"Generation failed: There is no Stream(gpu, 3) in current thread."}
```

Traceback, shortened:

```
mlx_vlm/server/generation.py, in _start_batch_request
mlx_vlm/server/generation.py, in _gpu_embed
mlx_vlm/models/apertus1p5/apertus1p5.py, line 108, in get_input_embeddings
    None if input_ids is None else int((input_ids == self.config.image_token_id).sum()),
RuntimeError: There is no Stream(gpu, 3) in current thread.
```

**Cause, as far as I can tell**

`Apertus1p5Processor.__call__` returns lazy arrays, for example `mx.array(ids)[None]`. The server calls the processor on the request thread and evaluates the result on its GPU thread. With mlx 0.32 a lazy array seems to be bound to the stream of the thread that created it, so the first evaluation on the other thread fails.

**Fix that works here**

In `processing_apertus1p5.py`, evaluate the arrays before returning them:

```python
        if waveforms:
            out["input_features"] = [mx.array(w.reshape(1, -1, 1)) for w in waveforms]
        mx.eval([a for v in out.values() for a in (v if isinstance(v, list) else [v])])
        return out
```

With this change, non-streaming image and audio requests return correct answers, and text requests still work. I tested one small PNG and one 5-second WAV; I did not test streaming requests with media.
