"""Put the narration under a rendered chapter: each section's MP3 starts at the time animate_wiring.py logged in
build/audio/wiring_timing.json; the section SRTs are shifted the same way and added as a subtitle track.

usage: python mix_audio.py <video.mp4> <out.mp4> [chapter = wiring | assembly]   (reads build/audio/<chapter>_timing.json)
"""
import json, re, subprocess, sys
from pathlib import Path
import imageio_ffmpeg

AUD = Path(__file__).resolve().parent.parent / "build" / "audio"


def ts(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt_shift(path, off):
    out = []
    for blk in path.read_text(encoding="utf-8").strip().split("\n\n"):
        ln = blk.splitlines()
        a, b = [sum(float(x) * k for x, k in zip(re.split("[:]", s.replace(",", ".")), (3600, 60, 1))) for s in ln[1].split(" --> ")]
        out.append((a + off, b + off, " ".join(ln[2:])))
    return out


def main(video, out, chapter="wiring"):
    start = json.loads((AUD / f"{chapter}_timing.json").read_text())["start"]
    secs = sorted((t, s) for s, t in start.items() if (AUD / f"{s}.mp3").exists())
    cues = [c for t, s in secs for c in srt_shift(AUD / f"{s}.srt", t)]
    srt = AUD / f"{chapter}_chapter.srt"
    srt.write_text("\n\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{t}" for i, (a, b, t) in enumerate(cues)) + "\n", encoding="utf-8")
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", video]
    for _, s in secs: cmd += ["-i", str(AUD / f"{s}.mp3")]
    cmd += ["-i", str(srt)]
    flt = "".join(f"[{i + 1}:a]adelay={int(t * 1000)}:all=1[a{i}];" for i, (t, _) in enumerate(secs))
    flt += "".join(f"[a{i}]" for i in range(len(secs))) + f"amix=inputs={len(secs)}:normalize=0[aout]"
    cmd += ["-filter_complex", flt, "-map", "0:v", "-map", "[aout]", "-map", f"{len(secs) + 1}:s",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stderr[-600:] if r.returncode else f"wrote {out} ({len(secs)} voice sections, {len(cues)} subtitle cues)")


if __name__ == "__main__":
    main(*sys.argv[1:4])
