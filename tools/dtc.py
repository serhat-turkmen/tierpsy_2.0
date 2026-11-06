#!/usr/bin/env python3
"""dtc: analyse MAT-rig videos with Tierpsy 2.0 (DeepTangle-Crawling) on Cheaha.

  python tools/dtc.py check   <video_folder>
  python tools/dtc.py submit  <video_folder> --session NAME  [--yes]
  python tools/dtc.py status  --session NAME
  python tools/dtc.py pull    --session NAME
  python tools/dtc.py summary --session NAME  [--out DIR]   (plate + per-worm, 256 + 16 features)
  python tools/dtc.py view    --session NAME  [--video TEXT]

Defaults are the MAT-validation settings for day-1 adults on the MAT rig (11.12 um/px):
params/MAT_NN_raw_bg_sf09.json = scale_factor 0.9, background removal on.  Raw .mp4 only (not masked .hdf5).
Settings that differ per person (environment variables):
  DTC_USER        Cheaha user name                       (default: turkmen)
  DTC_LOCAL_ROOT  where `pull` puts results on this PC   (default: ~/DT_C_results)
Needs: ffprobe (for check), ssh access to Cheaha (approve Duo first: ssh <user>@cheaha.rc.uab.edu true),
conda env `tierpsy` (summary, view).  Step-by-step guide: notes/STUDENT_GUIDE_DTC.md
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = os.environ.get("DTC_USER", "turkmen")
HOST = f"{USER}@cheaha.rc.uab.edu"
REMOTE_ROOT = f"/scratch/{USER}/RawVideos_new"
LOCAL_ROOT = os.path.expanduser(os.environ.get("DTC_LOCAL_ROOT", "~/DT_C_results"))
TIERPSY_PY = os.path.expanduser("~/miniconda3/envs/tierpsy/bin/python")
SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,60}$")


def clean_env():
    env = dict(os.environ); env.pop("LD_LIBRARY_PATH", None)   # conda's libs break system ffprobe/ssh
    return env


def probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,r_frame_rate,nb_frames,duration", "-of", "json", path],
                             capture_output=True, text=True, env=clean_env(), timeout=60)
        s = json.loads(out.stdout)["streams"][0]
        num, den = s["r_frame_rate"].split("/"); fps = float(num) / float(den)
        nfr = int(s["nb_frames"]) if s.get("nb_frames", "N/A") != "N/A" else int(float(s["duration"]) * fps)
        return dict(w=int(s["width"]), h=int(s["height"]), fps=fps, frames=nfr)
    except Exception as e:
        return dict(error=str(e)[:80])


def find_videos(folder):
    return sorted(glob.glob(os.path.join(folder, "**", "*.mp4"), recursive=True))


def check(folder):
    folder = os.path.abspath(os.path.expanduser(folder))
    vids = find_videos(folder)
    if not vids:
        print(f"no .mp4 files under {folder}"); masked = glob.glob(os.path.join(folder, "**", "*.hdf5"), recursive=True)
        if masked: print("  found .hdf5 files: DT_C needs the raw .mp4 videos, not masked hdf5.")
        return None
    print(f"{len(vids)} videos under {folder}\n")
    print(f"{'video':58s} {'size':>9s} {'fps':>5s} {'frames':>7s} {'min':>5s} {'GB':>5s}")
    total_gb, warn, specs, stems = 0.0, [], set(), {}
    for v in vids:
        p = probe(v); gb = os.path.getsize(v) / 1e9; total_gb += gb; rel = os.path.relpath(v, folder)
        if "error" in p:
            print(f"{rel[:58]:58s}  UNREADABLE ({p['error']})"); warn.append(f"cannot read {rel}"); continue
        print(f"{rel[-58:]:58s} {p['w']}x{p['h']:<4d} {p['fps']:5.1f} {p['frames']:7d} {p['frames'] / p['fps'] / 60:5.1f} {gb:5.2f}")
        specs.add((p["w"], p["h"], round(p["fps"], 1)))
        if abs(p["fps"] - 25) > 0.6: warn.append(f"{rel}: {p['fps']:.1f} fps (MAT rig records 25 fps)")
        if gb < 0.01: warn.append(f"{rel}: very small file ({gb * 1000:.1f} MB), recording may be cut short")
        stems.setdefault(re.sub(r"_cropped$", "", os.path.splitext(os.path.basename(v))[0]), []).append(rel)
    dup = {k: v for k, v in stems.items() if len(v) > 1}
    for k, v in dup.items(): warn.append(f"same video twice ({k}): {', '.join(v)}  -> keep only one copy (cropped OR full frame)")
    ws = [x[0] for x in specs]; fp = {x[2] for x in specs}   # cropped videos differ by ~1% per camera: that is normal
    if len(fp) > 1 or (ws and max(ws) / min(ws) > 1.1):
        warn.append(f"videos differ a lot in size or fps: {sorted(specs)}  -> are they all from the same rig setup?")
    print(f"\ntotal {total_gb:.1f} GB")
    if warn:
        print("\nCHECK THESE BEFORE SUBMITTING:"); [print("  -", w) for w in warn]
    else:
        print("\nlooks fine")
    return dict(videos=vids, gb=total_gb, warnings=warn)


def run(cmd, **kw):
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=REPO, env=clean_env(), **kw)


def need_session(a):
    if not a.session or not SESSION_RE.match(a.session):
        sys.exit("give a session name with --session (letters, digits, _ . -; at least 3 characters), e.g. --session Student_N2_D1_20261104")
    return a.session


def submit(a):
    sess = need_session(a); info = check(a.folder)
    if not info: sys.exit(1)
    if info["warnings"] and not a.yes:
        if input("\nThere are warnings above. Continue anyway? [y/N] ").strip().lower() != "y": sys.exit("stopped")
    print(f"\nThis uploads {len(info['videos'])} videos ({info['gb']:.1f} GB) to Cheaha as session '{sess}' and submits the jobs.")
    if not a.yes and input("Go ahead? [y/N] ").strip().lower() != "y": sys.exit("stopped")
    rc = run(["bash", "hpc/submit_new_recording.sh", "--local-src", os.path.abspath(os.path.expanduser(a.folder)), "--session", sess,
              "--host", HOST, "--remote-root", REMOTE_ROOT])
    if rc == 0: print(f"\nNext: python tools/dtc.py status --session {sess}")
    sys.exit(rc)


def status(a):
    sys.exit(run(["bash", "hpc/status_session.sh", "--session", need_session(a), "--user", USER, "--host", HOST, "--remote-root", REMOTE_ROOT]))


def pull(a):
    sess = need_session(a)
    rc = run(["bash", "hpc/sync_dtc_results.sh", "--session", sess, "--host", HOST, "--remote-root", REMOTE_ROOT, "--local-dest-root", LOCAL_ROOT])
    if rc == 0: print(f"\nNext: python tools/dtc.py view --session {sess}    then    python tools/dtc.py summary --session {sess}")
    sys.exit(rc)


def features_files(sess):
    return sorted(glob.glob(os.path.join(LOCAL_ROOT, sess, "Results_NN", "**", "metadata_featuresN.hdf5"), recursive=True))


def summary(a):
    """Tierpsy feature summaries: plate level and individual-worm level, 256 and 16 features -> out/{plate,worm}_{256,16}/"""
    sess = need_session(a); fs = features_files(sess)
    if not fs: sys.exit(f"no metadata_featuresN.hdf5 under {LOCAL_ROOT}/{sess}/Results_NN  (run `pull` first, and check `status`)")
    out = os.path.abspath(os.path.expanduser(a.out)) if a.out else os.path.join(LOCAL_ROOT, sess, "summary")
    code = f"""
