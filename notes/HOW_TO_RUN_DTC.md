# How to run DeepTangle (DT_C) on MAT videos — operational guide

Single source of truth for **submitting videos through DeepTangle** and getting Tierpsy-style
results. Written from the 2026-07 runs (100+ arenas, local + Cheaha). Read `CLAUDE.md` +
`PROGRESS.md` first for context; this is the "what do I run" reference.

---

## 0. TL;DR decision tree

| your video | where to run | input | notes |
|---|---|---|---|
| **cropped well** (24/96-well, ≤~2 MP) | **local GPU** (A4000) OR Cheaha | masked hdf5 or raw mp4 | fits the 16 GB A4000 |
| **full-FOV** (35 mm / 6-well, 12 MP) | **Cheaha A100 only** | masked hdf5 (fast) or raw mp4 (slow) | **12 MP OOMs the local 16 GB A4000** — hard limit |
| **crowded (D10/D30)** | Cheaha A100 | prefer raw for overlap; masked ok for isolated coils | see raw-vs-masked note §7 |

**Cheaha is now self-sufficient (detect + features).** The old "features must be local" rule was
because the vendored code used removed NumPy aliases (`np.int` etc.) + a bare `except:continue`,
silently emitting **0 worms**. **FIXED** (2026-07 `sed` on 4 files — see §6) and re-verified on
Cheaha (a D3 well → 6 worms, 0 failures, `rc=0`). So run `--get_features True` **on Cheaha CPU
nodes** (`express`/`short` partitions — plentiful, unlike the contended A100s). A **fresh** Cheaha
install needs the 4-file patch re-applied (see `hpc/upstream_patch/`).

---

## 1. The pipeline (3 stages)

`ProcessLocal` (or `main_process_local.py` per-video) runs: **detect** (NN → splines) →
**track** (identity_assignment + merge_tracks) → **features** (Tierpsy-compatible).
- Stage 1+2 write `skeletonNN.hdf5` (detections + tracks). **GPU.**
- Stage 3 writes `metadata_featuresN.hdf5` (`/timeseries_data`, `/trajectories_data`, `/skeleton`). **CPU.**
- Because of the Cheaha features bug, we run **1+2 on Cheaha, 3 locally** (§6).

---

## 2. Prepare the videos (input)

- **Accepted:** `*.mp4`, `*.hdf5` (Tierpsy masked `/mask`), `*.yaml`. No "raw hdf5" exists — raw = mp4.
- **Path MUST contain `RawVideos`** and **each video in its own subfolder**:
  `.../RawVideos/<arena_name>/<arena_name>.{hdf5,mp4}` → output → sibling `.../Results_NN/<arena_name>/`.
- **Keep the MAT filename** (`P3-24wD1-04_20260707_1401_83_BM_well02`) — needed downstream for the
  1.5 comparison (`well_unit` parse). Data locations: `notes/RAW_DATA_LOCATIONS.md`.
- **masked vs raw:** masked hdf5 = fast random-access, already background-removed → run with
  `remove_background:false`. raw mp4 = DT_C's training input → run with `remove_background:true`
  (its own mean-bg subtraction), BUT mp4 decode is ~10× slower than hdf5 (§7).

---

## 3. Params (`params/`)

`MAT_NN_singlearena.json` covers ALL cropped/single-arena MAT formats (35mm/6w/24w/96w):
`microns_per_pixel:11.12`, `is_light_background:true`, `MWP_mapping:""` (single arena),
`expected_fps:25`, `remove_background:false` (masked) — flip to `true` for raw mp4.
`num_batches:10` default; **lower to 2–4 if GPU memory is tight** on full-FOV.
(The Hydra MWP configs only *assign* wells post-detection — they do NOT tile/crop for detection.)

