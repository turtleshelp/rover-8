"""Join the narrated chapter videos into one tutorial: chapter titles fade in at each chapter start (drawtext),
the chapter subtitle files are shifted and merged into one soft subtitle track.

usage: python join_chapters.py <folder with <chapter>_preview_voice.mp4> <out.mp4>
"""
import re, subprocess, sys
from pathlib import Path
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
AUD = Path(__file__).resolve().parent.parent / "build" / "audio"
CHAPTERS = [("intro", None), ("design", "1  Design"), ("printing", "2  3D printing"), ("assembly", "3  Assembly"),
            ("wiring", "4  Wiring"), ("software", "5  Software"), ("outro", None)]
FONT = "C\\:/Windows/Fonts/segoeuib.ttf"


def duration(p):
    r = subprocess.run([FF, "-i", str(p)], capture_output=True, text=True)
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def srt_cues(path, off):
    if not path.exists(): return []
    out = []
    for blk in path.read_text(encoding="utf-8").strip().split("\n\n"):
        ln = blk.splitlines()
        if len(ln) < 3: continue
        a, b = [sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1))) for s in ln[1].split(" --> ")]
        out.append((a + off, b + off, " ".join(ln[2:])))
    return out


def ts(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(folder, out, crf="20", preset="medium"):
    folder = Path(folder)
    vids = [(folder / f"{c}_preview_voice.mp4", label, c) for c, label in CHAPTERS]
    missing = [str(v) for v, _, _ in vids if not v.exists()]
    if missing: sys.exit("missing: " + ", ".join(missing))
    starts, t = [], 0.0
    for v, _, _ in vids: starts.append(t); t += duration(v)
    cues = [cue for (v, _, c), s in zip(vids, starts) for cue in srt_cues(AUD / f"{c}_chapter.srt", s)]
    srt = AUD / "tutorial_full.srt"
    srt.write_text("\n\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{x}" for i, (a, b, x) in enumerate(cues)) + "\n", encoding="utf-8")
    cmd = [FF, "-y"]
    for v, _, _ in vids: cmd += ["-i", str(v)]
    n = len(vids)
    flt = "".join(f"[{i}:v]setsar=1,fps=30[v{i}];[{i}:a]aresample=48000[a{i}];" for i in range(n))
    flt += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac];"
    # chapter titles: fade in 0.4 s, hold, fade out, top-left
    draws = []
    for (v, label, _), s in zip(vids, starts):
        if not label: continue
        a0, a1 = s + 0.3, s + 3.8
        alpha = f"if(lt(t,{a0 + 0.4}),(t-{a0})/0.4,if(gt(t,{a1 - 0.4}),({a1}-t)/0.4,1))"
        draws.append(f"drawtext=fontfile='{FONT}':text='{label}':fontsize=h/18:fontcolor=white:alpha='{alpha}':"
                     f"box=1:boxcolor=black@0.55:boxborderw=18:x=(w-tw)/2:y=h*0.05:enable='between(t,{a0},{a1})'")
    # subtitles burned in (bottom centre); the .srt is also kept next to the video for YouTube captions
    sub = "subtitles=tutorial_full.srt:force_style='FontName=Segoe UI,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=22'"
    flt += "[vc]" + ",".join(draws + [sub]) + "[vout]"
    cmd += ["-filter_complex", flt, "-map", "[vout]", "-map", "[ac]",
            "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", str(Path(out).resolve())]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(AUD))   # cwd: the subtitles filter gets a plain file name
    (Path(out).with_suffix(".srt")).write_text(srt.read_text(encoding="utf-8"), encoding="utf-8")
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
    print(f"wrote {out}: {int(t // 60)} min {t % 60:.0f} s, {len(cues)} subtitle cues")
    for (v, label, c), s in zip(vids, starts): print(f"  {int(s // 60)}:{s % 60:04.1f}  {c}")


if __name__ == "__main__":
    main(*sys.argv[1:5])   # folder out [crf preset]
