#!/usr/bin/env python3
"""Rename fat-strain aging recordings to the project naming scheme.

Scheme
  session folder: <date>_<HHMM>_FATaging_D<age:02d>_r<round>
  video file:     <rig prefix YYYYMMDD_HHMM_<serial>_<pos>>_<strain>_D<age:02d>_r<round>.mp4
  strains:        N2, FAT-1, FAT-4

Rig sidecars (*_timestamps.json, *_ffmpeg.log) keep their original names: they only
carry the rig prefix. Inside each session, metadata.csv gets the new filenames plus
strain/stage columns, and session_metadata.json gets the new session name/dir.

Dry run by default; pass --apply to rename. Every rename is appended to
RENAME_LOG so old names stay traceable.

  python fat_aging/rename_fat_aging.py            # dry run
  python fat_aging/rename_fat_aging.py --apply
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("/data/recordings")
RENAME_LOG = Path(__file__).resolve().parent / "rename_log_fat_aging.csv"

# old session folder -> (age_days, round, {camera position: strain})
SESSIONS = {
    "20261010_120416_fat strains D1": (1, 1, {"TL": "N2", "TM": "FAT-1", "BM": "FAT-4"}),
    "20261010_121709_fat strains D1": (1, 2, {"TL": "FAT-1", "TM": "FAT-4", "BM": "N2"}),
    "20261010_122341_fat strains D1": (1, 3, {"TL": "FAT-4", "TM": "N2", "BM": "FAT-1"}),
    "20261011_102158_fat strains day 2": (2, 1, {"TL": "FAT-1", "TM": "N2", "BM": "FAT-4"}),
    "20261011_102847_fat strains day 2 r2": (2, 2, {"TL": "N2", "TM": "FAT-4", "BM": "FAT-1"}),
    # r3 strains inferred (Latin square) -- confirm before --apply
    "20261011_103459_fat strains day 2 r3": (2, 3, {"TL": "FAT-4", "TM": "FAT-1", "BM": "N2"}),
    # D3 strains read directly from the (messy D3/DAY3/R1-3) original filenames
    "20261012_065549_Fat_aging_D3": (3, 1, {"TL": "N2", "TM": "FAT-4", "BM": "FAT-1"}),
    "20261012_070425_Fat_aging_DAY3_R2": (3, 2, {"TL": "FAT-1", "TM": "N2", "BM": "FAT-4"}),
    "20261012_071933_Fat_aging_DAY3_R3": (3, 3, {"TL": "FAT-1", "TM": "FAT-4", "BM": "N2"}),
    # D4: the MAT app did not save the strains (see PROGRESS.md 2026-10-13); given by Serhat
    "20261013_104342_Fatging_Day4": (4, 2, {"TL": "N2", "TM": "FAT-4", "BM": "FAT-1"}),
    # D4 r1 re-recorded (the 10:35 take was discarded: strains uncertain)
    "20261013_105433_Fatging_Day4": (4, 1, {"TL": "FAT-4", "TM": "N2", "BM": "FAT-1"}),
    "20261013_110331_Fatging_Day4": (4, 3, {"TL": "FAT-4", "TM": "FAT-1", "BM": "N2"}),   # applied once recording finished
    # D6: rig BL/BR/BM; strains from the (agreeing) metadata.csv + filenames written by the recorder
    "20261015_140613_Serhat_FATaging_R1_D06": (6, 1, {"BL": "N2", "BR": "FAT-4", "BM": "FAT-1"}),
    "20261015_141557_Serhat_FATaging_R2_D06": (6, 2, {"BL": "FAT-4", "BR": "FAT-1", "BM": "N2"}),
    "20261015_142430_Serhat_FATaging_R3_D06": (6, 3, {"BL": "FAT-1", "BR": "N2", "BM": "FAT-4"}),
    # D7 (2026-10-16): exposure test, same plates filmed twice; label = exposure in us (round slot holds a string).
    # Strains from the recorder's metadata.csv (lowercase there); its stage said "Fay6"/"day6" (stale), folder + date say D7.
    "20261016_122813_Serhat_FATaging_D7": (7, "exp12500", {"BL": "FAT-4", "BM": "FAT-1", "BR": "N2"}),
    # D7 rotation rounds recorded with the new recorder via record_6cameras.py (standard exposure 9000 us)
    "20261016_133617_Serhat_FATaging_D07_R1": (7, 1, {"BL": "N2", "BM": "FAT-1", "BR": "FAT-4"}),
    "20261016_140731_Serhat_FATaging_D07_R3": (7, 3, {"BL": "FAT-1", "BM": "FAT-4", "BR": "N2"}),
    # D8 (2026-10-17): rotation rounds, standard exposure 9000 us, new recorder
    "20261017_165446_Serhat_FATaging_D08_R1": (8, 1, {"BL": "N2", "BM": "FAT-1", "BR": "FAT-4"}),
    "20261017_170141_Serhat_FATaging_D08_R2": (8, 2, {"BL": "FAT-4", "BM": "N2", "BR": "FAT-1"}),
    "20261017_170826_Serhat_FATaging_D08_R3": (8, 3, {"BL": "FAT-1", "BM": "FAT-4", "BR": "N2"}),
    # D9 (2026-10-18): rotation rounds, standard exposure 9000 us, new recorder (zoom/focus adjusted before r1; scale unchanged)
    "20261018_121208_Serhat_FATaging_D09_R1": (9, 1, {"BL": "N2", "BM": "FAT-1", "BR": "FAT-4"}),
    "20261018_121843_Serhat_FATaging_D09_R2": (9, 2, {"BL": "FAT-4", "BM": "N2", "BR": "FAT-1"}),
    "20261018_123141_Serhat_FATaging_D09_R3": (9, 3, {"BL": "FAT-1", "BM": "FAT-4", "BR": "N2"}),
    "20261016_123418_Serhat_FATaging_D7": (7, "exp9000", {"BL": "FAT-4", "BM": "FAT-1", "BR": "N2"}),
}

# rig prefix: 20261011_1028_44_TL
PREFIX = re.compile(r"^(\d{8}_\d{4}_\d+_(TL|TM|TR|BL|BM|BR))(?:_.*)?$")


def plan_session(old_name, age, rnd, strains):
    old_dir = ROOT / old_name
    first = sorted(old_dir.glob("2026*_*.mp4"))
    if not first:
        sys.exit(f"no videos in {old_dir}")
    date, hm = PREFIX.match(first[0].stem).group(1).split("_")[:2]
    lab = rnd if isinstance(rnd, str) else f"r{rnd}"
    new_name = f"{date}_{hm}_FATaging_D{age:02d}_{lab}"
    tag = lambda s: f"{s}_D{age:02d}_{lab}"

    ops = []  # (old_path, new_path) relative to ROOT, files only, folder rename last
    vids = {}  # pos -> (old_stem, new_stem)
    for mp4 in sorted(old_dir.glob("2026*.mp4")):
        m = PREFIX.match(mp4.stem)
        prefix, pos = m.group(1), m.group(2)
        new_stem = f"{prefix}_{tag(strains[pos])}"
        vids[pos] = (mp4.stem, new_stem, prefix)
        ops.append((mp4, mp4.with_name(new_stem + ".mp4")))
    crop = old_dir / "cropped"
    if crop.is_dir():
        for f in sorted(crop.iterdir()):
            for pos, (old_stem, new_stem, _) in vids.items():
                if f.name.startswith(old_stem + "_"):
                    ops.append((f, f.with_name(new_stem + f.name[len(old_stem):])))
    return old_dir, ROOT / new_name, ops, vids, age


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    pending = {n: v for n, v in SESSIONS.items() if (ROOT / n).is_dir()}
    skipped = set(SESSIONS) - set(pending)
    if skipped:
        print(f"[skip] already renamed previously: {sorted(skipped)}")
    plans = [plan_session(n, *v) for n, v in pending.items()]

    # collision / sanity checks
    dests = [d for _, d, *_ in plans]
    if len(set(dests)) != len(dests):
        sys.exit("duplicate destination session names")
    for old_dir, new_dir, ops, vids, _ in plans:
        if new_dir.exists() and new_dir != old_dir:
            sys.exit(f"destination exists: {new_dir}")
        for o, n in ops:
            if n.exists() and n != o:
                sys.exit(f"destination exists: {n}")

    log_rows = []
    for old_dir, new_dir, ops, vids, age in plans:
        print(f"\n{old_dir.name}\n  -> {new_dir.name}")
        for o, n in ops:
            print(f"     {o.relative_to(old_dir)}  ->  {n.relative_to(old_dir)}")
            log_rows.append((str(o), str(new_dir / n.relative_to(old_dir))))
        log_rows.append((str(old_dir), str(new_dir)))

    if not args.apply:
        print("\n[dry run] nothing changed. Re-run with --apply.")
        return

    for old_dir, new_dir, ops, vids, age in plans:
        for o, n in ops:
            o.rename(n)

        # metadata.csv: new filenames + strain/stage
        mcsv = old_dir / "metadata.csv"
        rows = list(csv.DictReader(mcsv.open()))
        fields = list(rows[0].keys())
        by_prefix = {p: (ns, pos) for pos, (os_, ns, p) in vids.items()}
        strain_of = {pos: SESSIONS[old_dir.name][2][pos] for pos in vids}
        for r in rows:
            prefix = PREFIX.match(r["filename"][:-4]).group(1)
            ns, pos = by_prefix[prefix]
            r["filename"] = ns + ".mp4"
            r["strain"] = strain_of[pos]
            r["stage"] = f"D{age:02d}"
        with mcsv.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

        # session_metadata.json
        sj = old_dir / "session_metadata.json"
        meta = json.loads(sj.read_text())
        meta["session"] = new_dir.name
        meta["session_dir"] = str(new_dir)
        meta.setdefault("experiment", {})["name"] = new_dir.name
        sj.write_text(json.dumps(meta, indent=2) + "\n")

        old_dir.rename(new_dir)

    RENAME_LOG.parent.mkdir(exist_ok=True)
    new_file = not RENAME_LOG.exists()
    with RENAME_LOG.open("a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["old_path", "new_path"])
        w.writerows(log_rows)
    print(f"\nDone. Log: {RENAME_LOG}")


if __name__ == "__main__":
    main()