### ★ `scale_factor: 0.9` — REQUIRED for our rig (2026-07-20 finding)
The model was **trained at 12.4 µm/px**; our rig is **11.12 µm/px** (finer) → worms appear
**~12% bigger** than the net expects (measured 88 px vs training ~79 px). Left uncorrected
(`scale_factor: null`) this causes, all at once: **duplicate detections** (double skeletons the
NMS can't merge), **~10% short splines**, and **heavy track fragmentation** (flickery detections
break the tracker). Setting `scale_factor: 0.9` (≈ 11.12/12.4 — the author's own debug default)
downscales the input to training scale and fixes all three at the source. Measured on a raw D30
plate vs human ground truth (27 worms, 24 max-conc): duplicates **7.1%→1.2%**, length
**0.97→1.06 mm** (manual 1.08), distinct IDs **268→54**. **Keep native tracking** — a custom relink
*hurts* the clean scale-fixed output (over-splits it; native memory=15/merge=50 already handles it).
Now set in `MAT_NN_singlearena.json` + `MAT_NN_96well_nobg.json`. Validated on RAW; masked is the
same px size so it should carry over — **spot-check one masked arena before committing the study.**

---

## 4. Run LOCALLY (wells, or single test)

```bash
conda activate DT_C                    # REQUIRED on PATH — ProcessLocal shells out via os.system
export CUDA_VISIBLE_DEVICES=1          # GPU 1 free; GPU 0 = MAT recorder
ProcessLocal --input_vid <DIR>/RawVideos --params_well params/MAT_NN_singlearena.json \
  --apply_spline True --process_type local --track_detect True --post_process True \
  --file_extension "*.hdf5"            # GLOB form ("*.hdf5" not ".hdf5") or it finds 0 files
```
- One DT_C session at a time (32 GB RAM, no swap). Safe alongside the 1.5 CPU extraction (different resources).
- **Do NOT run full-FOV 12 MP locally** — OOMs the A4000 on a single 11-frame stack (silently skips frames via `except:continue` → incomplete detection).

## 5. Run on CHEAHA (full-FOV, or many arenas in parallel)

**One-time / per-session setup**
- SSH needs **Duo** + a host-key quirk. `~/.ssh/config` has `UpdateHostKeys no` + ControlMaster.
  Seat the socket once in a real terminal: `ssh turkmen@cheaha.rc.uab.edu` (approve Duo) — then
  scripts/rsync reuse it for ~8 h without re-auth.
- Env: `/home/turkmen/miniforge3/envs/DT_C`; code `/home/turkmen/tierpsy_tracker_2.0`; model present.
- **JAX needs modules loaded in the job:** `module load CUDA/12.1.1` + `cuDNN/8.9.2.26-CUDA-12.1.1`
  or detection dies "DNN library initialization failed". (`run_dtc.sh` in ~/Desktop is STALE — ignore.)
- Partitions: `amperenodes` (A100, preferred) / `pascalnodes` (P100). **QOS caps ~4 concurrent GPU jobs.**

**Transfer data** (reuses the SSH socket; use literal `/scratch/turkmen/...`, NOT `$USER` in rsync path):
```bash
ssh turkmen@cheaha.rc.uab.edu 'mkdir -p /scratch/turkmen/DT_C_cnn_subset/RawVideos'
rsync -avL --info=progress2 <local>/RawVideos/ turkmen@cheaha.rc.uab.edu:/scratch/turkmen/DT_C_cnn_subset/RawVideos/
```

**Submit as a Slurm array** (one arena per task). Build a video list, then an array qfile:
```bash
# on Cheaha:
find $PWD/RawVideos -name '*.hdf5' | sort > video_list.txt   # or *.mp4 for raw
sbatch --array=1-$(wc -l < video_list.txt)%20 dtc_array.q     # %20 = max concurrent (QOS caps ~4 anyway)
```
`dtc_array.q` template (detect-only; features come back local): partition=amperenodes, gpu:1,
mem=48-64G, loads conda + CUDA/cuDNN, then per line `SLURM_ARRAY_TASK_ID`:
`python .../main_process_local.py --input_vid <line> --params_well <json> --track_detect True --apply_spline True --get_features False`.
(A working copy lives at `/scratch/turkmen/DT_C_cnn_subset/dtc_array.q` and `hpc/` in this repo.)

**Priority / stuck jobs**
- Give a job priority: `scontrol hold <other_array_jobid>` (holds its pending tasks) → submit yours →
  it takes the next freed GPU → `scontrol release <other>` once yours is RUNNING.
- A task running ~6× slower than its siblings = a **degraded node**. `scancel <job_taskid>` and
  resubmit with `--exclude=<node>` (e.g. `sbatch --array=<i> --exclude=c0253 dtc_array.q`).
- Monitor: `squeue -u $USER`, `sacct -j <id>`.

## 6. Extract features LOCALLY (the Cheaha features bug workaround)

Detection on Cheaha writes `skeletonNN.hdf5`. Pull those back and run features here (works):
```bash
rsync -aL --include='*/' --include='skeletonNN.hdf5' --exclude='*' \
  turkmen@cheaha.rc.uab.edu:/scratch/turkmen/DT_C_cnn_subset/Results_NN/ <local>/Results_NN/
# then per arena (CPU-only, safe to parallelize -P5):
CUDA_VISIBLE_DEVICES="" python .../main_process_local.py --input_vid <local>/RawVideos/<a>/<a>.hdf5 \
  --params_well params/MAT_NN_singlearena.json --track_detect False --get_features True --apply_spline True
```
An ongoing sync+extract loop pattern is in `PROGRESS.md`. **Fix-later:** pin `numba==0.64.0`,
`scipy==1.11.2`, `pandas==1.5.3` in the Cheaha env to make its features step work.

## 7. masked vs raw (which input) — current understanding

- **Isolated coilers:** masked is fine — DT_C skeletonizes omega coils from masked hdf5 (proven).
- **Crowded/overlap (D10/D30):** open question — masked may merge touching worms; raw is
  in-distribution. Raw mp4 is ~10× slower to decode (12 MP h264). Run the raw-vs-masked sanity
  test on a crowded arena (A100, `remove_background:true`) before committing the study to one input.
- **Detection accuracy (masked):** accurate through D10 (max-concurrent ≈ density); **D30 under-counts.**
- **Track fragmentation** (crowded): DT_C ≈ CNN; short tracks are worm-sized *fragments*, not debris.
  Coverage filter and native re-linking (memory) don't fix it (fragments aren't gaps/coincident).
  For the study: **count via max-concurrent-worms/frame; feature via long tracks.**

