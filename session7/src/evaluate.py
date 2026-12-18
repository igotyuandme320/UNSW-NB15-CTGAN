"""Fit all pre-registered RFs, freeze them, then open final held-out sets."""
import argparse
import os
from datetime import datetime,timezone
import time
from zipfile import ZipFile
import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score,precision_score,recall_score,f1_score
from core import *
from common import quality,write_augmented_csv

CLASSES=['Analysis','Backdoor','DoS','Exploits','Fuzzers','Generic','Normal','Reconnaissance','Shellcode','Worms']
SLUGS={'Original':'original','Class Weight':'class_weight','SMOTENC':'smote','CTGAN v2':'ctgan_v2','Raw random5':'raw_random','Raw IF5':'raw_IF','Log random5':'log_random','Log IF5':'log_IF'}
CACHE=LOCAL/'a_cache'
ARCHIVE=Path(os.environ.get('SESSION7_A_ARCHIVE',str(ROOT.parent/'GAN_NIDS_Member_A.zip')))

def extract(name):
    target=CACHE/name
    if not target.exists():
        target.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(ARCHIVE) as z: target.write_bytes(z.read(name))
    return target

def dataset(train,method):
    if method in ['Original','Class Weight']: return train.copy(),None
    if method=='SMOTENC': path=A/'data/augmented/smote_synthetic.csv'
    elif method=='CTGAN v2': path=ROOT/'local/full/ctgan_synthetic.csv'
    else: path=LOCAL/SLUGS[method]/'synthetic.csv'
    synth=pd.read_csv(path)
    assert synth.shape==(3992,44) and list(synth)==list(train)
    assert synth.attack_cat.value_counts().to_dict()==CFG['quotas']
    assert synth.label.eq(synth.attack_cat.ne('Normal').astype(int)).all()
    data=pd.concat([train,synth],ignore_index=True)
    assert data.shape==(144166,44)
    if method not in ['SMOTENC','CTGAN v2']:
        write_augmented_csv(path,LOCAL/SLUGS[method]/'train_augmented.csv')
    return data,synth

def fit():
    start=time.perf_counter()
    train=pd.read_csv(A/'data/splits/train.csv')
    pre=joblib.load(A/'models/feature_preprocessor.joblib')
    assert list(pre.get_feature_names_out())==pd.read_csv(A/'data/transformed/feature_names.csv').feature_name.tolist()
    xr=joblib.load(extract('data/transformed/X_train.joblib'))
    check=pre.transform(train[features(train)])
    diff=check-xr
    maxdiff=float(abs(diff.data).max()) if sparse.issparse(diff) and diff.nnz else 0 if sparse.issparse(diff) else float(abs(diff).max())
    assert maxdiff<1e-10
    stats=[];models=[];datasets=[]
    for method in CFG['methods']:
        data,synth=dataset(train,method)
        slug=SLUGS[method]
        out=LOCAL/'rf'/slug
        out.mkdir(parents=True,exist_ok=True)
        if method=='SMOTENC':
            x=joblib.load(extract('data/augmented/X_train_smote.joblib'))
            y=pd.read_csv(extract('data/augmented/y_train_smote.csv')).attack_cat
            assert np.array_equal(y,data.attack_cat)
        elif synth is None: x=xr;y=train.attack_cat
        else:
            x=sparse.vstack([xr,pre.transform(synth[features(train)])],format='csr') if sparse.issparse(xr) else np.vstack([xr,pre.transform(synth[features(train)])])
            y=data.attack_cat
        assert x.shape==(len(data),194)
        if synth is not None:
            key=LOCAL/slug/'synthetic.csv' if method not in ['SMOTENC','CTGAN v2'] else (A/'data/augmented/smote_synthetic.csv' if method=='SMOTENC' else ROOT/'local/full/ctgan_synthetic.csv')
            datasets.append({'method':method,'synthetic_sha256':sha(key),'rows':len(data)})
        for seed in CFG['rf_seeds']:
            cached=seed==42 and method in ['Original','Class Weight','SMOTENC','CTGAN v2']
            modelpath=out/f'seed_{seed}.joblib'
            t=time.perf_counter()
            if cached:
                if method=='CTGAN v2': src=ROOT/'local/full/ctgan_random_forest.joblib'
                else: src=extract({'Original':'models/original_random_forest.joblib','Class Weight':'models/class_weight_random_forest.joblib','SMOTENC':'models/smote_random_forest.joblib'}[method])
                model=joblib.load(src)
                joblib.dump(model,modelpath)
            else:
                model=RandomForestClassifier(n_estimators=100,random_state=seed,class_weight='balanced' if method=='Class Weight' else None,n_jobs=-1)
                model.fit(x,y)
                compute_seconds=time.perf_counter()-t
                save_start=time.perf_counter()
                joblib.dump(model,modelpath)
                save_seconds=time.perf_counter()-save_start
            elapsed=time.perf_counter()-t
            assert list(model.classes_)==CLASSES and model.n_features_in_==194
            models.append({'method':method,'seed':seed,'path':str(modelpath.relative_to(ROOT)),'sha256':sha(modelpath),'rows':len(data),'cached_published_seed42':cached,'fit_or_load_and_save_seconds':elapsed})
            stats.append({'method':method,'rf_seed':seed,'cached_seed42_model':cached,'stage_seconds':elapsed,'fit_seconds':None if cached else compute_seconds,'save_seconds':None if cached else save_seconds})
            print(f'FROZEN MODEL: {method}, seed={seed}, n={len(data)}, cached={cached}, seconds={elapsed:.2f}',flush=True)
            del model
        del x
    pd.DataFrame(stats).to_csv(RESULTS/'rf_training_times.csv',index=False)
    save_json(RESULTS/'frozen_models.json',{'utc':datetime.now(timezone.utc).isoformat(),'protocol_sha256':sha(S7/'config/protocol.json'),'preprocessor_sha256':sha(A/'models/feature_preprocessor.joblib'),'real_train_matrix_max_abs_difference':maxdiff,'models':models,'datasets':datasets,'validation_opened_by_fitting_stage':False,'official_test_opened_by_fitting_stage':False,'total_seconds':time.perf_counter()-start})

