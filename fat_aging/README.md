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

## Files here
- `rename_fat_aging.py` — one-off rename of D01/D02 to this scheme (dry-run default). Already applied;
  for later age-days, add the new sessions to its `SESSIONS` table or copy the pattern.
- `rename_log_fat_aging.csv` — every old → new path from the 2026-10-11 rename.

## Not part of this study
- `20261010_113019_FS day 2` — separate project.
- `20261010_124010_Serhat_Washed fat strains 1` — incomplete 61 s test, deleted 2026-10-11.
