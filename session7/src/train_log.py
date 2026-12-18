"""Fit one pre-registered log-coordinate CTGAN using outer training only."""
import inspect
import platform
import importlib.metadata
import time
import torch
import pandas as pd
from ctgan import CTGAN
from core import A, BASE, CFG, LOCAL, RESULTS, encode_log, sha, save_json
from generate import seed_all

def main():
    out = LOCAL / 'log_model'
    out.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    seed_all(CFG['gan_seed'])
    torch.set_num_threads(8)
    train = pd.read_csv(A / 'data/splits/train.csv')
    assert train.shape == (140174,44)
    encoded = encode_log(train.drop(columns='label'))
    kwargs = {k:BASE[k] for k in inspect.signature(CTGAN).parameters if k in BASE}
    kwargs.update(epochs=CFG['epochs'], batch_size=CFG['batch_size'], pac=CFG['pac'], verbose=True, enable_gpu=torch.backends.mps.is_available() or torch.cuda.is_available())
    model = CTGAN(**kwargs)
    model.set_random_state(CFG['gan_seed'])
    env={'python':platform.python_version(),'platform':platform.system()+'-'+platform.machine(),'device':str(model._device),'packages':{n:importlib.metadata.version(n) for n in ['torch','ctgan','rdt','numpy','pandas','scikit-learn']},'parameters':kwargs,'seed':CFG['gan_seed'],'input_sha256':sha(A/'data/splits/train.csv'),'protocol_sha256':sha(RESULTS.parent/'config/protocol.json'),'training_rows':len(train),'representation':'log1p of 37 nonnegative numeric fields; flags and categorical columns preserved'}
    save_json(RESULTS/'log_training_environment.json',env)
    print(env,flush=True)
    start=time.perf_counter()
    try:
        model.fit(encoded,discrete_columns=['proto','service','state','attack_cat','is_ftp_login','is_sm_ips_ports'])
    except Exception as e:
        save_json(RESULTS/'training_failure.json',{'error':str(e),'completed_epochs':len(model.loss_values) if model.loss_values is not None else 0})
        raise
    if torch.backends.mps.is_available(): torch.mps.synchronize()
    seconds=time.perf_counter()-start
    model.save(out/'ctgan.pkl')
    model.loss_values.to_csv(RESULTS/'log_loss.csv',index=False)
    save_json(RESULTS/'log_training.json',{'seconds':seconds,'epochs_completed':len(model.loss_values),'model_sha256':sha(out/'ctgan.pkl'),'source_train_sha256':env['input_sha256']})
    print(f'FULL LOG TRAINING COMPLETE: {len(model.loss_values)} epochs, {seconds:.3f}s',flush=True)

if __name__=='__main__': main()
