# Tierpsy 2.0 (DeepTangle-Crawling) — PROGRESS

Source of truth for where we are. Read this first every session.

## Goal
Evaluate **Tierpsy 2.0 / DeepTangle-Crawling (DT_C)** as the worm detector for the
**density × arena-size** study, potentially replacing the classical Tierpsy 1.5 pipeline
(+ CNN/stitch/merge-coil patches) for the crowded/overlapping/coiling cases it was
designed to handle. See `CLAUDE.md` and `notes/TIERPSY_2.0_OVERVIEW.md`.

## Where things stand (2026-07-18)
- **DT_C validated end-to-end** on our data (detect → track → features). Env + GPU + model
  checkpoint all confirmed working. See Session Log 2026-07-18 (b).
- **Decision (Serhat): use the masked hdf5 as DeepTangle input** (available locally for all
  preps; a raw-vs-masked test showed masked is actually cleaner on a sparse well — see below).
- Code at `~/tierpsy_tracker_2.0/` (`tierpsynn`), env `DT_C`. Params in `params/`.
- **1.5 side, still running:** a CNN (is-worm filter) subset run on 167 balanced arenas
  (`/data/recordings/MAT_validation_cnn/`) for the 5-method extraction comparison. When it
  finishes, the 1.5 project builds the 5-method consensus Excel + figures on that subset.
  (That work belongs to the 1.5 project, not here.)

## NEXT (start here)
1. ~~Verify DT_C env + GPU~~ DONE (2026-07-18 b). ~~Find entrypoint~~ DONE (`ProcessLocal`).
2. Review the two full-length runs in progress: 24-well D3 (raw mp4) and 96-well D3 (masked
   hdf5, no-bg). Check whether a real 3rd worm is tracked in the D3 wells (capped test found
   only 2 persistent worms + 1 raw false-positive).
3. Test the case where masked hdf5 might HURT: a **crowded/coiling** well (D10/D30, 6-well),
   where masking could delete real overlapping worms — this is where raw should win, if ever.
4. Build a Tierpsy-style features_summary aggregation (DT_C only emits per-frame HDF5, no
   summary CSV) → then compare vs 1.5+CNN on the same arenas (`…/analysis/cnn_subset_arenas.csv`).

## How to run DT_C (validated 2026-07-18)
```bash
conda activate DT_C   # or: export PATH=~/miniconda3/envs/DT_C/bin:$PATH  (REQUIRED — ProcessLocal
                      # shells out to tierpsynn_process via os.system; bare full-path invocation fails)
export CUDA_VISIBLE_DEVICES=1                       # GPU 1 = free; GPU 0 = recorder
ProcessLocal --input_vid <DIR>/RawVideos \          # path MUST contain "RawVideos"; each video in
  --params_well params/MAT_NN_singlearena.json \    #   its own subfolder → output → sibling Results_NN/
  --apply_spline True --process_type local \
  --track_detect True --post_process True \
  --file_extension "*.hdf5"                         # GLOB form ("*.hdf5" not ".hdf5") or it finds 0 files
```
- Outputs (per video, in `Results_NN/<name>/`): `skeletonNN.hdf5` (detections+tracks),
  `metadata_featuresN.hdf5` (Tierpsy-compatible: /timeseries_data, /trajectories_data, /skeleton).
  **HDF5 only — no CSV** (aggregate yourself for a features_summary).
- Params: `params/MAT_NN_singlearena.json` (11.12 µm/px, brightfield, single arena, no-bg) works
  for ALL cropped formats (35mm/6w/24w/96w wells). `MAT_NN_96well_nobg.json` = same, explicit.
- **GPU memory:** ~13 GB for a 2 MP well → a full-FOV frame (12 MP) WILL OOM the 16 GB A4000.
  Use cropped wells; for 35mm/6-well full-FOV, downscale/tile (not just recompress).
- **RAM:** 32 GB, no swap → run ONE DT_C session at a time (safe alongside the 1.5 CPU extraction;
  DT_C is GPU-bound so no compute conflict, but watch host RAM).

## Session Log
### 2026-10-22 — Codec benchmark: rounds 2-3, feature fidelity, 11-video panel, control reruns
- **Done (10-10 to 10-22):** round 3 (x264 CRF 29-32, NVENC full-res), per-feature fidelity, collision figures + 10 s clips, and the **11-video validation panel**
  (5 candidates: x264 CRF 23/28/30, NVENC cq28/cq33; 55 runs; criteria fixed beforehand; `results/codec_panel_scores.csv`). Control reruns of the original on 4 videos done.
- **Results:** space gain per 7500-frame video: NVENC cq33 ~14 MB from 4.4 GB (~300x), x264 CRF 23 ~120-140 MB (30-40x); panel totals 35.3 GB -> cq33 129 MB (273x), CRF 23 1.5 GB (24x).
  A, B, C: cq33 and CRF 23 pass everything. Panel (11): passes-all cq28 8, CRF 23 7, CRF 28 6, cq33 6, CRF 30 5 -> **no candidate reaches the 10/11 rule**. Misses mostly small; 24-well D1/D3 and
  96-well D3 fail for every candidate. Controls (original rerun) differ <1% on speed/curvature, <=1 track -> the misses are real, not noise.
  96-well D3: the production run itself draws false skeletons along the plate wall (overlay clip); interior tracks agree (6 tracks, 98.5-99% recall).
- **Decision logic / corrections:** body speed must be compared as ABSOLUTE speed (codecs flip head/tail sign; signed median looked 50-115% off). A/B/C not redone with abs speed. x264 CRF 23 cannot run live on the recorder
  PC (~6 fps/camera vs 150 needed). Current proposal: record NVENC cq33 live, archive x264 CRF 23; drop CRF 30.
- **HTML:** `results/share/codec_results.html` republished (Version 6) at https://claude.ai/artifact/9uw8m5Ky2T4J4xUNvPQanm (private). Built by `hpc/codec_test/build_report.py`.
- **Next:** decide if 10/11 is the right bar (or judge on crowded plates); inspect the 24-well/6-well misses like the 96-well one; recorder pilot (dual-write raw + cq33); density-study group summaries from compressed input; optionally NVENC cq30.
- Uncommitted: results/, notes/, hpc/codec_test/ (new scripts: score_panel.py, make_panel_figure.py, make_well_diff_figure.py, make_overlay_clip.py).

### 2026-10-13 — Fat-aging: D01-D03 strain comparison; D04 recorded; disk full; recorder metadata bug
- **Strain x age comparison (D01-D03, 27 videos, per-camera calibrated pipeline)** in `fat_aging/`
  (table `features_per_video.csv`, summary `strain_by_day_summary.csv`, figure `figures/strain_by_day.pdf`).
  Speed (um/s, N2/FAT-1/FAT-4): D1 78/50/27, D2 126/136/45, D3 124/149/53. FAT-4 is the slowest every day (~35-43% of N2),
  FAT-4 shorter on D1-D2 (-12%) but longer on D3 (1105 vs 1018 um). FAT-1 slower than N2 on D1, ~N2 on D2, faster on D3.
  **D3 oddity:** N2 and FAT-1 jump from ~70 to 240-350 tracks/video and get shorter/less moving (length 1134->1018, moving 0.90->0.69);
  FAT-4 stays ~45 tracks. Likely progeny/small worms or fragmentation -> check before interpreting D3. No stats yet; n=3 are technical repeats.
- **Scale check:** recalibrated features = old x (cal um/px / 11.12), tracks identical. Another session had already rerun D01/D02 per camera
  (`FATaging_D0x_{cam}_cropped`) -> those are the analysis set; combined `FATaging_D01/D02` folders are superseded (my features rerun was redundant).
