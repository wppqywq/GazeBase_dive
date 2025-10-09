## Gaze Dive - GazeBase quick analysis

exploration of GazeBase eye-tracking data with pymovements, pandas, numpy, and matplotlib.

Dataset: GazeBase v2.0

### how to run

```python
import pymovements as pm
ds = pm.Dataset("GazeBase", path="data/gazebase")
ds.download()
```

Use a virtual environment to avoid changing the base environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pymovements pandas numpy matplotlib jupyter
```
and call:
```python
import pymovements as pm
ds = pm.Dataset("GazeBase", path="data/gazebase")
ds.download()
```
which automatically download the dataset from 
[Figshare - GazeBase v2.0](https://figshare.com/ndownloader/files/27039812).



### layout
- `data/gazebase/`
  - `definition.json` - dataset definition and filename pattern
  - `downloads/` - optional zip location
  - `raw/` - extracted CSV files per subject, round, session, task
- `_cache/`: compressed caches and processed data table.
- main notebook (last update Oct 09): `ver2.ipynb`, before running it we should build the subject table using `./build_params_all.py`.

### Introduce the dataset

- general info from `ds.fileinfo['gaze']`, including path to individual files. 
    columns include:
    - 'round_id': round ([1, 2, 3, 4, 5, 6, 7, 8, 9])
    - 'subject_id': people (322 in total)
    - 'session_id': session ([1,2])
    - 'task_name': ['BLG', 'HSS', 'FXS', 'TEX', 'RAN', 'VD2', 'VD1']
    - 'filepath' and 'load_function'
- task name meaning:
    - BLG: Balura Game Task, gaze target at a moving red dot.
    - FXS: Fixation task, stare at the central target for 15 seconds to capture subtle fixation eye movements.
    - HSS: Horizontal Saccade Task, the target point jumps back and forth ±15deg to the left and right -> a horizontal sweep of constant amplitude.
    - TEX: Reading Text, silently read a fragment of Lewis Carroll's poem.
    - RAN: Random Saccade Task, a target point jumps randomly on the screen -> sweeps of different directions and magnitudes.
    - VD1 and VD 2: Video Viewing, watch the first and last 60 seconds of the trailer for The Hobbit (no sound).
- Individual file data columns:
    - n: time stamp, in ms
    - X, Y: gaze coordinate in degree, (0,0) at screen center. (+ve: up/right; -ve" down/left)
    - val: data validity (val=0: valid data)
    - dP: pupil diameter in pixel
    - lab: label of target
    - xT, yT: target coordinates
