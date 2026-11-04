#!/usr/bin/env python3
"""Make small 25 fps H.264 proxies (1280 px long side, keyframe every 1 s) of every analysed fat-aging video
for the QC viewer. Output: /home/serhat/viewer_proxies/<name>.mp4 (skips existing). GPU 1 NVENC encode.
  python make_proxies.py [nworkers]"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from viewer_day import day_items

OUT = "/home/serhat/viewer_proxies"


def make(item):
    out = f"{OUT}/{item['name']}.mp4"
    if os.path.exists(out):
        return item["name"], "exists"
    tmp = out + ".part.mp4"
    cmd = ["/usr/bin/ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-hwaccel_device", "1", "-i", item["src"],
           "-vf", "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'", "-c:v", "h264_nvenc", "-gpu", "1",
           "-preset", "p4", "-cq", "30", "-g", "25", "-an", "-pix_fmt", "yuv420p", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        os.replace(tmp, out)
        return item["name"], "ok"
    return item["name"], "FAILED " + r.stderr[-200:]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    items = [i for d in ("D01", "D02", "D03", "D04", "D06", "D07", "D08", "D09") for i in day_items(d) if i["src"]]
    print(len(items), "videos", flush=True)
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as ex:
        for n, s in ex.map(make, items):
            print(n, s, flush=True)
