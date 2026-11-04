#!/usr/bin/env python3
"""Egg labelling tool for the fat-aging videos (env `tierpsy`; stdlib server, no extra packages).
  python fat_aging/eggs/egg_label_server.py [port=8765]   ->  open http://localhost:8765
Tile by tile, as a looping clip: 'timelapse' = 60 frames spread over the whole video (worms move, eggs stay put),
'real time' = 50 consecutive frames (2 s) from the middle, or the still worm-free median of the 60 frames.
Click = egg (number keys 2-9 first = a clump of that many eggs). Labels save on every change to eggs/labels/<video>.json
with full-resolution pixel coordinates; reviewed windows are saved as [x, y, size] (a reviewed window with no marks = 0 eggs).
Zoom 1x = full resolution (1024 px window), 2x = 512 px, 4x = 256 px."""
import os, sys, json, glob, threading, subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from viewer_day import day_items
LAB = f"{HERE}/labels"; CACHE = os.path.expanduser("~/egg_label_cache"); os.makedirs(CACHE, exist_ok=True)
TILE = 256
VIDEOS = {i["name"]: i["src"] for d in ("D01", "D02", "D03", "D04", "D06", "D07", "D08", "D09") for i in day_items(d)}
LOCK = threading.Lock(); IMGS = {}   # only the current video is kept in memory (~0.8 GB of frames)

def prep(name):
    """median + middle frame (grayscale), cached as png; tiles that are inside the plate"""
    with LOCK:
        if name in IMGS: return IMGS[name]
        IMGS.clear()
        cap = cv2.VideoCapture(VIDEOS[name]); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); tl = []
        for k in np.linspace(0, n - 1, 60).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, im = cap.read()
            if ok: tl.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
        cap.set(cv2.CAP_PROP_POS_FRAMES, n // 2); rt = []
        for _ in range(50):
            ok, im = cap.read()
            if ok: rt.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
        tl, rt = np.array(tl), np.array(rt); med_p = f"{CACHE}/{name}_median.png"
        if not os.path.exists(med_p): cv2.imwrite(med_p, np.median(tl, 0).astype(np.uint8))
        med = cv2.imread(med_p, 0); frm = tl[len(tl) // 2]
        H, W = med.shape
        tiles = tiles_for(med, TILE)
        IMGS[name] = dict(median=med, frame=frm, tl=tl, rt=rt, W=W, H=H, tiles=tiles); return IMGS[name]

def tiles_for(med, size):
    """view windows of `size` px on a grid, skipping windows mostly outside the plate"""
    H, W = med.shape
    return [[x, y] for y in range(0, H, size) for x in range(0, W, size) if (med[y:y + size, x:x + size] > 40).mean() > 0.3]

def sprite_png(name, mode, x, y, contrast, size=TILE):
    """all frames of one tile stacked vertically in one PNG; the page animates it"""
    d = prep(name); st = d["tl" if mode == "tl" else "rt"][:, y:y + size, x:x + size]
    if contrast:
        cl = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4)); st = np.array([cl.apply(f) for f in st])
    return cv2.imencode(".png", st.reshape(-1, st.shape[2]))[1].tobytes()

def crop_png(name, kind, x, y, contrast, size=TILE):
    d = prep(name); im = d["median" if kind == "median" else "frame"][y:y + size, x:x + size]
    if contrast: im = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4)).apply(im)
    return cv2.imencode(".png", im)[1].tobytes()

SUGG = {}   # video -> "computing" | "error: ..."   (finished = the cache file exists)
PY_NN = os.path.expanduser("~/miniconda3/envs/deep-pose-tracker/bin/python")

def suggest(name):
    """egg suggestions from the heatmap U-Net: cached next to the median; computed once per video in a background process (GPU 1)"""
    f = f"{CACHE}/{name}_unet.json"
    if os.path.exists(f): return dict(status="ready", **json.load(open(f)))
    if SUGG.get(name) == "computing": return dict(status="computing")
    if SUGG.get(name, "").startswith("error"): return dict(status=SUGG[name])
    SUGG[name] = "computing"
    def work():
        try:
            prep(name)   # makes the median image if needed
            env = dict(os.environ, CUDA_VISIBLE_DEVICES="1"); env.pop("LD_LIBRARY_PATH", None)
            r = subprocess.run([PY_NN, f"{HERE}/yolo/prelabel_cli.py", name], env=env, capture_output=True, text=True, timeout=900)
            SUGG[name] = "ready" if r.returncode == 0 else "error: " + (r.stderr.strip().splitlines() or ["failed"])[-1][:200]
        except Exception as e: SUGG[name] = f"error: {e}"
    threading.Thread(target=work, daemon=True).start(); return dict(status="computing")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype="application/json", code=200):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        elif isinstance(body, str): body = body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/": return self.send(open(f"{HERE}/egg_label.html").read(), "text/html; charset=utf-8")
        if u.path == "/api/videos":
            out = []
            for n in VIDEOS:
                p = f"{LAB}/{n}.json"; L = json.load(open(p)) if os.path.exists(p) else {}
                out.append(dict(name=n, eggs=sum(e["n"] for e in L.get("eggs", [])), reviewed=len(L.get("reviewed_tiles", []))))
            return self.send(out)
        if u.path == "/api/prep":
            d = prep(q["v"]); size = int(q.get("s", TILE))
            return self.send(dict(W=d["W"], H=d["H"], tile=size, tiles=tiles_for(d["median"], size)))
        if u.path == "/api/labels":
            p = f"{LAB}/{q['v']}.json"
            return self.send(json.load(open(p)) if os.path.exists(p) else dict(video=q["v"], eggs=[], reviewed_tiles=[]))
        if u.path == "/api/suggest" and q.get("v") in VIDEOS: return self.send(suggest(q["v"]))
        if u.path == "/sprite":
            return self.send(sprite_png(q["v"], q.get("m", "tl"), int(q["x"]), int(q["y"]), q.get("c") == "1", int(q.get("s", TILE))), "image/png")
        if u.path == "/img":
            return self.send(crop_png(q["v"], q.get("k", "median"), int(q["x"]), int(q["y"]), q.get("c") == "1", int(q.get("s", TILE))), "image/png")
        self.send({"error": "not found"}, code=404)
    def do_POST(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/api/labels" and q.get("v") in VIDEOS:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            data.update(video=q["v"], source=VIDEOS[q["v"]], image="timelapse 60 frames / real time 50 frames / median")
            tmp = f"{LAB}/{q['v']}.json.tmp"; json.dump(data, open(tmp, "w"), indent=1); os.replace(tmp, f"{LAB}/{q['v']}.json")
            return self.send({"ok": True, "eggs": sum(e["n"] for e in data["eggs"])})
        self.send({"error": "bad request"}, code=400)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"egg labelling: http://localhost:{port}  ({len(VIDEOS)} videos; labels -> {LAB})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
