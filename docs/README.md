# Trail Dash Detector web installer

A static site by Rockcat Labs: `index.html` reads `boards.json` and installs `firmware/<id>.bin` through `manifest/<id>.json` with [ESP Web Tools](https://esphome.github.io/esp-web-tools/) (Chrome or Edge on a computer; Web Serial needs https).

## How this branch is built

- This branch is `main` plus a **page commit** ("Web flasher page: ...", this folder's `index.html` and `README.md`), plus at most one **images commit** on top.
- **The page lives here.** It's owned by the web flasher chat, not the firmware source. Edit it on this branch.
- **The images commit comes from the nightly all-boards build on the owner's PC** (`Arduino\TrailDashNightly`, Windows task "Trail Dash nightly build", 11 PM). It holds `boards.json`, `manifest/` and `firmware/`.
- **The Claude task "Detector nightly build report" puts the images commit on.** It rebuilds the branch as main + page commit + new images commit and force-pushes, so old images don't pile up in the repo.
- **The Recommended board** (shown first) is set in `index.html` (`FEATURED`): the Heltec WiFi LoRa 32 V4.

## Publish on GitHub Pages (only when the owner says so)

1. Vendor ESP Web Tools first: copy `dist/web` of `esp-web-tools@10.1.1` into `docs/ewt/`, and point the script tag at `./ewt/install-button.js`. Then every file the installer runs is served from this repository.
2. Repository Settings → Pages → Source: deploy from branch `web-flasher`, folder `/docs`. The installer is then at `https://ratsjelly.github.io/trail-dash/`.

Status: **not published**; GitHub Pages is off.

## Device links and cases (`board-extras.json`)

Owned by the web flasher chat, part of the page commit; the nightly build never touches it.
Per board id: `link` (plain product page), `amazon` (affiliate link to the exact listing we bought, only for boards with a case; shown as "(paid link)" with the Amazon Associate line, and only once `amazonTag` and its `url` are filled in), and `case` (name, description, `files`: [{type: "3MF"|"STL", url}], files go in `docs/cases/`). Every case shows the fit note.

`liveBoards` (in `board-extras.json`): while it lists board ids, the page shows only those boards. Set to the Heltec V4 and the 2.8" CYD (ILI9341) for the first live test (owner, 2026-11-28); empty it to show every board.

**Find my board** (2026-11-29): the visitor picks the USB port. Step 2 (fw 2.19+): the page opens the port at 115200, sends `BOARD?` (up to 3 times in 2.5 s) and reads only the answer `TDD1,board,<id>,<fw>`; a board naming one the page offers is chosen, one naming a board not offered is reported and nothing is guessed. Otherwise (older firmware, a blank board, a busy port, or id `unknown`) the page falls back to the port's USB vendor:product ID matched against `usb` in `board-extras.json` (among the boards shown). Nothing else is sent to or read from the board. Add IDs there as more boards go live; a shared ID (e.g. the CH340 on many CYDs) lists every board that uses it, and the page then outlines those boards instead of choosing one.
