#!/usr/bin/env python3
"""Tierpsy 256 feature summary (one row per video) for the fat-aging study.

Symlinks every result's metadata_featuresN.hdf5 into one flat dir as <video>_featuresN.hdf5 (the layout
tierpsy's calculate_summaries expects) and runs the plate-level `tierpsy_256` summary. Run with the `tierpsy` env:
  ~/miniconda3/envs/tierpsy/bin/python fat_aging/feature_summary_256.py
Output: fat_aging/tierpsy256/<group>/{features,filenames}_summary_tierpsy_256_*.csv
Adults only: per-worm mean length >= 1000 um from D03 on (progeny crowd the plates; adults are >1 mm);
D01-D02 worms are young adults (0.8-1.15 mm), so those two days use >= 700 um (still drops larvae).
Result sessions per age day match build_features_table.py (scale_factor follows worm age).
"""
import glob, os, re
from tierpsy.summary.collect import calculate_summaries

ROOT = "/data/recordings/DT_C_new"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tierpsy256")
PATS = ["FATaging_D01_*_cropped", "FATaging_D02_*_cropped_sf085", "FATaging_D03_*_cropped_sf072",
        "FATaging_D04_*_cropped_sf070", "FATaging_D06_*_sf072", "FATaging_D07_*_sf072", "FATaging_D07rot_*_sf072", "FATaging_D08_*_sf072", "FATaging_D09_*_sf072"]
NAME = re.compile(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D(\d+)_")

import shutil
shutil.rmtree(OUT, ignore_errors=True)
GROUPS = {"d01_d02": ("700", lambda a: a <= 2), "d03_plus": ("1000", lambda a: a >= 3)}   # name: (min length um, age test)
for name, (lmin, test) in GROUPS.items():
    links = os.path.join(OUT, name, "links")
    os.makedirs(links, exist_ok=True)
    n = 0
    for pat in PATS:
        for d in sorted(glob.glob(f"{ROOT}/{pat}/Results_NN/*")):
            f = f"{d}/metadata_featuresN.hdf5"
            m = NAME.search(os.path.basename(d))
            if m and os.path.exists(f) and test(int(m.group(3))):
                dst = f"{links}/{os.path.basename(d).replace('_cropped', '')}_featuresN.hdf5"
                if not os.path.lexists(dst):
                    os.symlink(f, dst)
                n += 1
    print(f"{name}: {n} videos linked, adults >= {lmin} um", flush=True)
    # tracks >= 250 frames (10 s) and per-worm mean length >= lmin; width filter off (DT_C has no width_midbody)
    calculate_summaries(root_dir=links, feature_type="tierpsy", summary_type="plate", is_manual_index=False,
                        abbreviate_features=False, dorsal_side_known=False, select_feat="tierpsy_256", n_parallel=8,
                        filter_time_min="250", filter_travel_min="", filter_time_units="frame_numbers",
                        filter_distance_units="microns", filter_length_min=lmin, filter_length_max="3000",
                        filter_width_min="", filter_width_max="")
    for f in glob.glob(f"{links}/*summary*.csv"):
        os.replace(f, f"{OUT}/{name}/{os.path.basename(f)}")
