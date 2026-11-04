---
description: Walk a new recording session from local disk through to submitted DT_C Cheaha jobs
---

Walk Serhat through pushing a **new recording session** (raw mp4, not yet on Cheaha) through
DT_C detection + features, using `hpc/submit_new_recording.sh`. This is the "recording ->
Cheaha -> DT_C" slice of the pipeline (see `notes/END_TO_END_PIPELINE.md`); it does NOT touch
the separate Tierpsy 1.5 raw->masked pipeline.

Steps:
1. Ask (if not given in `$ARGUMENTS`): the local path to the new session's raw mp4, and a
   short session name (e.g. `Prep4_20260903`). Confirm whether the local dir is already split
   into `fullFOV/`/`wells/` subfolders or flat (script handles both, see script header).
2. Check Cheaha auth is live: `ssh -o BatchMode=yes -o ConnectTimeout=10 turkmen@cheaha.rc.uab.edu true`.
   If it fails, tell Serhat to run `ssh cheaha.rc.uab.edu true` himself (Duo push) and stop.
3. Confirm the params file: default `params/MAT_NN_raw_bg_sf09.json` (raw input,
   `remove_background:true`, `scale_factor:0.9` — the validated rig-vs-model µm/px fix, see
   PROGRESS.md Session Log). Only override if this is masked-hdf5 input instead of raw mp4.
4. Run `bash hpc/submit_new_recording.sh --local-src <DIR> --session <NAME> --params <PATH>`.
   This rsyncs the mp4 to Cheaha, classifies fullFOV vs wells, builds video lists, and submits
   the detect (GPU array) + features (CPU array, chained via `--dependency=afterany`) sbatch jobs.
5. Report back the job IDs and the remote results path it prints. Remind Serhat to monitor with
   `ssh turkmen@cheaha.rc.uab.edu squeue -u turkmen`, and that once jobs finish he runs
   `bash hpc/sync_dtc_results.sh --session <NAME>` to pull results to
   `/data/recordings/DT_C_new/<NAME>/Results_NN/`.
6. If this is a durable/repeatable session (not a one-off test), remind Serhat to append a
   `PROGRESS.md` Session Log entry per the session protocol in `CLAUDE.md`.

$ARGUMENTS
