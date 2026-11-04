#!/usr/bin/env python3
"""Full Tierpsy feature summaries (select_feat='all', incl. the per-worm length-normalised '_norm' features) for the
cleaned DT_C results of the given days (env `tierpsy`):  python summaries_all.py D01 D02 D03
Same filters as d01_heatmap.py (tracks >= 250 frames, per-worm mean length 700-3000 um). Output: tierpsy_all_<day>_nobg_clean/."""
import glob, os, sys, shutil
from tierpsy.summary.collect import calculate_summaries
HERE = os.path.dirname(os.path.abspath(__file__))
for DAY in sys.argv[1:]:
    d = DAY.lower(); SRC = os.path.expanduser(f"~/dtc_{d}_nobg_clean"); OUT = f"{HERE}/tierpsy_all_{d}_nobg_clean"
    if glob.glob(f"{OUT}/features_summary*.csv"): print(DAY, "exists"); continue
    shutil.rmtree(OUT, ignore_errors=True); links = f"{OUT}/links"; os.makedirs(links)
    for f in glob.glob(f"{SRC}/*/Results_NN/*/metadata_featuresN.hdf5"):
        os.symlink(f, f"{links}/{os.path.basename(os.path.dirname(f)).replace('_cropped', '')}_featuresN.hdf5")
    calculate_summaries(root_dir=links, feature_type="tierpsy", summary_type="plate", is_manual_index=False, abbreviate_features=False,
                        dorsal_side_known=False, select_feat="all", n_parallel=2, filter_time_min="250", filter_travel_min="",
                        filter_time_units="frame_numbers", filter_distance_units="microns", filter_length_min=("700" if int(DAY[1:]) <= 2 else "1000"), filter_length_max="3000",
                        filter_width_min="", filter_width_max="")
    for f in glob.glob(f"{links}/*summary*.csv"): os.replace(f, f"{OUT}/{os.path.basename(f)}")
    print(DAY, "done", flush=True)
