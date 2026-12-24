"""Screens of the REAL Rover-8 app (app/index.html) for the software chapter.
The app's own demo robot (file:// = demo mode) is driven by a small injected script, headless Chrome takes the shots,
and each shot is put into the phone frame from screens.py.
usage: python app_shots.py"""
import subprocess, urllib.parse, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import screens as S

APP = HERE.parents[1] / "app" / "index.html"
OUT = HERE.parent / "build" / "screens"
CAP = OUT / "app_capture.html"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

INJECT = r"""
<style>
  /* phone layout: headless Chrome will not open a window narrower than ~500 px, so pin the page to 360 px */
  body { width: 360px !important; overflow: hidden; }
  .tele { grid-template-columns: repeat(2, 1fr) !important; }
  body.scanshot .grid > section:nth-of-type(2) { display: none; }
</style>
<script>
(function () {
  const q = new URLSearchParams(location.search), shot = q.get('shot') || 'drive', dist = +(q.get('dist') || 85);
  // the video shows the robot itself, not the demo: label the link as connected
  const fix = () => { const el = $('conn'); el.className = 'pill ok'; $('connText').textContent = 'Connected'; };
  setInterval(fix, 5); fix();
  setInterval(() => { link.dist = dist; }, 5);
  if (shot === 'drive' || shot === 'stop') {
    setTimeout(() => { document.querySelector('[data-dir="F"]').classList.add('on'); state.input = { mode: 'pad', dir: 'F', x: 0, y: 0 }; pushDrive(); }, 400);
  }
  if (shot === 'scan') {
    setTimeout(() => send('SC:1'), 400);
    document.body.classList.add('scanshot');
  }
})();
</script>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    html = APP.read_text(encoding="utf-8")
    CAP.write_text(html.replace("</body>", INJECT + "</body>"), encoding="utf-8")
    base = CAP.as_uri()
    shots = [("app_drive", "drive", 60, 2500), ("app_stop", "stop", 20, 2500)]
    shots += [(f"app_scan{i}", "scan", 45, t) for i, t in enumerate((1300, 2100, 2900, 3700, 4500))]
    for name, shot, dist, budget in shots:
        png = OUT / f"{name}_raw.png"
        url = base + "?" + urllib.parse.urlencode({"shot": shot, "dist": dist})
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                        "--window-size=600,900", f"--virtual-time-budget={budget}", f"--screenshot={png}",
                        "--allow-file-access-from-files", url], capture_output=True, timeout=120)
        shot_im = Image.open(png).convert("RGB").crop((0, 0, 540, 1140 - 64))   # below a phone status bar (clear of the notch)
        def draw(d, im=shot_im):
            S.status_bar(d); d._image.paste(im, (0, 64))
        S.phone(draw, "phone_" + name)
        print("wrote", "phone_" + name)


if __name__ == "__main__":
    main()
