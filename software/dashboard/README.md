# ReBot dashboard

A live web dashboard for the AutoEco sorting arm. It runs on the Raspberry Pi
next to `detect.py` and opens in any browser on the same network.

![dashboard](docs/screenshot.png)

## What it shows

- the camera feed, live (MJPEG, no plugins)
- how many items were sorted this session, per class (plastic / metal / paper)
- activity over the last 60 seconds
- the most recent items with confidence and position in cm
- whether the model and the camera are up, and the capture rate

## Run it

```bash
python3 dashboard.py                       # camera + best.pt
python3 dashboard.py --demo                # no camera needed, synthetic feed
python3 dashboard.py --port 8000 --conf 0.45
```

Then open `http://<pi-address>:8000`.

Put `dashboard.py` in the same folder as `detect.py` so it can import the
`Detector` class. `best.pt` must be next to it, or pass `--model /path/best.pt`.

## No new dependencies

Python standard library plus OpenCV, which the rest of the project already uses.
Nothing to install.

## Endpoints

| Path | What it returns |
| --- | --- |
| `/` | the dashboard |
| `/stream.mjpg` | live MJPEG feed |
| `/api/snapshot` | one JPEG frame |
| `/api/stats` | counts, fps, uptime, recent items (JSON) |
| `/api/reset` | POST, clears the counters |

## How counting works

`detect.py` returns the items in a frame. The dashboard counts an item when a
detection appears after a quiet gap of `--cooldown` seconds (1.2 by default),
so one bottle moving across the table counts once, not thirty times a second.
Raise the cooldown if the arm is slow, lower it if items arrive quickly.

## Files

```
dashboard.py          server, camera loop, counting
static/index.html     page structure
static/style.css      styling
static/app.js         polls /api/stats and paints the page
```
