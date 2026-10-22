# Codec benchmark, Stage 3: draft validation panel (for approval, nothing submitted)

Drafted 2026-10-11. Table with raw paths: `results/codec_panel_draft.csv`.
Anchors A, B, C (done) stay in the final analysis; the 11 videos below are NEW. Updated 2026-10-11: CRF 23 added as an archival-tier candidate (5 candidates).

## Candidates to run on every panel video (5 encodes each)
| id | encoder | setting | why |
|---|---|---|---|
| X23 | x264, 100% res | CRF 23 | archival tier: only setting matching the original on everything measured (speed bias <1%, passes 3/3), but 12-38x smaller than raw and 14-20x bigger than CRF 30 |
| X28 | x264, 100% res | CRF 28 | conservative pick (passed A/B/C, speed bias ~1%) |
| X30 | x264, 100% res | CRF 30 | more aggressive pick |
| N33 | NVENC H.264, 100% res | cq33 | the one the recorder could use live |
| N28 | NVENC H.264, 100% res | cq28 | safer fallback if N33 slips |
Dropped: downsampling, HEVC/AV1, crops/masks, CRF 32-33, network-scale changes (reasons in `CODEC_BENCHMARK_PLAN.md`).
Reference = existing production DT_C run of each video (`Results_NN_all`, scale_factor 0.9). Manual truth exists for all 11 (Tierpsy 1.5 `worm_label==1`).

## Panel (11 new videos; all have a production run and manual truth)
| # | regime | prep / camera | video stem | raw size |
|---|---|---|---|---|
| 1 | 35 mm D1 | prep1 BM | P1-35D1-02_20260628_1050_83_BM | 4.5 GB |
| 2 | 35 mm D3 | prep3 BM | P3-35D3-05_20260707_1011_83_BM | 4.5 GB |
| 3 | 35 mm D10 | prep3 BR | P3-35D10-06_20260707_1513_42_BR | 4.5 GB |
| 4 | 35 mm D30 | prep1 TL | P1-35D30-01_20260628_0926_44_TL | 4.3 GB |
| 5 | 35 mm D30 | prep3 BL | P3-35D30-02_20260707_1553_21_BL | 4.5 GB |
| 6 | 6-well D10 | prep2 TR | P2-6wD10-01_20260630_0714_46_TR | 4.4 GB |
| 7 | 6-well D30 | prep3 BR | P3-6wD30-04_20260707_1543_42_BR | 4.5 GB |
| 8 | 24-well D1 | prep3 BR well01 | P3-24wD1-05_20260707_1433_42_BR_well01 | 0.57 GB |
| 9 | 24-well D3 | prep1 BR well04 | P1-24wD3-01_20260628_0933_42_BR_well04 | 3.1 GB (unusually large for a well; check length) |
| 10 | 96-well D1 | prep3 BR well05 | P3-96wD1-02_20260707_1342_42_BR_well05 | 0.17 GB |
| 11 | 96-well D3 | prep2 BM well04 | P2-96wD3-02_20260630_0828_83_BM_well04 | 0.18 GB |
Coverage: all 4 densities, 4 plate formats, 3 preps, cameras TL/BM/BR/BL/TR, two D30 plates for the coil/overlap-heavy end. Anchors add D30 TL (A), D10 TR (B), 24-well D3 (C).
Gap: no video is specifically chosen as coil-heavy; D30 (#4, #5, #7) is the proxy. Could rank by coil rate in the production features first.

## Pass criteria (fixed BEFORE running)
Per video, each candidate vs the production run:
1. tracks <= +10% of reference; max concurrent worms within +-1; duplicate rate <= 2%.
2. recall of manual worms >= reference recall - 1 point.
3. median length within 1%; body speed (speed_midbody) median within 2%; matched-row speed Spearman >= 0.95; curvature medians within 3%.
Candidates are judged separately (two tiers: archival = CRF 23; lean = CRF 28/30 and NVENC). A candidate is accepted if it passes on >= 10 of 11 panel videos (+ A, B, C) and fails none by a wide margin.
Final test (Stage 4): group-level density-study summaries (e.g. speed by density) from compressed vs original input, difference vs the noise floor.

## Cost
- 7 full-frame videos x 5 = 35 detects x ~67 min = ~39 GPU-h; 4 well videos x 5 = 20 detects x ~20 min = ~7 GPU-h (#9 longer). ~46 GPU-h total.
- ~12-14 h wall with 3-4 GPU jobs at once. Encoding: x264 on Cheaha CPU (~30 min each); NVENC locally on GPU 1 (~2 min each), needs the 11 raw videos pulled (~35 GB; disk has ~170 GB free).

## Decisions needed
1. Approve / change the 11 videos (swap any; the CSV lists other arenas per cell).
2. Approve the 5 candidates and the criteria above (especially speed within 2%).
3. Add a coil-heavy video chosen by coil rate?
