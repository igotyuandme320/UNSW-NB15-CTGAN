"""Fixed-config quality audit and A-compatible validation evaluation."""
import time
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report, confusion_matrix
from common import A, LOCAL, RESULTS, CONFIG, load_train, features, quality, repair, distributions, save_json, write_augmented_csv

CLASSES = ['Analysis', 'Backdoor', 'DoS', 'Exploits', 'Fuzzers', 'Generic', 'Normal', 'Reconnaissance', 'Shellcode', 'Worms']

def metrics(actual, predicted, method, out):
    assert len(actual) == len(predicted) == 35167
    matrix = confusion_matrix(actual, predicted, labels=CLASSES)
    report = classification_report(actual, predicted, labels=CLASSES, output_dict=True, zero_division=0)
    fprs = []
    for i, cat in enumerate(CLASSES):
        tp = int(matrix[i, i])
        fp = int(matrix[:, i].sum() - tp)
        fn = int(matrix[i, :].sum() - tp)
        tn = int(matrix.sum() - tp - fp - fn)
        fprs.append(dict(attack_cat=cat, TP=tp, FP=fp, FN=fn, TN=tn, FPR=fp/(fp+tn)))
    summary = dict(Method=method, Accuracy=accuracy_score(actual, predicted),
                   **{'Macro Precision': precision_score(actual, predicted, labels=CLASSES, average='macro', zero_division=0),
                      'Macro Recall': recall_score(actual, predicted, labels=CLASSES, average='macro', zero_division=0),
                      'Macro F1': f1_score(actual, predicted, labels=CLASSES, average='macro', zero_division=0),
                      'Weighted F1': f1_score(actual, predicted, labels=CLASSES, average='weighted', zero_division=0),
                      'Macro FPR': np.mean([r['FPR'] for r in fprs]),
                      'Target Four Mean F1': np.mean([report[c]['f1-score'] for c in CONFIG['quotas']])})
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(report).T.to_csv(out / 'classification_report.csv')
    pd.DataFrame(matrix, index=CLASSES, columns=CLASSES).to_csv(out / 'confusion_matrix.csv')
    pd.DataFrame(fprs).to_csv(out / 'false_positive_rates.csv', index=False)
    pd.DataFrame([summary]).to_csv(out / 'summary.csv', index=False)
    return summary, report, matrix