- **Disk went 100% full** (0 free on / incl. /data) mid-session; recorder writes there. Freed by deleting (Serhat's call): `Sharrell/` (48 GB LIN28 copy),
  incomplete `20261013_102811_Fatging_Day4` (4630 frames, truncated), discarded `20261013_103501` take (strains uncertain).
  /tmp scratchpads of other sessions hold hard links only (deleting frees nothing). Still ~99% used: free more before long recordings.
- **MAT recorder bug:** the regular launcher (`/opt/MAT/launch_mat.sh`, hand-picked config) drops operator/strain/food/stage/per-camera metadata -
  files come out blank (D01-D04). The dev version (`mat_recorder_dev`) passes the full config (untested). Workaround used: put strains in the
  session NAME (saved), e.g. `FATaging D04 r3 TL-FAT4 TM-FAT1 BM-N2`.
- **D04 recorded:** r1 (TL FAT-4, TM N2, BM FAT-1) and r2 (TL N2, TM FAT-4, BM FAT-1) renamed; r3 (TL FAT-4, TM FAT-1, BM N2) recording at time of writing
  (queued in `rename_fat_aging.py`). D04 NOT yet cropped/submitted. Camera-strain balance: r3 chosen to even out cumulative strain-per-camera counts.
- **Next:** rename D04 r3, crop (`tierpsy-tracker-1.5/tools/crop_dish.py`) + submit D04 (per-camera sessions), investigate D3 track surge, add D04.

### 2026-10-11 — Fat-strain aging study: recordings organised + naming scheme
- **New sub-project folder `fat_aging/`** (README with scheme + camera→strain table, rename
  script, rename log). Multi-week aging time course, N2 vs FAT-1 vs FAT-4, 3-camera rig.
- **Naming scheme** (long project, so sortable + unambiguous): session folder
  `<date>_<HHMM>_FATaging_D<age>_r<round>`, video `<rig prefix>_<strain>_D<age>_r<round>.mp4`,
  strains `N2`/`FAT-1`/`FAT-4`, age zero-padded (`D01`…`D10`). `metadata.csv` now has
  `strain` + `stage`; `session_metadata.json` carries the new name. Rig sidecars untouched.
- **Renamed** D01 (3 sessions, Oct 10) + D02 (3 sessions, Oct 11) = 18 videos, incl. D01
  `cropped/` files. Old→new paths in `fat_aging/rename_log_fat_aging.csv`. Strain capitalisation
  was inconsistent before (`fat-1`/`Fat-1`/`FAT-1`) → standardised.
- **D02 r3 strains were inferred** (rotation forces TL FAT-4 / TM FAT-1 / BM N2); Serhat confirmed.
- **Deleted** `20261010_124010_Serhat_Washed fat strains 1` (61 s, 6-camera, `_Serhat` tags) —
  incomplete test recording, Serhat's call.
- **`20261010_113019_FS day 2` is a separate project** — not renamed, not in `fat_aging/`.
  (Its DT_C results already exist as `DT_C_new/FS_day2_20261010`.)
- **Gotcha:** the rotation of strains over cameras differs between D01 and D02 — always read
  strain from filename/`metadata.csv`, never from camera position.
- **Cropped D02 + submitted all fat-aging to Cheaha (2026-10-11).** Raw frames of D01+D02 showed
  neighbour-dish slivers at frame edges (same rig overlap issue as RIA_FoodSources) → cropped.
  D01 crops already existed; D02 cropped with `tierpsy-tracker-1.5/tools/crop_dish.py` (previews
  checked, GPU 1 nvenc) → `<session>/cropped/*_cropped.mp4` + `_cropbox.csv` (18/18, ~3 GB each,
  7500 frames). Sent via `submit_new_recording.sh` (hard-linked staging dirs
  `/data/recordings/hpc_stage_FATaging_D0{1,2}`), default params `MAT_NN_raw_bg_sf09.json`
  (11.12 µm/px; NOT per-camera ruler-calibrated). Sessions `FATaging_D01` detect 40917899 →
  features 40917900; `FATaging_D02` detect 40917905 → features 40917906 (9 videos each).
  Results → `/scratch/turkmen/Results_NN_new/FATaging_D0{1,2}`; pull with
  `bash hpc/sync_dtc_results.sh --session FATaging_D01` (and D02).
- Operator field still blank in metadata.

### 2026-10-10 — First live `submit_new_recording.sh` run; viewer fix; food-contour tool
- **First real end-to-end test of the recording→Cheaha→DT_C scripts** (flagged untested since
  2026-09-03): session `sidney_fat4_20260928` (`/data/recordings/20260928_114420_sidney_fat4/`,
  2 fullFOV cameras TM/BM, flat dir, no `fullFOV/`/`wells/` split). Ran
  `submit_new_recording.sh` → detect job 40585602 + chained features job 40585604 on Cheaha →
  both COMPLETED (detect ~1h9m/video, features ~5min/video) → pulled back with
  `sync_dtc_results.sh` to `/data/recordings/DT_C_new/sidney_fat4_20260928/Results_NN/`.
- **★ Bug found + fixed in `submit_new_recording.sh`:** a session that's purely fullFOV (or
  purely wells) crashes step 3 — `grep -iE '_well[0-9]+\.mp4$'` finds zero matches, exits 1,
  and `set -euo pipefail` kills the whole script before `video_list_fullfov.txt` is written
  (confirmed: this is exactly what happened on the first run — had to resume step 3+ manually).
  **Fixed** by wrapping both grep pipelines in `{ grep ... || true; }`.
