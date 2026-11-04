# Fat-strain aging study (N2 vs FAT-1 vs FAT-4)

Multi-week C. elegans aging time course, recorded on the 3-camera MAT rig (TL/TM/BM),
analysed with DT_C. Raw recordings live in `/data/recordings/`.

## Naming scheme (set 2026-10-11)
- **Strains:** `N2`, `FAT-1`, `FAT-4` (always uppercase, hyphenated).
- **Age:** `D01`, `D02`, … `D10` (zero-padded so it sorts).
- **Round:** `r1`–`r3` = camera-rotation round within an age-day (each strain visits each camera once).
- **Session folder:** `<date>_<HHMM>_FATaging_D<age>_r<round>`
  e.g. `20261011_1028_FATaging_D02_r2`
- **Video:** `<rig prefix YYYYMMDD_HHMM_<serial>_<pos>>_<strain>_D<age>_r<round>.mp4`
  e.g. `20261011_1028_44_TL_N2_D02_r2.mp4`
- Rig sidecars (`*_timestamps.json`, `*_ffmpeg.log`) keep the rig prefix only.
- `metadata.csv` has `strain` and `stage` (age) filled in; `session_metadata.json` has the new session name.

## Camera → strain map (each strain visits each camera once per age-day)

| Session | TL | TM | BM |
|---|---|---|---|
| D01 r1 | N2 | FAT-1 | FAT-4 |
| D01 r2 | FAT-1 | FAT-4 | N2 |
| D01 r3 | FAT-4 | N2 | FAT-1 |
| D02 r1 | FAT-1 | N2 | FAT-4 |
| D02 r2 | N2 | FAT-4 | FAT-1 |
| D02 r3 | FAT-4 | FAT-1 | N2 |

Note the rotation differs between D01 and D02 (D01 r1 ≠ D02 r1), so always read the strain from
the filename / `metadata.csv`, never infer it from the camera.

## Analysis (2026-10-13)
- Use the **per-camera sessions** `DT_C_new/FATaging_D0x_{TL,TM,BM}_cropped` (cropped, ruler-calibrated µm/px 11.0327/11.0231/10.9745,
  scale_factor 0.9) for every day. The combined `FATaging_D01/D02` folders are the first generic-11.12 run (features rescaled afterwards);
  do not mix them in.
- `build_features_table.py` -> `features_per_video.csv` (tracks >=250 frames, per-worm median then per-video median).
- `plot_strains_by_day.py` -> `figures/strain_by_day.{pdf,png}`, `strain_by_day_summary.csv`.
- `check_scale_change.py` -> `scale_change_check.csv` (new/old features differ exactly by the µm/px ratio; tracks identical).
- Rounds r1-r3 are independent plates with independent worms (filmed under rotating cameras): n=3 plates per strain/day.

## Calibration (µm/px, ruler)
Per-camera values are in `calibration.csv`. D06 (2026-10-15, bottom row BL/BM/BR, ruler on agar, no droplets): BL 10.915, BM 10.890, BR 10.891 (mean 10.898).
Recorder `metadata.csv` still holds the generic 11.12; use `calibration.csv` for analysis params.

## Files here
- `rename_fat_aging.py` — one-off rename of D01/D02 to this scheme (dry-run default). Already applied;
  for later age-days, add the new sessions to its `SESSIONS` table or copy the pattern.
- `rename_log_fat_aging.csv` — every old → new path from the 2026-10-11 rename.

## Not part of this study
- `20261010_113019_FS day 2` — separate project.
- `20261010_124010_Serhat_Washed fat strains 1` — incomplete 61 s test, deleted 2026-10-11.

## D07 exposure test (2026-10-16)
Same three plates filmed twice on the new recorder (BL FAT-4, BM FAT-1, BR N2), differing only in exposure.
Named by exposure instead of round: `20261016_1228_FATaging_D07_exp12500` (recorded FIRST = Serhat's "R2") and
`20261016_1234_FATaging_D07_exp9000` (recorded second = "R1"). Recorder metadata stage said "Fay6/day6" (stale) -> set to D07.
Analysis: `FATaging_D07_{BL,BM,BR}_sf072` (scale 0.72, calibration as D06). Raw on NAS, local raw deleted 2026-10-16.