def main():
    # Generator configuration/model already fixed and saved before validation is opened.
    assert (LOCAL / 'full/training.json').exists()
    train = load_train()
    raw = pd.read_csv(LOCAL / 'full/ctgan_before_repair.csv')
    synth = pd.read_csv(LOCAL / 'full/ctgan_synthetic.csv')
    smote = pd.read_csv(A / 'data/augmented/smote_synthetic.csv')
    write_augmented_csv(LOCAL / 'full/ctgan_synthetic.csv', LOCAL / 'full/train_ctgan.csv')
    augmented = pd.read_csv(LOCAL / 'full/train_ctgan.csv')
    assert list(augmented) == list(train)
    pd.testing.assert_frame_equal(augmented.iloc[:len(train)].reset_index(drop=True), train, check_dtype=False, check_exact=True)
    sampling = json.loads((LOCAL / 'full/sampling.json').read_text())
    actual_counts = {r['attack_cat']: r['accepted'] for r in sampling['classes']}
    assert synth.attack_cat.value_counts().to_dict() == actual_counts
    assert synth.shape == (sum(actual_counts.values()), 44) and augmented.shape == (len(train)+len(synth), 44)
    start = time.perf_counter()
    matched_candidates = []
    for cat in CONFIG['quotas']:
        candidate = pd.read_csv(LOCAL / f'full/candidates_{cat}.csv')
        matched_candidates.append(candidate.loc[candidate.attack_cat.eq(cat)])
    all_matched = pd.concat(matched_candidates, ignore_index=True)
    repaired_smote, changed, invalid = repair(smote, train)
    rows = []
    for method, stage, df in [('CTGAN', 'all_label_matched_candidates_before_repair', all_matched), ('CTGAN', 'before_repair_paired_to_accepted', raw), ('CTGAN', 'after_repair_evaluated', synth), ('SMOTENC', 'original_evaluated_by_A', smote), ('SMOTENC', 'audit_only_same_repairs_not_evaluated', repaired_smote)]:
        rows.extend(quality(df, train, method, stage))
    q = pd.DataFrame(rows)
    q.to_csv(RESULTS / 'quality.csv', index=False)
    final = q.loc[(q.method == 'CTGAN') & (q.stage == 'after_repair_evaluated')]
    for c in ['missing_cells', 'nonfinite_numeric_cells', 'illegal_category_cells', 'negative_numeric_rows', 'semantic_bounds_violation_cells', 'noninteger_cells', 'derived_label_mismatch_rows']:
        assert final[c].sum() == 0, f'Failed final quality: {c}'
    distributions({'Real training': train, 'CTGAN before': raw, 'CTGAN after': synth, 'SMOTENC original': smote, 'SMOTENC audit repaired': repaired_smote})
    save_json(RESULTS / 'smotenc_repair_audit.json', {'repaired_rows': int(changed.sum()), 'rejected_rows': int(invalid.sum()), 'baseline_evaluation_unchanged': True})
    quality_seconds = time.perf_counter()-start
    val = pd.read_csv(A / 'data/splits/validation.csv')
    assert len(val) == 35167 and val.attack_cat.eq('Worms').sum() == 22
    pre = joblib.load(A / 'models/feature_preprocessor.joblib')
    names = pd.read_csv(A / 'data/transformed/feature_names.csv').feature_name.tolist()
    assert list(pre.get_feature_names_out()) == names and len(names) == 194
    t = time.perf_counter()
    xtrain, xval = pre.transform(augmented[features(train)]), pre.transform(val[features(train)])
    assert xtrain.shape == (len(augmented), 194) and xval.shape == (35167, 194)
    for x in [xtrain, xval]:
        assert np.isfinite(x.data if hasattr(x, 'toarray') else x).all()
    transform_seconds = time.perf_counter()-t
    summaries, reports, matrices = [], {}, {}
    original_table = pd.read_csv(A / 'results/comparison/baseline_comparison.csv').set_index('Method')
    checks = []
    for folder, method, expected in [('original', 'Original', 55.65), ('class_weight', 'Class Weight', 57.30), ('smote', 'SMOTENC', 55.02)]:
        pred = pd.read_csv(A / f'results/{folder}/predictions.csv')
        assert np.array_equal(pred.Actual, val.attack_cat), f'{method}: validation row order changed'
        summary, report, matrix = metrics(pred.Actual, pred.Predicted, method, RESULTS / folder)
        saved = pd.read_csv(A / f'results/{folder}/summary.csv').iloc[0]
        for field in ['Accuracy', 'Macro Precision', 'Macro Recall', 'Macro F1', 'Weighted F1', 'Macro FPR']:
            assert np.isclose(summary[field], saved[field], rtol=0, atol=1e-12)
            assert np.isclose(summary[field], original_table.loc[method, field], rtol=0, atol=1e-12)
        saved_cm = pd.read_csv(A / f'results/{folder}/confusion_matrix.csv', index_col=0)
        assert np.array_equal(matrix, saved_cm.loc[CLASSES, CLASSES].to_numpy())
        saved_report = pd.read_csv(A / f'results/{folder}/classification_report.csv', index_col=0)
        for cat in CLASSES:
            for key in ['precision', 'recall', 'f1-score', 'support']:
                assert np.isclose(report[cat][key], saved_report.loc[cat, key], rtol=0, atol=1e-12)
        assert round(summary['Macro F1'] * 100, 2) == expected
        checks.append(dict(method=method, predictions_rows=len(pred), validation_row_order_verified=True, comparison_table_verified=True, saved_summary_verified=True, confusion_matrix_verified=True, per_class_metrics_verified=True, macro_f1_percent=summary['Macro F1']*100))
        summaries.append(summary)
        reports[method], matrices[method] = report, matrix
    save_json(RESULTS / 'baseline_verification.json', checks)
    model = RandomForestClassifier(**CONFIG['rf'])
    save_json(RESULTS / 'rf_parameters.json', model.get_params())
    t = time.perf_counter()
    model.fit(xtrain, augmented.attack_cat)
    rf_seconds = time.perf_counter()-t
    t = time.perf_counter()
    pred = model.predict(xval)
    predict_seconds = time.perf_counter()-t
    joblib.dump(model, LOCAL / 'full/ctgan_random_forest.joblib')
    pd.DataFrame({'validation_row': np.arange(len(val)), 'Actual': val.attack_cat, 'Predicted': pred}).to_csv(LOCAL / 'full/predictions.csv', index=False)
    summary, report, matrix = metrics(val.attack_cat, pred, 'CTGAN', RESULTS / 'ctgan')
    summaries.append(summary)
    reports['CTGAN'], matrices['CTGAN'] = report, matrix
    pd.DataFrame(summaries).to_csv(RESULTS / 'four_method_comparison.csv', index=False)
    sizes = [{'method': method, 'training_rows': int(original_table.loc[method, 'Training Samples']), 'generated_rows': 3992 if method == 'SMOTENC' else 0, 'quota_status': 'complete' if method == 'SMOTENC' else 'not_applicable'} for method in ['Original', 'Class Weight', 'SMOTENC']]
    sizes.append({'method': 'CTGAN', 'training_rows': len(augmented), 'generated_rows': len(synth), 'quota_status': 'complete' if all(r['shortfall'] == 0 for r in sampling['classes']) else 'partial_cap_reached'})
    pd.DataFrame(sizes).to_csv(RESULTS / 'training_size_comparison.csv', index=False)
    deltas = [{'baseline': s['Method'], 'ctgan_macro_f1': summary['Macro F1'], 'baseline_macro_f1': s['Macro F1'], 'macro_f1_delta_percentage_points': (summary['Macro F1']-s['Macro F1'])*100, 'target_four_f1_delta_percentage_points': (summary['Target Four Mean F1']-s['Target Four Mean F1'])*100} for s in summaries[:-1]]
    pd.DataFrame(deltas).to_csv(RESULTS / 'ctgan_deltas.csv', index=False)
    perclass = []
    for method, rep in reports.items():
        for i, cat in enumerate(CLASSES):
            perclass.append(dict(method=method, attack_cat=cat, **rep[cat], hits=int(matrices[method][i, i])))
    pd.DataFrame(perclass).to_csv(RESULTS / 'per_class_comparison.csv', index=False)
    counts = pd.DataFrame({'Original': train.attack_cat.value_counts(), 'Synthetic': synth.attack_cat.value_counts(), 'Augmented': augmented.attack_cat.value_counts()}).fillna(0).astype(int)
    counts.to_csv(RESULTS / 'class_distribution.csv')
    save_json(RESULTS / 'timings.json', {'gan_training_seconds': json.loads((RESULTS / 'training.json').read_text())['seconds'], 'sampling_seconds': json.loads((RESULTS / 'sampling.json').read_text())['seconds'], 'quality_seconds': quality_seconds, 'transform_seconds': transform_seconds, 'rf_training_seconds': rf_seconds, 'prediction_seconds': predict_seconds})
    print(pd.DataFrame(summaries).to_string(index=False), flush=True)
    print(pd.DataFrame(deltas).to_string(index=False), flush=True)

if __name__ == '__main__':
    main()
