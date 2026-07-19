# Exporting DeepTangle (DT_C) results into the 1.5 comparison format

Goal: add **DeepTangle-Crawling** as one more method in the 1.5+CNN extraction comparison,
head-to-head on the **same arenas**. To do that, DT_C output must land in the exact format
the 1.5 comparison consumes. This note specifies that format and the recommended route.

The 1.5 comparison currently holds 6 methods in 2 groups:
`{plate,trajectory} × {auto, manual, CNN}`. We add a 7th: **DeepTangle** (trajectory group,
optionally plate too). Builder that reads the CSVs:
`~/projects/tierpsy-tracker-1.5/tools/build_cnn_comparison3.py`.

---

## 0. What "the format" is (the target)

Each method = **two CSVs** produced by Tierpsy's `calculate_summaries`:

```
CMP__<tag>__features.csv     # the feature values
CMP__<tag>__filenames.csv    # file_id -> source filename map
```

**features.csv** — a preamble of `#` comment lines, then a header line starting `file_id,`:
```
# FILENAMES SUMMARY FILE,<path>
# MIN TRAJECTORY LENGTH,-1.0,frame_numbers
# MIN DISTANCE TRAVELED,-1.0,microns
# MIN/MAX WORM LENGTH,700.0,1300.0,microns     <- eLife length filter (present iff filtered)
# MIN/MAX WORM WIDTH,20.0,200.0,microns        <- eLife width  filter
file_id,worm_index,n_skeletons,<~3016 tierpsy feature cols...>   # trajectory summary
# (plate summary drops worm_index,n_skeletons: "file_id,<feature cols...>")
1,2,4123,<values...>
...
```
- **trajectory** summary = one row **per worm** (`file_id, worm_index, n_skeletons, features`).
- **plate** summary     = one row **per video** (`file_id, features`), frame-weighted pool.
- `select_feat='all'` → ~3016 feature columns (superset of tierpsy_16). Column **names and
  definitions must be Tierpsy's** or the comparison is apples-to-oranges.

**filenames.csv** — `#` preamble, then `file_id,filename,is_good` rows:
```
# FEATURE SUMMARIES FILE,<path>
# TIERPSY_VERSION,...
# SUMMARY_TYPE,tierpsy_trajectory
# SELECTED FEATURES,all
file_id,filename,is_good_well
1,/.../P3-24wD1-04_20260707_1401_83_BM_well02_featuresN.hdf5,True
```
The comparison maps `file_id → filename → well_unit` by regex on the **MAT filename
convention** (see §3). So the filenames MUST follow that convention.

---

## 1. RECOMMENDED route — go through Tierpsy's own feature pipeline

**Do NOT hand-compute features in DeepTangle.** Instead, write DeepTangle's per-frame
skeletons into a Tierpsy-format HDF5, let **Tierpsy compute the features**, then run the
**identical `calculate_summaries` call**. This guarantees (a) identical feature definitions
and (b) byte-identical CSV format — zero mapping work, and the comparison is valid by
construction.

### 1a. Write DT_C skeletons into a Tierpsy `_featuresN.hdf5` / `_skeletons.hdf5`
Per arena, produce one Tierpsy skeletons file the feature step can read. Minimum contents:
- `/trajectories_data` table — one row per (frame, worm), columns Tierpsy needs:
  `frame_number`, `worm_index_joined` (the tracked/linked worm id — DeepTangle must link
  splines across frames into trajectories), `skeleton_id`, `coord_x`,`coord_y`,
  `has_skeleton`(=1), and `timestamp_raw`/`timestamp_time`.