- **New: `tools/food_contour_from_raw.py`** — one-off food-patch contour detection directly on
  raw mp4 (no masked hdf5 required), reusing Tierpsy 1.5's actual
  `get_patch_mask`/`mask_to_food_contour` (`tierpsy/analysis/food_cnt/getFoodContourMorph.py`)
  instead of re-deriving the algorithm. Feeds it a max-projection of the first 2 raw frames
  (mirrors what `get_food_contour_morph` does from a masked hdf5's `/full_data`).
  **Had to add an arena-interior crop step first** — on fullFOV frames the dish/arena rim is a
  stronger circular edge than the food patch itself and hijacks the Hough-circle fit (confirmed
  by eyeballing the first attempt: the "contour" was the whole dish, not the food patch).
  After cropping: TM camera traces the food patch correctly; BM's fit is still off-center
  (Hough fit grabbing a secondary peak) — needs param tuning if this becomes more than a
  one-off check. Scope note: this is a standalone tool for occasional use, not wired into the
  DT_C sbatch pipeline (Serhat's call — this request was explicitly session-scoped).
- **★ Diagnosed + fixed "DT_C skeletons not viewable in Tierpsy viewer":**
  - The `metadata_featuresN.hdf5` data itself is NOT broken — replayed the viewer's own read
    path (`TrackerViewerAux.py:updateSkelFile`) against it directly: `/skeleton` top-level
    layout is a supported fallback, `skeleton_id`/`worm_index_joined` are present, and a
    missing `fps` attr (DT_C only writes `expected_fps`) never crashes — `AttrReader.get_fps()`
    silently falls back. All of this parses fine.
  - **Real cause:** the Tierpsy 1.5 viewer (`HDF5VideoPlayer.py:updateVideoFile`) can only open
    a masked `.hdf5` (pytables) or a LoopBio "imgstore" directory — never a plain `.mp4`. Since
    DT_C runs directly on raw mp4 by design, there's no video the viewer's auto-lookup
    (`results2maskedvideo`) can ever find for a DT_C-only session.
  - **Fix (not a hack — the real 1.5 COMPRESS step):** ran `tierpsy_process --end_point
    COMPRESS` (env `tierpsy`, preset `tierpsy-tracker-1.5/recommended/
    tierpsy_MAT_35mm_RECOMMENDED.json`: 11.12 µm/px, 25 fps, matches our rig) on the two raw
    mp4s to produce real masked hdf5 purely so the viewer has something to open — classical
    tracking/features were NOT run, just COMPRESS. Landed at
    `/data/recordings/20260928_114420_sidney_fat4/MaskedVideos/*.hdf5`.
  - **Staged for viewing using a convention from a prior (undocumented) session**, found at
    `~/Desktop/DTC_viewer/<arena>/`: a per-arena folder with a real copy of
    `metadata_featuresN.hdf5` + a symlink literally named `metadata.hdf5` → the masked video.
    This works because `results2maskedvideo()` just strips `_featuresN` → `.hdf5` in the SAME
    folder when there's no `/Results.../` path segment to trigger directory substitution.
    Replicated at `~/Desktop/DTC_viewer/sidney_fat4_20260928_{TM,BM}/`. Verified by replaying
    the full open-sequence (both `updateVideoFile` and `updateSkelFile` logic) in a script —
    no exceptions, resolves correctly.
  - **This pattern is now the reusable recipe** for visually checking any future DT_C-only
    (raw-mp4) session: COMPRESS-only run of Tierpsy 1.5 on the raw mp4 → masked hdf5 (view-only,
    discard/ignore any classical tracking output) → `metadata_featuresN.hdf5` copy +
    `metadata.hdf5` symlink in one folder → open in Tierpsy viewer.
- **RIA_FoodSources session (`20261009_124727_RIA_FoodSources`, 3 cameras TL/TM/BM, NA22/OP50/
  HB101 D1 FUDR) — submitted, found a real camera-overlap bug, redone correctly:**
  - Found a **prior, more careful submission already on Cheaha** for the same videos:
    `FoodSources_20261009_{TL,TM,BM}` (uncropped raw, **per-camera ruler-calibrated µm/px**:
    TL=11.0327, TM=11.0231, BM=10.9745 — params at `tierpsy-tracker-1.5/experiments/
    food_sources_aging/params/MAT_NN_raw_bg_sf09_{cam}_ruler20261009.json`) — detect+features
    **COMPLETED**. Also a `_sfruler` refinement in progress (same per-camera µm/px, further
    tuned `scale_factor=0.8897` vs the standard `0.9`).
  - My first submission (`RIA_FoodSources_20261009`) used the **cropped** mp4s but the
    **generic** `params/MAT_NN_raw_bg_sf09.json` (µm/px=11.12 for all 3 cameras, not
    per-camera calibrated) — worse than the existing work on scale, so **cancelled**
    (40903859/40903862).
  - **★ Serhat flagged heavy track fragmentation vs. sidney_fat4's clean tracks → investigated
    and confirmed a real camera-FOV-overlap bug specific to this rig setup.** Pulled a raw frame
    from each of TL/TM/BM: **all three show partial slivers of neighboring dishes at the frame
    edges** (confirmed visually). Checked sidney_fat4's TM/BM frames the same way — **clean,
    single dish, full black border, no overlap** — so this is a property of this particular
    multi-camera rig arrangement, not a general DT_C/pipeline issue.
  - **Quantified how much overlap explains the fragmentation**, using the completed
    `FoodSources_20261009_{TL,TM,BM}` results against each camera's known crop box
    (from `cropped/crop.log`): tracks whose centroid falls **outside** the dish crop box are
    consistently shorter than tracks inside (TL: 111 vs 189 frames median; TM: 177 vs 351) —
    confirms contamination tracks are real and junkier. **But they're only ~15% of all tracks**
    (TL 79/517, TM 115/778) — most of the fragmentation is happening to tracks genuinely
    **inside** the dish too (median 189–351 frames out of a ~14,650-frame/10-min video is still
    heavy fragmentation). **Conclusion: overlap is a real, confirmed, partial cause — cropping
    will remove that ~15% of junk tracks — but it is NOT the dominant driver of the fragmentation
    Serhat noticed.** Scale calibration (this run used flat `0.9`, not the further-refined
    `0.8897`) or genuine worm density/touching in this assay are the more likely remaining
    cause — revisit once the cropped+calibrated redo below lands. (BM was an outlier: only 42
    tracks total, 0% outside the dish, median 3918 frames — much cleaner than TL/TM for reasons
    not yet investigated.)
  - **Action taken:** cancelled the `_sfruler` jobs (same uncropped-overlap problem) and my own
    wrong-scale cropped job, then resubmitted **3 corrected per-camera sessions** —
    `RIA_FoodSources_20261009_{TL,TM,BM}_cropped` — combining the cropped mp4 (fixes overlap)
    with each camera's correct ruler-calibrated µm/px (fixes scale): detect+features jobs
    TL 40904139→40904140, TM 40904171→40904174, BM 40904206→40904207.
  - Also built (then abandoned) a `~/Desktop/DTC_viewer/` setup for the old uncropped
    `FoodSources_20261009_*` results, using the same COMPRESS-for-viewing recipe as sidney_fat4
    — **killed partway through** once the cropped redo was decided, since it was for the
    run being superseded. Redo this (viewer for the new cropped+calibrated results) once
    those jobs finish.
  - **NEXT:** once the 3 cropped+calibrated jobs finish, pull results, check whether
    fragmentation actually improved, and build the viewer for the new results.
- A separate new session `FS_day2_20261010` (3 cameras TL/TM/BM, 601s, full `session_metadata.
  json`) was also submitted via `submit_new_recording.sh` (detect 40903928 → features 40903930)
  — an earlier aborted take of the same session (`20261010_112605_FS day 2`, no metadata, ~4 min
  shorter) was deleted at Serhat's request. **This session likely has the same camera-overlap
  risk as RIA_FoodSources** (same rig) — check its raw frames for neighbor-dish bleed before
  trusting its detections; not yet checked.

### 2026-10-09 — Codec / resolution / crop benchmark launched on Cheaha (raw-video size reduction)
- **Goal:** shrink the 4.4 GB/5-min raw mp4s without hurting DT_C tracking; also find what could be
  compressed on the fly at recording. **Full plan, job IDs, paths, metrics, pass criteria and a
  RESUME CHECKLIST: `notes/CODEC_BENCHMARK_PLAN.md`** (read it first if continuing).
- **Setup:** 3 test videos (A = D30 35mm TL, B = D10 35mm TR, C = sparse 24-well) x up to 33 variants
  (H.264/H.265/AV1/MJPEG/all-intra/NVENC x resolution 100/75/50/35% x CRF; Stage-1 network-scale
  `e`; Stage-2 arena crop/mask). Scripts in `hpc/codec_test/`; ffmpeg env `ffenc` on Cheaha;
  results land in `/scratch/turkmen/codec_test{,_B,_C}/Results_NN/`.
- **Key finding (mechanics, not a result):** downsampling the file does NOT lower GPU memory because
  `scale_factor` (=0.9/s) re-upscales to the net's trained scale (~14 GB on the A4000 either way).
  Memory only drops via lower effective net scale `e` (Stage 1) or cropping (Stage 2).
- **Measured:** file sizes (e.g. H.264 50% crf23 = 9.9 MB vs 4.4 GB original); NVENC (A4000) ~125 fps
  at 50% (A100s have no NVENC); a 10 MB NVENC-H.265 50% file runs locally end-to-end (500-frame test:
  28 tracks, max-conc 22, median length 1054 um). Full-length local run in progress.
- **NEXT:** monitor jobs, write `compare_variants.py`, apply the criteria, then Stage 3-5.

### 2026-09-03 — Scripted the "recording → Cheaha" gap for future sessions
- **Closed the Stage 0 gap flagged in `notes/END_TO_END_PIPELINE.md`** ("how raw mp4 gets from
  the rig to Cheaha... if this pipeline runs again, script it") — for the DT_C slice only (the
  Tierpsy 1.5 raw→masked side is still manual, out of scope here).
- **New:** `hpc/submit_new_recording.sh` — one command, run from the local box, that: rsyncs a
  new session's raw mp4 to `cheaha:/scratch/turkmen/RawVideos_new/<session>/`, classifies
  fullFOV vs wells (subdirs if present, else `_well<NN>.mp4` filename match), builds the video
  lists, and submits `dtc_all_fullfov.q`/`dtc_all_wells.q` (GPU detect) then `dtc_features.q`
  (CPU, chained via `--dependency=afterany`). `hpc/sync_dtc_results.sh --session <name>` pulls
  results back to `/data/recordings/DT_C_new/<session>/Results_NN/`.
- **Generalized the 3 `.q` job scripts** (previously hardcoded to the one-off 880-arena
  `RawVideos_all` batch): `LIST`/`PARAMS` now come from `sbatch --export=...` (old defaults
  kept for backward compat), and `dtc_features.q`'s path substitution is now the same literal
  `RawVideos`→`Results_NN` replace tierpsynn itself does (`pre_processing.py:225`), not a
  hardcoded `_all` suffix — works for any session name, not just the old batch.
- **New:** `.claude/commands/dtc-new-recording.md` slash command wrapping the same flow
  interactively (checks Cheaha/Duo auth first, confirms params file, reports job IDs).
- **New:** `notes/dtc_pipeline_slide.png` — a lab-meeting slide graphic of the standalone
  Tierpsy 2.0 (DT_C) pipeline (recording → local landing → Cheaha transfer/detect/features →
  sync back → Tierpsy-compatible output). **Framed as the DT_C production pipeline in its own
  right, not as a 1.5-comparison tool** (Serhat's correction); styled with the 1.5 project's
  Nature figure palette/typography (`tierpsy-tracker-1.5/tools/nature.mplstyle`) for visual
  consistency with other lab figures.
- **Bug caught before first use:** `submit_new_recording.sh` originally dumped all mp4 for a
  session into shared `fullFOV/`/`wells/` folders — but tierpsynn's output filename is fixed
  per parent folder (`skeletonNN.hdf5`, not video-named; `pre_processing.py:225`), and a real
  raw session packs multiple cameras/wells in one folder (confirmed on Prep3:
  `S22_P3-6wD1-06/session_.../` has 6 mp4 — BL/BR/TL/TR/TM/BM). Parallel array jobs would have
  clobbered each other's output — exactly the gotcha already documented in
  `notes/HOW_TO_RUN_DTC.md` §9. **Fixed:** step 3 now reorganizes every mp4 into its own
  `<stem>/<stem>.mp4` subfolder on Cheaha before building lists (idempotent).
- **New:** `notes/dtc_compute_timing_slide.png` — compute/turnaround slide (per-video GPU/CPU/
  RAM/time-cap table + measured runtimes: full-FOV ~65 min/video, wells ~7-15 min/video on
  Cheaha A100; features stage not yet benchmarked). Sourced only from measured numbers already
  in `notes/HOW_TO_RUN_DTC.md` §9 — no invented figures.
- **Not done yet:** nobody has run `submit_new_recording.sh` against a real new session — next
  actual recording should be the first live test (verify fullFOV/wells classification, the
  per-video-folder reorg, GPU partition fit, and that the chained features job waits correctly).
  **Done 2026-10-10** — see that Session Log entry (also found + fixed a pure-fullFOV crash bug).

### 2026-08-20 — Pipeline scripts recovered from Cheaha; confirmed production run = RAW, not masked
- **Reconstructed the full recording→comparison pipeline** by pulling the actual slurm scripts
  off Cheaha (none of this was previously committed to either repo — see
  `notes/END_TO_END_PIPELINE.md` for the full writeup):
  - `hpc/dtc_all_fullfov.q` / `dtc_all_wells.q` / `dtc_features.q` + `params/
    MAT_NN_raw_bg_sf09.json` — the scripts that actually produced the current 880-arena
    `dtc_scale09_all` export (from `/scratch/turkmen/RawVideos_all/`). These supersede the
    old `hpc/detect_skeletons.q`/`feature_calculations.q`/`HPC_RUNBOOK.md`, which were the
    first-pass 107-arena-subset plan (now marked superseded at the top of `HPC_RUNBOOK.md`).
  - Tierpsy 1.5's own separate Cheaha pipeline (`tierpsy_MAT.q` + `generate_tierpsy_list.sh`,
    raw mp4 → `tierpsy_process` → masked hdf5 + classical results) was also never committed —
    pulled into `tierpsy-tracker-1.5/hpc/`.
- **★ Resolved: the production `dtc_scale09_all` run (all 880 arenas, all densities) used
  RAW mp4 input, not masked hdf5** (`remove_background:true` in `MAT_NN_raw_bg_sf09.json`).
  Masked hdf5 was only ever used for the earlier/smaller batches (167-arena subset, omega-coil
  validation, first ~100-107 arena CNN-comparison batch). This closes the open question from
  the 2026-07-20 entry ("spot-check masked before committing the whole study") — moot, since
  the study committed to raw, not masked; the `scale_factor:0.9` fix is confirmed working on
  raw, which is what's actually used everywhere downstream.
- **Two real gaps flagged (not scripted anywhere), for Serhat to fill in if this pipeline runs
  again:** (1) how raw mp4 gets from the rig onto Cheaha (`~/Desktop/MAT Validation/
  3worms_per_plate/...`) in the first place; (2) how Tierpsy 1.5's masked/classical results
  get pulled back from Cheaha to the local box's canonical `/data/recordings/MAT_validation/`.
  Also flagged: `dtc_features.q` runs features directly on Cheaha and produced correct
  non-empty output for the full run, seemingly contradicting the 2026-07-18(c) finding that
  the Cheaha `DT_C` env produces empty features (numba/scipy/pandas skew) — unresolved whether
  that env got fixed or this run got lucky; verify env pins before relying on it again.
- **Also corrected a mistake this session:** built a physical copy-based "3-way comparison
  bundle" (masked+skeletons+features for manual/cnn/DT_C, 88 GB across 166 arenas) before
  realizing `tierpsy-tracker-1.5/ORGANIZATION.md` §7 mandates single-canonical-copy-per-method
  (no duplicate index folder, to avoid drift — likely the cause of the `.premislabelfix` files
  seen next to the CMP filenames CSVs). Deleted the bundle; the correct approach is a
  manifest/index (extend `experiments/mat_validation/analysis/method_comparison_manifest.csv`
  with DT_C paths) — not yet built, still open.
- **NEXT:** decide whether to commit the recovered scripts (`hpc/dtc_all_*.q`, `dtc_features.q`,
  `params/MAT_NN_raw_bg_sf09.json` here; `tierpsy_MAT.q`/`generate_tierpsy_list.sh` in 1.5) —
  currently untracked in both repos. Build the DT_C-inclusive manifest/index. Script the two
  gap steps above if this pipeline will run again for future preps.

### 2026-08-02 — 1.5-vs-2.0 methods & feature-coverage comparison written up
- **`notes/TIERPSY_1.5_vs_2.0_METHODS_FEATURES.md`** (+ `results/feature_inventory_1.5_vs_2.0.csv`,
  all 3016 features flagged per pipeline): formalizes why the two detectors differ and what that
  costs feature-wise. **1.5** = segment → contour → skeletonise (blobs, scale-tolerant, needs the
  80×80 CNN filter for debris, breaks on coils/overlap). **DT_C** = NN predicts an 8-dim eigenworm
  latent per worm directly → decoded to a 49-pt skeleton, no contour/segmentation step at all —
  natively survives coils and overlapping worms, intrinsic debris rejection, but scale-sensitive
  (`scale_factor:0.9`) and produces no width/area/contour.
- **Coverage result: DT_C fills 2315/3016 Tierpsy features (77%).** Everything skeleton-derived —
  posture/eigenworms (1016), locomotion (1133), length/path (86) — is populated identically by
  both pipelines (same feature code, `calculate_summaries`, run on each one's skeleton) and is
  directly comparable. The 701 NaN for DT_C are exactly the contour/segmentation-only features:
  448 blob, 120 width, 40 area, 93 food-edge/contour-path.
- **Practical takeaway for the density study:** behaviour readouts (posture, locomotion, length)
  are valid head-to-head; morphology (width/area) is 1.5-only — use skeleton `length` as the DT_C
  size proxy and exclude width-based features from any DT_C-vs-1.5 contrast. Reconfirms the
  eLife-filter asymmetry (needs `width_midbody`, NaN for DT_C → compare DT_C unfiltered).

### 2026-07-29 — DT_C summary builder extended to the full 880-arena, all-density export
- **`tools/build_dtc_summary_xlsx.py`** repointed at `dtc_scale09_all/featuresN` — the complete
  scale-fixed export, **all 880 arenas across all 4 densities (D1/D3/D10/D30)**, closing the gap
  flagged in the 2026-07-21 instructions (D10/D30 hadn't landed yet at that point).
  Full per-worm 3016-feature table split out to a companion CSV, `DTC_scale09_worms_all.csv`,
  so the main xlsx (`results/DTC_scale09_summary.xlsx`: README/Design/Counts/Videos/Worms-key)
  stays small and fast to open.
- **NEXT:** confirm on the 1.5 side that the full-density comparison
  (`compare_plate_auto_cnn_vs_manual.py`-style, DT_C as 7th method) has been re-run against this
  complete 880-arena set; chase the D30 under-detection / duplicate-split cleanup flagged
  2026-07-20; optional raw-vs-masked crowded spot-check.

### 2026-07-21 — INSTRUCTION (from 1.5 side): export landing OK; finish D10/D30 next
**Status seen from the 1.5 project:** the scale-fixed DT_C plate export is landing correctly at
`/data/recordings/MAT_validation_cnn/CMP__dtc_plate_filt__{features,filenames}.csv` (updated 08:03).
**461 arenas, `length_50th=1021µm` (scale_factor=0.9 confirmed working), unfiltered, D1(316)+D3(145)**
(24w 172, 96w 240, 35mm 25, 6w 24). Source `DT_C_cnn_subset/dtc_scale09_d13/`.
- **1.5 comparison already ran** on the available overlap: 235 matched D1/D3 arenas (∩ manual/auto/cnn).
  DT_C ≈ **9% median |%dev| from the manual gold** on the 2315 skeleton features it can compute
  (auto ~2%, CNN ~1.2%) — expected for a different detector; DT_C can't compute 701 (width/blob/area).
  This is NOT DT_C underperforming — its edge is coils + **D10/D30**, which aren't exported yet.
- **★ INSTRUCTIONS for the tierpsy_2.0 / Cheaha session:**
  1. **Finish D10/D30** (the crowded cases) — that's where DT_C is supposed to win and where the 1.5
     comparison most needs it. D1/D3 (sparse) is the least-interesting regime for DT_C.
  2. Keep exporting to the SAME `CMP__dtc_plate_filt` / `CMP__dtc_filt` names (the 1.5 tools read those);
     it will re-fold automatically. Note the run is **scale_factor=0.9** in this log (already done).
  3. Also emit the **per-worm `CMP__dtc_filt`** (trajectory) alongside plate, for the fragmentation /
     per-worm-count comparison (it updated too — 461-ish; good).
  4. Optional: a raw-vs-masked spot check on 1–2 crowded wells once D10/D30 lands (raw is on Cheaha).
- **NEXT (1.5 will do when D10/D30 arrives):** re-run `compare_plate_auto_cnn_vs_manual.py`-style 4-way
  incl. DT_C on the full density range; then the DT_C-specific coil/turn richness view.

### 2026-07-20 — ★★ SCALE FIX: `scale_factor: 0.9` fixes duplicates + length + fragmentation
- **Root cause found (Serhat's hypothesis, confirmed):** the model trained at **12.4 µm/px**; our
  rig is **11.12 µm/px** (finer) → worms appear **~12% bigger** to the net (measured 88 px vs the
  ~79 px it trained on). Our configs had `scale_factor: null` (no correction). The author's own
  debugging script hardcodes `scale_factor = 0.9 ≈ 11.12/12.4` for finer-than-Hydra data.
- **The oversize caused THREE problems at once** (diagnosed from the video Serhat watched —
  "double skeletons + colors changing"):
  1. **Duplicates** — net over-fires on one worm; NMS can't merge (double skeletons).
  2. **Length under-trace** — splines ~10% short.
  3. **Fragmentation** — flickery/duplicated detections break the tracker's identity.
- **Test (raw D30 arena `prep2_35mm_D30_02_TL`, Cheaha A100, job 39417028):** rerun with
  `scale_factor: 0.9`, all else identical. **Result vs baseline vs manual truth (27 worms, 24 max-conc):**
  | metric | manual | baseline(null) | **scale=0.9** |
  |---|---|---|---|
  | duplicate rate | — | 7.1% | **1.2%** |
  | max-concurrent (dedup) | 24 | 26 | **26** |
  | worm length | 1.08 mm | 0.97 mm | **1.06 mm** |
  | distinct track IDs | 27 | 268 | **54** |
- **Fragmentation is fixed at the SOURCE, not by relinking.** A custom dedup+Hungarian relink got
  baseline 268→168, but **scale=0.9 alone → 54** (native tracking). Relink on the *clean* scale-fixed
  output **hurt** (54→68): the native tierpsynn tracker (memory=15, merge window=50) already handles
  clean detections; my relink over-splits them. → **Recommendation: just set `scale_factor: 0.9`,
  keep native tracking.** (To close 54→27 further, tune native memory/merge, not bolt-on relink.)
- **Density study (163 arenas):** duplicates scale with crowding (D1 0% → D30 1.7%) — but that was
  all at scale=null. Fragmentation (ID-inflation) was high even at D1 (~6.8×) → NOT mainly crowding;
  it was the scale mismatch feeding the tracker bad detections. Expect the scale fix to help all densities.
- **DONE:** set `scale_factor: 0.9` in `params/MAT_NN_singlearena.json` + `MAT_NN_96well_nobg.json`.
  Validated on RAW; masked worms are the same px size so it should apply — **spot-check masked before
  committing the whole study.** Manual ground truth for a plate = `/trajectories_data.worm_label==1`
  in the 1.5 `Prep*/results/fullFOV|wells/S*/*_featuresN.hdf5`.
- **NEXT:** re-run the study arenas with `scale_factor: 0.9` (at least crowded/full-FOV); refresh CMP
  vs 1.5; masked spot-check. Figures/GIFs in `~/Desktop/DT_C_HPC_results/` (`DTC_D30_scalefix_compare.gif`).

### 2026-07-19 (b) — Sending ALL raw (fullFOV+wells) to Cheaha for raw-vs-masked test
- **Decision (Serhat):** run the full DT_C analysis on RAW mp4, not just the 167-subset — send
  ALL raw fullFOV + wells for Prep1/2/3 to Cheaha, **excluding the starved Prep1 6-well D30**.
  Motivation: masked hdf5 inherits Tierpsy's under-detection; raw is the independent input (esp.
  for crowded/overlap cases). NOTE the frame-846 coil recovery was proven ON masked, so masked
  isn't disqualified for isolated coils — raw matters mainly at high density/overlap.
- **Scope:** fullFOV + wells only (the analysis videos; NOT multiwell_src). **886 mp4, ~1.6 TB.**
  Sources: NAS for Prep1/2 (+ Prep3 wells), LOCAL for Prep3 fullFOV (faster). Dest:
  `cheaha:/scratch/turkmen/RawVideos_all/Prep<N>/<fullFOV|wells>/`.
- **★ Starved exclusion — naming gotcha:** the starved files are named `P1-6wD30_...` (underscore,
  no plate no.) inside session dir `S15_P1-6wD30-01`. A `P1-6wD30-*` (dash) pattern MISSES them.
  Correct rsync exclude = `*P1-6wD30*` (prep-specific → Prep2/3 fed 6wD30 kept). Verified: 6 starved
  mp4 excluded, P1-35D30 (fed) + Prep2/3 6wD30 (fed) preserved.
- **Transfer script:** `hpc/send_raw_to_cheaha.sh` — rsync, resumable, skips masked/results dirs.
  PREREQ: `ssh cheaha.rc.uab.edu true` (Duo) to seat the ControlMaster socket (currently EXPIRED),
  then run under tmux: `bash hpc/send_raw_to_cheaha.sh 2>&1 | tee ~/xfer_raw_cheaha.log`.
- **Next (on Cheaha):** detect DT_C on the raw; run the raw-vs-masked crowded (D10/D30) sanity
  test — if masked==raw detections, keep masked (convenient); else use raw for high density.

### 2026-07-19 — DT_C exported into 1.5 comparison format; results across 100 arenas
- **Full 107-arena masked batch done** on Cheaha (detect) + local features (60 wells + 47 D10/D30).
  **100 arenas** with features (~6 wells empty). Then submitted the **60 D1/D3 full-FOV** (masked,
  24 GB upload) to complete the 167 — detecting now. Also uploaded ALL **167 raw mp4 (508 GB)** to
  Cheaha `RawVideos_rawmp4/` for a future raw-vs-masked crowded test.
- **★ Exported DT_C → the 1.5 CMP format** per `notes/DTC_TO_TIERPSY_FORMAT.md`. Route: feed DT_C's
  `metadata_featuresN.hdf5` straight into Tierpsy `calculate_summaries` (tierpsynn vendors Tierpsy's
  feature code → identical defs). **Two fixes:** (1) DT_C writes `expected_fps` but not `fps` → add
  `fps=25` attr to `/trajectories_data` or the summary bails (0 worms). (2) eLife size filter is
  hardcoded to `['length','width_midbody']` (`parsers.py:243`); DT_C `width_midbody` is all-NaN
  (skeleton-only) → width filter drops everything → run **UNFILTERED** (§4 route b; width feats n/a).
- **Data files (100 arenas):** `/data/recordings/MAT_validation_cnn/CMP__dtc_filt__{features,filenames}.csv`
  (traj: 4933 worms × 3019 feats) + `CMP__dtc_plate_filt__*` (101 plate rows). Staging tree
  `/data/recordings/DTC_results/` (copies + fps attr). Format verified == CNN's.
- **★ Decision (Serhat): NO filters at all for DT_C** in the comparison. Edited 1.5
  `tools/build_cnn_comparison3.py`: added `traj_dtc`(clean=False)/`plate_dtc` as the 7th method,
  `load(clean=False)` skips merge/coil + coverage. Effect: merge/coil drops **0%** (DT_C coilers
  don't spike length — validates coil handling); coverage<375 would've dropped 72% (short tracks);
  we keep **all 4933**. → DT_C column will show more/shorter worms than coverage-filtered methods.
- **RESULTS (100 arenas, `~/Desktop/DT_C_HPC_results/`):** detection accurate through D10 (maxConc
  9–11 vs 10; 6-well ≥ 35mm), **D30 under-counts** (21–26 vs 30). **Coiling in 85/100** arenas —
  DT_C skeletonizes omega coils (the 1.5-fail case), incl. from masked hdf5. **Genuine 2-worm
  touches handled** (both skeletons kept distinct). Crowded-case artifacts seen: under-detection,
  duplicate (2 IDs/1 worm), split (1 worm/2 IDs). medLen ~1008 µm (matches 1.5). Figures/GIFs:
  fig_DTC_summary_100arenas, fig_touching_real, omega_coil GIFs, crossing/split examples.
- **NEXT:** finish D1/D3 detection → refresh CMP files to full ~160 → run `build_cnn_comparison3.py`
  (DT_C is 7th method). Optional: raw-vs-masked crowded test (raw already on Cheaha); investigate
  D30 under-detection + split/duplicate cleanup.

### 2026-07-18 (c) — CNN-subset comparison launched; Cheaha HPC; **Cheaha features-env bug**; omega WIN
- **Goal:** run DT_C on the SAME 167 arenas as the 1.5+CNN comparison subset
  (`~/projects/tierpsy-tracker-1.5/.../analysis/cnn_subset_arenas.csv`; 60 wells 24/96w +
  107 full-FOV 35mm/6w). Mapping in `hpc/subset_mapping.csv` (all 167 → masked hdf5).
- **Local well batch** (60) started, then MOVED to Cheaha for speed (parallel vs ~17h sequential).
- **Full-FOV (12.2 MP) OOMs the local 16 GB A4000 while the 1.5 job runs** → run on Cheaha.
  GPU *can* do 12 MP with `XLA_PYTHON_CLIENT_PREALLOCATE=false`; the local blocker is host RAM
  (1.5 CNN run uses ~23 GB of 32, no swap).
- **Cheaha setup:** env `DT_C` at `/home/turkmen/miniforge3/envs/DT_C`, code `/home/turkmen/
  tierpsy_tracker_2.0`, model checkpoint present. Data in `/scratch/turkmen/DT_C_cnn_subset/`.
  **JAX needs `module load CUDA/12.1.1` + `cuDNN/8.9.2.26-CUDA-12.1.1`** (local-CUDA jaxlib) or
  detection dies with "DNN library initialization failed". Partitions: amperenodes (A100) /
  pascalnodes (P100). **QOS caps ~4 concurrent GPU jobs** (`QOSMaxGRESPerUser`). SSH: Cheaha
  needs Duo (interactive) + load-balancer host-key quirk → `~/.ssh/config` has
  `UpdateHostKeys no` + ControlMaster (auth once, tools reuse socket). `run_dtc.sh` on Cheaha
  is STALE (dead /data/user paths); the miniforge env above is the working one.
- **★ ROOT-CAUSE BUG:** **the Cheaha DT_C env produces EMPTY features** (0 worms) for every
  arena — detection+tracking are fine (skeletonNN has all tracks), but `_process_skeletons`
  yields nothing. Cause = **dependency skew**: Cheaha has numba 0.65.1 / scipy 1.10.1 /
  pandas 1.5.0 vs the WORKING local env numba 0.64.0 / scipy 1.11.2 / pandas 1.5.3. Confirmed:
  running features LOCALLY on a Cheaha-detected skeleton → real worms (6). This also explains
  why Serhat's PREVIOUS Cheaha DT_C runs looked empty (he saw detections in the viewer).
- **★ WORKAROUND (in use): detect on Cheaha (GPU, parallel), extract features LOCALLY** (CPU-only:
  `CUDA_VISIBLE_DEVICES="" ... main_process_local.py --track_detect False --get_features True`).
  Ongoing loop `/tmp/feat_loop.sh` (log `/data/recordings/DT_C_local_feat/feat_loop.log`) rsyncs
  each skeletonNN back and runs features (-P5). Working tree `/data/recordings/DT_C_local_feat/`.
  FIX-LATER option: pin numba 0.64.0 / scipy 1.11.2 / pandas 1.5.3 in the Cheaha env.
- **★ OMEGA RESULT (the win):** on masked-hdf5 wells DT_C detects & **skeletonizes through omega
  coils** (head-tail/length down to 0.07, ~118-161 coiled frames on single worms) — the exact case
  1.5 fails. Proves the **masked/COMPRESS hdf5 does NOT skip omega bends** for individual coilers.
  Figures/GIF in `~/Desktop/DT_C_HPC_results/` (fig_omega_coil_check.png, omega_coil.gif,
  fig_skeletons_on_worms.png, fig_DTC_hpc_preliminary.png). Preliminary counts: wells give 2-3
  substantial worms, median length ~952 µm (matches 1.5 ~979). One caveat seen: DT_C sometimes
  MISSES a clear worm on masked input (low-contrast/edge). Overlap case (crowded D10/D30) still
  detecting — that's where masking might merge worms (open question).
- **NEXT:** let the feat loop finish all 107 → then (a) coil check on crowded D10/D30 (overlap +
  masking test), (b) full 1.5-vs-DT_C comparison on the shared arenas, (c) investigate missed-worm.

### 2026-07-18 (b) — DT_C validated end-to-end; masked-vs-raw; decision to use masked hdf5
- **Read the whole 1.5 project + the DT_C code/env/GitHub** (repo `WeheliyeHashi/tierpsy_tracker_2.0`;
  core model = Alonso & Kirkegaard DeepTangle, `deeptangle/`; wrapper = `tierpsynn/`). Confirmed
  env `DT_C` (py3.10, jax 0.4.13 cuda12/cudnn89), JAX runs on GPU 1, model checkpoint loads
  (~47.3M params, in `extras/models/parameters_...` — the empty `models/model/` dir is unused).
- **Entrypoint = `ProcessLocal`** → per-video `tierpsynn_process` → detect → track (memory=15) →
  features. Documented run recipe + gotchas in "How to run DT_C" above (RawVideos-in-path,
  `*.hdf5` glob, env-on-PATH, Results_NN output, HDF5-only no CSV).
- **Raw-data locations** captured by another agent in `notes/RAW_DATA_LOCATIONS.md`: no raw hdf5
  exists (raw = mp4). Complete raw mp4 on NAS (`…/MAT_analysis/Prep<N>/{fullFOV,wells,multiwell_src}`);
  local raw only for Prep3; masked hdf5 local for all preps.
- **Masked-vs-raw test** on the SAME arena (P3-24wD3-01 TM well03, capped 1500 fr): masked hdf5
  (`/mask`) vs raw mp4 (NAS), same params. Result: **both tracked the same 2 persistent worms**;
  the raw run added a 21-frame corner track (id1) that visual check (montage/GIF, Serhat confirmed)
  showed is **BACKGROUND, no worm** — a false positive. Masking suppressed it → masked was cleaner.
  → so masked hdf5 is fine for sparse wells; the naive "raw is always better" is not true here.
  Caveat: still must test a CROWDED/COILING well, where masking could delete real overlaps.
- **Note:** area in `metadata_featuresN.hdf5/blob_features` is a constant placeholder (=100) — use
  `length` from /timeseries_data, not area, for now.
- **In progress (background, GPU 1, sequential):** full-length 24-well D3 (raw) + 96-well D3
  (masked, no-bg, `MAT_NN_96well_nobg.json`). First-test outputs copied to
  `~/Desktop/DT_C_first_test/` (figures, per-worm CSVs, result hdf5).
- **Next:** see NEXT above (check for missed real 3rd worm; crowded/coiling test; features_summary
  aggregation → compare vs 1.5+CNN subset).
- **HOW to export DT_C into the 1.5 comparison format** is now fully specified:
  `notes/DTC_TO_TIERPSY_FORMAT.md` (skeleton→Tierpsy `_featuresN.hdf5` → exact
  `calculate_summaries` → `CMP__dtc_filt__*` / `CMP__dtc_plate_filt__*` in
  `/data/recordings/MAT_validation_cnn/`). This makes DeepTangle the 7th method in the
  1.5 `build_cnn_comparison3.py` comparison. Caveat flagged: skeleton-only DT_C fills the
  motion/curvature/length tierpsy-16 features but not the width ones (need widths/contour).

### 2026-07-18 — project created
- Spun off Tierpsy 2.0 work into its own project after establishing (in the 1.5 project)
  that DeepTangle targets our exact failure modes (overlap/coiling/high-density/debris).
- Wrote CLAUDE.md + notes/TIERPSY_2.0_OVERVIEW.md capturing what DeepTangle is, why it
  matters for the density study, key locations (code `~/tierpsy_tracker_2.0/`, env `DT_C`,
  GPU/JAX), and the next steps above.
- **Next:** Serhat will continue the 2.0 work in a new chat rooted in this folder.

### 2026-10-25 -- Codec benchmark: interior rescoring, cq29-31, Obsidian page
- Interior-only rescoring and the NVENC cq29/30/31 test on five 35 mm videos are done and on the results page (artifact Version 11, section "cq29-31"). cq29/30/31 pass all criteria on 5/5 videos; cq31 is 127x smaller (~35 MB per video) vs cq33 314x (4/5, one thin curvature miss). Details in `notes/CODEC_BENCHMARK_PLAN.md` section 15.
- Decision: cq31 is the next candidate to test on 6-well and 24-well panel videos; the verdict (archive CRF 23, live NVENC as second copy) stands until then.
- New: `hpc/codec_test/apply_criteria.py`; `/obsidian-page` command (`.claude/commands/obsidian-page.md`) and the page `~/Documents/obsidian/Tierpsy 2.0/Codec benchmark.md` (pushed to the vault repo; it still needs the cq29-31 result added). Obsidian Sync is not used; the vault syncs by the obsidian-git plugin and is not open in Obsidian on this PC.
- Fat-aging report can be shared via a symlink folder `~/share_aging` on port 8001.
- Security: the vault's git remote URL contains a GitHub token in plain text -- revoke and switch to ssh.
- Next: run cq31 on 6-well/24-well; density-study check; recorder pilot. Uncommitted: all codec changes since `89ba1af` -- commit.

### 2026-10-27 -- Codec benchmark: cq32, same-video rerun, feature heatmap, missed coils
- NVENC cq32 (v54) on the five 35 mm videos: passes 5/5 (all detections and interior), 117 MB for the five (191x, ~23 MB/video); thinnest margin tracks on 35 mm D30 BL 75 vs 69 (+8.7%, limit +10%). cq32 is now the candidate to test on 6-well and 24-well.
- Rerun of the original through the pipeline on the five 35 mm videos (`v50_rerun_original`, jobs 41050938-41050947): median feature change 0.02%, max 1.3% -> the tracker is deterministic enough; feature shifts under compression are real effects.
- Feature heatmap `results/figures/fig8_feature_changes.png` (`hpc/codec_test/feature_heatmap.py`; single panel, all detections, 64 features, cq32 and same-video rerun columns). Largest shifts: head-tip angular/relative velocities (-4 to -7% NVENC, -9 to -10% x264 CRF 28/30).
- Missed coils: on 35 mm D30 BL 0.52% of original skeletons have no cq32 partner; coiled worms (end-to-end/length < 0.3, 1.9% of skeletons) are missed ~2-3x more often; misses rise with compression. Likely cause (blur of fine detail lowers detector confidence) is NOT yet tested. `hpc/codec_test/make_missed_curvature_figure.py` reads /tmp pickles (needs making self-contained).
- Results page = artifact Version 14. Next: cq32 on 6-well/24-well; test the blur hypothesis; density-study check; recorder pilot. Uncommitted: all codec changes since `89ba1af` -- commit.

### 2026-10-28 -- Fat-aging: scale + background per age, track cleanup, D01 strain stats, D02 rerun
- **Track fragmentation is not crop/codec.** Cropped vs raw D03 clip (Cheaha A100): 179 vs 190 IDs, 93% detection match at 0.61 px. Cause is `scale_factor` vs worm size (age).
- **Background removal erases still/small worms.** `remove_background: true` subtracts the video mean and masks pixels within `SVD_threshold` (6) of it (`tierpsynn/analysis/detect_track_process.py:112-113`), so worms that don't move vanish. `remove_background: false` found the missed worms (FAT-1 D01 TM clip: 31.0 -> 36.4 worms/frame; Serhat counted ~36). Side effect: still junk on the plate rim/bubbles (worse on uncropped D06: +3.8 edge detections/frame).
- **D01 = scale 1.10, background off** (all strains; chosen by eye: 0.90 misses small worms, 1.15 more false detections, 1.20 breaks tracks). Full rerun: Cheaha `Results_NN_new/FATaging_D01_*_cropped_sf110nobg`, local `~/dtc_d01_nobg`. FAT-4 at old 0.90 had only 11-13 worms/frame; now ~30.
- **D02 = scale 0.90, background off** (1.00/1.10 collapse tracking; 0.90 rim junk is removed by the cleanup; better FAT-4 continuity by eye). Full rerun submitted: job 41081185 -> `FATaging_D02_*_cropped_sf090nobg`.
- **New tools (fat_aging/):** `track_quality.py` (per-individual coverage; joins a track that restarts <=250 frames / <=30 px later), `clean_tracks.py` (keep individuals tracked >=50% of video, drop still junk moving <=20 px; 60 px removed real slow FAT-4 worms), `make_qc_video.py` (proxy video of kept individuals), `run_dtc_local.sh` (local GPU 1 run; A4000 OOMs at scale >=1.05 -> use Cheaha), `d01_heatmap.py`, `d01_cleanup_compare.py`, `d01_group_stats.py`, `make_scale_report.py` (+ `scale_background_report.html`). Viewer patch to read DT_C mp4 directly: `~/tierpsy-tracker` branch `dtc-mp4-viewer`, tag `dtc-viewer-v1`.
- **D01 result (cleaned, 27-37 worms/plate):** model strain + camera, BH-FDR over 226 features: FAT-4 vs N2 205/226 significant (shorter, slower, pauses 0.56 vs 0.19, less head turning); FAT-1 vs N2 72/226 (mainly more variable curvature; pauses slightly more). Cleanup barely moved FAT-4 effects (r=0.96) but changed FAT-1 more (r=0.77). Caveat: 3 plates/strain from one day/batch.
- Next: when job 41081185 finishes -> clean + summarise + group stats for D02; consider writing re-joined identities back into the results; then D03+ (needs its own scale test; check rim junk on uncropped D06+). Old D01-D04 results at age-mismatched scales should not be used for strain comparisons.

### 2026-10-30 -- Fat-aging: all days D01-D09 analysed (size rule, dead worms, survival, lipid logic, report)
- **Settings final:** D01 1.10, D02 0.90, D03 0.80, **D04-D09 size rule** scale = 970 / plate median length (N2 ~0.70-0.79, FAT-1 ~0.75-0.88, FAT-4 ~0.80-0.87), background removal off everywhere. D04 assembled from N2 0.70 / FAT-1 0.75 / FAT-4 0.80 runs (full-video test: 0.80 split big N2 worms into ~500 pieces). D06-D09: Cheaha job 41097053 (35 videos; 1 reused at 0.80).
- **Cleanup (clean_tracks.py) final:** keep all worms incl. fragments (Serhat: dropping fragmented worms biases); remove tracks outside the plate (arena = largest bright region of the median frame; e.g. 97 rim tracks in D06 BM N2 r2); remove still junk; remove + count **dead worms** (immobile >=50% of video at one site; **recount_dead.py** adds an appearance check: contrast >= 0.65 and width >= 6 px on the median image - calibrated on 5 dead worms Serhat confirmed vs 5 D01 agar grooves/streak/bubble). Review copies `~/dtc_<day>_review` number dead worms 9000+, still junk 8000+ (confirmed in viewer).
- **Adult cutoff bug fixed:** summaries had used >=700 um on all days; progeny (no FUDR) then entered D03+ (D07 length dip to 830 um). Now 700 um D01-D02, **1000 um from D03** (as the original pipeline); re-summarised D03-D09.
- **Protocol/timeline:** eggs plated 2026-10-07 (D00); D01 = 10 Oct = 70-72 h = first day of adulthood; transfers at D02 (11 Oct) and D05 (14 Oct; hand counts in fat_aging/manual_counts.csv, plate n = round rn); no FUDR. Video live-adult count (95th pct) vs hand count at D02: +0.4 worms, r = 0.95. timeline.csv has recording times (D03 06:55 morning, ~20 h after transfer -> N2-only dip at D03 = day effect, consistent over its 3 plates).
- **Results (report fat_aging/optimized_report.html, figures/key_lines.png, story.png, lipid_logic.png):** FAT-4 slower per body length, paused more and more often, less body bend, longer dwelling on (almost) every day; FAT-4 head bend converges on N2 by D04; FAT-1 faster than N2 per body length, less body bend. Lipid logic (fat-1: no n-3/EPA, more ARA; fat-4: no ARA/EPA, DGLA/ETA up; composition from literature, approximate): shared both = time forward/paused, body bend (EPA/n-3?); opposite = forward speed (ARA dose? fat-4 < N2 < fat-1); fat-4 only = head turning, pause frequency, bend variability, dwelling (ARA/delta-5 loss?). Hypotheses -> dietary EPA/ARA rescue + GC-MS.
- **Survival proxy:** live adults rel. to D1 fall to ~0.6 for N2 and FAT-1 by D06-D09 but stay ~0.95 for FAT-4; the drop coincides with D06 = first day on the new rig (BL/BM/BR) - needs hand counts after D05 to separate deaths/loss from detection. Dead worms: 0 (D01-D03), 1 (D04), 12 (D06), 7 (D07), 1 (D08), 4 (D09).
- **Open:** later plate-change hand counts (survival); check D06 rig change vs worm loss; D07 behaviour odd for all strains (rot sessions + exposure tests); optional D03 rerun with size rule; egg detector (295 labels so far; Tierpsy EggCounting tool exists in MAT); new Blackwell workstation (rebuild DT_C env, CUDA 12.8+).
- **Decline rates (plot_decline.py, figures/decline.png):** D3-D9, % of own D3 value, model strain x age + camera: all strains decline at similar rates (no rate differs from N2, min q = 0.14, also without D07); FAT-4 differences are present from early adulthood, not age-emerging; FAT-1 activity score hints at faster decline (p = 0.07).
- **Published:** report as artifact https://claude.ai/artifact/M91BuSGEzfs73VQ3tmFn1z (private until shared; rebuild with `PUBLISH_DIR=<dir> python fat_aging/build_optimized_report.py`, then republish the same file).

### 2026-11-04 -- Overview page, egg detectors, CoTracker test, student pipeline, NSC panel draft
- **Overview page** (private artifact https://claude.ai/artifact/HqFyohcKCJw5mYkB6TP6oH, v2): rig, M.A.T., Tierpsy 1.5 vs DT_C, counting (worms, eggs, plate-assay rig), sample results, open items. No photo of the physical rig found - slot left on the page.
- **Egg detection on the 295 hand labels** (`fat_aging/eggs/yolo/`): YOLOv8n with sliced inference (plain full-image inference found 0 eggs): held-out D04 P/R 0.76/0.90 (conf 0.05); other day (D01 TL) recall 0.42. Heatmap U-Net: val F1 0.85, same other-day recall (0.42, P 0.91). Marks are ~1 px from the blob centre (`snap_marks.py`), so centring is not the issue; the limit is 18 training blocks from one plate. **Labelling page now has U-Net suggestions** (`g`; accepted marks get `src: unet`, reviewed windows with suggestions get a 4th value 1). Restart the server on 8765 to use it. Keep the held-out test video blind (suggestions off).
- **CoTracker3** (`fat_aging/cotracker_all.py`, results in ~/cotracker_out): on 34 DT_C fragment breaks (D03+D04 N2 plates), points seeded on track A land on track B in 47%; control (nearest other worm) 16%. Useful as a check on a proposed join, not as a fixer (fails at crossings/coils). No ground truth for the links.
- **Student pipeline:** `tools/dtc.py` (check / submit / status / pull / summary / view) + `notes/STUDENT_GUIDE_DTC.md`; `hpc/status_session.sh`. Defaults = MAT-validation (sf 0.9, bg on) for D1 adults on the MAT rig. check + summary tested; submit/status/pull NOT tested (Cheaha needs Duo); try `status` on an old session first.
- **NSC Exploratory request** redrafted around a full fat-strain panel x 3 independent cohorts (`grants/NSC_exploratory/request_panel_draft.*`); open: strain list, budget/core quotes, deadline.
- **Other:** Deserno & Bozek 2025 (bioRxiv 10.1101/2025.02.14.638285) = label-free pose/behaviour embeddings; single-worm OWMD data, no code link seen. c302 (OpenWorm connectome simulation) does not analyse video.
- **Next:** label more eggs from other days/cameras + one blind full test video; retrain; test the Cheaha status script; D06 rig-change vs survival (hand counts after 14 Oct).

### 2026-11-06 -- Codec benchmark: cq19 reference, well-plate cq19, Tierpsy 256 heatmap, summary page
- NVENC cq19 (`v55`) on all 11 panel videos + 5 35 mm: files 2.6-3.0 GB (35 mm, 6-well), 0.15-0.57 GB (96/24-well); panel total 21.2 GB = 1.7x smaller than raw -> reference only. Passes 8/11 (all detections), 9/11 (interior), same as cq28. Only criterion missed: track count, on 35 mm D10 (20 vs 18, +11%) and 6-well D10 (17 vs 13); 96-well D3 on all detections is the production-run corner/wall errors.
- Finding: the 24-well speed rank-correlation misses disappear at cq19 (0.96-0.97 vs 0.86-0.95 at cq28/cq33/CRF23) -> compression effect, not a reference problem. 6-well D10 track count does not follow the compression level (cq19 17, cq28 12, cq33 15).
- Tierpsy 256 summary (`hpc/codec_test/summary256_codec.py`, `heatmap256_codec.py`) on the five 35 mm videos: orig, rerun, cq19, cq28-32 -> `results/figures/fig10_tierpsy256_changes.png`, `results/codec_tierpsy256_changes.csv`. 226 of 256 features have values. Median change: rerun 0.06%, cq19 1.1%, cq28-32 1.7-2.0%; features changed >5%: rerun 2%, cq19 12%, cq28 17% -> cq32 24%. Percent changes meaningless where the original median is ~0.
- Results page (artifact Version 15, https://claude.ai/artifact/9uw8m5Ky2T4J4xUNvPQanm): new "Results at a glance", "cq19 and wells", "Tierpsy 256" sections; conclusion updated. Verdict unchanged (archive CRF 23; live NVENC cq33 as second copy) -- no setting reaches 10/11.
- Scripts: `hpc/codec_test/make_missed_curvature_figure.py` now self-contained (was reading /tmp pickles). Source video for it is `/data/recordings/DT_C_codec_test/overlay/src_BL.mp4`.
- Next: cq32 on 6-well/24-well/96-well (candidate: 191x on 35 mm); test the blur hypothesis for missed coils (detector confidence); a fragmentation check (track-length distribution) instead of the +10% track-count rule; density-study check on compressed input; recorder pilot.

### 2026-11-06 (later) -- Codec benchmark: archive vs live 256-feature heatmaps, page Version 17
- Tierpsy 256 summaries added for x264 CRF 23 (archive) and NVENC cq33 (live) (`summary256_codec.py`, `ONLY=crf23|cq33`). `hpc/codec_test/heatmap256_archive_live.py` -> `fig11_tierpsy256_archive_live.png` (percent change, colour -100..+100%, value in brackets) and, with argument `sd`, `fig12_tierpsy256_archive_live_sd.png` (change in SDs of the feature across the 5 original videos, colour -1..+1 SD); CSVs `results/codec_tierpsy256_archive_live{,_sd}.csv`.
- Result: archive and live are close (median change 1.7% vs 1.8%; 0.10 vs 0.12 SD; >5%: 23% vs 26%; rerun 0.06% / 0.003 SD). Both shift the head-tip relative velocities by ~2 SD; live differs from archive on some path-curvature features (e.g. d_path_curvature_tail_w_backward_abs_90th +30% vs -1.4%).
- Percent change is not meaningful where the original is near zero; the SD yardstick comes from only 5 videos of different densities (coarse). A better yardstick: SD between replicate plates of the same group (e.g. fat-aging data) -- not done.
- Results page = artifact Version 17 (6.2 MB; tall heatmaps embedded as 64-colour PNG via `build_report.py` to keep the page small -- the 9 MB version did not open in the browser).
- Next: cq32 on the well plates; fragmentation metric instead of +10% track-count rule; blur hypothesis for missed coils; density-study check; recorder pilot.

### 2026-11-06 (evening) -- Codec benchmark: paired and equivalence tests on the Tierpsy 256 features
- `hpc/codec_test/paired_tests256.py`: per-feature paired t-test (5 pairs, original vs setting) with BH false-discovery correction, plus equivalence tests (two one-sided t-tests) at margins 0.1 / 0.25 / 0.5 SD of the feature across the 5 original videos. Only 147 of 226 features present in all 5 videos can be tested. Outputs `results/codec_tierpsy256_paired_tests.csv`, `codec_tierpsy256_equivalence_counts.csv`.
- Result: p<0.05 in 3 of 147 for the rerun (chance ~7), 9 at cq19, 42-56 at cq28-33 and CRF 23 -> compression shifts features consistently. After FDR 0-16 (erratic, low power). Equivalent within 0.5 SD: live cq33 108/147, archive CRF 23 121, cq19 136, rerun 147; within 0.25 SD: 73 / 90 / 112 / 145; within 0.1 SD: 23 / 42 / 59 / 138. Not equivalent: mostly head-tip kinematics (e.g. relative_to_neck_radial_velocity_head_tip_50th +2.2 SD).
- `hpc/codec_test/heatmap_paired256.py` -> `fig13_tierpsy256_paired_equivalence.png` (change in SD with * for p<0.05, and equivalence category). On the results page (Version 19).
- Caveats: n=5 pairs, SD margin from 5 videos of different densities (coarse); margins chosen by me.
- Next: cq32 on the well plates; fragmentation metric; blur hypothesis for missed coils; SD yardstick from replicate plates (fat-aging); density-study check; recorder pilot.

### 2026-11-06 (night) -- Conclusion revised: live compression not required
- Decision (Serhat): compression does not have to be live on the camera or recorder PC; compress after recording, any machine or Cheaha. Best offline setting: x264 CRF 23 (~20 min CPU per 5-min video, no GPU) -- NVENC cq28 nearly tied (22x, ~4 min on GPU; 9/11 interior vs 8/11, but fewer features equivalent: 80 vs 90 within 0.25 SD); smaller option cq32 (191x, 5/5 on 35 mm) still needs a well-plate test. Live NVENC cq33 stays possible, not needed; keep raw until the density-study check.
- Page (Version 20) conclusion now has a statistics bullet (paired/equivalence tests) and a paragraph on the Tierpsy compress steps: 1.5 COMPRESS = adaptive-threshold worm mask stored as masked HDF5 + a full frame every ~200 s (~0.9 GB per 4.5 GB video, ~5x, 25-30 min CPU/video, everything downstream uses it); 2.0 DeepTangle has no compress step, reads raw mp4 and does its own background subtraction, so 1.5 masked files cannot be used; the codec step here is separate storage that 2.0 reads directly.

### 2026-12-04 -- Fat-aging behaviour-cluster heatmaps and talk (recorded from the files; work done 19-20 Nov)
- **Heatmaps** (`fat_aging/plot_cluster_slide.py`, `plot_cluster_slide_log2fc.py`; env `tierpsy`; 16:9 slides to `fat_aging/figures/cluster_heatmap_*_slide.{svg,png,pdf}`): features x strain-day, rows clustered into K=6 behaviour clusters, side strips = cluster + feature family, plus a correlation matrix of the profiles and cluster means over age.
  - z-score version (`cluster_heatmap_slide`, `cluster_heatmap_all_slide`): z across all 72 videos, mean per strain x day.
  - log2 fold-change versions: `REF=sameday` = strain / N2 of the same day (`cluster_heatmap_all_log2fc_slide`); `REF=n2mean` = strain / mean of all 24 N2 plates, so the N2 block shows N2 ageing (`cluster_heatmap_all_log2fc_n2mean_slide`, latest, 20 Nov 06:25). Env knobs: `K`, `VMAX` (colour limit, default 1 = 2-fold), `REF`, `FEATSET`.
  - Fold change needs one sign: 63 of 2,311 size-normalised features were dropped (values cross zero), leaving 2,248; 72 plates, 8 recorded days (D1-D4, D6-D9). Tables: `fat_aging/cluster_log2fc_vs_N2.csv`, `cluster_log2fc_vs_N2mean.csv`.
  - From the n2mean figure: fat-4 is strongly negative in cluster 5 (angular velocity / speed) at all ages; fat-1 is closer to N2. Not yet checked statistically here.
- **Other slide figures:** `plot_corr_explainer.py`, `plot_volcano_slide.py` (D1 vs D4, first 5 days), `plot_lipid_logic_slide.py`, hero title images (`figures/hero_title_slide/`).
- **Talk:** `fat_aging/build_presentation.py` (python-pptx) -> `fat_aging/presentation/FatAging_talk.pptx` (+ pdf, `figure_captions.md`).
- Not logged at the time; this entry was written from file dates and the figure. Decisions behind K=6, Ward linkage and the feature filter are not recorded.
- Next: Serhat wants help with the heatmaps (what exactly: to be decided); cluster stats / which features drive cluster 5.

### 2026-12-17 -- Fatty-acid desaturase aging study RESTARTED (new plating; dotted food ruined the first run)
- **Why:** the food on the plates of the first run (D01 5 Dec, D03 7 Dec) had dots on it, so the experiment was restarted with a new cohort. Treat the 5/7 Dec recordings as not usable for the aging question. Their videos are on the NAS (`/mnt/mat-nas/...D01_r1-5`, `...D03_r1-5`); the full D01/D03 Cheaha submission was never done.
- **Timeline (t = 0 = plating):** plated Mon 14 Dec 2026 08:30; last molt about 40 h later (Wed 16 Dec about 00:30; an estimate, may differ between strains); transferred to experiment plates Wed 16 Dec 15:00 (about 54.5 h); first recordings Thu 17 Dec afternoon (about 77 h).
- **Day label = hours after plating** (e.g. `H077`), not D-numbers: the plating time is exact, the molt time is not. Exact hours can always be computed from the timestamp in the file name (t0 above). Old fat-aging scripts parse `D01`-style labels and need a small change for `H077` before use.
- **Design:** 7 strains (N2, fat1, fat2, fat3, fat4, fat7, fat4xfat1), 20 worms per plate. fat3: 3 plates; every other strain: 5 plates. 33 plates in 6 recording sessions (r1-r6, 6 cameras each). Each of the six other strains skips one session; fat3 takes the spare camera in r2, r3, r4; cameras r1-BL, r5-TM, r6-BM stay empty. Strains rotate over cameras (each strain on a different camera in every session). No within-session control (decided). Layout: `fat_aging/restart/layout_H077.csv` (random seed 20261217).
- **Scale for the full runs:** not chosen yet. Scale test running on Cheaha (queued 7 Dec): N2 + fat3, D01 r1 at 0.9/1.0/1.1/1.2, D03 r1 at 0.7/0.8/0.9/1.0 (`hpc/submit_scaletest.sh`, sessions `FADaging_scaletest_*`). Note the test was on the old (dotted-food) cohort; the new worms are at about 77 h, adults of about day 1.
- Next: record sessions r1-r6 this afternoon; check the scale-test results (pull, compare N2 vs fat3); then submit the new recordings with the chosen scale.

### 2026-12-17 (addendum) — per-camera µm/px from ruler
- Measured all six cameras with the cut ruler (0.5 mm ticks): BR 10.93, BM 10.93, BL 10.94, TR 10.96, TM 10.98, TL 11.01 µm/px (mean 10.96, ~1.4% below the 11.12 in parameter files; scale factor ≈ 0.88–0.89 vs 0.90).
- Saved in `params/camera_um_per_px_20261217.json` and `notes/CAMERA_UM_PER_PX_20261217.md`. MAT app `holder_profiles.py` still writes 11.0 into session metadata (not changed).
- Freed 102 GB locally (deleted `hpc_stage_FATaging_D04/D08/D09`, verified identical on `/mnt/mat-nas`); 187 GB free.
- Next: record restart D1, check files, copy to NAS, check Cheaha scale test (jobs 41710533–41710630), choose scale per strain.
