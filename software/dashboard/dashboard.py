#!/usr/bin/env python3
"""
ReBot — live dashboard for the AutoEco sorting arm.

Serves a small web app on the Raspberry Pi:

    python3 dashboard.py                 # camera + YOLO model (best.pt)
    python3 dashboard.py --demo          # no camera, synthetic feed (for a demo)
    python3 dashboard.py --port 8000 --conf 0.45

Then open  http://<pi-address>:8000  on any phone or laptop on the same network.

Endpoints
    /               the dashboard
    /stream.mjpg    live MJPEG feed
    /api/snapshot   one JPEG frame
    /api/stats      JSON: counts, fps, recent items
    /api/reset      POST, clears the counters

Dependencies: Python standard library + OpenCV, which detect.py already uses.
Nothing else to install.
"""
import argparse
import io
import json
import os
import threading
import time
from collections import Counter, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
CLASSES = ("plastic", "metal", "paper")
CLASS_COLORS = {"plastic": "#38bdf8", "metal": "#a78bfa", "paper": "#fbbf24"}


class State:
    """Everything the page reads. One lock, short critical sections."""

    def __init__(self):
        self.lock = threading.Lock()
        self.counts = Counter({c: 0 for c in CLASSES})
        self.events = deque(maxlen=30)
        self.fps = 0.0
        self.started = time.time()
        self.frame = None          # latest JPEG bytes
        self.frame_id = 0
        self.model_ready = False
        self.camera_ready = False
        self.error = None

    def set_frame(self, jpeg):
        with self.lock:
            self.frame = jpeg
            self.frame_id += 1

    def count(self, cls, conf, pos):
        with self.lock:
            self.counts[cls] += 1
            self.events.appendleft({
                "t": time.time(),
                "cls": cls,
                "conf": round(float(conf), 3),
                "x": None if pos is None else round(float(pos[0]), 1),
                "y": None if pos is None else round(float(pos[1]), 1),
                "n": self.counts[cls],
            })

    def reset(self):
        with self.lock:
            for c in CLASSES:
                self.counts[c] = 0
            self.events.clear()

    def snapshot(self):
        with self.lock:
            return {
                "counts": dict(self.counts),
                "total": sum(self.counts.values()),
                "events": list(self.events),
                "fps": round(self.fps, 1),
                "uptime": int(time.time() - self.started),
                "model": self.model_ready,
                "camera": self.camera_ready,
                "error": self.error,
                "colors": CLASS_COLORS,
            }


STATE = State()


