# Trail Dash tested radios

The list of radios confirmed working in the Trail Dash app. The app reads `tested-radios.json` once a day (or right away with Refresh in Settings > Radio > Online commands). A radio listed here loses its Beta tag for everyone, with no app update.

## Confirmed working

| Radio | Used for | Confirmed |
|---|---|---|
| Kenwood TH-D75 | Radio control (scan, control head) and programming (CHIRP) | 2026 |
| Baofeng BF-F8HP Pro | Programming (read and write channels) | 2026-11-28 read on a real radio; writing confirmed 2026-12-10 |

## Files

- `tested-radios.json`: the list the app reads. `control` holds radio-control model ids; `chirp` holds CHIRP keys (the id in brackets in a "Works on my radio" email).
- `radios.json`: online radio settings and commands for radio families the app already supports.
