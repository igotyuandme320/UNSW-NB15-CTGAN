"""Verify final artifacts, quotas, row order, metrics, and delivery hashes."""
import json
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, confusion_matrix
from common import ROOT, LOCAL, RESULTS, CONFIG, load_train, sha, save_json, repair, A

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--require-full-quotas', action='store_true')
    args = p.parse_args()
    training = json.loads((RESULTS / 'training.json').read_text())
    assert training['epochs_completed'] == 50 and training['rows'] == 140174 and training['mode'] == 'full'
    assert len(pd.read_csv(RESULTS / 'loss.csv')) == 50
    train = load_train()
    synth = pd.read_csv(LOCAL / 'full/ctgan_synthetic.csv')
    aug = pd.read_csv(LOCAL / 'full/train_ctgan.csv')
    sampling = json.loads((RESULTS / 'sampling.json').read_text())
    actual_counts = {r['attack_cat']: r['accepted'] for r in sampling['classes']}
    assert synth.shape == (sum(actual_counts.values()),44) and aug.shape == (140174+len(synth),44)
    assert list(synth) == list(aug) == list(train)
    pd.testing.assert_frame_equal(aug.iloc[:len(train)].reset_index(drop=True), train, check_dtype=False, check_exact=True)
    original_bytes = (A / 'data/splits/train.csv').read_bytes()
    with open(LOCAL / 'full/train_ctgan.csv', 'rb') as f:
        assert f.read(len(original_bytes)) == original_bytes
    pd.testing.assert_frame_equal(aug.iloc[len(train):].reset_index(drop=True), synth, check_dtype=False, check_exact=True)
    assert synth.label.eq(synth.attack_cat.ne('Normal').astype(int)).all()
    assert synth.attack_cat.value_counts().to_dict() == actual_counts
    raw = pd.read_csv(LOCAL / 'full/ctgan_before_repair.csv')
    assert synth.attack_cat.equals(raw.attack_cat)
    repaired, _, invalid = repair(raw, train)
    assert invalid.sum() == 0
    pd.testing.assert_frame_equal(repaired.reset_index(drop=True), synth, check_dtype=False)
    for info in sampling['classes']:
        candidates = pd.read_csv(LOCAL / f"full/candidates_{info['attack_cat']}.csv")
        assert len(candidates) == info['candidates'] <= info['candidate_cap']
        assert candidates.attack_cat.eq(info['attack_cat']).sum() == info['label_hits']
        assert len(candidates) - info['label_hits'] == info['wrong_label_rejected']
        assert info['accepted'] + info['shortfall'] == info['quota']
        if info['shortfall']:
            assert info['candidates'] == info['candidate_cap']
    distribution = aug.attack_cat.value_counts()
    for cat, count in train.attack_cat.value_counts().items():
        assert distribution[cat] == count + actual_counts.get(cat,0)
    pred = pd.read_csv(LOCAL / 'full/predictions.csv')
    assert pred.validation_row.tolist() == list(range(35167))
    summary = pd.read_csv(RESULTS / 'ctgan/summary.csv').iloc[0]
    assert np.isclose(f1_score(pred.Actual, pred.Predicted, average='macro'), summary['Macro F1'], atol=1e-14, rtol=0)
    cm = pd.read_csv(RESULTS / 'ctgan/confusion_matrix.csv', index_col=0)
    assert np.array_equal(confusion_matrix(pred.Actual, pred.Predicted, labels=cm.index), cm.to_numpy())
    manifest = pd.read_csv(RESULTS / 'delivery_manifest.csv')
    for row in manifest.itertuples(index=False):
        path = ROOT / row.path
        assert not Path(row.path).is_absolute() and path.resolve().is_relative_to(ROOT.resolve())
        assert path.stat().st_size == row.bytes and sha(path) == row.sha256, f'Manifest mismatch: {row.path}'
    assert len(json.loads((RESULTS / 'baseline_verification.json').read_text())) == 3
    quota_complete = not any(r['shortfall'] for r in sampling['classes'])
    if args.require_full_quotas:
        assert quota_complete and synth.shape == (3992,44) and aug.shape == (144166,44)
    save_json(RESULTS / 'verification.json', {'verified': True, 'formal_epochs': 50, 'quota_complete': quota_complete, 'shortfalls': {r['attack_cat']: r['shortfall'] for r in sampling['classes']}, 'synthetic_shape': list(synth.shape), 'augmented_shape': list(aug.shape), 'validation_predictions': len(pred), 'artifact_hashes_verified': len(manifest), 'original_order_and_actual_counts_verified': True, 'note': 'PASS verifies actual delivery; it does not imply requested quotas were reached.'})
    print(f'PASS: 50 formal epochs; actual counts and original row order verified; quota_complete={quota_complete}; saved metrics; {len(manifest)} artifact hashes.')

if __name__ == '__main__':
    main()
