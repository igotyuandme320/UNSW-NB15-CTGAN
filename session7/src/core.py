import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / 'src'))
from common import A, CONFIG as BASE, FLAGS, CATEGORICAL, CONTINUOUS, repair, sha, save_json, features

S7 = ROOT / 'session7'
LOCAL = S7 / 'local'
RESULTS = S7 / 'results'
CFG = json.loads((S7 / 'config/protocol.json').read_text())
LOG_COLS = [c for c in pd.read_csv(A / 'data/splits/train.csv', nrows=0) if c not in CATEGORICAL + FLAGS + ['label']]

def encode_log(frame):
    out = frame.copy()
    assert len(LOG_COLS) == 37
    assert np.isfinite(out[LOG_COLS]).all().all() and out[LOG_COLS].ge(0).all().all()
    out[LOG_COLS] = np.log1p(out[LOG_COLS].astype(float))
    return out

def decode_log(frame):
    out = frame.copy()
    with np.errstate(over='ignore', invalid='ignore'):
        out[LOG_COLS] = np.expm1(out[LOG_COLS].astype(float))
    return out

def choose_indices(scores, quota, kind, seed):
    scores = np.asarray(scores)
    if len(scores) < quota:
        raise ValueError('Insufficient candidates; no replacement is allowed')
    if not np.isfinite(scores).all():
        raise ValueError('Nonfinite ranking score')
    if kind == 'IF':
        return np.argsort(-scores, kind='stable')[:quota]
    if kind == 'random':
        return np.random.default_rng(seed).choice(len(scores), quota, replace=False)
    raise ValueError(kind)
