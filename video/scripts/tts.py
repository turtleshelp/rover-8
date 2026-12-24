"""Voice the narration script with edge-tts (Andrew) and write one MP3 + SRT per section.

usage: python tts.py [section-prefix ...]     e.g.  python tts.py 4.    (only the wiring chapter)
Output: build/audio/<id>.mp3, <id>.srt and durations.csv (section, seconds, words).
"""
import asyncio, csv, re, subprocess, sys
from pathlib import Path
import edge_tts, imageio_ffmpeg

VOICE, RATE = "en-US-AndrewNeural", "+0%"
HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "build" / "audio"


def sections(md):
    """(id, title, spoken text) for each ## / ### heading that has '> ' lines."""
    out, cur, title, lines = [], None, "", []
    def flush():
        if cur and lines: out.append((cur, title, " ".join(lines)))
    for ln in md.splitlines():
        m = re.match(r"#{2,3} (\d+(?:\.\d+)?)\s+(.*)", ln)
        if m:
            flush(); cur, title, lines = m.group(1), m.group(2), []
            continue
        if ln.startswith(">"):
            t = ln[1:].strip()
            if t: lines.append(t)
    flush()
    # a chapter whose text lives in its ### subsections has none of its own; drop empty parents
    return out


def duration(mp3):
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(mp3)], capture_output=True, text=True)
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


async def voice(sid, text):
    com = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="SentenceBoundary")
    sub = edge_tts.SubMaker()
    with open(OUT / f"{sid}.mp3", "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] in ("WordBoundary", "SentenceBoundary"): sub.feed(ch)
    (OUT / f"{sid}.srt").write_text(sub.get_srt(), encoding="utf-8")


async def main(prefixes):
    OUT.mkdir(parents=True, exist_ok=True)
    secs = sections((HERE / "narration_script.md").read_text(encoding="utf-8"))
    if prefixes: secs = [s for s in secs if any(s[0].startswith(p) for p in prefixes)]
    rows = []
    for sid, title, text in secs:
        await voice(sid, text)
        d = duration(OUT / f"{sid}.mp3")
        rows.append((sid, title, round(d, 1), len(text.split())))
        print(f"{sid:5} {d:6.1f} s  {len(text.split()):4} words  {title}")
    old = {}
    if (OUT / "durations.csv").exists():   # keep the other sections' rows
        with open(OUT / "durations.csv", encoding="utf-8") as f:
            old = {r[0]: tuple(r) for r in list(csv.reader(f))[1:]}
    old.update({r[0]: r for r in rows})
    with open(OUT / "durations.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("section", "title", "seconds", "words")] + [old[k] for k in sorted(old)])
    print(f"total {sum(r[2] for r in rows):.1f} s")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
