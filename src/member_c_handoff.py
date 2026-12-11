"""Package measured B outputs, verify the bundle, and let C refit only the RF."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import shutil
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from common import A, CONFIG, LOCAL, RESULTS, ROOT, features, save_json, sha, write_augmented_csv
from evaluate import metrics

HANDOFF = ROOT / 'handoff/member_c'
PACKAGE_DIR = LOCAL / 'member_c_handoff'
PACKAGE_NAME = 'UNSW-NB15-CTGAN-Member-C.zip'
TAG = 'member-c-handoff-v2'
RELEASE_URL = f'https://github.com/igotyuandme320/UNSW-NB15-CTGAN/releases/tag/{TAG}'
PAYLOAD = ['ctgan_synthetic.csv', 'ctgan_before_repair.csv', 'predictions.csv']
A_INPUTS = ['data/splits/train.csv', 'data/splits/validation.csv', 'models/feature_preprocessor.joblib', 'data/transformed/feature_names.csv']

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify_bundle(path):
    with ZipFile(path) as z:
        names = z.namelist()
        assert len(names) == len(set(names)), 'Duplicate bundle entries'
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
        entries = list(csv.DictReader(io.StringIO(z.read('MANIFEST.csv').decode())))
        assert {r['path'] for r in entries} == set(names) - {'MANIFEST.csv'}
        for row in entries:
            data = z.read(row['path'])
            assert len(data) == int(row['bytes']) and digest(data) == row['sha256'], row['path']
        summary = json.loads(z.read('handoff_summary.json'))
        synth = pd.read_csv(io.BytesIO(z.read('payload/ctgan_synthetic.csv')))
        pred = pd.read_csv(io.BytesIO(z.read('payload/predictions.csv')))
        assert list(synth) == summary['columns'] and synth.shape == (summary['synthetic_rows'], 44)
        assert synth.attack_cat.value_counts().to_dict() == summary['accepted_by_class']
        assert synth.label.eq(synth.attack_cat.ne('Normal').astype(int)).all()
        assert pred.validation_row.tolist() == list(range(summary['validation_rows']))
    return summary, len(entries)

def pack():
    HANDOFF.mkdir(parents=True, exist_ok=True)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)
    original_manifest = pd.read_csv(RESULTS / 'delivery_manifest.csv').set_index('path')
    for name in PAYLOAD + ['train_ctgan.csv']:
        path = LOCAL / 'full' / name
        assert sha(path) == original_manifest.loc[f'local/full/{name}', 'sha256']
    status = json.loads((RESULTS / 'generation_status.json').read_text())
    sampling = json.loads((RESULTS / 'sampling.json').read_text())
    source_commit = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'results/ctgan/summary.csv'], cwd=ROOT, text=True).strip()
    synth = pd.read_csv(LOCAL / 'full/ctgan_synthetic.csv')
    summary = {
        'schema_version': 2, 'experiment_source_commit': source_commit,
        'experiment_date': '2026-12-12', 'model_training_date': '2026-12-11', 'handoff_date': '2026-12-12',
        'formal_epochs': 50, 'seed': 42, 'batch_size': 500, 'pac': 10,
        'synthetic_rows': len(synth), 'augmented_rows': status['actual_augmented_rows'],
        'validation_rows': 35167, 'quota_complete': status['quota_complete'], 'shortfall': status['shortfall'],
        'accepted_by_class': synth.attack_cat.value_counts().to_dict(), 'requested_by_class': CONFIG['quotas'],
        'candidate_accounting': sampling['classes'], 'columns': list(synth),
        'input_features': features(synth), 'transformed_features': 194,
        'required_a_input_hashes': {name: sha(A / name) for name in A_INPUTS},
        'expected_augmented_sha256': sha(LOCAL / 'full/train_ctgan.csv'),
        'ctgan_metrics': pd.read_csv(RESULTS / 'ctgan/summary.csv').iloc[0].to_dict(),
        'rf_parameters': json.loads((RESULTS / 'rf_parameters.json').read_text()),
        'scope': 'Synthetic records, label-only predictions, aggregate results and runnable code. Real traffic rows, full augmented training tables and models are not included.',
        'interpretation': 'Corrected conditional-offset adapter; four target quotas equal SMOTENC. One fixed seed and substantial postprocessing still limit conclusions.',
        'conditioning_audit': json.loads((RESULTS / 'conditioning_audit.json').read_text())
    }
    save_json(HANDOFF / 'summary.json', summary)
    files = {f'payload/{name}': (LOCAL / 'full' / name).read_bytes() for name in PAYLOAD}
    files['handoff_summary.json'] = (HANDOFF / 'summary.json').read_bytes()
    files['handoff/member_c/README.md'] = (HANDOFF / 'README.md').read_bytes()
    files['README_MEMBER_C.md'] = b'# Member B to Member C\n\nSee [the handoff guide](handoff/member_c/README.md) for measured results, quota shortfalls, payload columns, download verification and RF reproduction commands.\n\nThe complete per-file checksum list is MANIFEST.csv. Synthetic records and label-only predictions are under payload/.\n'
    sources = [ROOT / n for n in ['README.md', 'run.sh', 'requirements.txt', 'requirements.lock', 'requirements-eval.txt', 'requirements-eval.lock', 'requirements-pdf.lock']]
    sources += list((ROOT / 'src').glob('*.py')) + list((ROOT / 'config').glob('*.json'))
    sources += list((ROOT / 'docs').glob('*.md'))
    sources += [p for p in RESULTS.rglob('*') if p.is_file() and p.suffix in ['.csv', '.json']]
    sources += list((ROOT / 'output/pdf').glob('*.pdf'))
    for path in sources:
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    rows = [{'path': name, 'bytes': len(data), 'sha256': digest(data)} for name, data in sorted(files.items())]
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=['path', 'bytes', 'sha256'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    files['MANIFEST.csv'] = buffer.getvalue().encode()
    (HANDOFF / 'package_manifest.csv').write_bytes(files['MANIFEST.csv'])
    path = PACKAGE_DIR / PACKAGE_NAME
    with ZipFile(path, 'w', compression=ZIP_DEFLATED, compresslevel=6) as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    verified_summary, count = verify_bundle(path)
    assert verified_summary == summary
    pdf_name = 'Member_B_to_Member_C_CTGAN_v2.pdf'
    pdf = ROOT / 'output/pdf' / pdf_name
    shutil.copyfile(pdf, PACKAGE_DIR / pdf_name)
    checksum = f'{sha(path)}  {PACKAGE_NAME}\n{sha(pdf)}  {pdf_name}\n'
    (PACKAGE_DIR / 'SHA256SUMS').write_text(checksum)
    save_json(HANDOFF / 'release.json', {'tag': TAG, 'url': RELEASE_URL, 'asset': PACKAGE_NAME, 'bytes': path.stat().st_size, 'sha256': sha(path), 'manifest_entries': count, 'pdf_asset': pdf_name, 'pdf_bytes': pdf.stat().st_size, 'pdf_sha256': sha(pdf)})
    print(f'PACKED {path.relative_to(ROOT)}; {count} entries; SHA256 {sha(path)}', flush=True)

def evaluate_bundle(path, archive):
    summary, count = verify_bundle(path)
    if archive:
        with ZipFile(archive) as z:
            for name in A_INPUTS:
                target = A / name
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(z.read(name))
    missing = [name for name in A_INPUTS if not (A / name).exists()]
    if missing:
        raise FileNotFoundError(f'Missing A inputs; pass --archive GAN_NIDS_Member_A.zip: {missing}')
    for name, expected in summary['required_a_input_hashes'].items():
        assert sha(A / name) == expected, f'A input hash mismatch: {name}'
    out = LOCAL / 'member_c_evaluation'
    inputs = out / 'input'
    inputs.mkdir(parents=True, exist_ok=True)
    with ZipFile(path) as z:
        for name in PAYLOAD:
            (inputs / name).write_bytes(z.read(f'payload/{name}'))
    train = pd.read_csv(A / 'data/splits/train.csv')
    val = pd.read_csv(A / 'data/splits/validation.csv')
    assert train.shape == (140174, 44) and val.shape == (35167, 44)
    write_augmented_csv(inputs / 'ctgan_synthetic.csv', out / 'train_ctgan.csv')
    assert sha(out / 'train_ctgan.csv') == summary['expected_augmented_sha256']
    augmented = pd.read_csv(out / 'train_ctgan.csv')
    assert augmented.shape == (summary['augmented_rows'], 44)
    pd.testing.assert_frame_equal(augmented.iloc[:len(train)], train, check_dtype=False, check_exact=True)
    pre = joblib.load(A / 'models/feature_preprocessor.joblib')
    names = pd.read_csv(A / 'data/transformed/feature_names.csv').feature_name.tolist()
    assert len(names) == 194 and list(pre.get_feature_names_out()) == names
    xtrain, xval = pre.transform(augmented[features(train)]), pre.transform(val[features(train)])
    assert xtrain.shape == (len(augmented), 194) and xval.shape == (35167, 194)
    for x in [xtrain, xval]:
        assert np.isfinite(x.data if hasattr(x, 'toarray') else x).all()
    rf = RandomForestClassifier(**summary['rf_parameters'])
    t = time.perf_counter()
    rf.fit(xtrain, augmented.attack_cat)
    training_seconds = time.perf_counter() - t
    t = time.perf_counter()
    predicted = rf.predict(xval)
    prediction_seconds = time.perf_counter() - t
    expected = pd.read_csv(inputs / 'predictions.csv')
    assert np.array_equal(expected.Actual, val.attack_cat)
    actual, _, _ = metrics(val.attack_cat, predicted, 'CTGAN', out / 'metrics')
    for key, value in summary['ctgan_metrics'].items():
        if key != 'Method':
            assert np.isclose(actual[key], value, rtol=0, atol=1e-12), key
    assert np.array_equal(expected.Predicted, predicted), 'Refit predictions differ from measured handoff'
    pd.DataFrame({'validation_row': np.arange(len(val)), 'Actual': val.attack_cat, 'Predicted': predicted}).to_csv(out / 'predictions.csv', index=False)
    save_json(out / 'verification.json', {'bundle_entries_verified': count, 'bundle_sha256': sha(path), 'a_input_hashes_verified': True, 'rebuilt_augmented_sha256': sha(out / 'train_ctgan.csv'), 'synthetic_rows': summary['synthetic_rows'], 'augmented_rows': len(augmented), 'predictions_equal_all_rows': True, 'validation_rows': len(val), 'metrics_equal_within_1e_12': True, 'quota_complete': summary['quota_complete'], 'gan_retrained': False, 'rf_training_seconds': training_seconds, 'prediction_seconds': prediction_seconds, 'note': 'Independent handoff acceptance check; original benchmark outputs and timings were not overwritten.'})
    print(f'PASS: C rebuilt {len(augmented)} rows and reproduced all {len(val)} predictions; no GAN training.', flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['pack', 'verify', 'evaluate'])
    p.add_argument('--bundle', type=Path, default=PACKAGE_DIR / PACKAGE_NAME)
    p.add_argument('--archive', type=Path)
    args = p.parse_args()
    if args.action == 'pack':
        pack()
    elif args.action == 'verify':
        _, count = verify_bundle(args.bundle)
        print(f'PASS: {count} bundle file sizes/hashes and payload dimensions verified.')
    else:
        evaluate_bundle(args.bundle, args.archive)

if __name__ == '__main__':
    main()
