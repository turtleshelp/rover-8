"""Drawn screens for the software chapter (no screenshots): laptop editor while uploading, phone Wi-Fi list,
phone remote app (colours and layout of app/index.html). -> build/screens/*.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "build" / "screens"
SRC = HERE.parent.parent / "firmware" / "robot_uno" / "robot_uno.ino"
F = "C:/Windows/Fonts/"
def font(n, s):
    try: return ImageFont.truetype(F + n, s)
    except OSError: return ImageFont.load_default()
UI, UIB, MONO = (lambda s: font("segoeui.ttf", s)), (lambda s: font("segoeuib.ttf", s)), (lambda s: font("consola.ttf", s))

# ---------- laptop: editor + console
def ide(state):
    W, H = 1600, 1000
    im = Image.new("RGB", (W, H), (30, 30, 30)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 56), fill=(52, 58, 70))
    d.text((24, 12), "robot_uno  |  IDE", font=UIB(28), fill=(255, 255, 255))
    for i, sym in enumerate(("✓", "→")):
        x = 1360 + i * 90
        on = state != "idle" and sym == "→"
        d.ellipse((x, 8, x + 42, 50), fill=(255, 255, 255) if on else (90, 98, 115))
        d.text((x + 9, 6), sym, font=font("seguisym.ttf", 30), fill=(40, 45, 55) if on else (255, 255, 255))
    d.rectangle((0, 56, W, 100), fill=(45, 45, 48)); d.text((24, 62), "robot_uno.ino", font=UI(24), fill=(230, 230, 230))
    lines = SRC.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("void setup")), 0)
    y = 118
    for n, l in enumerate(lines[start:start + 22], start + 1):
        d.text((20, y), f"{n:3d}", font=MONO(24), fill=(110, 110, 110))
        col = (106, 153, 85) if l.strip().startswith("//") else (220, 220, 220)
        d.text((90, y), l[:95], font=MONO(24), fill=col); y += 31
    d.rectangle((0, 810, W, H), fill=(15, 15, 15)); d.rectangle((0, 810, W, 850), fill=(40, 40, 40))
    d.text((24, 814), "Output", font=UIB(24), fill=(230, 230, 230))
    msg = {"idle": ["Sketch uses 21 834 bytes (67%) of program storage space."],
           "up": ["Sketch uses 21 834 bytes (67%) of program storage space.", "Uploading..."],
           "done": ["Sketch uses 21 834 bytes (67%) of program storage space.", "Done uploading."]}[state]
    for i, m in enumerate(msg):
        d.text((24, 862 + i * 36), m, font=MONO(26), fill=(120, 220, 140) if m.startswith("Done") else (230, 230, 230))
    if state == "up":
        d.rectangle((24, 950, 724, 972), outline=(90, 90, 90)); d.rectangle((26, 952, 480, 970), fill=(61, 139, 253))
    im.save(OUT / f"ide_{state}.png")

# ---------- phone (screen 540 x 1140 inside a dark bezel)
BG, PANEL, LINE, TEXT, MUTED, OK, BAD, ACC = (17, 21, 28), (27, 33, 43), (47, 57, 71), (232, 237, 243), (142, 154, 171), (47, 191, 113), (229, 72, 77), (61, 139, 253)
def phone(draw_screen, name):
    W, H = 600, 1220
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 70, fill=(12, 12, 14)); d.rounded_rectangle((6, 6, W - 7, H - 7), 64, outline=(70, 70, 76), width=3)
    scr = Image.new("RGB", (540, 1140), BG); draw_screen(ImageDraw.Draw(scr))
    mask = Image.new("L", scr.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, 539, 1139), 46, fill=255)
    im.paste(scr, (30, 40), mask)
    d.rounded_rectangle((235, 52, 365, 84), 16, fill=(0, 0, 0))
    im.save(OUT / f"{name}.png")

def status_bar(d):
    d.text((40, 22), "9:41", font=UIB(26), fill=TEXT)

def wifi(d):
    status_bar(d)
    d.text((30, 110), "Wi-Fi", font=UIB(44), fill=TEXT)
    d.rounded_rectangle((20, 190, 520, 360), 22, fill=PANEL)
    d.text((44, 212), "Rover8", font=UIB(32), fill=TEXT); d.text((44, 256), "Connected", font=UI(24), fill=OK)
    d.text((44, 296), "Password: cpps2026", font=UI(24), fill=MUTED); d.text((460, 214), "✓", font=font("seguisym.ttf", 34), fill=ACC)
    d.text((30, 400), "OTHER NETWORKS", font=UIB(22), fill=MUTED)
    for i, n in enumerate(("Lab-2.4G", "Office", "Guest")):
        y = 440 + i * 86
        d.rounded_rectangle((20, y, 520, y + 72), 18, fill=PANEL); d.text((44, y + 18), n, font=UI(28), fill=TEXT)

def app(stop):
    def draw(d):
        status_bar(d)
        d.text((30, 90), "Rover-8", font=UIB(36), fill=TEXT)
        pill = ("Obstacle 20 cm", BAD) if stop else ("Connected", OK)
        w = 30 + d.textlength(pill[0], font=UI(24)) + 20
        d.rounded_rectangle((520 - w, 92, 520, 136), 22, fill=PANEL, outline=LINE)
        d.ellipse((520 - w + 14, 107, 520 - w + 28, 121), fill=pill[1]); d.text((520 - w + 36, 96), pill[0], font=UI(24), fill=TEXT)
        d.rounded_rectangle((20, 170, 520, 700), 26, fill=PANEL, outline=LINE)
        d.text((44, 186), "DRIVE", font=UIB(22), fill=MUTED)
        syms = ["↖", "▲", "↗", "⟲", "STOP", "⟳", "↙", "▼", "↘"]
        for i, s in enumerate(syms):
            r, c = divmod(i, 3); x, y = 44 + c * 156, 236 + r * 150
            if s == "STOP":
                d.rounded_rectangle((x, y, x + 140, y + 134), 20, fill=BAD); d.text((x + 28, y + 46), "STOP", font=UIB(30), fill=(255, 255, 255))
            else:
                pressed = (s == "▲" and not stop)
                d.rounded_rectangle((x, y, x + 140, y + 134), 20, fill=ACC if pressed else (35, 43, 55), outline=LINE)
                d.text((x + 50, y + 36), s, font=font("seguisym.ttf", 46), fill=TEXT)
        d.rounded_rectangle((20, 730, 520, 960), 26, fill=PANEL, outline=LINE)
        d.text((44, 746), "SENSOR HEAD", font=UIB(22), fill=MUTED)
        d.text((44, 800), "Distance ahead", font=UI(26), fill=MUTED)
        d.text((44, 840), "20 cm" if stop else "85 cm", font=UIB(64), fill=BAD if stop else TEXT)
        if stop: d.text((250, 866), "forward blocked", font=UI(26), fill=BAD)
    return draw

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in ("idle", "up", "done"): ide(s)
    phone(wifi, "phone_wifi"); phone(app(False), "phone_app"); phone(app(True), "phone_stop")
    print("screens written to", OUT)
