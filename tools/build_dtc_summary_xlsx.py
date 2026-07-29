#!/usr/bin/env python3
"""Per-video + per-worm Excel summary for the DeepTangle (DT_C, scale=0.9) run.

Mirrors the Tierpsy 1.5 study workbook (MAT_Prep1_Prep2_features.xlsx):
README / Design / Counts / Videos (per-arena) / Worms (key) / Worms (all).
Source = DT_C calculate_summaries output (trajectory + plate), UNFILTERED, scale=0.9.
Rebuild as more densities finish detection (currently D1/D3).
"""
import pandas as pd, numpy as np, re, os, glob, math

D   = '/data/recordings/DT_C_cnn_subset/dtc_scale09_all/featuresN'
OUT = os.path.expanduser('~/Desktop/DTC_scale09_summary.xlsx')
REPO= '/home/serhat/projects/tierpsy_2.0/results'; os.makedirs(REPO, exist_ok=True)
WORMS_ALL_CSV = os.path.expanduser('~/Desktop/DTC_scale09_worms_all.csv')  # full 3016-feat table (too big for a fast xlsx sheet)

FMT ={'35':'35mm','6w':'6-well','24w':'24-well','96w':'96-well'}
AREA={'35mm':855.0,'6-well':1546.0,'24-well':371.0,'96-well':82.0}
BL=1.2
NFR=2480   # DT_C detects every step_size=3 frames over 7500 -> ~2480 detection timepoints
pat=re.compile(r'P(?P<p>\d)-(?P<fmt>\d+w?)D(?P<d>\d+)(?:-(?P<plate>\d+))?_\d{8}_\d{4}_\d+_(?P<cam>[A-Z]{2})(?:_well(?P<well>\d+))?')
KEY_FEATS=['length_10th','length_50th','length_90th',
 'curvature_mean_head_abs_50th','curvature_mean_midbody_abs_50th','curvature_mean_hips_abs_50th',
 'curvature_std_midbody_abs_50th','quirkiness_50th',
 'speed_midbody_10th','speed_midbody_50th','speed_midbody_90th',
 'angular_velocity_midbody_abs_50th','motion_mode_paused_fraction',
 'eigen_projection_1_abs_50th','eigen_projection_2_abs_50th',
 'eigen_projection_3_abs_50th','eigen_projection_4_abs_50th',
 'width_midbody_norm_10th','minor_axis_w_forward_50th']   # last two are NaN (skeleton-only)

def hdr(p,k):
    for i,l in enumerate(open(p)):
        if l.startswith(k): return i
def nn(fmt,n):
    A=AREA[fmt]; return (math.sqrt(A)/2)/BL if n==1 else (1/(2*math.sqrt(n/A)))/BL
def regime(n,b): return 'individual' if n==1 else ('independent' if b>5 else ('occasional' if b>=2 else 'frequent'))
def fmap(fn):
    t=open(fn).read(); t=t[t.index('file_id,'):]
    return {int(i):os.path.basename(x.replace('\n',' ').strip())
            for i,x,_ in re.findall(r'(\d+),(.*?),(True|False)',t,flags=re.DOTALL)}
def meta_for(name):
    g=pat.search(name or '')
    if not g: return dict(prep=None,group=None,format=None,density=None,dens_n=np.nan,plate=None,camera=None,well=None,plate_id=None)
    fmt=FMT[g['fmt']]; plate=g['plate'] or '01'; grp='wells' if g['well'] else 'fullFOV'
    return dict(prep='prep'+g['p'],group=grp,format=fmt,density='D'+g['d'],dens_n=int(g['d']),
                plate=plate,camera=g['cam'],well=g['well'],
                plate_id=f"prep{g['p']}_{fmt}_D{g['d']}_{plate}"+(f"|{g['cam']}"+(f"|w{g['well']}" if g['well'] else "")))

# ---------- load per-worm (trajectory) ----------
tfp=glob.glob(f"{D}/features_summary_tierpsy_trajectory_*.csv")[0]
tfn=glob.glob(f"{D}/filenames_summary_tierpsy_trajectory_*.csv")[0]
tj=pd.read_csv(tfp,skiprows=hdr(tfp,'file_id,'))
nm=fmap(tfn)
md=pd.DataFrame([meta_for(nm.get(int(f))) for f in tj['file_id']])
W=pd.concat([md,tj],axis=1)
W['coverage']=W['n_skeletons']/NFR
W['area_mm2']=W['format'].map(AREA); W['area_per_worm']=W['area_mm2']/W['dens_n']
W['nn_bl']=[nn(f,int(n)) if pd.notna(f) else np.nan for f,n in zip(W['format'],W['dens_n'])]
W['contact_regime']=[regime(int(n),b) if pd.notna(b) else None for n,b in zip(W['dens_n'],W['nn_bl'])]
if 'length_50th' in W:
    med=W.groupby('format')['length_50th'].transform('median')
    mad=W.groupby('format')['length_50th'].transform(lambda s:(s-s.median()).abs().median())
    W['merge_coil_flag']=(W['length_50th']>med+5*mad)|(W['length_50th']>1600)|(W.get('length_90th',0)>1600)
W=W[W['format'].notna()].reset_index(drop=True)

META=['prep','group','format','density','dens_n','plate','camera','well','plate_id',
      'contact_regime','nn_bl','area_mm2','area_per_worm','n_skeletons','coverage','merge_coil_flag']
featcols=[c for c in tj.columns if c not in ('file_id','worm_index','n_skeletons')]

