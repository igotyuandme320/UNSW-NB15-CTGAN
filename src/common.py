"""Training-only schema, deterministic repairs, and common quality checks."""
import hashlib
import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / 'local'
A = LOCAL / 'member_a'
RESULTS = ROOT / 'results'
CONFIG = json.loads((ROOT / 'config/experiment.json').read_text())
CATEGORICAL = ['proto', 'service', 'state', 'attack_cat']
FLAGS = ['is_ftp_login', 'is_sm_ips_ports']
CONTINUOUS = ['dur', 'rate', 'sload', 'dload', 'sinpkt', 'dinpkt', 'sjit', 'djit', 'tcprtt', 'synack', 'ackdat']
PACKET_BYTES = ['spkts', 'dpkts', 'sbytes', 'dbytes']
SEMANTIC_MAX = {'sttl': 255, 'dttl': 255, 'swin': 65535, 'dwin': 65535, 'stcpb': 4294967295, 'dtcpb': 4294967295}

def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=lambda x: x.item() if isinstance(x, np.generic) else str(x)) + '\n')

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def load_train():
    return pd.read_csv(A / 'data/splits/train.csv')

def features(df):
    return [c for c in df if c not in ['attack_cat', 'label']]

def write_augmented_csv(synthetic_path, target):
    """Keep the complete original training CSV as an exact byte prefix."""
    original = A / 'data/splits/train.csv'
    shutil.copyfile(original, target)
    with open(target, 'rb+') as f:
        f.seek(-1, 2)
        if f.read(1) != b'\n':
            f.seek(0, 2)
            f.write(b'\n')
    with open(synthetic_path, 'rb') as src, open(original, 'rb') as orig, open(target, 'ab') as dst:
        assert src.readline().rstrip(b'\r\n') == orig.readline().rstrip(b'\r\n')
        shutil.copyfileobj(src, dst)

def schema_for(train):
    schema = {}
    for c in train:
        s = train[c]
        rule = {'source_dtype': str(s.dtype), 'ctgan_type': 'discrete' if c in CATEGORICAL + FLAGS else 'continuous', 'missing_training': int(s.isna().sum())}
        if c == 'label':
            rule.update(ctgan_type='excluded', conversion='Derived from actual attack_cat != Normal; never fitted')
        elif c in CATEGORICAL + FLAGS:
            rule.update(values=sorted(s.unique().tolist()), conversion='Preserve training vocabulary; reject unseen values; no relabeling')
            if c in FLAGS:
                rule['conversion'] += '; numeric discrete flag, preserve observed multi-valued FTP states (including 2 and 4); accept float roundoff within 1e-6 of legal value'
        else:
            rule.update(min=float(s.min()), max=float(s.max()), integer=c not in CONTINUOUS,
                        conversion='Reject nonfinite; clip to nonnegative; ' + ('round to nearest integer (ties to even)' if c not in CONTINUOUS else 'preserve real-valued precision'))
            if c in SEMANTIC_MAX:
                rule.update(semantic_max=SEMANTIC_MAX[c])
                rule['conversion'] += f'; clip to semantic maximum {SEMANTIC_MAX[c]}'
            rule['empirical_range_policy'] = 'Observed maximum is descriptive only; no empirical upper-range filtering'
            if c not in CONTINUOUS:
                rule['integer_basis'] = 'Integer encoding in the original dataset; preserve that representation'
            if c in ['smean', 'dmean']:
                rule['integer_note'] = 'A encodes mean packet size as an integer; arbitrary packet-size means need not be integral'
        schema[c] = rule
    return schema

def repair(raw, train):
    """No learned thresholds; rejects unknown categories/nonfinite values, never changes attack_cat."""
    out = raw.copy()
    invalid = pd.Series(False, index=out.index)
    changed = pd.Series(False, index=out.index)
    for c in features(train) + ['attack_cat']:
        old = out[c].copy()
        if c in FLAGS:
            legal = np.asarray(sorted(train[c].unique()), dtype=float)
            numeric = pd.to_numeric(old, errors='coerce').to_numpy(dtype=float)
            distances = abs(numeric[:, None] - legal[None, :])
            nearest = legal[distances.argmin(axis=1)]
            valid_flag = np.isfinite(numeric) & (abs(numeric - nearest) <= CONFIG['integer_tolerance'])
            invalid |= ~valid_flag
            out[c] = np.where(valid_flag, nearest, numeric)
        elif c in CATEGORICAL:
            invalid |= ~old.isin(train[c].unique())
        else:
            out[c] = pd.to_numeric(old, errors='coerce')
            invalid |= ~np.isfinite(out[c])
            out[c] = out[c].clip(lower=0, upper=SEMANTIC_MAX.get(c))
            if c not in CONTINUOUS:
                out[c] = np.rint(out[c])
        changed |= ~old.eq(out[c])
    out['label'] = (out['attack_cat'] != 'Normal').astype(int)
    changed |= raw['label'].ne(out['label']) if 'label' in raw else False
    return out.loc[~invalid, train.columns], changed, invalid

