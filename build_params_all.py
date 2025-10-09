from pathlib import Path
import pandas as pd
import numpy as np
import pymovements as pm
import warnings
from tqdm import tqdm

warnings.filterwarnings('ignore')

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "gazebase"
CACHE = ROOT / "_cache"

SR = 1000.0
THRESHOLD = 50.0
WIN = 11
POLY = 2
MIN_SAMPLES = 6

TASKS = ['BLG', 'FXS', 'HSS', 'RAN', 'TEX', 'VD1', 'VD2']
TARGET_TASKS = ['FXS', 'HSS', 'RAN']

def segments_from_speed(speed, threshold, min_len):
    if speed is None or len(speed) == 0:
        return []
    mask = np.isfinite(speed) & (speed > threshold)
    segs, in_seg, start = [], False, 0
    for k, flag in enumerate(mask):
        if flag and not in_seg:
            in_seg, start = True, k
        elif not flag and in_seg:
            if k - start >= min_len:
                segs.append((start, k))
            in_seg = False
    if in_seg and (len(mask) - start) >= min_len:
        segs.append((start, len(mask)))
    return segs

ds = pm.Dataset('GazeBase', path=str(DATA))
ds.scan()
info = ds.fileinfo['gaze'].to_pandas()

data = np.load(CACHE / 'availability_tensor.npz')
all_subjects = data['subjects']

print(f"Processing ALL {len(all_subjects)} subjects")
print(f"Total files: {len(info)}")

results = []

for subj in tqdm(all_subjects, desc="Subjects"):
    subj_files = info[info['subject_id'] == subj]
    
    for _, row in subj_files.iterrows():
        
        fp = DATA / 'raw' / row['filepath']
        if not fp.exists():
            continue
        
        df = pd.read_csv(fp)
        valid = (df['val'] == 0) if 'val' in df.columns else np.ones(len(df), dtype=bool)
        df_v = df.loc[valid].reset_index(drop=True)
        
        mask = df_v[['n','x','y']].notna().all(axis=1)
        pos = df_v.loc[mask, ['n','x','y']].reset_index(drop=True)
        if len(pos) < 100:
            continue
        
        gaze = pm.gaze.from_pandas(
            pos.rename(columns={'n':'time','x':'x_deg','y':'y_deg'}),
            time_column='time',
            position_columns=['x_deg','y_deg'],
            experiment=pm.Experiment(sampling_rate=SR, origin='center')
        )
        
        gaze.pos2vel(method='savitzky_golay', window_length=WIN, degree=POLY)
        gaze.detect('ivt', velocity_threshold=THRESHOLD, minimum_duration=MIN_SAMPLES)
        
        vel = gaze.frame['velocity'].to_list() if 'velocity' in gaze.frame.columns else []
        if vel:
            speed = np.array([np.hypot(v[0],v[1]) if (v and len(v)==2) else np.nan for v in vel])
            segs = segments_from_speed(speed, THRESHOLD, MIN_SAMPLES)
        else:
            speed, segs = None, []
        
        pos_list = gaze.frame['position'].to_list() if 'position' in gaze.frame.columns else []
        
        fix = None
        if gaze.events and len(gaze.events) > 0:
            ev = gaze.events.frame
            fix = ev.filter(ev['name']=='fixation') if 'name' in ev.columns else None
        
        dur = len(pos) / SR
        
        res = {
            'subject': row['subject_id'],
            'round': row['round_id'],
            'session': row['session_id'],
            'task': row['task_name'],
            'dur': dur,
            'n_sacc': len(segs),
            'n_fix': int(len(fix)) if fix is not None else 0,
            'rate': len(segs)/dur if dur>0 else 0,
        }
        
        if segs and pos_list:
            pos_arr = np.array(pos_list, dtype=object)
            amps, durs, peaks = [], [], []
            for a, b in segs:
                if b - a <= 1:
                    continue
                xa, ya = pos_arr[a] if pos_arr[a] is not None else (np.nan, np.nan)
                xb, yb = pos_arr[b-1] if pos_arr[b-1] is not None else (np.nan, np.nan)
                amps.append(np.hypot(xb-xa, yb-ya))
                durs.append((b-a)*1000/SR)
                if speed is not None:
                    peaks.append(np.nanmax(speed[a:b]))
            
            if amps:
                res['amp'] = float(np.nanmean(amps))
                res['amp_std'] = float(np.nanstd(amps))
            if durs:
                res['sdur'] = float(np.nanmean(durs))
            if peaks:
                res['vel'] = float(np.nanmean(peaks))
            if len(amps) > 5 and len(peaks) > 5:
                c = np.polyfit(amps, peaks, 1)
                res['slope'] = float(c[0])
        
        if fix is not None and len(fix) > 0:
            fix_pd = fix.to_pandas()
            if 'duration' in fix_pd.columns:
                res['fdur'] = float(fix_pd['duration'].mean())
            if 'dispersion' in fix_pd.columns:
                res['fdisp'] = float(fix_pd['dispersion'].mean())
        
        if 'dP' in df_v.columns:
            p = df_v['dP'].dropna()
            if len(p) > 0:
                res['pupil'] = float(p.mean())
        
        task = row['task_name']
        if task in TARGET_TASKS and 'xT' in df_v.columns and pos_list:
            tgt = df_v.loc[mask, ['xT','yT']].reset_index(drop=True)
            vt = tgt.notna().all(axis=1)
            if vt.sum() > 10:
                xT = tgt.loc[vt,'xT'].values
                yT = tgt.loc[vt,'yT'].values
                pos_arr = np.array(pos_list, dtype=object)
                x_pos = np.array([p[0] if p is not None else np.nan for p in pos_arr[vt]])
                y_pos = np.array([p[1] if p is not None else np.nan for p in pos_arr[vt]])
                res['acc_x'] = float(np.nanmean(x_pos - xT))
                res['acc_y'] = float(np.nanmean(y_pos - yT))
        
        results.append(res)

df_params = pd.DataFrame(results)
df_params.to_csv(CACHE / 'params_all.csv', index=False)

print(f"\nComplete!")
print(f"Total records: {len(df_params)}")
print(f"Subjects: {df_params['subject'].nunique()}")
print(f"Files per subject: min={df_params.groupby('subject').size().min()}, max={df_params.groupby('subject').size().max()}")
print(f"Output: {CACHE / 'params_all.csv'}")