def summarize(actual,pred,method,seed,split,out):
    cm=confusion_matrix(actual,pred,labels=CLASSES)
    report=classification_report(actual,pred,labels=CLASSES,output_dict=True,zero_division=0)
    fpr=[]
    rows=[]
    for i,c in enumerate(CLASSES):
        tp=int(cm[i,i]);fp=int(cm[:,i].sum()-tp);fn=int(cm[i].sum()-tp);tn=int(cm.sum()-tp-fp-fn)
        fpr.append(fp/(fp+tn))
        rows.append({'method':method,'rf_seed':seed,'split':split,'attack_cat':c,**report[c],'TP':tp,'FP':fp,'FN':fn,'TN':tn,'FPR':fpr[-1]})
    out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(cm,index=CLASSES,columns=CLASSES).to_csv(out/'confusion_matrix.csv')
    pd.DataFrame(rows).to_csv(out/'per_class.csv',index=False)
    summary={'method':method,'rf_seed':seed,'split':split,'rows':len(actual),'Accuracy':accuracy_score(actual,pred),'Macro Precision':precision_score(actual,pred,labels=CLASSES,average='macro',zero_division=0),'Macro Recall':recall_score(actual,pred,labels=CLASSES,average='macro',zero_division=0),'Macro F1':f1_score(actual,pred,labels=CLASSES,average='macro',zero_division=0),'Weighted F1':f1_score(actual,pred,labels=CLASSES,average='weighted',zero_division=0),'Macro FPR':float(np.mean(fpr)),'Target Four Mean F1':float(np.mean([report[c]['f1-score'] for c in CFG['quotas']])),'Worms hits':int(cm[-1,-1]),'Worms support':int(cm[-1].sum())}
    return summary,rows

