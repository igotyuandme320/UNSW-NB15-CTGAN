"""Extract only authorized A inputs; validate immutable grouped split."""
import argparse
from pathlib import Path
from zipfile import ZipFile
import pandas as pd
import joblib
import numpy as np
from common import A, RESULTS, ROOT, features, sha, save_json, schema_for

HASHES = {'train': '3f87998c35ffdac7b2e525cb0db1517d1052f018544b2637fbcb7cc8b6892265', 'validation': '0fa6ca2cbc333b2c1bdb2d684d64801c82c05a9513f978b418469d06230ce7d1'}

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--archive', type=Path)
    args = p.parse_args()
    if args.archive:
        RESULTS.mkdir(parents=True, exist_ok=True)
        save_json(RESULTS / 'source_archive.json', {'filename': args.archive.name, 'bytes': args.archive.stat().st_size, 'sha256': sha(args.archive)})
        with ZipFile(args.archive) as z:
            for name in z.namelist():
                required = name.endswith('.py') or name == 'requirements.txt' or name.startswith(('results/', 'data/splits/')) or name in ['models/feature_preprocessor.joblib', 'data/transformed/feature_names.csv', 'data/augmented/smote_synthetic.csv']
                if required:
                    target = (A / name).resolve()
                    assert target.is_relative_to(A.resolve())
                    if not target.exists():
                        z.extract(name, A)
    required = ['data/splits/train.csv', 'data/splits/validation.csv', 'models/feature_preprocessor.joblib', 'data/transformed/feature_names.csv', 'data/augmented/smote_synthetic.csv', '05_feature_transform.py', '06_original_baseline.py', '07_class_weight_baseline.py', '08_smote_baseline.py', 'results/comparison/baseline_comparison.csv']
    missing = [s for s in required if not (A / s).exists()]
    if missing:
        raise FileNotFoundError(f'Missing Member A inputs: {missing}')
    RESULTS.mkdir(exist_ok=True)
    data = {}
    audit = {'official_test_extracted_or_used': False, 'hashes': {}}
    for part, n in [('train', 140174), ('validation', 35167)]:
        path = A / f'data/splits/{part}.csv'
        audit['hashes'][part] = sha(path)
        assert sha(path) == HASHES[part], f'{part} SHA mismatch'
        df = pd.read_csv(path)
        assert df.shape == (n, 44) and len(features(df)) == 42 and df.attack_cat.nunique() == 10
        assert df.label.eq(df.attack_cat.ne('Normal').astype(int)).all()
        data[part] = df
    train, val = data['train'], data['validation']
    assert train.columns.equals(val.columns)
    fs = features(train)
    overlap = val[fs].merge(train[fs].drop_duplicates(), on=fs, how='inner')
    assert len(overlap) == 0
    audit['exact_feature_overlap_rows'] = len(overlap)
    for part, df in data.items():
        groups = df.groupby(fs, dropna=False, observed=True).attack_cat.agg(['size', 'nunique'])
        audit[part] = {'shape': list(df.shape), 'class_counts': df.attack_cat.value_counts().to_dict(), 'unique_feature_groups': len(groups), 'duplicate_feature_excess': int((groups['size'] - 1).sum()), 'conflicting_label_groups': int(groups['nunique'].gt(1).sum()), 'rows_in_conflicting_label_groups': int(groups.loc[groups['nunique'].gt(1), 'size'].sum())}
    pre = joblib.load(A / 'models/feature_preprocessor.joblib')
    names = pd.read_csv(A / 'data/transformed/feature_names.csv').iloc[:, 0].tolist()
    assert len(names) == 194 and list(pre.get_feature_names_out()) == names
    xt = pre.transform(train[fs].iloc[:100])
    assert xt.shape == (100, 194) and np.isfinite(xt.data if hasattr(xt, 'toarray') else xt).all()
    save_json(RESULTS / 'input_audit.json', audit)
    save_json(RESULTS / 'feature_schema.json', schema_for(train))
    save_json(RESULTS / 'input_manifest.json', [{'path': str(f.relative_to(ROOT)), 'bytes': f.stat().st_size, 'sha256': sha(f)} for f in sorted(A.rglob('*')) if f.is_file()])
    print(audit, flush=True)

if __name__ == '__main__':
    main()
