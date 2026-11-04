#!/usr/bin/env python3
"""Stage ONE age-day of fat-aging videos for the Tierpsy viewer, then clean it up.

  python viewer_day.py build D01[,D02,...] [nproc]   # COMPRESS the day's videos -> ~/Desktop/DTC_viewer/FATaging/D01/<stem>/
  python viewer_day.py clean D01     # delete the day's masked videos + viewer folders (frees ~15 GB)
  python viewer_day.py list D01      # just show what would be built

Only the videos that feed the results tables are included: those linked in tierpsy256/*/links
(the D07 exp12500 run is excluded, as in build_report.py). Each viewer folder holds a copy of
the DT_C metadata_featuresN.hdf5 + a symlink `metadata.hdf5` -> masked video (see PROGRESS 2026-10-10).
Open one with:  python open_viewer.py ~/Desktop/DTC_viewer/FATaging/D01/<stem>   (env `tierpsy`, DISPLAY set)

Source mp4: D01-D04 = the cropped mp4 DT_C ran on; D06+ = raw mp4. Local if present, else /mnt/nas/MAT_recordings.
"""
import glob, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC = "/data/recordings"
NAS = "/mnt/nas/MAT_recordings"
STAGE = os.environ.get("VIEWER_STAGE", f"{REC}/viewer_stage")
OUT = os.path.expanduser("~/Desktop/DTC_viewer/FATaging")
PRESET = os.path.expanduser("~/projects/tierpsy-tracker-1.5/recommended/tierpsy_MAT_35mm_RECOMMENDED.json")


def day_items(day):
    items = []
    for link in sorted(glob.glob(f"{HERE}/tierpsy256/*/links/*_featuresN.hdf5")):
        name = os.path.basename(link)[: -len("_featuresN.hdf5")]
        if f"_{day}_" not in name or "exp12500" in name:
            continue
        feat = os.path.realpath(link)
        cropped = "cropped" in os.path.basename(os.path.dirname(feat))
        m = re.match(r"(\d{8}_\d{4})_", name)
        sess = glob.glob(f"{REC}/{m.group(1)}_FATaging_{day}_*") or glob.glob(f"{REC}/{m.group(1)}_FATaging_{day}*")
        sess_name = os.path.basename(sess[0]) if sess else None
        if sess_name is None:  # local session folder gone: derive from the rename log naming
            sess_name = f"{m.group(1)}_FATaging_{day}_" + re.search(r"_(r\d|exp\d+)$", name).group(1)
        fname = name + ("_cropped.mp4" if cropped else ".mp4")
        cands = [f"{REC}/{sess_name}/{'cropped/' if cropped else ''}{fname}"]
        cands += glob.glob(f"{REC}/hpc_stage_*/*/{fname}")
        cands += [f"{NAS}/{sess_name}/{'cropped/' if cropped else ''}{fname}"]
        src = next((c for c in cands if os.path.exists(c)), None)
        stem = os.path.basename(feat.rsplit("/", 1)[0])  # DT_C result folder = video stem
        items.append(dict(name=name, feat=feat, src=src, cands=cands[0], stem=stem))
    return items


def build(days, nproc=3):
    """days: 'D01' or 'D02,D03,...' (one tierpsy_process over all of them)."""
    days = days.split(",")
    items = [i for d in days for i in day_items(d)]
    missing = [i["name"] for i in items if not i["src"]]
    if missing:
        sys.exit("source mp4 not found for:\n  " + "\n  ".join(missing))
    tag = days[0] if len(days) == 1 else f"{days[0]}-{days[-1]}"
    raw = f"{STAGE}/{tag}/RawVideos"
    mask = f"{STAGE}/{tag}/MaskedVideos"
    os.makedirs(raw, exist_ok=True)
    lst = []
    for i in items:
        link = f"{raw}/{os.path.basename(i['src'])}"
        if not os.path.lexists(link):
            os.symlink(i["src"], link)
        lst.append(link)
    listfile = f"{STAGE}/{tag}/videos.txt"
    open(listfile, "w").write("\n".join(lst) + "\n")
    cmd = ["tierpsy_process", "--video_dir_root", raw, "--mask_dir_root", mask, "--videos_list", listfile,
           "--json_file", PRESET, "--analysis_checkpoints", "COMPRESS", "--end_point", "COMPRESS",
           "--max_num_process", str(nproc), "--tmp_dir_root", f"{STAGE}/{tag}/tmp"]
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    for i in items:
        day = re.search(r"_(D\d+)_", i["name"]).group(1)
        mh = glob.glob(f"{mask}/**/{os.path.splitext(os.path.basename(i['src']))[0]}.hdf5", recursive=True)
        if not mh:
            print("NO MASKED VIDEO for", i["name"]); continue
        d = f"{OUT}/{day}/{i['name']}"
        os.makedirs(d, exist_ok=True)
        shutil.copy(i["feat"], f"{d}/metadata_featuresN.hdf5")
        if os.path.lexists(f"{d}/metadata.hdf5"):
            os.remove(f"{d}/metadata.hdf5")
        os.symlink(mh[0], f"{d}/metadata.hdf5")
    print(f"ready: {OUT}  ({len(items)} videos)")


def clean(day):
    for p in (f"{STAGE}/{day}", f"{OUT}/{day}"):
        if os.path.exists(p):
            print("removing", p)
            shutil.rmtree(p)


if __name__ == "__main__":
    act, day = sys.argv[1], sys.argv[2]
    if act == "list":
        for i in day_items(day):
            print(i["name"], "<-", i["src"] or f"MISSING (looked: {i['cands']})")
    elif act == "build":
        build(day, int(sys.argv[3]) if len(sys.argv) > 3 else 3)
    elif act == "clean":
        clean(day)
