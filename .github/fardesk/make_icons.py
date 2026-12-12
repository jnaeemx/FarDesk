"""Draw the FarDesk icon and logos and write every size the Windows build needs.

Usage: python3 make_icons.py OUT_DIR
"""
import io
import sys
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

# Binoculars on a teal-to-blue tile: "see a faraway PC".
ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#14B8A6"/>
      <stop offset="1" stop-color="#1E40AF"/>
    </linearGradient>
    <radialGradient id="lens" cx="0.38" cy="0.36" r="0.75">
      <stop offset="0" stop-color="#1D5FD1"/>
      <stop offset="1" stop-color="#0A1F4D"/>
    </radialGradient>
  </defs>
  <rect x="40" y="40" width="944" height="944" rx="210" fill="url(#bg)"/>
  <g fill="#FFFFFF">
    <rect x="262" y="250" width="176" height="240" rx="48"/>
    <rect x="586" y="250" width="176" height="240" rx="48"/>
    <rect x="420" y="318" width="184" height="104" rx="30"/>
    <circle cx="340" cy="618" r="208"/>
    <circle cx="684" cy="618" r="208"/>
  </g>
  <circle cx="340" cy="618" r="132" fill="url(#lens)"/>
  <circle cx="684" cy="618" r="132" fill="url(#lens)"/>
  <circle cx="296" cy="572" r="34" fill="#FFFFFF" fill-opacity="0.9"/>
  <circle cx="640" cy="572" r="34" fill="#FFFFFF" fill-opacity="0.9"/>
</svg>
"""


def render(size: int) -> Image.Image:
    png = cairosvg.svg2png(bytestring=ICON_SVG.encode(), output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")


(OUT / "icon.svg").write_text(ICON_SVG, encoding="utf-8")
render(1024).save(OUT / "icon.png")
for s, name in [(32, "32x32.png"), (64, "64x64.png"), (128, "128x128.png"), (256, "128x128@2x.png")]:
    render(s).save(OUT / name)
render(48).save(OUT / "icon-48.png")

# A multi-size .ico, each size drawn from the vector rather than shrunk from one bitmap.
ico_sizes = [256, 128, 96, 64, 48, 40, 32, 24, 20, 16]
frames = [render(s) for s in ico_sizes]
frames[0].save(OUT / "icon.ico", format="ICO", sizes=[(s, s) for s in ico_sizes],
               append_images=frames[1:])
# The tray reads the largest entry, so it stays a single 32 px image like upstream.
render(32).save(OUT / "tray-icon.ico", format="ICO", sizes=[(32, 32)])

# Wordmarks for the home screen (shown at up to 300 x 60).
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"


def wordmark(text_color: str, path: Path):
    h = 180
    icon = render(h)
    font = ImageFont.truetype(FONT, 118)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    l, t, r, b = probe.textbbox((0, 0), "FarDesk", font=font)
    gap = 36
    w = h + gap + (r - l) + 8
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.alpha_composite(icon, (0, 0))
    d = ImageDraw.Draw(img)
    d.text((h + gap - l, (h - (b - t)) // 2 - t), "FarDesk", font=font, fill=text_color)
    img.save(path)


wordmark("#0F2E5C", OUT / "logo.png")
wordmark("#0F2E5C", OUT / "logo_light.png")
wordmark("#FFFFFF", OUT / "logo_dark.png")
print("written:", sorted(p.name for p in OUT.iterdir()))
