"""53E: default rehearsal; explicit commit using authenticated rehearsal evidence."""
import argparse, datetime, hashlib, json, os, shutil, sqlite3, sys
from pathlib import Path
from collections import Counter
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PROD='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
DEV='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
PIN='C0AF685FB5B877019753FE0A946B01BF78B20826F677E8E8A50F5EAAE9C7ADBD'
PIN_C='7A6F217F01AA636A99D802FE24C21797242160CAB232AC9E20582AFAE7BF4A8E'
RUN='20261215_060936_531749'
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--commit',action='store_true');ap.add_argument('--rehearsal',type=Path);ap.add_argument('--rehearsal-sha');a=ap.parse_args();root=a.root.resolve();base=root/'Backups'/'Manufacturing_Capacity_Production_Promotion_Runs';out=base/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);prod=root/'enterprise_business_health.db';dev=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_corrected_'+RUN+'_dev.db');backup=out/'enterprise_business_health_before_supplementary_manufacturing_capacity_corrected.db';candidate=out/'production_candidate.db';stage=out/'replacement.tmp';controls=[];reports={};before={};created=set();error=None;promoted=False;attempted=False;lock=root/'.53E_promotion.lock';locked=False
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
            old,new=schema(x),schema(y);names={r['View'] for r in defs};check('Exact schema delta',len(names)==24 and [r for r in new if r[1] not in names]==old and len(new)-len(old)==24);check('Approved definitions',all(('view',r['View'],r['View'],r['SQL'].strip().rstrip(';')) in [(t,n,tbl,(sql.strip().rstrip(';') if sql else sql)) for t,n,tbl,sql in new] for r in defs));check('Schema totals',sum(r[0]=='view' for r in old)==218 and sum(r[0]=='view' for r in new)==242 and sum(r[0]=='index' for r in new)==82)
            tables=[r[1] for r in old if r[0]=='table'];check('85 tables',len(tables)==85);tr=[];vr=[]
            from itertools import zip_longest
            sentinel=object()
            for t in tables:
                count=0
                for u,v in zip_longest(x.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),y.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),fillvalue=sentinel):
                    if u is sentinel or v is sentinel or repr(u)!=repr(v):raise RuntimeError('Table difference '+t)
                    count+=1
                tr.append(dict(Table=t,Rows=count,Equal=True));check('Exact table '+t,True)
            check('Total source records',sum(r['Rows'] for r in tr)==2270350);check('Business inventory',sum(r['Rows'] for r in tr if not r['Table'].startswith('audit_'))==2270230 and sum(len(x.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in tables if not t.startswith('audit_'))==922)
            for typ,n,_,sql in new:
                if typ!='view':continue
                cur=y.execute('SELECT * FROM '+q(n));cols=[r[0] for r in cur.description];count=sum(1 for _ in cur)
                if n in names:
                    spec=specs[n];check('New view '+n,count==spec['Rows'] and count*len(cols)==spec['Cells'])
                else:
                    cur=x.execute('SELECT * FROM '+q(n));oldcols=[r[0] for r in cur.description];check('Exact production regression '+n,oldcols==cols and Counter(map(repr,cur))==Counter(map(repr,y.execute('SELECT * FROM '+q(n)))))
                check('Authenticated historical row count '+n,count==regression[n]['Rows'])
                with closing(connect(original_dev)) as z:
                    cur=z.execute('SELECT * FROM '+q(n));check('Exact original development regression '+n,[r[0] for r in cur.description]==cols and Counter(map(repr,cur))==Counter(map(repr,y.execute('SELECT * FROM '+q(n)))))
                vr.append(dict(View=n,Rows=count,Columns=cols))
            return tr,vr
    try:
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd);locked=True
        cdir=root/'Backups'/'Manufacturing_Capacity_Corrective_SQL_Implementation_Runs'/RUN
        ddir=root/'Backups'/'Manufacturing_Capacity_Independent_Revalidation_Runs'/'20261215_063209_879582'
        c,cp=auth(cdir,PIN_C);d,dp=auth(ddir,PIN)
        check('53D2 approved',c['Corrective_Implementation_Passed'] and c['Ready_For_Independent_Revalidation'] and c['Development_Transaction_Committed'] and c['Development_SHA256']==DEV and c['Controls_Passed']==484 and c['Controls_Failed']==0 and not c['Production_Promoted'] and c['Execution_Error'] is None and len(c['Report_SHA256'])==6)
        check('53D3 approved',d['Independent_Revalidation_Passed'] and d['Ready_For_Production_Promotion_Rehearsal'] and d['Controls_Passed']==766 and d['Controls_Failed']==0 and d['Development_SHA256']==DEV and d['Views_Validated']==24 and d['Cells_Compared']==1785767 and d['Regression_Views']==218 and d['Historical_Views_Compared']==242 and d['Synthetic_Tests']==26 and not d['Production_Promoted'] and d['Execution_Error'] is None and len(d['Report_SHA256'])==8)
        for folder,summary in [(cdir,c),(ddir,d)]:
            rows=load(folder/'controls.json');check('Complete passed controls '+summary['Script'],len(rows)==summary['Controls_Passed'] and all(r['Status']=='PASS' for r in rows))
        regression={r['View']:r for r in load(ddir/'historical_comparisons.json')};check('Historical evidence coverage',len(regression)==242 and all(r['Passed'] is True for r in regression.values()))
        independent=load(ddir/'view_validation.json');check('Independent evidence',len({r['View'] for r in independent})==24 and sum(r['Cells'] for r in independent)==1785767 and all(r['Passed'] is True for r in independent))
        tests=load(ddir/'synthetic_tests.json');check('Synthetic evidence',len(tests)==26 and all(r['Passed'] is True for r in tests))
        reg=load(ddir/'regression.json');check('Production regression evidence',len({r['View'] for r in reg})==218 and all(r['Passed'] is True for r in reg))
        original_dev=root/'Development'/'enterprise_business_health_supplementary_manufacturing_capacity_20261215_051948_083135_dev.db'
        check('Operational databases pinned',all(clean(p) for p in (prod,dev,original_dev)) and sha(prod)==PROD and sha(dev)==DEV and sha(original_dev)=='7C6F0E80990FCA81AE6E86302AD65254E5982440241DE13B1E9B72E1EEF1A33F')
        evidence=cp|dp
        if a.commit:
            check('Explicit rehearsal arguments',a.rehearsal is not None and bool(a.rehearsal_sha) and len(a.rehearsal_sha)==64);rp=a.rehearsal.resolve();check('Rehearsal location',rp.parent==base and rp!=out);r,paths=auth(rp,a.rehearsal_sha.upper());check('Rehearsal approved',r['Script']=='53E' and r['Mode']=='rehearsal' and r['Promotion_Rehearsal_Passed'] and not r['Production_Promoted'] and r['Controls_Failed']==0 and r['Production_SHA256']==PROD and r['Candidate_SHA256']==DEV and sha(rp/backup.name)==PROD and sha(rp/candidate.name)==DEV);evidence|=paths
        original=inventory(root);before={p:sha(p) for p in original|evidence};defs=load(cdir/'implemented_definitions.json');specs={r['View']:r for r in independent};reports['governance.json']=load(cdir/'governance.json')
        for src,dst,h in [(prod,backup,PROD),(dev,candidate,DEV)]:
            check('New destination '+dst.name,not dst.exists());created.add(dst);shutil.copy2(src,dst);check('Copy '+dst.name,sha(dst)==h and clean(dst))
        reports['table_validation.json'],reports['view_validation.json']=validate(backup,candidate,defs,specs)
        check('Pre-promotion preservation',all(sha(p)==h for p,h in before.items()) and inventory(root)==original|created and clean(prod) and clean(dev) and clean(original_dev))
        if a.commit:
            check('Explicit confirmation',input('Close all database applications. Type PROMOTE 53E to replace production: ').strip()=='PROMOTE 53E');shutil.copy2(candidate,stage)
            with stage.open('rb+') as f:os.fsync(f.fileno())
            check('Replacement verified',all(sha(p)==h for p,h in before.items()) and sha(stage)==DEV and sha(prod)==PROD and clean(prod) and clean(dev) and clean(original_dev));attempted=True;os.replace(stage,prod);promoted=True;check('Promoted fingerprint',sha(prod)==DEV and clean(prod));with_check=connect(prod)
            with closing(with_check) as z:check('Promoted integrity',z.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Promoted foreign keys',z.execute('PRAGMA foreign_key_check').fetchone() is None);check('Promoted view count',z.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()==(242,))
        check('Final preservation',all(sha(p)==(DEV if p==prod and promoted else h) for p,h in before.items()) and inventory(root)==original|created and clean(prod) and clean(dev) and clean(original_dev))
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        if stage.exists():stage.unlink()
        if locked:lock.unlink()
        reports['controls.json']=controls;reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];reports['recovery.json']=dict(Backup=str(backup),Expected_Backup_SHA256=PROD,Replacement_Attempted=attempted,Instructions='If replacement occurred and validation failed, stop. Preserve current production and backup; do not automatically overwrite. Verify backup hash and obtain explicit recovery authorization.');reports['methodology.json']=dict(Method='Byte-identical validated development copy, read-only table and view verification, explicit atomic replacement',Limitations=['Exclusive access must be ensured by operator; lock only coordinates this script','No accounting or public release approval','All 242 historical views compared exactly; independent reconstruction inherited from pinned 53D3','No automatic rollback or guarantee of crash durability'])
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('view_validation.json',[]))==242 and all(r['Status']=='PASS' for r in controls);s=dict(Script='53E',Version='1.0',Mode='commit' if a.commit else 'rehearsal',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Promotion_Rehearsal_Passed=passed and not a.commit,Production_Promoted=promoted,Ready_For_Post_Promotion_Validation=passed and promoted,Production_SHA256=sha(prod) if prod.exists() else None,Candidate_SHA256=sha(candidate) if candidate.exists() else None,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(s,indent=2),encoding='utf-8');print(json.dumps(s,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
