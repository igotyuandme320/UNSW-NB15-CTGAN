"""Standard-library-only validation of a downloaded Session 7 handoff ZIP."""
import argparse,csv,hashlib,io,json
from pathlib import Path
from zipfile import ZipFile

def main():
    p=argparse.ArgumentParser();p.add_argument('zip',type=Path);args=p.parse_args()
    with ZipFile(args.zip) as z:
        names=z.namelist()
        assert len(names)==len(set(names))
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
        rows=list(csv.DictReader(io.StringIO(z.read('MANIFEST.csv').decode())))
        assert {r['path'] for r in rows}==set(names)-{'MANIFEST.csv'}
        for r in rows:
            b=z.read(r['path'])
            assert len(b)==int(r['bytes']) and hashlib.sha256(b).hexdigest()==r['sha256'],r['path']
        for slug in ['raw_random','raw_IF','log_random','log_IF']:
            data=list(csv.DictReader(io.StringIO(z.read(f'payload/{slug}/synthetic.csv').decode())))
            assert len(data)==3992 and len(data[0])==44
            counts={c:sum(r['attack_cat']==c for r in data) for c in ['Analysis','Backdoor','Shellcode','Worms']}
            assert counts=={'Analysis':1577,'Backdoor':1403,'Shellcode':904,'Worms':108}
        verification=json.loads(z.read('session7/results/verification.json'))
        assert verification['passed'] and verification['verified_model_predictions_and_metrics']==48
    print(f'PASS: {len(rows)} file hashes and all four synthetic quotas verified; 48 classifier/split predictions and metrics have an acceptance receipt.')

if __name__=='__main__':main()