# ---------- per-video (arena) ----------
pfp=glob.glob(f"{D}/features_summary_tierpsy_plate_*.csv")[0]
pfn=glob.glob(f"{D}/filenames_summary_tierpsy_plate_*.csv")[0]
pl=pd.read_csv(pfp,skiprows=hdr(pfp,'file_id,')); pnm=fmap(pfn)
pmd=pd.DataFrame([meta_for(pnm.get(int(f))) for f in pl['file_id']])
V=pd.concat([pmd,pl],axis=1)
nworms=W.groupby('plate_id').size().rename('n_worms')
covmax=W.groupby('plate_id')['coverage'].max().rename('coverage_max')
V=V[V['format'].notna()].merge(nworms,on='plate_id',how='left').merge(covmax,on='plate_id',how='left')
V['area_mm2']=V['format'].map(AREA); V['coverage_plate']=V['n_skeletons']/NFR
VID_COLS=['plate_id','prep','group','format','density','dens_n','plate','camera','well',
          'area_mm2','n_worms','n_skeletons','coverage_plate','coverage_max']+[c for c in KEY_FEATS if c in V.columns]

# ---------- Counts ----------
def counts_table(df):
    rows=[]
    for (fmt,dens),g in df.groupby(['format','density']):
        rows.append(dict(format=fmt,density=dens,
            videos=g['plate_id'].nunique(),
            worms=len(g),
            worms_cov67=int((g['coverage']>=0.67).sum()),
            merge_coil=int(g['merge_coil_flag'].sum()) if 'merge_coil_flag' in g else 0))
    return pd.DataFrame(rows).sort_values(['format','density'])
CNT=counts_table(W)

# ---------- Design ----------
des=[]
for fmt in ['35mm','6-well','24-well','96-well']:
    row={'Arena':fmt,'Area (mm2)':AREA[fmt]}
    for n in [1,3,10,30]:
        b=nn(fmt,n); row[f'nn_bl n={n}']=round(b,1); row[f'regime n={n}']=regime(n,b)
    des.append(row)
DES=pd.DataFrame(des)

# ---------- README ----------
readme=[
 ('DeepTangle (DT_C) — scale=0.9 worm summary',''),
 ('Generated','rebuild as densities finish; currently D1/D3 (crowded D10/D30 fullFOV still detecting)'),
 ('Source','DT_C tierpsynn detect+track (scale_factor=0.9, raw mp4, remove_background) -> Tierpsy calculate_summaries, UNFILTERED'),
 ('Rig','11.12 um/px, 25 fps, 5-min video; DT_C detects every 3rd frame -> ~2480 detection timepoints (=NFR here)'),
 ('Worms',f'{len(W)} DT_C tracked worms across {W["plate_id"].nunique()} analysed videos'),
 ('Features','3016 Tierpsy features (select_feat=all). NOTE width/area/blob/contour features are NaN — DT_C is skeleton-only.'),
 ('SHEETS',''),
 ('  Design','arena areas, nearest-neighbour distance (BL) & contact regime per density'),
 ('  Counts','video & worm counts by format x density, coverage>=67%, merge/coil flags'),
 ('  Videos','one row per analysed arena: worm count + frame-weighted plate medians (this is the fragmentation-robust view)'),
 ('  Worms (key)','per DT_C track: metadata + quality (coverage/merge_coil) + ~20 interpretable skeleton features'),
 ('  Worms (all)','per DT_C track: full 3016-feature table -> companion CSV DTC_scale09_worms_all.csv (too big for a fast sheet)'),
 ('KEY COLUMNS',''),
 ('  coverage','n_skeletons / 2480 detection frames (fraction of the video the track spans)'),
 ('  merge_coil_flag','TRUE = length outlier (per-format median+5*MAD, or >1600um) — likely merge/coil'),
 ('  n_worms','DT_C tracks per video — inflated by fragmentation (no manual join); use max-concurrent for true count'),
 ('CAVEATS',''),
 ('  UNFILTERED','no eLife size filter (DT_C widths are NaN); includes short fragment tracks. Prefer the Videos/plate view.'),
 ('  fragmentation','one worm may span several tracks; per-worm medians are fragment-biased, plate (Videos) is frame-weighted & robust'),
 ('  scope','D1/D3 only so far; D10/D30 (fullFOV) pending — regenerate this workbook when they complete'),
]
RM=pd.DataFrame(readme,columns=['field','value'])

# ---------- write ----------
for path in (OUT, f"{REPO}/DTC_scale09_summary.xlsx"):
    with pd.ExcelWriter(path, engine='openpyxl') as xw:
        RM.to_excel(xw,'README',index=False,header=False)
        DES.to_excel(xw,'Design',index=False)
        CNT.to_excel(xw,'Counts',index=False)
        V[VID_COLS].sort_values(['format','density','plate_id']).to_excel(xw,'Videos',index=False)
        W[META+[c for c in KEY_FEATS if c in W.columns]].to_excel(xw,'Worms (key)',index=False)
# full per-worm feature table -> companion CSV (keeps the workbook fast to open)
W[META+featcols].to_csv(WORMS_ALL_CSV,index=False)
print(f"WROTE {OUT}")
print(f"WROTE {WORMS_ALL_CSV}  (full per-worm 3016-feature table)")
print(f"  videos={V['plate_id'].nunique()}  worms={len(W)}  features={len(featcols)}")
print("Counts by format x density:")
print(CNT.to_string(index=False))
