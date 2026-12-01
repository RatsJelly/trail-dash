#!/usr/bin/env python3
"""Redraw the Heltec V4 OLED in docs/index.html's hero picture from the firmware itself (owner, 2026-11-30 7:05 PM:
keep the screen true to the real V4 output; 7:57 PM: keep it up to date with what the detector would actually show).

Usage: python3 tools/oled_hero.py <firmware/detector> <fw version> [docs/index.html]

fw 2.55+ draws the V4 screen with v4/oledui (title bar, icons, big counts). This compiles the firmware's own
v4/oled.cpp + v4/oledui.cpp on the host with tools/oled_hero_dump.cpp (the sim's stubs, as sim/run.sh does), renders
the summary page (uiStatus page 0) with sample values taken through statusInput()'s rules for a Heltec V4, and puts
the 128 x 64 SSD1306 buffer into the picture pixel for pixel. Re-run it whenever the V4 version shown on the page,
v4/oledui.cpp, v4/oled.cpp or statusInput() changes.
"""
import os, re, subprocess, sys, tempfile
fwdir, fw = sys.argv[1], sys.argv[2]
page = sys.argv[3] if len(sys.argv) > 3 else "docs/index.html"
src = os.path.join(fwdir, "src"); sim = os.path.join(fwdir, "sim")
harness = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oled_hero_dump.cpp")
with tempfile.TemporaryDirectory() as t:
    exe = os.path.join(t, "dump")
    subprocess.run(["g++", "-std=gnu++17", "-w", "-DTD_HOST", "-I", os.path.join(sim, "stub"), "-I", src,
                    "-I", os.path.join(src, "core"), harness, os.path.join(src, "v4", "oled.cpp"),
                    os.path.join(src, "v4", "oledui.cpp"), os.path.join(src, "v4", "minitft.cpp"), "-o", exe], check=True)
    buf = subprocess.run([exe, fw], check=True, capture_output=True).stdout
assert len(buf) == 1024, len(buf)
on = lambda x, y: (buf[(y >> 3) * 128 + x] >> (y & 7)) & 1
d = []
for y in range(64):                        # one path, horizontal runs of lit pixels
    x = 0
    while x < 128:
        if on(x, y):
            s = x
            while x < 128 and on(x, y): x += 1
            d.append(f"M{s},{y}h{x - s}v1h-{x - s}z")
        else: x += 1
# the screen's active area in the hero drawing: x 18.23, y 8.17, 21.74 x 10.86 (2:1, like 128 x 64)
g = (f'<g id="oled" transform="translate(18.23 8.17) scale({21.74/128:.5f} {10.86/64:.5f})">'
     f'<rect width="128" height="64" fill="#06080b"/><path d="{"".join(d)}" fill="#EAF2FF"/></g>')
html = open(page, encoding="utf-8").read()
html = re.sub(r'<g id="oled".*?</g>', lambda m: g, html, count=1, flags=re.S)
open(page, "w", encoding="utf-8").write(html)
for y in range(64): print("".join("#" if on(x, y) else "." for x in range(128)))
