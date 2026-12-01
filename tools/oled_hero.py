#!/usr/bin/env python3
"""Redraw the Heltec V4 OLED in docs/index.html's hero picture from the firmware itself (owner, 2026-11-30 7:05 PM:
keep the screen true to the real V4 output).

Usage: python3 tools/oled_hero.py <firmware/detector/src/v4/oled.cpp> <fw version> [docs/index.html]

Pixel-exact to the detector: SSD1306 128x64, the 5x7 font from oled.cpp (6 px per character, 21 per row), the status
page laid out as main.cpp does it (row 0 on page 0, rows 1-5 on pages 2-6), with sample values passed through the
same rules as statusLines() in v4/status.cpp. Re-run it whenever status.cpp, the font or the published V4 version changes.
"""
import re, sys
oled, fw = sys.argv[1], sys.argv[2]
page = sys.argv[3] if len(sys.argv) > 3 else "docs/index.html"
src = open(oled, encoding="utf-8").read()
body = src[src.index("FONT[95 * 5] = {"):]
body = body[body.index("{") + 1:body.index("};")]
FONT = [int(x, 16) for x in re.findall(r"0x[0-9A-Fa-f]{2}", body)]
assert len(FONT) == 95 * 5, len(FONT)

# Status page (page 0) with sample values, following statusLines(): kind label too long for "Last: " stands alone;
# signal word + detail don't fit together, so the signal word goes with "ago" on the last row.
kind, detail, sig = "AirTag / Find My", "owner not nearby", "Close"
rows = [f"Dash Detector v{fw}", "Phone: connected", "Heard 14  Alerts 1",
        (f"Last: {kind}" if len(kind) + 6 <= 21 else kind),
        (f"{sig}, {detail}" if len(sig) + 2 + len(detail) <= 21 else detail),
        (f"{sig}, 2m ago" if len(sig) + 2 + len(detail) > 21 else "2m ago")]
fb = [[0] * 128 for _ in range(64)]
for r, text in enumerate(rows):
    pg = r + (1 if r > 0 else 0)          # main.cpp: oledText(0, r + (r > 0 ? 1 : 0), rows[r])
    for c, ch in enumerate(text[:21]):
        o = ord(ch) if 32 <= ord(ch) <= 126 else ord("?")
        for col in range(5):
            bits = FONT[(o - 32) * 5 + col]
            for bit in range(8):
                if bits >> bit & 1: fb[pg * 8 + bit][c * 6 + col] = 1
d = []
for y in range(64):                        # one path, horizontal runs of lit pixels
    x = 0
    while x < 128:
        if fb[y][x]:
            s = x
            while x < 128 and fb[y][x]: x += 1
            d.append(f"M{s},{y}h{x - s}v1h-{x - s}z")
        else: x += 1
# the screen's active area in the hero drawing: x 18.23, y 8.17, 21.74 x 10.86 (2:1, like 128 x 64)
g = (f'<g id="oled" transform="translate(18.23 8.17) scale({21.74/128:.5f} {10.86/64:.5f})">'
     f'<rect width="128" height="64" fill="#06080b"/><path d="{"".join(d)}" fill="#EAF2FF"/></g>')
html = open(page, encoding="utf-8").read()
if '<g id="oled"' in html:
    html = re.sub(r'<g id="oled".*?</g>', lambda m: g, html, count=1, flags=re.S)
else:   # first run: replace the old hand-drawn text block
    a = html.index('<rect x="18.23" y="8.17" width="21.74" height="10.86" fill="#06080b"/>')
    b = html.index('<path d="M12.65,6.22', a)
    html = html[:a] + g + html[b:]
open(page, "w", encoding="utf-8").write(html)
print("\n".join(rows))
