"""Train a joint CTGAN on raw training fields, then accept actual conditional labels."""
import argparse
import importlib.metadata
import inspect
import platform
import random
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
from ctgan import CTGAN
from ctgan_conditioning import ADAPTER_VERSION, install_conditioning_fix
from common import ROOT, LOCAL, A, RESULTS, CONFIG, CATEGORICAL, FLAGS, load_train, features, repair, save_json, sha, write_augmented_csv

def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.backends.mps.is_available():
        torch.mps.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def sample_targets(model, train, quotas, out):
    start = time.perf_counter()
    accepted, paired_raw, stats = [], [], []
    for cat, quota in quotas.items():
        t = time.perf_counter()
        cap = max(CONFIG['max_candidates_minimum'], quota * CONFIG['max_candidates_multiplier'])
        generated = hits = repaired_count = rejected = received = surplus = 0
        labels = {}
        while received < quota and generated < cap:
            n = min(CONFIG['sampling_batch'], cap - generated)
            raw = model.sample(n, condition_column='attack_cat', condition_value=cat)
            assert list(raw.columns) == list(train.drop(columns='label').columns)
            raw['label'] = raw.attack_cat.ne('Normal').astype(int)
            raw = raw[train.columns]
            raw.to_csv(out / f'candidates_{cat}.csv', mode='a', header=generated == 0, index=False)
            generated += len(raw)
            for k, v in raw.attack_cat.value_counts().items():
                labels[k] = labels.get(k, 0) + int(v)
            matched = raw.loc[raw.attack_cat.eq(cat)].copy()
            hits += len(matched)
            clean, changed, invalid = repair(matched, train)
            rejected += int(invalid.sum())
            repaired_count += int((changed & ~invalid).sum())
            take = clean.iloc[:quota - received]
            surplus += len(clean) - len(take)
            paired_raw.append(matched.loc[take.index])
            accepted.append(take)
            received += len(take)
            print(f'{cat}: candidates={generated}, actual-label hits={hits}, accepted={received}/{quota}, cap={cap}', flush=True)
        stats.append(dict(attack_cat=cat, quota=quota, candidate_cap=cap, candidates=generated, label_hits=hits,
                          wrong_label_rejected=generated-hits, invalid_rejected=rejected,
                          repaired_valid_candidates=repaired_count, valid_surplus_not_used=surplus,
                          accepted=received, shortfall=quota-received, seconds=time.perf_counter()-t,
                          returned_label_counts=labels))
    synthetic = pd.concat(accepted, ignore_index=True)[train.columns]
    raw_paired = pd.concat(paired_raw, ignore_index=True)[train.columns]
    assert synthetic.attack_cat.equals(raw_paired.attack_cat)
    synthetic.to_csv(out / 'ctgan_synthetic.csv', index=False)
    raw_paired.to_csv(out / 'ctgan_before_repair.csv', index=False)
    save_json(out / 'sampling.json', dict(seconds=time.perf_counter()-start, classes=stats))
    return synthetic, stats

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', choices=['smoke', 'full'], required=True)
    p.add_argument('--device', choices=['auto', 'cpu', 'mps', 'cuda'])
    p.add_argument('--sample-only', action='store_true')
    args = p.parse_args()
    cfg = CONFIG.copy()
    if args.device:
        cfg['device'] = args.device
    out = LOCAL / args.mode
    out.mkdir(parents=True, exist_ok=True)
    seed_all(cfg['seed'])
    torch.set_num_threads(cfg['torch_threads'])
    train = load_train()  # The generator never opens validation or official tests.
    if args.mode == 'smoke':
        train = train.groupby('attack_cat', group_keys=False).sample(n=cfg['smoke_rows_per_class'], random_state=cfg['seed']).reset_index(drop=True)
        cfg['epochs'] = cfg['smoke_epochs']
    else:
        assert len(train) == 140174
    device = cfg['device']
    if device == 'auto':
        device = 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    kwargs = {k: cfg[k] for k in inspect.signature(CTGAN).parameters if k in cfg}
    kwargs.update(enable_gpu=device != 'cpu')
    for k in ['generator_dim', 'discriminator_dim']:
        kwargs[k] = tuple(kwargs[k])
    model = CTGAN(**kwargs)
    model.set_device(device)
    model.set_random_state(cfg['seed'])
    env = {'python': platform.python_version(), 'platform': platform.system() + '-' + platform.machine(),
           'packages': {n: importlib.metadata.version(n) for n in ['ctgan', 'rdt', 'torch', 'numpy', 'pandas', 'scipy', 'scikit-learn', 'joblib']},
           'device': str(model._device), 'torch_threads': torch.get_num_threads(), 'seed': cfg['seed'],
           'ctgan_random_state': cfg['seed'], 'training_rows': len(train), 'training_columns': list(train.drop(columns='label')),
           'discrete_columns': CATEGORICAL + FLAGS, 'parameters': kwargs, 'input_sha256': sha(A / 'data/splits/train.csv'),
           'single_seed_determinism_note': 'CPU and device RNGs seeded; MPS kernels need not be bit-identical across hardware/versions.'}
    if not args.sample_only:
        save_json(out / 'environment.json', env)
        print(env, flush=True)
        start = time.perf_counter()
        try:
            model.fit(train.drop(columns='label'), discrete_columns=CATEGORICAL + FLAGS)
        except Exception as error:
            loss = model.loss_values if model.loss_values is not None else pd.DataFrame()
            loss.to_csv(out / 'failed_loss.csv', index=False)
            save_json(out / 'failure.json', {'seconds': time.perf_counter()-start, 'epochs_completed': len(loss), 'error_type': type(error).__name__, 'error': str(error), 'mode': args.mode})
            raise
        if device == 'mps':
            torch.mps.synchronize()
        elapsed = time.perf_counter()-start
        model.save(out / 'ctgan_model.pkl')
        model.loss_values.to_csv(out / 'loss.csv', index=False)
        save_json(out / 'training.json', {'seconds': elapsed, 'epochs_completed': len(model.loss_values), 'mode': args.mode, 'rows': len(train)})
        print(f'Training complete: {len(model.loss_values)} epochs in {elapsed:.3f}s', flush=True)
    else:
        model = CTGAN.load(out / 'ctgan_model.pkl')
        model.set_device(device)
    conditioning = install_conditioning_fix(model)
    conditioning['model_sha256'] = sha(out / 'ctgan_model.pkl')
    save_json(out / 'conditioning_audit.json', conditioning)
    if args.sample_only:
        import json
        env = json.loads((out / 'environment.json').read_text())
    env['sampling_adapter'] = ADAPTER_VERSION
    save_json(out / 'environment.json', env)
    seed_all(cfg['seed'])
    model.set_random_state(cfg['seed'])
    for old in out.glob('candidates_*.csv'):
        old.unlink()
    quotas = {c: 5 for c in cfg['quotas']} if args.mode == 'smoke' else cfg['quotas']
    synthetic, stats = sample_targets(model, train, quotas, out)
    pre = joblib.load(A / 'models/feature_preprocessor.joblib')
    xt = pre.transform(synthetic[features(train)])
    assert xt.shape == (len(synthetic), 194)
    names = pd.read_csv(A / 'data/transformed/feature_names.csv').iloc[:, 0].tolist()
    assert list(pre.get_feature_names_out()) == names
    if args.mode == 'full':
        augmented = pd.concat([train, synthetic], ignore_index=True)
        write_augmented_csv(out / 'ctgan_synthetic.csv', out / 'train_ctgan.csv')
        pd.testing.assert_frame_equal(augmented.iloc[:len(train)], train, check_dtype=False, check_exact=True)
        counts = augmented.attack_cat.value_counts()
        for cat, original in train.attack_cat.value_counts().items():
            assert counts[cat] == original + len(synthetic.loc[synthetic.attack_cat.eq(cat)])
        status = {'quota_complete': not any(s['shortfall'] for s in stats), 'requested_synthetic_rows': sum(cfg['quotas'].values()), 'actual_synthetic_rows': len(synthetic), 'shortfall': sum(s['shortfall'] for s in stats), 'actual_augmented_rows': len(augmented), 'action': 'Evaluate actual accepted rows; never increase fixed caps or copy/relabel records'}
        save_json(out / 'generation_status.json', status)
        assert synthetic.shape == (sum(s['accepted'] for s in stats), 44)
        assert augmented.shape == (len(train) + len(synthetic), 44)
        if status['quota_complete']:
            assert synthetic.shape == (3992, 44) and augmented.shape == (144166, 44)
        else:
            print(f'PARTIAL QUOTAS: fixed candidate caps reached; {status}', flush=True)
        for name in ['environment.json', 'training.json', 'sampling.json', 'loss.csv', 'generation_status.json', 'conditioning_audit.json']:
            (RESULTS / name).write_bytes((out / name).read_bytes())
    else:
        save_json(RESULTS / 'smoke.json', {'mode': 'smoke_only', 'epochs': 2, 'training_rows': len(train), 'synthetic_rows': len(synthetic), 'transformed_shape': list(xt.shape), 'sampling': stats})
    print(f'{args.mode} sampling and preprocessing assertions passed: {synthetic.shape}', flush=True)

if __name__ == '__main__':
    main()
