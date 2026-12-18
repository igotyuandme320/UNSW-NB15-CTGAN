"""Report writer: reproduce one selected arm without fitting any generator."""
import argparse,json,sys,time
from pathlib import Path
from zipfile import ZipFile
import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score,accuracy_score

ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--synthetic',type=Path,required=True)
    p.add_argument('--slug',default='log_IF',choices=['raw_random','raw_IF','log_random','log_IF'])
    p.add_argument('--seed',type=int,default=42,choices=[42,43,44])
    p.add_argument('--expected-base',type=Path,default=ROOT/'session7/local/predictions')
    args=p.parse_args()
    a=ROOT/'local/member_a'
    with ZipFile(args.archive) as z:
        names=['data/splits/train.csv','data/splits/validation.csv','models/feature_preprocessor.joblib','data/transformed/feature_names.csv','data/transformed/X_train.joblib','data/processed/test_no_overlap.csv']
        for name in names:
            dest=a/name
            if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
    sys.path.append(str(ROOT/'src'))
    from common import sha,save_json,features
    receipt=json.loads((ROOT/'session7/results/protocol_receipt.json').read_text())
    for name,key in [('data/splits/train.csv','train_sha256'),('data/splits/validation.csv','validation_sha256'),('models/feature_preprocessor.joblib','preprocessor_sha256')]:assert sha(a/name)==receipt[key]
    synth=pd.read_csv(args.synthetic);train=pd.read_csv(a/'data/splits/train.csv')
    assert synth.shape==(3992,44) and list(synth)==list(train)
    assert synth.attack_cat.value_counts().to_dict()=={'Analysis':1577,'Backdoor':1403,'Shellcode':904,'Worms':108}
    manifest=pd.read_csv(ROOT/'session7/results/delivery_manifest.csv').set_index('path')
    expected_hash=manifest.loc[f'session7/local/{args.slug}/synthetic.csv','sha256']
    assert sha(args.synthetic)==expected_hash
    pre=joblib.load(a/'models/feature_preprocessor.joblib')
    assert list(pre.get_feature_names_out())==pd.read_csv(a/'data/transformed/feature_names.csv').feature_name.tolist()
    xr=joblib.load(a/'data/transformed/X_train.joblib')
    xs=pre.transform(synth[features(train)])
    x=sparse.vstack([xr,xs],format='csr') if sparse.issparse(xr) else np.vstack([xr,xs])
    y=pd.concat([train.attack_cat,synth.attack_cat],ignore_index=True)
    assert x.shape==(144166,194)
    clf=RandomForestClassifier(n_estimators=100,random_state=args.seed,n_jobs=-1,class_weight=None)
    t=time.perf_counter();clf.fit(x,y);fit_s=time.perf_counter()-t
    out=ROOT/'session7/local/independent_refit'
    out.mkdir(parents=True,exist_ok=True)
    checks=[]
    for split,name in [('validation','data/splits/validation.csv'),('test_no_overlap','data/processed/test_no_overlap.csv')]:
        frame=pd.read_csv(a/name)
        pred=clf.predict(pre.transform(frame[features(train)]))
        expected=pd.read_csv(args.expected_base/split/args.slug/str(args.seed)/'predictions.csv')
        assert np.array_equal(expected.Actual,frame.attack_cat)
        changed=int(np.sum(expected.Predicted.to_numpy()!=pred))
        checks.append({'split':split,'rows':len(frame),'changed_predictions':changed,'exact_match':changed==0,'Macro F1':f1_score(frame.attack_cat,pred,average='macro'),'Accuracy':accuracy_score(frame.attack_cat,pred)})
        pd.DataFrame({'row_index':np.arange(len(frame)),'Actual':frame.attack_cat,'Predicted':pred}).to_csv(out/(split+'.csv'),index=False)
    save_json(out/'verification.json',{'slug':args.slug,'seed':args.seed,'rf_fit_seconds':fit_s,'generator_retrained':False,'preprocessor_refit':False,'all_predictions_equal':all(c['exact_match'] for c in checks),'checks':checks})
    print(json.dumps(checks,indent=2),flush=True)
    assert all(c['exact_match'] for c in checks),'Different predictions: receipt retained; inspect environment/matrices instead of changing the report numbers'

if __name__=='__main__':main()
