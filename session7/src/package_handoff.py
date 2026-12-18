"""Ship only synthetic records, label predictions, aggregates, source and PDF."""
import csv,hashlib,io,json,shutil
from zipfile import ZipFile,ZIP_DEFLATED
from core import *

def main():
    out=LOCAL/'package';out.mkdir(exist_ok=True)
    files={}
    for dirname in ['config','docs','results','src','output']:
        for p in (S7/dirname).rglob('*'):
            if p.is_file() and p.suffix in ['.py','.md','.json','.csv','.pdf','.svg','.png'] and '__pycache__' not in p.parts:
                files['session7/'+str(p.relative_to(S7))]=p.read_bytes()
    for slug in ['raw_random','raw_IF','log_random','log_IF']:
        for name in ['synthetic.csv','before_repair.csv']:
            files[f'payload/{slug}/{name}']=(LOCAL/slug/name).read_bytes()
    for p in (LOCAL/'predictions').rglob('*.csv'):
        files['payload/predictions/'+str(p.relative_to(LOCAL/'predictions'))]=p.read_bytes()
    for name in ['common.py','ctgan_conditioning.py','generate.py']:
        files['src/'+name]=(ROOT/'src'/name).read_bytes()
    for name in ['requirements.lock','requirements-eval.lock','requirements-pdf.lock']:
        files[name]=(ROOT/name).read_bytes()
    files['config/experiment.json']=(ROOT/'config/experiment.json').read_bytes()
    files['session7/run.sh']=(S7/'run.sh').read_bytes()
    files['README.md']=(S7/'README.md').read_bytes()
    rows=[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())]
    s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=['path','bytes','sha256'],lineterminator='\n');w.writeheader();w.writerows(rows)
    files['MANIFEST.csv']=s.getvalue().encode()
    (S7/'package_manifest.csv').write_bytes(files['MANIFEST.csv'])
    path=out/'Session7_Report_Writer_Handoff.zip'
    with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in sorted(files.items()):z.writestr(name,data)
    with ZipFile(path) as z:
        assert len(z.namelist())==len(files)
        for row in rows:
            data=z.read(row['path']);assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
    pdf=S7/'output/Session7_Report_Writer_Handoff.pdf'
    shutil.copyfile(pdf,out/pdf.name)
    (out/'SHA256SUMS').write_text(f'{sha(path)}  {path.name}\n{sha(pdf)}  {pdf.name}\n')
    save_json(S7/'release.json',{'tag':'session7-v1','assets':[{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in [path,out/pdf.name]],'manifest_entries':len(rows),'only_synthetic_feature_rows_and_label_predictions':True})
    print(f'PACKAGED {len(rows)} entries, {path.stat().st_size} bytes, sha256={sha(path)}')

if __name__=='__main__':main()
