# Tierpsy 1.5 vs Tierpsy 2.0 (DeepTangle / DT_C) — detection methods & feature coverage

How the two pipelines find worms and build skeletons, and which of the 3016 Tierpsy
features each can actually populate. Feature coverage is measured empirically from this
study's data (880 arenas, scale=0.9); full per-feature table:
`results/feature_inventory_1.5_vs_2.0.csv`.

---

## 1. Detection & skeletonisation — the core difference

Both end with a **49-point midline skeleton per worm per frame** fed to the *same* Tierpsy
feature engine — but they *get* that skeleton in fundamentally different ways.

| stage | **Tierpsy 1.5 (classical)** | **Tierpsy 2.0 / DT_C (DeepTangle)** |
|---|---|---|
| input | masked HDF5 (COMPRESS) | raw `.mp4` (or masked HDF5) |
| background | COMPRESS static-background removal (offline) | mean-background subtraction, in-pipeline |
| find worms | **segmentation**: adaptive threshold → connected-component **blobs** | **NN detector** (ResNet): per grid-cell, `n_suggestions` predictions of (worm-exists prob + latent) |
| worm shape | trace the blob **contour**, then compute the **midline** as the ridge halfway between the two contour sides | NN outputs an **8-dim PCA / eigenworm latent**; decoded straight to a 49-pt skeleton via a learned PCA matrix (`points_from_pca`) — **no contour, no segmentation** |
| widths / area | measured from the contour (dorsal–ventral distance, enclosed area) | **not produced** — skeleton only |
| temporal | per-frame, independent | predicts a **3-frame window** (t-1, t, t+1) jointly → motion-aware detection |
| overlapping / touching worms | blobs merge → one blob → mis-skeleton or dropped | trained on overlapping worms; each worm predicted separately, de-duplicated by **latent-space non-max-suppression** |
| coils / omega | self-touching contour breaks skeletonisation → fails or coil-flag | eigenworm basis represents coils natively → traces the folded midline |
| debris rejection | optional post-hoc **80×80 CNN "is-worm" filter** | intrinsic — the detector only fires on worm-shaped/-moving objects |
| tracking | nearest-neighbour link + stitch/merge heuristics | `identity_assignment` (memory=15) + `merge_tracks` (window=50) on latent encodings |
| scale sensitivity | segmentation is scale-tolerant | **scale-sensitive** — worms must match the training px size (→ `scale_factor:0.9`, see `HOW_TO_RUN_DTC.md`) |

**One-line summary.** 1.5 = *segment → contour → skeletonise* (pixels first, shape second).
DT_C = *predict the skeleton directly* as low-dimensional eigenworm coefficients (shape first,
no pixels-to-contour step). That is why DT_C survives coils/overlap that break 1.5's
contour step — but also why it produces **no width/area/contour** information.

---

## 2. Feature extraction — same engine, different coverage

**Key point:** both pipelines run the **identical Tierpsy feature code** (`calculate_summaries`,
`select_feat='all'`, 3016 features) on their skeleton. So feature *definitions and units are
identical* — the comparison is valid by construction. What differs is which features can be
*computed at all*, because 1.5 has a contour and DT_C does not.

| feature category | source | **Tierpsy 1.5** | **Tierpsy 2.0 (DT_C)** |
|---|---|---|---|
| **posture / shape** (curvature, bends, angles, **eigenworms**, quirkiness) | skeleton | 1016 | **1016 ✅** |
| **locomotion** (speed, velocity, angular velocity, motion-mode) | skeleton | 1133 | **1133 ✅** |
| **length / path** (length, path curvature, turns) | skeleton | 86 | **86 ✅** |
| length/path needing food-edge/contour (dist-from-food, some path) | contour | 93 | 0 |
| **width** (head/midbody/tail widths + norms) | contour | 120 | 0 |
| **blob** (area, perimeter, Hu moments, box, blob-quirkiness) | segmentation | 448 | 0 |
| **area** | contour | 40 | 0 |
| **axis** (major/minor axis) | skeleton bbox / contour | 80 | 80* |
| **TOTAL** | | **3016** | **2315 (77%)** |

\*axis features are largely skeleton-bounding-box derived, so DT_C fills them; the few that
need width are effectively NaN.

**DT_C populates 2315 / 3016 features (77%).** The 701 it leaves NaN are exactly the
**contour/segmentation-derived** ones: all `blob_*` (448), all `width_*` (120), all `area`
(40), and 93 food-edge/contour path features. Everything **skeleton-derivable** — the
biologically central posture, eigenworm, curvature, locomotion and length features — is
**fully covered by both** and directly comparable.

---

## 3. Practical implications for the density study

- **Behaviour readouts are comparable head-to-head.** Posture (eigenworms, curvature),
  locomotion (speed/motion-mode) and length — the features the study actually reasons about —
  are populated identically by both. Length is the DT_C size proxy.
- **Morphology (width/area) is 1.5-only.** For DT_C, width/area/blob features are n/a; use
  skeleton **length** for size and don't include width-based features in a DT_C-vs-1.5 contrast.
- **DT_C's win is at detection, not features.** It resolves coils, overlaps and high density
  that make 1.5 merge/mis-skeletonise — the failure modes this project was spun off to fix —
  and needs no is-worm filter (no debris false-positives). Cost: no contour → 23% of features
  unavailable, and scale-sensitivity (fixed by `scale_factor:0.9`).
- **Filtering asymmetry to remember** in any comparison: the eLife size filter uses
  `width_midbody` (NaN for DT_C) → DT_C must be compared **unfiltered** or length-filtered only.

See also: `TIERPSY_2.0_OVERVIEW.md` (what DT_C is), `HOW_TO_RUN_DTC.md` (pipeline/params),
`DTC_TO_TIERPSY_FORMAT.md` (feature-export route), `results/feature_inventory_1.5_vs_2.0.csv`
(all 3016 features flagged per pipeline).
