# MAT rig µm/px per camera (ruler, 2026-12-17)

Cut ruler on agar, 0.5 mm minor ticks, ~28-30 ticks per frame, tilted rulers rotated flat before measuring.
Pictures: `/opt/MAT/calibration/ruler_check_20261217_<CAM>/`. Frames are 2863x2860 (BR 4024x3036).

| Camera | serial | px per 0.5 mm | µm/px | scale factor (µm/px / 12.4) |
|---|---|---|---|---|
| BR | 24803542 | 45.73 | 10.93 | 0.881 |
| BM | 24608383 | 45.76 | 10.93 | 0.881 |
| BL | 24536721 | 45.72 | 10.94 | 0.882 |
| TR | 24844046 | 45.63 | 10.96 | 0.884 |
| TM | 24608380 | 45.54 | 10.98 | 0.885 |
| TL | 24803544 | 45.43 | 11.01 | 0.888 |

Mean 10.96 µm/px (range 10.93-11.01), ~1.4% below the 11.12 in parameter files; session metadata says 11.0.
Error ~ +-0.3% (single frame, ruler tilt/flatness).