def quality(df, train, method, stage):
    rows = []
    fs = features(train)
    num = [c for c in fs if c not in CATEGORICAL]
    ints = [c for c in num if c not in CONTINUOUS]
    reference = train[fs].drop_duplicates().copy()
    # All integer fields in this dataset fit exactly in float64. Align numeric dtypes
    # for strict value joins without pandas int/float warnings; no rounding here.
    assert (abs(reference[num]) <= 2**53).all().all()
    reference[num] = reference[num].astype(float)
    global_duplicates = df.duplicated(fs, keep=False)
    # Exact merge compares all 42 feature values, rather than trusting hash collisions.
    for cat in CONFIG['quotas']:
        x = df.loc[df.attack_cat.eq(cat)].copy()
        n = len(x)
        values = x[num].apply(pd.to_numeric, errors='coerce')
        badcat = pd.DataFrame({c: ~x[c].isin(train[c].unique()) for c in CATEGORICAL})
        for c in FLAGS:
            legal = np.asarray(train[c].unique(), dtype=float)
            numeric = pd.to_numeric(x[c], errors='coerce').to_numpy(dtype=float)
            badcat[c] = ~np.any(abs(numeric[:, None] - legal[None, :]) <= CONFIG['integer_tolerance'], axis=1)
        semantic_bad = values.lt(0)
        for c, maximum in SEMANTIC_MAX.items():
            semantic_bad[c] |= values[c].gt(maximum)
        empirical_bad = pd.DataFrame({c: values[c].lt(train[c].min()) | values[c].gt(train[c].max()) for c in num})
        keys = x[fs].copy()
        keys[num] = keys[num].astype(float)
        matches = keys.merge(reference, on=fs, how='inner') if n else x
        duplicates = x.duplicated(fs, keep=False)
        row = dict(method=method, stage=stage, attack_cat=cat, rows=n,
                   missing_cells=int(x.isna().sum().sum()), missing_rows=int(x.isna().any(axis=1).sum()),
                   nonfinite_numeric_cells=int((~np.isfinite(values)).sum().sum()),
                   nonfinite_numeric_rows=int((~np.isfinite(values)).any(axis=1).sum()),
                   illegal_category_cells=int(badcat.sum().sum()), illegal_category_rows=int(badcat.any(axis=1).sum()),
                   negative_packet_byte_cells=int((values[PACKET_BYTES] < 0).sum().sum()),
                   negative_packet_byte_rows=int((values[PACKET_BYTES] < 0).any(axis=1).sum()),
                   negative_numeric_rows=int((values < 0).any(axis=1).sum()),
                   semantic_bounds_violation_cells=int(semantic_bad.sum().sum()),
                   semantic_bounds_violation_rows=int(semantic_bad.any(axis=1).sum()),
                   empirical_outside_training_range_cells=int(empirical_bad.sum().sum()),
                   empirical_outside_training_range_rows=int(empirical_bad.any(axis=1).sum()),
                   noninteger_cells=int((abs(values[ints] - np.rint(values[ints])) > CONFIG['integer_tolerance']).sum().sum()),
                   noninteger_rows=int((abs(values[ints] - np.rint(values[ints])) > CONFIG['integer_tolerance']).any(axis=1).sum()),
                   synthetic_duplicate_rows_all=int(duplicates.sum()), synthetic_duplicate_excess=int(x.duplicated(fs).sum()),
                   synthetic_duplicate_rows_across_all_classes=int(global_duplicates.loc[x.index].sum()),
                   real_training_exact_matches=len(matches), real_training_exact_match_fraction=len(matches) / n if n else 0,
                   derived_label_mismatch_rows=int(x['label'].ne(x.attack_cat.ne('Normal').astype(int)).sum()))
        rows.append(row)
    return rows

def distributions(datasets):
    quantiles, frequencies = [], []
    for method, data in datasets.items():
        for cat in CONFIG['quotas']:
            d = data.loc[data.attack_cat.eq(cat)]
            for c in PACKET_BYTES:
                for q, v in d[c].quantile([0, .01, .25, .5, .75, .95, .99, 1]).items():
                    quantiles.append(dict(method=method, attack_cat=cat, feature=c, quantile=q, value=v, rows=len(d)))
            for c in ['proto', 'service', 'state']:
                for value, count in d[c].value_counts(dropna=False).items():
                    frequencies.append(dict(method=method, attack_cat=cat, feature=c, value=value, count=count, fraction=count / len(d)))
    pd.DataFrame(quantiles).to_csv(RESULTS / 'quality_quantiles.csv', index=False)
    pd.DataFrame(frequencies).to_csv(RESULTS / 'quality_frequencies.csv', index=False)
    freq = pd.DataFrame(frequencies)
    distances = []
    for cat in CONFIG['quotas']:
        for feature in ['proto', 'service', 'state']:
            subset = freq.loc[freq.attack_cat.eq(cat) & freq.feature.eq(feature)]
            pivot = subset.pivot(index='value', columns='method', values='fraction').fillna(0)
            for method in pivot:
                if method != 'Real training':
                    distances.append(dict(method=method, attack_cat=cat, feature=feature, total_variation_distance=float(abs(pivot[method]-pivot['Real training']).sum()/2)))
    pd.DataFrame(distances).to_csv(RESULTS / 'quality_distribution_distance.csv', index=False)
