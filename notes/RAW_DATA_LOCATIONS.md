# Raw data locations — for DeepTangle / Tierpsy 2.0 input

DeepTangle runs on **`*.mp4`, `*.hdf5`, `*.yaml`** and does its **own background
subtraction** (brightfield → subtract mean-of-all-frames). So it wants **raw (unmasked)
video** — prefer the raw `.mp4`, NOT the masked hdf5 (whose background is already zeroed).

## ✅ NAS — complete raw backup for ALL preps (use this)
`/mnt/nas/Serhat Turkmen/MAT_analysis/Prep{1,2,3}/`
- `fullFOV/`       — raw mp4 of 35mm + 6-well plates (whole camera frame)
- `wells/`         — raw mp4 of **cropped individual wells** (24/96-well, post Chop&Drop)
- `multiwell_src/` — raw mp4 of the **uncropped** whole multiwell plate (pre-crop source)
- `Prep1/` also has `_dropout_test/`.

Counts: Prep1 fullFOV=88, wells=84 · Prep2 fullFOV=48, wells=92 · Prep3 similar.
This is the authoritative, complete set — every format/density/prep.

## Local `/data/recordings/MAT_validation/` — PARTIAL raw
- **Prep3 only** has local raw mp4 (204 files, **853 GB**):
  - `Prep3/raw/fullFOV/`   — 35mm + 6-well
  - `Prep3/raw/multiwell/` — **uncropped** 24/96-well plates (would need cropping to match
    the per-well analysis, or run DeepTangle whole-plate then split by well)
- **Prep1 / Prep2 local raw = DELETED** (freed for space). Only their **masked hdf5**
  remain locally at `Prep{1,2}/masked/`. → For Prep1/2 raw, pull from the **NAS**.

## Masked hdf5 (all preps, local) — NOT ideal DeepTangle input
`/data/recordings/MAT_validation/Prep<N>/masked/{fullFOV,wells}/`
Background already removed by the 1.5 masking step; DeepTangle's own mean-bg subtraction
expects raw. Use only if raw is unavailable and after checking DeepTangle handles it.

## Filename convention (both raw and masked)
`P<prep>-<fmt>D<density>[-<plate>]_<YYYYMMDD>_<HHMM>_<id>_<CAM>[_well<NN>].{mp4,hdf5}`
- fmt ∈ {35, 6w, 24w, 96w}; CAM ∈ {TL,TM,TR,BL,BM,BR}; wells only for 24/96-well crops.
- 35mm/6-well = one video per camera (fullFOV). 24/96-well = one video per cropped well.

## Recommended DeepTangle inputs
- **Quick start / crowded + coiling tests:** Prep3 **local** raw mp4 (`Prep3/raw/fullFOV`
  for 6-well/35mm; `Prep3/raw/multiwell` for uncropped 24/96-well).
- **Cropped per-well comparison vs the 1.5+CNN subset:** NAS `Prep<N>/wells/` cropped mp4
  (all preps) — these match the 1.5 well-level arenas one-to-one.
- **Same 167-arena subset** used in the 1.5 comparison: arena list at
  `~/projects/tierpsy-tracker-1.5/experiments/mat_validation/analysis/cnn_subset_arenas.csv`
  — map each well_unit to its raw mp4 (NAS wells/ or Prep3 raw) for a matched DeepTangle-vs-1.5 run.

## NAS access note
Mount = full read/write on the current account; keep git local, backups live on NAS.
See the 1.5 project's memory `nas-cifs-readonly` for account-dependent caveats.