def final_evaluation():
    frozen=__import__('json').loads((RESULTS/'frozen_models.json').read_text())
    assert frozen['protocol_sha256']==sha(S7/'config/protocol.json')
    for rec in frozen['models']: assert sha(ROOT/rec['path'])==rec['sha256']
    for rec in frozen['datasets']:
        method=rec['method']
        p=A/'data/augmented/smote_synthetic.csv' if method=='SMOTENC' else ROOT/'local/full/ctgan_synthetic.csv' if method=='CTGAN v2' else LOCAL/SLUGS[method]/'synthetic.csv'
        assert sha(p)==rec['synthetic_sha256']
    val=pd.read_csv(A/'data/splits/validation.csv')
    test_path=extract('data/processed/test_no_overlap.csv')
    test=pd.read_csv(test_path)
    train=pd.read_csv(A/'data/splits/train.csv')
    fs=features(train)
    assert len(fs)==42 and list(test)==list(train) and len(test)==73791
    real=pd.concat([train,val],ignore_index=True)[fs].drop_duplicates()
    overlap=len(test[fs].merge(real,on=fs,how='inner'))
    assert overlap==0
    assert len(val[fs].merge(train[fs].drop_duplicates(),on=fs,how='inner'))==0
    save_json(RESULTS/'heldout_audit.json',{'frozen_before_read':True,'test_rows':len(test),'validation_rows':len(val),'test_sha256':sha(test_path),'test_vs_train_and_validation_feature_overlap':overlap,'feature_columns':fs,'original_test_with_overlap_not_used':True,'test_used_for_model_selection':False,'test_previously_inspected_by_this_project':False})
    pre=joblib.load(A/'models/feature_preprocessor.joblib')
    all_summary=[];all_class=[];checks=[]
    for split,data in [('validation',val),('test_no_overlap',test)]:
        x=pre.transform(data[fs])
        assert x.shape==(len(data),194)
        for rec in frozen['models']:
            method,seed=rec['method'],rec['seed']
            model=joblib.load(ROOT/rec['path'])
            t=time.perf_counter();pred=model.predict(x);seconds=time.perf_counter()-t
            out=LOCAL/'predictions'/split/SLUGS[method]/str(seed)
            out.mkdir(parents=True,exist_ok=True)
            pd.DataFrame({'row_index':np.arange(len(data)),'Actual':data.attack_cat,'Predicted':pred}).to_csv(out/'predictions.csv',index=False)
            s,c=summarize(data.attack_cat,pred,method,seed,split,out)
            s['prediction_seconds']=seconds
            all_summary.append(s);all_class.extend(c)
            if split=='validation' and rec['cached_published_seed42']:
                old=pd.read_csv(ROOT/'local/full/predictions.csv') if method=='CTGAN v2' else pd.read_csv(A/f'results/{SLUGS[method]}/predictions.csv')
                assert np.array_equal(old.Actual,data.attack_cat) and np.array_equal(old.Predicted,pred)
                checks.append({'method':method,'predictions_exactly_equal':True,'rows':len(data)})
            print(f'EVALUATED {split}: {method} seed={seed}, MacroF1={s["Macro F1"]:.6f}, targetF1={s["Target Four Mean F1"]:.6f}, Worms={s["Worms hits"]}/{s["Worms support"]}',flush=True)
            del model
    pd.DataFrame(all_summary).to_csv(RESULTS/'all_runs.csv',index=False)
    pd.DataFrame(all_class).to_csv(RESULTS/'all_per_class.csv',index=False)
    save_json(RESULTS/'published_baseline_verification.json',checks)

def quality_audit():
    train=pd.read_csv(A/'data/splits/train.csv')
    rows=[];quantiles=[];freq=[]
    methods=['SMOTENC','CTGAN v2','Raw random5','Raw IF5','Log random5','Log IF5']
    for method in methods:
        _,synth=dataset(train,method)
        rows+=quality(synth,train,method,'final')
        if method in ['Raw random5','Raw IF5','Log random5','Log IF5']:
            before=pd.read_csv(LOCAL/SLUGS[method]/'before_repair.csv')
            rows+=quality(before,train,method,'inverse_before_repair')
        for cat in CFG['quotas']:
            a=train.loc[train.attack_cat.eq(cat)];b=synth.loc[synth.attack_cat.eq(cat)]
            for col in ['spkts','dpkts','sbytes','dbytes']:
                for q in [0,.25,.5,.75,.95,.99,1]:
                    quantiles.append({'method':method,'attack_cat':cat,'feature':col,'quantile':q,'real_value':a[col].quantile(q),'synthetic_value':b[col].quantile(q)})
            for col in ['proto','service','state']:
                pa=a[col].value_counts(normalize=True);pb=b[col].value_counts(normalize=True)
                keys=pa.index.union(pb.index)
                distance=float(abs(pa.reindex(keys,fill_value=0)-pb.reindex(keys,fill_value=0)).sum()/2)
                freq.append({'method':method,'attack_cat':cat,'feature':col,'TV':distance,'real_entropy':float(-(pa*np.log(pa)).sum()),'synthetic_entropy':float(-(pb*np.log(pb)).sum()),'synthetic_distinct_values':b[col].nunique()})
    pd.DataFrame(rows).to_csv(RESULTS/'quality.csv',index=False)
    pd.DataFrame(quantiles).to_csv(RESULTS/'packet_byte_quantiles.csv',index=False)
    pd.DataFrame(freq).to_csv(RESULTS/'categorical_distribution.csv',index=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['fit','evaluate','quality']);args=p.parse_args()
    started=time.perf_counter()
    {'fit':fit,'evaluate':final_evaluation,'quality':quality_audit}[args.stage]()
    save_json(RESULTS/(args.stage+'_timing.json'),{'stage':args.stage,'seconds':time.perf_counter()-started})
