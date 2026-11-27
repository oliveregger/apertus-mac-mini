"""Turn ANSI pane frames into an mp4: drop repeated frames, screenshot each distinct one in vhs, join with ffmpeg.
   python build-video.py <rec_dir> <out.mp4>     (rec_dir holds frames/*.ansi and show.sh)
Each frame is held for as long as it was on screen, from the frames' file modification times."""
import json, os, pathlib, subprocess, sys

R, OUT = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
THEME = {"name": "demo-light", "background": "#ffffff", "foreground": "#1f2328", "cursor": "#1f2328",
         "selection": "#c8d8f0", "black": "#24292f", "red": "#cf222e", "green": "#116329", "yellow": "#7d4e00",
         "blue": "#0969da", "magenta": "#8250df", "cyan": "#1b7c83", "white": "#6e7781", "brightBlack": "#57606a",
         "brightRed": "#a40e26", "brightGreen": "#1a7f37", "brightYellow": "#633c01", "brightBlue": "#218bff",
         "brightMagenta": "#a475f9", "brightCyan": "#3192aa", "brightWhite": "#8c959f"}

frames = sorted((R / "frames").glob("f_*.ansi"))
frames = [f for f in frames if f.stat().st_size > 0]
distinct = []                      # (frame, start time)
for f in frames:
    if not distinct or f.read_bytes() != distinct[-1][0].read_bytes():
        distinct.append((f, f.stat().st_mtime))
end = frames[-1].stat().st_mtime
durations = [(b[1] if b else end) - a[1] for a, b in zip(distinct, distinct[1:] + [None])]
durations[-1] = max(durations[-1], 5.0)          # hold the final frame
(R / "seq.json").write_text(json.dumps([[f.name, round(d, 2)] for (f, _), d in zip(distinct, durations)]))

(R / "shots").mkdir(exist_ok=True)
tape = ["Output shots/_vhs.gif", "Set Shell bash", "Set FontSize 15", "Set Width 1280", "Set Height 800",
        "Set Padding 20", f"Set Theme {json.dumps(THEME)}"]
for f, _ in distinct:
    tape += [f'Type "./show.sh {f.name}" Enter', "Sleep 450ms", f"Screenshot shots/{f.stem}.png", "Enter", "Sleep 150ms"]
(R / "render.tape").write_text("\n".join(tape) + "\n")
subprocess.run(["vhs", "render.tape"], cwd=R, check=True, stdout=subprocess.DEVNULL)

concat = []
for (f, _), d in zip(distinct, durations):
    concat += [f"file 'shots/{f.stem}.png'", f"duration {max(d, 0.04):.2f}"]
concat.append(f"file 'shots/{distinct[-1][0].stem}.png'")     # concat demuxer needs the last file repeated
(R / "concat.txt").write_text("\n".join(concat) + "\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", "concat.txt",
                "-vf", "fps=25,crop=1280:764:0:0,format=yuv420p", "-c:v", "libx264", "-crf", "20", str(OUT)],
               cwd=R, check=True)
print(f"{len(frames)} frames, {len(distinct)} distinct, {sum(durations):.0f} s -> {OUT}")
