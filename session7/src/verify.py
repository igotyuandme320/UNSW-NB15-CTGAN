"""Verify Session 7 against immutable inputs, predictions and actual artifacts."""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score,confusion_matrix
from core import *

def main():
    train=pd.read_csv(A/'data/splits/train.csv')
    fs=features(train)
    raw_hash=json.loads((RESULTS/'raw_sampling.json').read_text())['model_sha256']
    assert sha(ROOT/'local/full/ctgan_model.pkl')==raw_hash
    training=json.loads((RESULTS/'log_training.json').read_text())
    assert training['epochs_completed']==50 and len(pd.read_csv(RESULTS/'log_loss.csv'))==50
    assert sha(LOCAL/'log_model/ctgan.pkl')==training['model_sha256']
    for kind in ['raw','log']:
        pool=pd.read_csv(LOCAL/f'{kind}_pool/pool.csv')
        assert pool.shape==(19960,44) and not pool.duplicated(fs).any()
        assert len(pool[fs].merge(train[fs].drop_duplicates(),on=fs,how='inner'))==0
        assert pool.attack_cat.value_counts().to_dict()=={c:n*5 for c,n in CFG['quotas'].items()}
        for selector in ['random','IF']:
            s=pd.read_csv(LOCAL/f'{kind}_{selector}/synthetic.csv')
            before=pd.read_csv(LOCAL/f'{kind}_{selector}/before_repair.csv')
            assert s.shape==(3992,44) and s.attack_cat.value_counts().to_dict()==CFG['quotas']
            assert before.attack_cat.equals(s.attack_cat)
            assert s.label.eq(s.attack_cat.ne('Normal').astype(int)).all()
            repaired,_,bad=repair(before,train)
            assert not bad.any()
            pd.testing.assert_frame_equal(repaired.reset_index(drop=True),s,check_dtype=False)
    quality=pd.read_csv(RESULTS/'quality.csv')
    arm=quality.loc[quality.method.isin(['Raw random5','Raw IF5','Log random5','Log IF5'])&quality.stage.eq('final')]
    for col in ['nonfinite_numeric_cells','illegal_category_cells','negative_numeric_rows','semantic_bounds_violation_cells','noninteger_cells','synthetic_duplicate_excess','real_training_exact_matches']:
        assert arm[col].sum()==0,col
    runs=pd.read_csv(RESULTS/'all_runs.csv')
    assert len(runs)==48 and len(runs[['method','rf_seed','split']].drop_duplicates())==48
    from evaluate import SLUGS,CLASSES
    for row in runs.to_dict('records'):
        d=LOCAL/'predictions'/row['split']/SLUGS[row['method']]/str(row['rf_seed'])
        pred=pd.read_csv(d/'predictions.csv')
        assert pred.row_index.tolist()==list(range(row['rows']))
        assert np.isclose(f1_score(pred.Actual,pred.Predicted,labels=CLASSES,average='macro'),row['Macro F1'],rtol=0,atol=1e-12)
        cm=pd.read_csv(d/'confusion_matrix.csv',index_col=0)
        assert np.array_equal(cm,confusion_matrix(pred.Actual,pred.Predicted,labels=CLASSES))
    frozen=json.loads((RESULTS/'frozen_models.json').read_text())
    assert frozen['protocol_sha256']==sha(S7/'config/protocol.json')
    assert frozen['protocol_sha256']==json.loads((RESULTS/'log_training_environment.json').read_text())['protocol_sha256']
    for item in frozen['models']:assert sha(ROOT/item['path'])==item['sha256']
    manifest=pd.read_csv(RESULTS/'delivery_manifest.csv')
    for item in manifest.to_dict('records'):
        p=ROOT/item['path']
        assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],item['path']
    snapshot=LOCAL/'user_files_snapshot.json'
    if snapshot.exists():
        user=json.loads(snapshot.read_text())
        for path,expected in user.items():assert sha(ROOT/path)==expected,path
        assert not (ROOT/'output/pdf/Member_B_to_Member_C_CTGAN_v2.pdf').exists(), 'Pre-existing deletion must remain untouched'
    audit=json.loads((RESULTS/'heldout_audit.json').read_text())
    assert audit['test_vs_train_and_validation_feature_overlap']==0 and audit['test_rows']==73791
    checks=json.loads((RESULTS/'published_baseline_verification.json').read_text())
    assert len(checks)==4 and all(r['predictions_exactly_equal'] for r in checks)
    receipt={'passed':True,'log_gan_epochs':50,'unchanged_raw_gan':True,'factorial_arms':4,'pool_rows_per_representation':19960,'synthetic_rows_per_arm':3992,'methods':8,'rf_seeds':[42,43,44],'verified_model_predictions_and_metrics':48,'official_test_overlap':0,'canonical_artifact_hashes':len(manifest),'user_existing_edits_preserved':True if snapshot.exists() else None,'gan_seeds_per_representation':1}
    save_json(RESULTS/'verification.json',receipt)
    print(receipt)

if __name__=='__main__':main()