- `/coordinates/skeletons` (or `/skeleton`) — `(n_skeletons, 49, 2)` float array of the
  midline in **pixels**, indexed by `skeleton_id`. (Resample DeepTangle's spline to 49 pts.)
- If available, `/coordinates/widths` `(n_skeletons,49)` and dorsal/ventral contours — needed
  for **width/area** features. If DeepTangle gives skeleton only, those features come out NaN
  (see §4).
- **Attributes** on the root/`/trajectories_data`: `microns_per_pixel = 11.12`, `fps = 25`,
  `is_light_background = 1` (match the COMPRESS attrs of the source masked hdf5).

Then run the Tierpsy feature checkpoints on these files (FEAT_INIT → FEAT_TIERPSY) so each
arena ends up with a real `<basename>_featuresN.hdf5` in a `Results/` tree. (In the DT_C /
tierpsynn ecosystem this skeleton→featuresN bridge is the intended integration point with
Tierpsy 1.5; reuse it if it exists rather than re-deriving.)

### 1b. Name files with the MAT convention + one arena per subfolder
Keep the `well_unit` recoverable from the filename (§3). Stage like the other methods:
```
DTC_results/<arena-subfolder>/P3-24wD1-04_20260707_1401_83_BM_well02_featuresN.hdf5
```

### 1c. Run the EXACT calculate_summaries call (same as the other methods)
Run under the `tierpsy` conda env (Tierpsy 1.5). Two summary types, both filtered:
```python
from tierpsy.summary.collect import calculate_summaries
FILT = dict(filter_time_min='-1', filter_travel_min='-1', filter_time_units='frame_numbers',
            filter_distance_units='microns', filter_length_min='700', filter_length_max='1300',
            filter_width_min='20', filter_width_max='200')          # eLife size filter
ROOT = '/path/to/DTC_results'          # dir containing the *_featuresN.hdf5 (recursed)
for stype in ('trajectory', 'plate'):
    calculate_summaries(root_dir=ROOT, feature_type='tierpsy', summary_type=stype,
                        is_manual_index=False, abbreviate_features=False,
                        dorsal_side_known=False, select_feat='all', n_parallel=10, **FILT)
```
This emits `features_summary_tierpsy_{trajectory,plate}_<ts>.csv` +
`filenames_summary_...csv`. Rename to the CMP names and copy next to the 1.5 CSVs:
```
CMP__dtc_filt__features.csv        CMP__dtc_filt__filenames.csv          # trajectory
CMP__dtc_plate_filt__features.csv  CMP__dtc_plate_filt__filenames.csv    # plate
```
Put them in `/data/recordings/MAT_validation_cnn/` (where the CNN CSVs live) so the 1.5
builder finds them with the other extra-method CSVs.

**Match the CNN cleaning exactly** so DT_C is compared like-for-like:
- eLife size filter → the `FILT` dict above (done at extraction, as shown).
- trajectory-group extra cleaning (coverage `n_skeletons ≥ 375` + merge/coil exclusion) is
  applied by the 1.5 **builder**, not at extraction — you get it for free once the CSVs are
  in place. Nothing to do.

---

## 2. FALLBACK route — emit the CMP CSV directly (only if 1a is impossible)

If you cannot produce a Tierpsy `_featuresN.hdf5`, you can write `CMP__dtc_filt__*.csv`
yourself following §0's schema **exactly** (preamble lines, `file_id,worm_index,n_skeletons,`
header, one row per worm, MAT filenames in the companion filenames.csv). **Caveat:** the
feature columns must use Tierpsy's names AND definitions (same percentile conventions, same
units — length/width in **microns** using `microns_per_pixel=11.12`, velocities µm/s, etc.).
Any definitional mismatch invalidates the comparison. Route 1 avoids this entirely — prefer it.

---

## 3. Filename convention (so `well_unit` parses) — REQUIRED

The builder derives the arena key with this regex on the basename:
```
P(\d)-(35|6w|24w|96w)D(\d+)(?:-(\d+))?_\d{8}_\d{4}_\d+_([A-Z]{2})(?:_well(\d+))?
```
→ `well_unit = prep{P}_{fmt}_D{d}_{plate|01}|{CAM}[|w{well}]`, e.g.
`prep3_24-well_D1_04|BM|w2`. So keep the original MAT basename
(`P3-24wD1-04_20260707_1401_83_BM_well02`) on the DT_C output files. The DT_C arena list
already carries these keys: `notes/subset_wells_for_DTC.csv` (60 well arenas; if you ran
~100 videos, they still just need MAT basenames — any that don't parse are dropped from the
comparison, so check the parse count).

---

## 4. Caveat — which features DeepTangle can fill

DeepTangle detects the **skeleton (midline)**. From skeleton alone Tierpsy computes:
length, curvatures (head/midbody/hips) + their rates, quirkiness, bend angles, most
**velocities / angular velocities / motion-mode** (paused/forward/backward), eigen-projections.
It **cannot** compute width/area/contour or intensity features without widths+contours (→ NaN).
Of **tierpsy-16**: `length_90th`, the curvatures, `d_curvature_*`, the velocities,
`quirkiness_50th`, and the motion-mode features are all available; `minor_axis_50th`,
`width_midbody_norm_10th`, `width_head_base_norm_10th` need widths.
→ Decision for the DT_C agent: either (a) also export widths from the mask/contour so all 16
are covered, or (b) compare DeepTangle on the **skeleton-derived subset** only and mark the
width features "n/a" in the DT_C column. State which in PROGRESS.

---

## 5. Plugging into the comparison (what the 1.5 side does)

Once `CMP__dtc_filt__*` (and optionally `CMP__dtc_plate_filt__*`) exist, the 1.5 builder adds
DeepTangle as a method: it already loads CNN the same way —
```python
'traj_dtc':  load([(f'{CNN}/CMP__dtc_filt__features.csv',
                    f'{CNN}/CMP__dtc_filt__filenames.csv')], traj=True),
'plate_dtc': load([(f'{CNN}/CMP__dtc_plate_filt__features.csv',
                    f'{CNN}/CMP__dtc_plate_filt__filenames.csv')], traj=False),
```
Comparison runs on the **intersection** of DT_C's arenas and the subset — i.e. DeepTangle's
~60–100 well arenas — so the DT_C column is evaluated only where it has data. Metrics that
matter: worm count per arena (fragmentation vs the CNN's ~1.8×), length / merge-coil
behavior, and the tierpsy-16 distributions vs manual/CNN.

---

### TL;DR for the DT_C agent
1. Link DeepTangle splines into per-worm trajectories; write skeletons (px, 49 pts) +
   `/trajectories_data` into a Tierpsy `_featuresN.hdf5` per arena, attrs
   `microns_per_pixel=11.12, fps=25`. Keep the MAT basename.
2. Run FEAT_INIT→FEAT_TIERPSY, then the **exact** `calculate_summaries` in §1c
   (trajectory + plate, eLife FILT, `select_feat='all'`, `is_manual_index=False`).
3. Rename to `CMP__dtc_filt__*` / `CMP__dtc_plate_filt__*`, drop in
   `/data/recordings/MAT_validation_cnn/`. Done — the 1.5 builder does the rest.
