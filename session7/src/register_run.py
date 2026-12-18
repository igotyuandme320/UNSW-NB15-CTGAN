"""Refresh run-specific provenance when reproducing, without opening held-out rows."""
import json
import platform
from datetime import datetime,timezone
import joblib
import numpy as np
import pandas as pd
from core import *

def main():
    RESULTS.mkdir(parents=True,exist_ok=True)
    train=pd.read_csv(A/'data/splits/train.csv')
    assert train.shape==(140174,44) and train.attack_cat.nunique()==10
    train_hash=sha(A/'data/splits/train.csv')
    val_hash=sha(A/'data/splits/validation.csv')
    assert train_hash=='3f87998c35ffdac7b2e525cb0db1517d1052f018544b2637fbcb7cc8b6892265'
    assert val_hash=='0fa6ca2cbc333b2c1bdb2d684d64801c82c05a9513f978b418469d06230ce7d1'
    pre=joblib.load(A/'models/feature_preprocessor.joblib')
    assert len(pre.get_feature_names_out())==194
    save_json(RESULTS/'protocol_receipt.json',{
        'utc':datetime.now(timezone.utc).isoformat(),
        'protocol_sha256':sha(S7/'config/protocol.json'),
        'plan_sha256':sha(S7/'docs/PLAN.md'),
        'baseline_model_sha256':sha(ROOT/'local/full/ctgan_model.pkl'),
        'train_sha256':train_hash,'validation_sha256':val_hash,
        'preprocessor_sha256':sha(A/'models/feature_preprocessor.joblib'),
        'selection_reads_validation':False,'selection_reads_official_test':False,
        'previous_validation_already_seen':True,
        'run_kind':'local reproduction; published receipts are retained in Git history',
        'python':platform.python_version()})
    for source,target in [('environment.json','raw_baseline_environment.json'),('training.json','raw_baseline_training.json')]:
        p=ROOT/'results'/source
        if p.exists():save_json(RESULTS/target,json.loads(p.read_text()))
    print('Registered input, protocol and current raw checkpoint hashes. No held-out rows parsed.')

if __name__=='__main__':main()
