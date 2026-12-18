"""Generate shared per-class pools and random/ranked equal-quota ablations."""
import argparse
import time
import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import IsolationForest
from ctgan import CTGAN
from core import *
from generate import seed_all
from ctgan_conditioning import install_conditioning_fix

def canonical(frame, fs):
    out=frame[fs].copy()
    nums=[c for c in fs if c not in ['proto','service','state']]
    out[nums]=out[nums].astype(float)
    out[nums]=out[nums].mask(out[nums].eq(0),0.0)
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('representation',choices=['raw','log'])
    args=parser.parse_args()
    kind=args.representation
    out=LOCAL/f'{kind}_pool'
    out.mkdir(parents=True,exist_ok=True)
    train=pd.read_csv(A/'data/splits/train.csv')
    fs=features(train)
    real=canonical(train,fs).drop_duplicates()
    real_hash=set(pd.util.hash_pandas_object(real,index=False))
    pre=joblib.load(A/'models/feature_preprocessor.joblib')
    names=pd.read_csv(A/'data/transformed/feature_names.csv').feature_name.tolist()
    assert list(pre.get_feature_names_out())==names and len(names)==194
    assert int(pre.named_transformers_['numerical'].n_samples_seen_)==140174
    model_path=ROOT/'local/full/ctgan_model.pkl' if kind=='raw' else LOCAL/'log_model/ctgan.pkl'
    model=CTGAN.load(model_path)
    model.set_device('cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu')
    torch.set_num_threads(8)
    seed_all(CFG['gan_seed'])
    model.set_random_state(CFG['gan_seed'])
    conditioning=install_conditioning_fix(model)
    start=time.perf_counter()
    global_clean=pd.DataFrame(columns=train.columns)
    all_clean=[];all_raw=[];stats=[];selection=[]
    selected={'random':[], 'IF':[]}
    raw_selected={'random':[], 'IF':[]}
    for class_id,(cat,quota) in enumerate(CFG['quotas'].items()):
        want=quota*CFG['pool_multiplier']
        cap=max(CFG['minimum_candidate_cap'],want*CFG['candidate_cap_multiplier'])
        pool=train.iloc[:0].copy();raw_pool=train.iloc[:0].copy()
        generated=hits=invalid_count=repaired_count=duplicate_reject=real_reject=0
        t=time.perf_counter()
        path=out/f'candidates_{cat}.csv'
        if path.exists(): path.unlink()
        while len(pool)<want and generated<cap:
            n=min(CFG['sampling_batch'],cap-generated)
            raw=model.sample(n,condition_column='attack_cat',condition_value=cat)
            if kind=='log': raw=decode_log(raw)
            raw['label']=raw.attack_cat.ne('Normal').astype(int)
            raw=raw[train.columns]
            raw.to_csv(path,index=False,header=generated==0,mode='a')
            generated+=len(raw)
            matched=raw.loc[raw.attack_cat.eq(cat)].copy()
            hits+=len(matched)
            clean,changed,invalid=repair(matched,train)
            invalid_count+=int(invalid.sum())
            repaired_count+=int((changed & ~invalid).sum())
            keys=canonical(clean,fs)
            h=pd.util.hash_pandas_object(keys,index=False)
            possible=h.isin(real_hash)
            bad_indices=[]
            if possible.any():
                query=keys.loc[possible].copy()
                query['_candidate_index']=query.index
                bad_indices=query.merge(real,on=fs,how='inner')['_candidate_index'].tolist()
            real_reject+=len(bad_indices)
            clean=clean.drop(index=bad_indices)
            if len(clean):
                combined=pd.concat([global_clean,pool,clean],ignore_index=True)
                keep=~combined.duplicated(fs,keep='first').iloc[-len(clean):].to_numpy()
                duplicate_reject+=int((~keep).sum())
                clean=clean.iloc[np.flatnonzero(keep)]
                take=clean.iloc[:want-len(pool)]
                pool=pd.concat([pool,take],ignore_index=True)
                raw_pool=pd.concat([raw_pool,matched.loc[take.index]],ignore_index=True)
            if generated%20000==0 or len(pool)==want:
                print(f'{kind} {cat}: candidates={generated}/{cap}, actual hits={hits}, unique pool={len(pool)}/{want}',flush=True)
        stat={'representation':kind,'attack_cat':cat,'candidates':generated,'candidate_cap':cap,'actual_label_hits':hits,'nonfinite_or_illegal_rejected':invalid_count,'repaired_valid_candidates':repaired_count,'real_feature_matches_rejected':real_reject,'synthetic_duplicates_rejected':duplicate_reject,'pool_rows':len(pool),'pool_target':want,'seconds':time.perf_counter()-t}
        stats.append(stat)
        save_json(RESULTS/f'{kind}_sampling.json',{'classes':stats,'seconds_so_far':time.perf_counter()-start})
        if len(pool)!=want:
            pool.to_csv(out/f'incomplete_{cat}.csv',index=False)
            raise RuntimeError(f'Incomplete fixed-quota pool: {stat}; do not evaluate as matched-quota run')
        assert raw_pool.attack_cat.equals(pool.attack_cat)
        assert not pool.duplicated(fs).any()
        fit_start=time.perf_counter()
        detector=IsolationForest(**CFG['iforest'])
        real_class=train.loc[train.attack_cat.eq(cat)]
        xr=pre.transform(real_class[fs]);xp=pre.transform(pool[fs])
        detector.fit(xr)
        real_scores=detector.score_samples(xr)
        scores=detector.score_samples(xp)
        joblib.dump(detector,out/f'iforest_{cat}.joblib')
        pool_meta=pd.DataFrame({'attack_cat':cat,'candidate_index':np.arange(len(pool)),'if_score':scores})
        pool_meta.to_csv(out/f'scores_{cat}.csv',index=False)
        for selector in selected:
            ix=np.sort(choose_indices(scores,quota,selector,CFG['selection_seed']+class_id))
            take=pool.iloc[ix]
            selected[selector].append(take)
            raw_selected[selector].append(raw_pool.iloc[ix])
            selection.append({'representation':kind,'selector':selector,'attack_cat':cat,'pool_rows':len(pool),'accepted':len(take),'real_score_mean':float(real_scores.mean()),'real_score_q05':float(np.quantile(real_scores,.05)),'pool_score_mean':float(scores.mean()),'selected_score_mean':float(scores[ix].mean()),'selected_above_real_q05_fraction':float(np.mean(scores[ix]>=np.quantile(real_scores,.05))),'score_fit_and_selection_seconds':time.perf_counter()-fit_start})
            pd.DataFrame({'attack_cat':cat,'selected_pool_index':ix,'if_score':scores[ix]}).to_csv(out/f'selection_{selector}_{cat}.csv',index=False)
        all_clean.append(pool);all_raw.append(raw_pool)
        global_clean=pd.concat([global_clean,pool],ignore_index=True)
    pd.concat(all_clean,ignore_index=True).to_csv(out/'pool.csv',index=False)
    pd.concat(all_raw,ignore_index=True).to_csv(out/'raw_pool.csv',index=False)
    assert not global_clean.duplicated(fs).any()
    assert len(canonical(global_clean,fs).merge(real,on=fs,how='inner'))==0
    for selector,frames in selected.items():
        d=LOCAL/f'{kind}_{selector}'
        d.mkdir(exist_ok=True)
        frame=pd.concat(frames,ignore_index=True)[train.columns]
        assert frame.shape==(3992,44) and frame.attack_cat.value_counts().to_dict()==CFG['quotas']
        frame.to_csv(d/'synthetic.csv',index=False)
        pd.concat(raw_selected[selector],ignore_index=True)[train.columns].to_csv(d/'before_repair.csv',index=False)
    pd.DataFrame(selection).to_csv(RESULTS/f'{kind}_selection.csv',index=False)
    save_json(RESULTS/f'{kind}_sampling.json',{'classes':stats,'seconds':time.perf_counter()-start,'model_sha256':sha(model_path),'device':str(model._device),'conditioning':conditioning,'validation_read':False,'official_test_read':False})
    print(f'COMPLETE: {kind} 5x shared pool and two equal-quota ablations.',flush=True)

if __name__=='__main__': main()