## 8. Export to the 1.5 comparison format (add DT_C as a method)

Per `notes/DTC_TO_TIERPSY_FORMAT.md`. Route: DT_C's `metadata_featuresN.hdf5` → Tierpsy
`calculate_summaries` (identical feature defs). **Two required fixes:**
1. Add `fps=25` attr to `/trajectories_data` (DT_C writes `expected_fps`, not `fps` → summary bails).
2. Run **UNFILTERED** — the eLife size filter hardcodes `width_midbody`, which DT_C leaves NaN
   (skeleton-only), so any width filter drops everything. Width features are n/a for DT_C.
```bash
# stage copies with fps attr → calculate_summaries (trajectory+plate, select_feat='all') →
# rename to CMP__dtc_filt__{features,filenames}.csv + CMP__dtc_plate_filt__* →
# drop in /data/recordings/MAT_validation_cnn/  (1.5 build_cnn_comparison3.py picks it up)
```
DT_C is loaded with `clean=False` (no merge/coil, no coverage) in the 1.5 builder.

## 9. Gotchas cheat-sheet
- **★ Each mp4 MUST be in its OWN subfolder** — output is named after the mp4's **parent folder**,
  NOT the mp4 basename. The raw session layout packs many videos per folder (fullFOV = 6 cameras
  BL/BR/TL/TR/TM/BM per `session_*/`; wells = up to 56 `*_wellNN.mp4` per session) → they ALL
  clobber one `skeletonNN.hdf5` and read each other's half-written files ("bad object header" at the
  track stage). Fix: symlink each mp4 into its own subfolder (`dir/<stem>/<stem>.mp4`) before listing.
- **★ GPFS/`/scratch`: set `export HDF5_USE_FILE_LOCKING=FALSE`** in the job or concurrent tasks
  fast-fail at file-create with `BlockingIOError: unable to lock file` (rc=1, ~1–2 min, looks "done").
- **P100 (pascalnodes) can't hold a 12 MP (or ~10 MP scaled) full-FOV frame → OOM.** Route full-FOV
  to `amperenodes` (A100) only; cropped **wells fit P100 fine** (send wells to pascal to add slots).
- **Real raw timings (A100):** cropped well ~7–15 min; full-FOV ~65 min. Well speed is set by frame
  count (~2480 detection frames), not crop size — so wells are fast even on raw.
- `--file_extension` needs the **glob** `"*.hdf5"` / `"*.mp4"` (not `.hdf5`) or 0 files found.
- `ProcessLocal` must run with the **env on PATH** (shells out via `os.system`).
- Path must contain **`RawVideos`**; each video in its own subfolder; output → sibling `Results_NN`.
- **12 MP full-FOV OOMs the local A4000** → Cheaha A100. Lower `num_batches` if tight.
- Cheaha JAX: load **CUDA/12.1.1 + cuDNN/8.9.2.26** in the job.
- rsync remote path: use literal `/scratch/turkmen/...` (rsync doesn't expand `$USER`).
- Cheaha **features = 0 worms** (env bug) → do features locally.
- `fps` attr + unfiltered needed for `calculate_summaries` on DT_C output.
- Raw mp4 decode ~10× slower than masked hdf5.
