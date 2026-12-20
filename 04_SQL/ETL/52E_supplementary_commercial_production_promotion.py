"""52E: default rehearsal; explicit commit using authenticated rehearsal evidence."""
import argparse, datetime, hashlib, json, os, shutil, sqlite3, sys
from pathlib import Path
from collections import Counter
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PROD='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
DEV='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
PIN='6A4E0C7848C7873C1ED7DF12F1651793B3CF9F59066ADA12BE250C9B0819E710'
PIN_C='5A225FC443922B650376CC01F7183FBC2B38A8568708279C7AA34F3496185CB4'
RUN='20261214_182351_130555'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm','.sqlite3','.sqlite3-journal','.sqlite3-wal','.sqlite3-shm'))}
def connect(p):
    c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');return c
def schema(c):return c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--commit',action='store_true');ap.add_argument('--rehearsal',type=Path);ap.add_argument('--rehearsal-sha');a=ap.parse_args();root=a.root.resolve();base=root/'Backups'/'Supplementary_Commercial_Production_Promotion_Runs';out=base/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);prod=root/'enterprise_business_health.db';dev=root/'Development'/('enterprise_business_health_supplementary_commercial_'+RUN+'_dev.db');backup=out/'enterprise_business_health_before_supplementary_commercial.db';candidate=out/'production_candidate.db';stage=out/'replacement.tmp';controls=[];reports={};before={};created=set();error=None;promoted=False;attempted=False;lock=root/'.52E_promotion.lock';locked=False
    def check(n,ok):
        controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    def auth(folder,pin):
        p=folder/'summary.json';check('Pinned '+str(p),sha(p)==pin);s=load(p);paths={p}
        for n,h in s['Report_SHA256'].items():
            check('Evidence '+str(folder/n),Path(n).name==n and sha(folder/n)==h);paths.add(folder/n)
        return s,paths
    def validate(p,d,defs,specs):
        with closing(connect(p)) as x,closing(connect(d)) as y:
            for c,label in [(x,'baseline'),(y,'candidate')]:
                check(label+' integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check(label+' foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            old,new=schema(x),schema(y);names={r['View'] for r in defs};check('Exact schema delta',len(names)==30 and [r for r in new if r[1] not in names]==old and len(new)-len(old)==30);check('Approved definitions',all(('view',r['View'],r['View'],r['SQL'].strip().rstrip(';')) in [(t,n,tbl,(sql.strip().rstrip(';') if sql else sql)) for t,n,tbl,sql in new] for r in defs));check('Schema totals',sum(r[0]=='view' for r in old)==188 and sum(r[0]=='view' for r in new)==218 and sum(r[0]=='index' for r in new)==82)
            tables=[r[1] for r in old if r[0]=='table'];check('85 tables',len(tables)==85);tr=[];vr=[]
            from itertools import zip_longest
            sentinel=object()
            for t in tables:
                count=0
                for u,v in zip_longest(x.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),y.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),fillvalue=sentinel):
                    if u is sentinel or v is sentinel or repr(u)!=repr(v):raise RuntimeError('Table difference '+t)
                    count+=1
                tr.append(dict(Table=t,Rows=count,Equal=True));check('Exact table '+t,True)
            check('Business inventory',sum(r['Rows'] for r in tr if not r['Table'].startswith('audit_'))==2270230 and sum(len(x.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in tables if not t.startswith('audit_'))==922)
            for typ,n,_,sql in new:
                if typ!='view':continue
                cur=y.execute('SELECT * FROM '+q(n));cols=[r[0] for r in cur.description];count=sum(1 for _ in cur)
                if n in names:
                    spec=specs[n];check('New view '+n,cols==spec['Columns'] and count==spec['Rows'])
                else:check('Existing view executes '+n,True)
                check('Authenticated regression specification '+n,cols==regression[n]['Columns'] and count==regression[n]['Rows'])
                vr.append(dict(View=n,Rows=count,Columns=cols))
            return tr,vr
    try:
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd);locked=True
        cdir=root/'Backups'/'Supplementary_Commercial_SQL_Implementation_Runs'/RUN;ddir=root/'Backups'/'Commercial_Independent_Validation_Runs'/'20261214_183137_033211'
        c,cp=auth(cdir,PIN_C);d,dp=auth(ddir,PIN);check('52D approved',d['Independent_Validation_Passed'] and d['Ready_For_Production_Promotion'] and d['Controls_Failed']==0 and d['Execution_Error'] is None and d['Views_Validated']==30 and d['Cells_Compared']==421420 and not d['Production_Promoted']);check('52C approved',c['Implementation_Passed'] and c['Development_SHA256']==DEV and not c['Production_Promoted']);check('Operational databases pinned',clean(prod) and clean(dev) and sha(prod)==PROD and sha(dev)==DEV)
        rdir=root/'Backups'/'Commercial_Supplementary_Regression_Runs'/'20261214_185401_240888'
        r2,rp2=auth(rdir,'FDE9E7E7794F2B62F1DECE13D57FDEDF6F312A10E456E3320E8CC9D40EF35B75');check('52D2 approved',r2['Regression_Validation_Passed'] and r2['Ready_For_Production_Promotion'] and r2['Controls_Failed']==0 and r2['Existing_Views_Validated']==188 and r2['Development_Views_Executed']==218 and not r2['Production_Promoted'] and r2['Execution_Error'] is None)
        regression={r['View']:r for r in load(rdir/'regression.json')};check('Regression evidence coverage',len(regression)==218 and sum(r['Existing'] and r['Exact_Regression'] is True for r in regression.values())==188 and sum(not r['Existing'] and r['New_View_Specification_Matched'] is True for r in regression.values())==30 and all(r['Passed'] for r in regression.values()))
        evidence=cp|dp|rp2
        if a.commit:
            check('Explicit rehearsal arguments',a.rehearsal is not None and bool(a.rehearsal_sha));rp=a.rehearsal.resolve();check('Rehearsal location',rp.parent==base and rp!=out);r,paths=auth(rp,a.rehearsal_sha.upper());check('Rehearsal approved',r['Script']=='52E' and r['Mode']=='rehearsal' and r['Promotion_Rehearsal_Passed'] and not r['Production_Promoted'] and r['Controls_Failed']==0 and r['Production_SHA256']==PROD and r['Candidate_SHA256']==DEV and sha(rp/backup.name)==PROD and sha(rp/candidate.name)==DEV);evidence|=paths
        original=inventory(root);before={p:sha(p) for p in original|evidence};defs=load(cdir/'implemented_definitions.json');specs={r['View']:r for r in load(cdir/'view_validation.json')};reports['governance.json']=load(cdir/'governance.json')
        for src,dst,h in [(prod,backup,PROD),(dev,candidate,DEV)]:
            check('New destination '+dst.name,not dst.exists());created.add(dst);shutil.copy2(src,dst);check('Copy '+dst.name,sha(dst)==h and clean(dst))
        reports['table_validation.json'],reports['view_validation.json']=validate(backup,candidate,defs,specs)
        check('Pre-promotion preservation',all(sha(p)==h for p,h in before.items()) and inventory(root)==original|created and clean(prod) and clean(dev))
        if a.commit:
            check('Explicit confirmation',input('Close all database applications. Type PROMOTE 52E to replace production: ').strip()=='PROMOTE 52E');shutil.copy2(candidate,stage)
            with stage.open('rb+') as f:os.fsync(f.fileno())
            check('Replacement verified',sha(stage)==DEV and sha(prod)==PROD and clean(prod) and clean(dev));attempted=True;os.replace(stage,prod);promoted=True;check('Promoted fingerprint',sha(prod)==DEV and clean(prod));with_check=connect(prod)
            with closing(with_check) as z:check('Promoted integrity',z.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Promoted foreign keys',z.execute('PRAGMA foreign_key_check').fetchone() is None);check('Promoted view count',z.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()==(218,))
        check('Final preservation',all(sha(p)==(DEV if p==prod and promoted else h) for p,h in before.items()) and inventory(root)==original|created and clean(prod) and clean(dev))
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        if stage.exists():stage.unlink()
        if locked:lock.unlink()
        reports['controls.json']=controls;reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];reports['recovery.json']=dict(Backup=str(backup),Expected_Backup_SHA256=PROD,Replacement_Attempted=attempted,Instructions='If replacement occurred and validation failed, stop. Preserve current production and backup; do not automatically overwrite. Verify backup hash and obtain explicit recovery authorization.');reports['methodology.json']=dict(Method='Byte-identical validated development copy, read-only table and view verification, explicit atomic replacement',Limitations=['Exclusive access must be ensured by operator; lock only coordinates this script','No accounting or public release approval','Existing views executed, not independently reconstructed again'])
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('view_validation.json',[]))==218 and all(r['Status']=='PASS' for r in controls);s=dict(Script='52E',Version='1.0',Mode='commit' if a.commit else 'rehearsal',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Promotion_Rehearsal_Passed=passed and not a.commit,Production_Promoted=promoted,Ready_For_Post_Promotion_Validation=passed and promoted,Production_SHA256=sha(prod) if prod.exists() else None,Candidate_SHA256=sha(candidate) if candidate.exists() else None,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(s,indent=2),encoding='utf-8');print(json.dumps(s,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