import os, glob, shutil, sys
from tierpsy.summary.collect import calculate_summaries
fs = {fs!r}; out = {out!r}; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for level, stype in (('plate', 'plate'), ('worm', 'trajectory')):
    for nfeat in ('256', '16'):
        links = os.path.join(out, f'{{level}}_{{nfeat}}'); os.makedirs(links)
        for f in fs:
            stem = os.path.basename(os.path.dirname(f)); stem = stem[:-8] if stem.endswith('_cropped') else stem
            os.symlink(f, os.path.join(links, stem + '_featuresN.hdf5'))
        calculate_summaries(root_dir=links, feature_type='tierpsy', summary_type=stype, is_manual_index=False, abbreviate_features=False,
            dorsal_side_known=False, select_feat='tierpsy_' + nfeat, n_parallel=2, filter_time_min='250', filter_travel_min='',
            filter_time_units='frame_numbers', filter_distance_units='microns', filter_length_min='700', filter_length_max='3000',
            filter_width_min='', filter_width_max='')
        for p in glob.glob(os.path.join(links, '*summary*.csv')): os.replace(p, os.path.join(out, f'{{level}}_{{nfeat}}_' + os.path.basename(p)))
        shutil.rmtree(links, ignore_errors=True)
print('summary files:'); [print('  ', p) for p in sorted(glob.glob(os.path.join(out, '*summary*.csv')))]
"""
    print(f"summarising {len(fs)} videos: plate and per-worm tables, Tierpsy-256 and Tierpsy-16 (tracks >= 250 frames, worm length 700-3000 um)")
    sys.exit(subprocess.call([TIERPSY_PY, "-c", code], env=clean_env()))


def view(a):
    sess = need_session(a); fs = features_files(sess)
    if a.video: fs = [f for f in fs if a.video in f]
    if not fs: sys.exit("no matching results (run `pull` first)")
    if not os.environ.get("DISPLAY"): sys.exit("no display: run this on the computer's own screen, not over a plain ssh session")
    print("opening", fs[0], f"({len(fs)} matching; use --video TEXT to choose)")
    sys.exit(subprocess.call([TIERPSY_PY, os.path.join(REPO, "fat_aging", "open_viewer.py"), fs[0]], env=clean_env()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, folder in (("check", None, True), ("submit", submit, True), ("status", status, False), ("pull", pull, False),
                             ("summary", summary, False), ("view", view, False)):
        p = sp.add_parser(name)
        if folder: p.add_argument("folder")
        if name != "check": p.add_argument("--session")
        if name == "submit": p.add_argument("--yes", action="store_true")
        if name == "summary": p.add_argument("--out")
        if name == "view": p.add_argument("--video")
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    if a.cmd == "check": check(a.folder)
    else: a.fn(a)


if __name__ == "__main__":
    main()
