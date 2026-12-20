"""Read-only complete commercial regression gate. Python standard library."""
import argparse, collections, hashlib, json, sqlite3, traceback
from pathlib import Path
from datetime import datetime
from contextlib import ExitStack, closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
BASE='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
DEV='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
PINS=[('Supplementary_Commercial_SQL_Design_Runs','20261214_181314_090013','94DA3616EA37D39876535EA0561C0555E36FA322AA0EF92219D352BD6DFFE9A1'),('Supplementary_Commercial_SQL_Implementation_Runs','20261214_182351_130555','5A225FC443922B650376CC01F7183FBC2B38A8568708279C7AA34F3496185CB4'),('Commercial_Independent_Validation_Runs','20261214_183137_033211','6A4E0C7848C7873C1ED7DF12F1651793B3CF9F59066ADA12BE250C9B0819E710')]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def q(n):return '"'+n.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower() in ('.db','.sqlite','.sqlite3') or p.name.endswith(('-wal','-shm','-journal')))}
def schema(c):return {(t,n):s for t,n,s in c.execute('SELECT type,name,sql FROM sqlite_master') if not n.startswith('sqlite_') or t=='index'}
def result(c,n):
 cur=c.execute('SELECT * FROM '+q(n));cols=[d[0] for d in cur.description]
 return cols,collections.Counter(repr(tuple(r)) for r in cur)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve()
 archive=root/'Backups'/'Commercial_Supplementary_Regression_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');archive.mkdir(parents=True,exist_ok=False)
 controls=[];reg=[];pres=[];before={};dbfiles=set();evidence=set();error=None
 def check(n,ok):
  controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL'))
  if not ok:raise RuntimeError(n)
 def clean(p):return not any(Path(str(p)+x).exists() for x in ('-wal','-shm','-journal'))
 try:
  print('Authenticating historical evidence...',flush=True);summaries=[];folders=[]
  for folder,rid,pin in PINS:
   a=root/'Backups'/folder/rid;f=a/'summary.json';check('Summary '+rid,sha(f)==pin);s=load(f);summaries.append(s);folders.append(a);evidence.add(f)
   for n,h in s['Report_SHA256'].items():
    check('Safe report name '+rid+' '+n,Path(n).name==n);f=a/n;check('Evidence '+rid+' '+n,sha(f)==h);evidence.add(f)
  s=summaries[2];check('Prior independent validation',s['Independent_Validation_Passed'] and s['Controls_Passed']==s['Controls_Assessed']==196 and s['Controls_Failed']==0 and s['Execution_Error'] is None and not s['Production_Promoted'])
  old=load(folders[2]/'view_validation.json');check('Prior commercial coverage',len(old)==30 and len({r['View'] for r in old})==30 and all(r['Exact'] and r['Passed'] for r in old) and sum(r['Cells'] for r in old)==421420)
  defs=load(folders[1]/'implemented_definitions.json');specs=load(folders[1]/'view_validation.json');check('Approved definitions',defs==load(folders[0]/'design_definitions.json'));check('Approved specifications',specs==load(folders[0]/'view_specifications.json'));new={r['View']:r for r in specs};check('New view inventory',len(new)==30 and set(new)=={r['View'] for r in old}=={r['View'] for r in defs})
  prod=root/'enterprise_business_health.db';dev=root/'Development'/'enterprise_business_health_supplementary_commercial_20261214_182351_130555_dev.db'
  print('Fingerprinting database inventory (may take several minutes)...',flush=True);dbfiles=inventory(root)
  for p in sorted(dbfiles|evidence):before[p]=sha(p)
  check('Production fingerprint',before[prod]==BASE);check('Development fingerprint',before[dev]==DEV)
  with ExitStack() as stack:
   con=[]
   for p in (prod,dev):
    check('Clean journal '+p.name,clean(p));c=stack.enter_context(closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)));c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity '+p.name,c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys '+p.name,not c.execute('PRAGMA foreign_key_check').fetchall());con.append(c)
   b,c=con;bs,cs=schema(b),schema(c);existing={n for t,n in bs if t=='view'};allviews={n for t,n in cs if t=='view'}
   check('Existing view count',len(existing)==188);check('Development view count',len(allviews)==218);check('Schema preservation',all(k in cs and cs[k]==v for k,v in bs.items()));check('Exact schema delta',set(cs)-set(bs)=={('view',n) for n in new});check('Approved SQL',all(cs['view',r['View']].strip().rstrip(';')==r['SQL'].strip().rstrip(';') for r in defs));check('Table count',sum(t=='table' for t,n in cs)==85);check('Production index count',sum(t=='index' for t,n in bs)==82);check('Development index count',sum(t=='index' for t,n in cs)==82);check('Index inventory preservation',{k:v for k,v in bs.items() if k[0]=='index'}=={k:v for k,v in cs.items() if k[0]=='index'})
   for i,n in enumerate(sorted(allviews),1):
    print(f'[{i}/218] {n}',flush=True);cols,rows=result(c,n);count=sum(rows.values());isold=n in existing
    if isold:
     bc,br=result(b,n);ok=cols==bc and rows==br;del br
    else:
     r=new[n];ok=cols==r['Columns'] and count==r['Rows']
    reg.append(dict(View=n,Existing=isold,Rows=count,Columns=cols,Exact_Regression=ok if isold else None,New_View_Specification_Matched=ok if not isold else None,Passed=ok));del rows
    check('Regression '+n,ok)
   check('Full existing regression',sum(r['Existing'] and r['Passed'] for r in reg)==188);check('Full development execution',len(reg)==218 and all(r['Passed'] for r in reg))
  check('Final clean journals',clean(prod) and clean(dev))
 except Exception as e:
  error=repr(e);traceback.print_exc()
 # Final checks deliberately outside finally: exceptions cannot be suppressed by return.
 try:
  print('Verifying final file preservation...',flush=True)
  for p,h in before.items():
   a=sha(p) if p.is_file() else None;pres.append(dict(File=str(p),Before_SHA256=h,After_SHA256=a,Unchanged=a==h))
  check('Complete preservation inventory',bool(before) and inventory(root)==dbfiles and set(before)==dbfiles|evidence);check('All files unchanged',all(r['Unchanged'] for r in pres))
 except Exception as e:error=error or repr(e);traceback.print_exc()
 reports={'controls':controls,'regression':reg,'preservation':pres,'methodology':{'Existing':'Exact typed row multiset and ordered column names; duplicates retained','New':'Full execution and approved row count/column names; exact independent values inherited from authenticated 52D','Limitations':['Index inventory includes SQLite automatic indexes','Snapshot-specific','Exclusive access required','No business KPI certification','Memory proportional to largest view']}}
 manifest={}
 for n,r in reports.items():
  f=archive/(n+'.json');f.write_text(json.dumps(r,indent=2),encoding='utf-8');manifest[f.name]=sha(f)
 passed=error is None and len(reg)==218 and all(r['Status']=='PASS' for r in controls)
 summary=dict(Script='52D2',Version='1.1',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Existing_Views_Validated=sum(r['Existing'] and r['Passed'] for r in reg),New_Views_Executed=sum(not r['Existing'] and r['Passed'] for r in reg),Development_Views_Executed=len(reg),Regression_Validation_Passed=passed,Ready_For_Production_Promotion=passed,Production_Promoted=False,Database_Write_Operations_Performed=0,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(archive),Report_SHA256=manifest)
 (archive/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True);return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
