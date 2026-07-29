# Upstream PR / issue for WeheliyeHashi/tierpsy_tracker_2.0

Patch file: `numpy_compat_fix.patch` (in this folder). Apply with:
`git apply numpy_compat_fix.patch` from the repo root (or `git am` if converted to a commit).

---

## Title
Fix numpy ≥1.24 compatibility (removed `np.int`/`np.float`/`np.bool` aliases) + surface silently-swallowed per-worm feature errors

## Summary
On **numpy ≥ 1.24** the feature-extraction step (`get_features`) silently produces **0 worms**
for every video — detection and tracking work fine (`skeletonNN.hdf5` is correct), but
`metadata_featuresN.hdf5` comes out empty with **no error message**. The cause is vendored code
using `np.int` / `np.float` / `np.bool` (removed in NumPy 1.24), combined with a bare
`except: continue` in `_process_skeletons` that hides the resulting `AttributeError`.

This is easy to miss because `requirements_local.txt` pins `numpy==1.21.6`, where those aliases
still exist (deprecated). It only bites when the environment uses a modern NumPy (e.g. 1.26 on our
HPC). The `np.int`→`int` change is behavior-preserving and safe.

## Symptom
`get_features` reports 0 worms, no error. With logging added, every worm fails with:
```
AttributeError: module 'numpy' has no attribute 'int'.
  File "tierpsy/analysis/ske_orient/checkHeadOrientation.py", line 90, in getBlocksIDs
    block_ids = np.zeros(invalid.size, dtype=np.int)
  ... called from features_spline.py _process_skeletons -> isWormHTSwitched(...)
```

## Root cause
Removed NumPy aliases in vendored code, hit during head/tail orientation + downstream feature
calc. The per-worm `try/except ... continue` in `tierpsynn/analysis/features_spline.py`
swallows the exception, so the whole video yields 0 worms with no diagnostic.

## Changes
1. **NumPy ≥1.24 compatibility** — replace removed aliases with builtins across vendored files:
   `np.int→int`, `np.float→float`, `np.bool→bool`, `np.object→object` (22 sites, 9 files):
   `tierpsy/analysis/ske_orient/checkHeadOrientation.py`,
   `tierpsy/analysis/split_fov/FOVMultiWellsSplitter.py`,
   `tierpsy/features/open_worm_analysis_toolbox/prefeatures/skeleton_calculator1.py`,
   `tierpsy/features/open_worm_analysis_toolbox/utils.py`,
   `tierpsy/features/tierpsy_features/{events,helper,path,smooth}.py`.
2. **Surface swallowed errors** — in `tierpsynn/analysis/features_spline.py`, log the exception in
   the per-worm `except` (`print(f"Worm {i} failed: {type(e).__name__}: {e}")`) so a failing
   feature step is visible instead of silently emitting 0 worms.
3. **Tracker robustness** — in `deeptangle/tracking.py`, guard the links comprehension against
   `StopIteration`/`RuntimeError` (PEP 479 / empty-links), returning `[]` instead of raising.

## Testing
On numpy 1.26.4: before, `get_features` → 0 worms on all videos; after, a 24-well D3 arena that
gives 11 worms locally now gives 11 worms (identical), with only the expected benign per-worm skips
now visible in the log.

## Note for the maintainer
If you prefer to keep the pinned-NumPy contract, this can be framed as "support NumPy ≥1.24" — the
change is safe on 1.21.6 too (`int` etc. are builtins). Bumping the `numpy` pin in
`requirements_*.txt` would make the compatibility guarantee explicit.