def demo_frame(t, w=960, h=540):
    """Synthetic feed so the page can be shown without the hardware."""
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = (18, 20, 19)
    # table surface
    cv2.rectangle(img, (0, int(h * 0.62)), (w, h), (28, 31, 30), -1)
    for x in range(0, w, 60):
        cv2.line(img, (x, int(h * 0.62)), (x, h), (34, 38, 36), 1)
    # moving items
    for i, cls in enumerate(CLASSES):
        cx = int(w * 0.5 + np.sin(t * 0.6 + i * 2.1) * w * 0.28)
        cy = int(h * 0.72 + np.cos(t * 0.9 + i) * h * 0.06)
        col = tuple(int(CLASS_COLORS[cls][j:j + 2], 16) for j in (5, 3, 1))
        cv2.circle(img, (cx, cy), 34, col, -1)
        cv2.putText(img, cls, (cx - 28, cy + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)
    cv2.putText(img, "DEMO FEED", (24, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (90, 96, 92), 2, cv2.LINE_AA)
    return img


def capture_worker(args):
    cap = None
    if not args.demo:
        cap = cv2.VideoCapture(args.cam)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
        if not cap.isOpened():
            STATE.error = "camera not found - run with --demo to preview the page"
            cap = None

    detector = None
    if not args.demo:
        try:
            from detect import Detector  # same folder as detect.py
            detector = Detector(args.model)
            STATE.model_ready = True
        except Exception as exc:  # noqa: BLE001 - surfaced on the page
            STATE.error = "model not loaded: %s" % exc

    last_count = 0.0
    t0, frames = time.time(), 0
    t = 0.0

    while True:
        if cap is not None:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            STATE.camera_ready = True
        else:
            t += 1 / 20.0
            frame = demo_frame(t)
            STATE.camera_ready = True
            time.sleep(1 / 20.0)

        items = []
        if detector is not None:
            try:
                items = detector.detect(frame) or []
            except Exception as exc:  # noqa: BLE001
                STATE.error = "detect failed: %s" % exc

        # one count per item: a detection that starts after a quiet gap
        now = time.time()
        if items:
            best = max(items, key=lambda d: float(d.get("conf", d.get("confidence", 0))))
            conf = float(best.get("conf", best.get("confidence", 0)))
            cls = str(best.get("cls", best.get("name", ""))).lower()
            if cls in CLASSES and conf >= args.conf and now - last_count > args.cooldown:
                STATE.count(cls, conf, best.get("pos"))
                last_count = now
            for it in items:
                box = it.get("box")
                if not box:
                    continue
                x1, y1, x2, y2 = [int(v) for v in box]
                c = CLASS_COLORS.get(str(it.get("cls", it.get("name", ""))).lower(), "#4ade80")
                col = tuple(int(c[j:j + 2], 16) for j in (5, 3, 1))
                cv2.rectangle(frame, (x1, y1), (x2, y2), col, 2)
        elif args.demo:
            # keep the demo alive: pretend something gets sorted now and then
            if now - last_count > 2.6:
                cls = CLASSES[int(now / 2.6) % len(CLASSES)]
                STATE.count(cls, 0.86 + 0.1 * ((int(now) % 3) / 10.0), (34.0, 21.5))
                last_count = now

        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 78])
        if ok:
            STATE.set_frame(buf.tobytes())

        frames += 1
        if frames % 10 == 0:
            STATE.fps = frames / max(time.time() - t0, 1e-6)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):  # keep the console readable
        pass

    def _send(self, code, body, ctype="text/plain; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            return self._file("index.html", "text/html; charset=utf-8")
        if path == "/api/stats":
            return self._send(200, json.dumps(STATE.snapshot()), "application/json")
        if path == "/api/snapshot":
            with STATE.lock:
                frame = STATE.frame
            if not frame:
                return self._send(503, "no frame yet")
            return self._send(200, frame, "image/jpeg")
        if path == "/stream.mjpg":
            return self._stream()
        if path.startswith("/static/"):
            name = os.path.basename(path)
            ctype = {"css": "text/css; charset=utf-8", "js": "application/javascript; charset=utf-8"}.get(
                name.rsplit(".", 1)[-1], "application/octet-stream")
            return self._file(name, ctype)
        return self._send(404, "not found")

    def do_POST(self):
        if self.path.split("?")[0] == "/api/reset":
            STATE.reset()
            return self._send(200, json.dumps({"ok": True}), "application/json")
        return self._send(404, "not found")

    def _file(self, name, ctype):
        path = os.path.join(STATIC, name)
        if not os.path.exists(path):
            return self._send(404, "missing %s" % name)
        with open(path, "rb") as fh:
            return self._send(200, fh.read(), ctype)

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        last = -1
        try:
            while True:
                with STATE.lock:
                    frame, fid = STATE.frame, STATE.frame_id
                if frame and fid != last:
                    last = fid
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")
                else:
                    time.sleep(0.02)
        except (BrokenPipeError, ConnectionResetError):
            return


def main():
    ap = argparse.ArgumentParser(description="ReBot live dashboard")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--cam", type=int, default=0)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--model", default="best.pt")
    ap.add_argument("--conf", type=float, default=0.45)
    ap.add_argument("--cooldown", type=float, default=1.2, help="seconds before the same item can count again")
    ap.add_argument("--demo", action="store_true", help="synthetic feed, no camera or model")
    args = ap.parse_args()

    threading.Thread(target=capture_worker, args=(args,), daemon=True).start()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print("ReBot dashboard  ->  http://%s:%d" % ("localhost" if args.host in ("0.0.0.0", "") else args.host, args.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
