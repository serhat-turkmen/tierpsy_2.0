# Analysing MAT-rig videos with Tierpsy 2.0 (DeepTangle-Crawling)

For videos of **day-1 adult C. elegans filmed on the MAT rig** (25 fps, 11.12 µm/px). One command, `tools/dtc.py`,
does every step. The settings are the MAT-validation defaults: `params/MAT_NN_raw_bg_sf09.json`
(scale factor 0.9, background removal on). If your worms are a different age, or the videos come from another
microscope, **stop and ask Serhat**: the scale factor depends on how big the worms look.

## Before you start (once)
- A Cheaha account and its Duo set-up. Set your user name: `export DTC_USER=yourname` (default is `turkmen`).
- Work from the repo folder: `cd ~/projects/tierpsy_2.0`.
- Videos must be the **raw `.mp4` files** from the rig (not masked `.hdf5`).
- Choose a session name: `Name_Strain_Day_Date`, for example `IAN_N2_D1_20261104`. Letters, digits, `_`, `.`, `-` only.

## The six steps

**1. Check the videos** (nothing is uploaded)
```bash
python tools/dtc.py check /path/to/videos /data/recordings/IAN/20260731_1645_80_TM.mp4
```
You see each video's size, frame rate and length. Fix everything under "CHECK THESE BEFORE SUBMITTING".
Typical problems: the same video twice (a `cropped/` copy and a full-frame copy: keep one), a video that stopped early
(tiny file), a different frame rate.

**2. Approve Duo, then submit**
```bash
ssh yourname@cheaha.rc.uab.edu true        # approve the Duo prompt on your phone
python tools/dtc.py submit /path/to/videos --session IAN_N2_D1_20261104
```
It asks before uploading. It copies the videos to Cheaha, starts detection (one GPU job per video), and starts the
feature job, which waits for detection to finish by itself. You don't need to stay connected.

**3. Watch progress** (approve Duo again if asked)
```bash
python tools/dtc.py status --session IAN_N2_D1_20261104
```
It shows how many videos have finished detection and features, the job states, and the reason for any failed job.
The last line says `complete` when everything is done. Each detection job is allowed up to 3 hours, and a job that
waits in the queue first is normal.

**4. Pull the results to this computer**
```bash
python tools/dtc.py pull --session IAN_N2_D1_20261104
```
Results go to `~/DT_C_results/<session>/Results_NN/` (set `DTC_LOCAL_ROOT` to change that).

**5. Look at the detections** (always do this before trusting numbers)
```bash
python tools/dtc.py view --session IAN_N2_D1_20261104
python tools/dtc.py view --session IAN_N2_D1_20261104 --video TL_N2     # pick one by name
```
Run it on the computer's own screen. It opens the Tierpsy viewer on one video.

**6. Make the feature table**
```bash
python tools/dtc.py summary --session Ayse_N2_D1_20261104
```
Output: `~/DT_C_results/<session>/summary/features_summary_tierpsy_256_*.csv`, one row per video, 256 Tierpsy features
(plus `filenames_summary_*.csv` to match rows to videos). It uses worm tracks of at least 250 frames (10 s) and worms
of 700–3000 µm length.
Width features are empty (`NaN`) with DT_C. The network predicts skeletons, not outlines.

## What a good result looks like (check in the viewer)
- Every worm on the plate has a skeleton, and the skeleton follows the body from head to tail.
- No skeletons on the plate edge, on bubbles, on agar grooves or on dust.
- One worm = one track number for most of the video. Worms that cross may swap or restart a track briefly. That is expected.
- The number of worms is about what you see by eye. Roughly check three frames.
- Worm length in the table is around 1000 µm for day-1 adults.

## If something looks wrong
| What you see | Likely cause | What to do |
|---|---|---|
| Two skeletons on one worm, or skeletons too long/short | scale factor is wrong for these worms | ask Serhat; do not change the parameter file yourself |
| Worms broken into many short tracks | scale, or crowding | ask Serhat with the video name |
| Skeletons on the plate rim or on dust | junk detections | note the video; they are filtered by the track and length limits in the summary |
| `status` shows a job FAILED | out of memory, time limit or a bad video | copy the line shown under "problems" to Serhat |
| `status` says no live connection | Duo not approved | run the `ssh ... true` line again |
| `summary` finds no features | `pull` not done, or the features job failed | run `status`, then `pull` |

## Where things are
- Command: `tools/dtc.py` (`python tools/dtc.py -h` lists everything).
- Cheaha job scripts: `hpc/` (`submit_new_recording.sh`, `status_session.sh`, `sync_dtc_results.sh`).
- Pipeline notes: `notes/HOW_TO_RUN_DTC.md`, `notes/END_TO_END_PIPELINE.md`.
