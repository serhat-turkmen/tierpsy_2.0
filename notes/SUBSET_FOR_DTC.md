# Run DeepTangle on the SAME arenas as the 1.5+CNN comparison

To compare DeepTangle head-to-head with the 1.5 methods (plate_auto, plate_manual,
traj_manual, CNN+filter), run it on the **same arenas** the 1.5 project used. The 1.5
comparison uses a **167-arena balanced subset** (D1/D3/D10/D30 × formats); the arena list
is the single source of truth:
`~/projects/tierpsy-tracker-1.5/experiments/mat_validation/analysis/cnn_subset_arenas.csv`

## The well arenas (24/96-well) — DeepTangle's sweet spot → do these first
DeepTangle runs cropped wells fine on GPU (~13 GB for a 2 MP well); **full-FOV 35mm/6-well
(12 MP) OOM the 16 GB A4000** (per PROGRESS "How to run DT_C"). So the directly-runnable,
directly-comparable arenas are the **cropped 24-well + 96-well**:

**`notes/subset_wells_for_DTC.csv`** — 60 well arenas, each with:
- `well_unit` (matches the 1.5 comparison key), `density`, `format`
- `masked_hdf5` — local COMPRESS hdf5 path (the chosen DeepTangle input; all 60 present)
- `raw_mp4_nas` — NAS raw mp4 path (alternative input; all 60 present)

Breakdown: **D1: 24-well ×15, 96-well ×15 · D3: 24-well ×15, 96-well ×15** (= 60).
(D10/D30 have NO cropped wells in the subset — only 35mm/6-well full-FOV, which DeepTangle
can't run without downscaling/tiling; skip or handle separately.)

## How to feed them to DT_C
Per the run recipe, DT_C wants each video in its own subfolder under a path containing
`RawVideos`, then outputs to a sibling `Results_NN/`. So stage the 60 arenas, e.g.:
```
DTC_subset/RawVideos/<well_unit-safe-name>/<the .hdf5 or .mp4>
```
Use the **masked hdf5** column (decision: masked is fine / cleaner on sparse wells — see
Session Log 2026-07-18 b), single-arena no-bg params (`MAT_NN_singlearena.json`).
Keep the `well_unit` in the folder name so results map back to the 1.5 arenas for comparison.

## After running — export into the 1.5 comparison format
DT_C emits per-frame HDF5 only (no summary CSV). To join the comparison, its output must land
in the exact `CMP__<tag>__{features,filenames}.csv` format the 1.5 builder consumes.
**→ Full recipe: [`DTC_TO_TIERPSY_FORMAT.md`](DTC_TO_TIERPSY_FORMAT.md).**
Short version: write DT_C skeletons into a Tierpsy `_featuresN.hdf5` (px skeletons + attrs
`microns_per_pixel=11.12, fps=25`), run the **exact** `calculate_summaries` (trajectory + plate,
eLife size filter, `select_feat='all'`, `is_manual_index=False`) → rename to `CMP__dtc_filt__*` /
`CMP__dtc_plate_filt__*` → drop in `/data/recordings/MAT_validation_cnn/`. Then compare vs the
1.5 methods on these same well_units — worm count, length/merge-coil behavior, fragmentation,
Tierpsy-16.

## The full 167 subset (for reference / later)
`cnn_subset_arenas.csv` also contains the 35mm/6-well full-FOV arenas (D1/D3/D10/D30). Those
need a downscale/tile strategy for DT_C's GPU limit before they can join the comparison.
