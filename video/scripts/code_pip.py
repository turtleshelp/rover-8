"""Code picture-in-picture images for the wiring chapter: real firmware lines, the narrated ones highlighted.

usage: python code_pip.py          -> build/code/<id>.png  (ids used by animate_wiring.py: PIP below)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent.parent
FW = HERE.parent.parent / "firmware" / "robot_uno"
OUT = HERE / "build" / "code"

# id: (file, first highlighted line, last highlighted line)  -- line numbers as in the firmware
PIP = {
    "cfg_pins":    ("config.h", 71, 76),
    "cfg_pwm":     ("config.h", 83, 88),
    "mot_dir":     ("motors.cpp", 44, 47),
    "cfg_invert":  ("config.h", 100, 101),
    "cfg_split":   ("config.h", 121, 124),
    "cfg_servo":   ("config.h", 77, 77),
    "sen_servo":   ("sensor.cpp", 42, 50),
    "cfg_us":      ("config.h", 78, 79),
    "sen_measure": ("sensor.cpp", 30, 39),
    "cfg_obstacle": ("config.h", 166, 168),
}
CTX, MAXC, FS = 2, 66, 26
BG, BAR, HL, FG, CM, NUM, ACC = (30, 30, 30), (50, 50, 52), (58, 61, 65), (220, 220, 220), (106, 153, 85), (110, 110, 110), (255, 200, 60)


def font(bold=False):
    for n in (("consolab.ttf" if bold else "consola.ttf"), "cour.ttf"):
        try: return ImageFont.truetype("C:/Windows/Fonts/" + n, FS)
        except OSError: pass
    return ImageFont.load_default()


def render(pid, fn, a, b):
    src = (FW / fn).read_text(encoding="utf-8").splitlines()
    lo, hi = max(1, a - CTX), min(len(src), b + CTX)
    f, fb = font(), font(True)
    lh, cw = int(FS * 1.35), f.getlength("M")
    W = int(cw * (MAXC + 6) + 40); H = int(lh * (hi - lo + 1) + 70)
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 44), fill=BAR)
    for i, c in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
        d.ellipse((14 + i * 24, 14, 30 + i * 24, 30), fill=c)
    d.text((100, 9), fn, font=fb, fill=FG)
    y = 56
    for n in range(lo, hi + 1):
        t = src[n - 1].replace("\t", "  ")
        if len(t) > MAXC: t = t[:MAXC - 1] + "…"
        on = a <= n <= b
        if on:
            d.rectangle((0, y - 3, W, y + lh - 3), fill=HL); d.rectangle((0, y - 3, 6, y + lh - 3), fill=ACC)
        d.text((16, y), f"{n:3d}", font=f, fill=ACC if on else NUM)
        x = 16 + cw * 5
        ci = t.find("//")
        code, com = (t, "") if ci < 0 else (t[:ci], t[ci:])
        d.text((x, y), code, font=fb if on else f, fill=FG if on else (170, 170, 170))
        if com: d.text((x + f.getlength(code), y), com, font=f, fill=CM)
        y += lh
    im.save(OUT / f"{pid}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for pid, (fn, a, b) in PIP.items():
        render(pid, fn, a, b); print("wrote", pid)
