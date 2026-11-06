#!/usr/bin/env python3
"""Tierpsy 256 plate summaries (one row per video) of the original run and NVENC cq28-32 for the five 35 mm panel videos.
Run with the tierpsy env: ~/miniconda3/envs/tierpsy/bin/python hpc/codec_test/summary256_codec.py
Output: results/tierpsy256_codec/<setting>/{features,filenames}_summary_tierpsy_256_*.csv
Same filters as fat_aging/feature_summary_256.py except no length filter: tracks >= 250 frames."""
import glob, os, shutil
from tierpsy.summary.collect import calculate_summaries
D = "/data/recordings/DT_C_codec_test"; OUT = "results/tierpsy256_codec"
SET = {"crf23": "v02", "cq33": "v46", "rerun": "v50", "cq19": "v55", "orig": None, "cq28": "v45", "cq29": "v51", "cq30": "v52", "cq31": "v53", "cq32": "v54"}
stems = sorted(os.path.basename(p) for p in glob.glob(f"{D}/panel_res/*35D*"))
ONLY = os.environ.get("ONLY")
for name, v in SET.items():
    if ONLY and name != ONLY: continue
    links = f"{OUT}/{name}/links"; shutil.rmtree(f"{OUT}/{name}", ignore_errors=True); os.makedirs(links)
    for s in stems:
        src = f"{D}/ref_panel/{s}/orig_featuresN.hdf5" if v is None else glob.glob(f"{D}/panel_res/{s}/Results_NN/{v}_*/metadata_featuresN.hdf5")[0]
        os.symlink(src, f"{links}/{s}_featuresN.hdf5")
    calculate_summaries(root_dir=links, feature_type="tierpsy", summary_type="plate", is_manual_index=False,
                        abbreviate_features=False, dorsal_side_known=False, select_feat="tierpsy_256", n_parallel=5,
                        filter_time_min="250", filter_travel_min="", filter_time_units="frame_numbers",
                        filter_distance_units="microns", filter_length_min="", filter_length_max="",
                        filter_width_min="", filter_width_max="")
    for f in glob.glob(f"{links}/*summary*.csv"): os.replace(f, f"{OUT}/{name}/{os.path.basename(f)}")
    print(name, "done", flush=True)
