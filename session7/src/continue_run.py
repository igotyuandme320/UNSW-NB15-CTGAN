"""Resume the sequential protocol after the already-running full GAN fit."""
import subprocess
import sys
import time
from core import ROOT,S7,LOCAL,RESULTS,save_json

def main():
    state=S7/'tmp/pipeline_state.json'
    start=time.time()
    while not (RESULTS/'log_training.json').exists():
        if (RESULTS/'training_failure.json').exists():raise RuntimeError('GAN training failed; inspect the saved failure')
        if time.time()-start>7200:raise TimeoutError('Full training did not complete within 2h')
        save_json(state,{'stage':'waiting_for_full_log_training'})
        time.sleep(5)
    steps=[('raw_pool','pools.py','raw'),('log_pool','pools.py','log'),('rf_fit','evaluate.py','fit'),('quality','evaluate.py','quality'),('final_evaluation','evaluate.py','evaluate'),('report_tables','report_tables.py',None)]
    for name,script,arg in steps:
        save_json(state,{'stage':name,'status':'running'})
        command=[sys.executable,'-u',str(S7/'src'/script)]+([arg] if arg else [])
        print('START',name,flush=True)
        with open(LOCAL/(name+'.log'),'w') as log:
            result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            save_json(state,{'stage':name,'status':'failed','returncode':result.returncode})
            raise RuntimeError(f'{name} failed; inspect session7/local/{name}.log')
        print('COMPLETE',name,flush=True)
    save_json(state,{'stage':'all_experiments_complete','status':'complete'})

if __name__=='__main__':main()
