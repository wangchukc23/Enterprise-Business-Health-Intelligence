"""51C: authenticate 51B2 and commit approved views to a new development copy only."""
import argparse, datetime, hashlib, json, re, shutil, sqlite3, sys
from pathlib import Path
from decimal import Decimal, localcontext
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='E01332044471DC5AF5B792F83CE050094DB8F694A2BBC06D9A0E6A3D845EAAD8'
DBPIN='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
RUN='20261213_204515_484038'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm'))}
def q(s):return '"'+s.replace('"','""')+'"'
def schema(c):return c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
def fingerprint(c,t):
    h=hashlib.sha256();count=0
    for row in c.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'):
        h.update(repr(row).encode('utf-8'));h.update(b'\n');count+=1
    return {'Table':t,'Rows':count,'SHA256':h.hexdigest().upper()}
def units(v):
    if v is None:return None
    if not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]{1,2})?',str(v)):raise ValueError('Unsupported amount format')
    with localcontext() as ctx:
        ctx.prec=100;n=int(Decimal(str(v))*100)
    if abs(n)>2**63-1:raise OverflowError('Amount range')
    return n
def u(c):
    s=f"ltrim(CAST({c} AS TEXT),'+-')";w=f"CASE WHEN instr({s},'.')=0 THEN {s} ELSE substr({s},1,instr({s},'.')-1) END";f=f"CASE WHEN instr({s},'.')=0 THEN '00' ELSE substr(substr({s},instr({s},'.')+1)||'00',1,2) END"
    return f"CASE WHEN {c} IS NULL THEN NULL ELSE (CASE WHEN substr(CAST({c} AS TEXT),1,1)='-' THEN -1 ELSE 1 END)*CAST(({w})||({f}) AS INTEGER) END"
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);args=ap.parse_args();root=args.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Supplementary_Financial_SQL_Design_Runs'/RUN;run=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out=root/'Backups'/'Supplementary_Financial_SQL_Implementation_Runs'/run;out.mkdir(parents=True);dev=root/'Development'/('enterprise_business_health_supplementary_financial_'+run+'_dev.db');controls=[];reports={};before={};original=set();error=None;committed=False
    def check(n,ok):
        controls.append({'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        check('Pinned design summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('Design approval',s['Script']=='51B2' and s['Design_Passed'] and s['Ready_For_Implementation'] and s['Controls_Failed']==0 and s['Views_Designed']==24 and len(s['Report_SHA256'])==8)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,sha(src/n)==h)
        defs=load(src/'design_definitions.json');specs=load(src/'view_specifications.json');names={d['View'] for d in defs};check('Unique definitions and specifications',len(defs)==len(specs)==len(names)==24 and names=={x['View'] for x in specs});check('SQL artifact matches definitions',(src/'supplementary_financial_views.sql').read_text(encoding='utf-8-sig').strip()=='\n\n'.join(d['SQL']+';' for d in defs));reports['governance.json']=load(src/'governance.json')
        original=inventory(root);before={p:sha(p) for p in original|{src/'summary.json'}|{src/n for n in s['Report_SHA256']}};check('Production baseline',clean(db) and before[db]==DBPIN);check('New development path',not dev.exists());dev.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(db,dev);check('Copy fingerprint',sha(dev)==DBPIN)
        with closing(sqlite3.connect(dev)) as c:
            c.execute('PRAGMA foreign_keys=ON');check('Initial integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Initial foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);old=schema(c);tables=[x[1] for x in old if x[0]=='table'];business=[t for t in tables if not t.startswith('audit_')];check('Baseline schema',len(tables)==85 and len(business)==82 and sum(x[0]=='index' for x in old)==82 and sum(x[0]=='view' for x in old)==164 and not names.intersection(x[1] for x in old));check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in business)==922)
            base=[fingerprint(c,t) for t in tables];check('Business records',sum(x['Rows'] for x in base if x['Table'] in business)==2270230)
            precision=[]
            for p in load(src/'precision.json'):
                t,col=p['Table'],p['Column'];count=nulls=absolute=0
                for raw,sql in c.execute(f'SELECT {q(col)},{u(q(col))} FROM {q(t)}'):
                    n=units(raw);count+=1;nulls+=n is None;absolute+=abs(n or 0)
                    if n!=sql:raise ValueError('Precision mismatch '+t+'.'+col)
                actual=dict(Table=t,Column=col,Rows=count,Nulls=nulls,AbsoluteSum_x100=absolute);precision.append(actual);check('Precision '+t+'.'+col,actual==p)
            check('Overflow bound',sum(p['AbsoluteSum_x100'] for p in precision)<2**63-1);reports['precision.json']=precision
            c.execute('BEGIN IMMEDIATE')
            try:
                for d in defs:
                    n=d['View'];check('Definition type '+n,bool(re.fullmatch(r'vw_fin_[a-z_]+',n)) and d['SQL'].startswith('CREATE VIEW '+n+' AS '));c.execute(d['SQL'])
                results=[]
                for p in specs:
                    n=p['View'];cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];rows=sum(1 for _ in cur);actual=dict(View=n,Grain=p['Grain'],Columns=cols,Rows=rows);results.append(actual);check('View specification '+n,actual==p)
                reports['view_validation.json']=results
                check('Treasury reconciliation',c.execute('SELECT count(*),sum(Amount_x100),sum(Applied_x100),sum(Difference_x100),sum(Difference_x100>0),sum(Difference_x100<0) FROM vw_fin_cash_receipt_reconciliation').fetchone()==(7320,8667200160,8633268805,33931355,44,0));check('Future debt service',c.execute('SELECT sum(FutureService_x100) FROM vw_fin_debt_maturity_summary').fetchone()==(43080553,));check('Budget overlap',c.execute("SELECT count(*) FROM vw_fin_budget_source_overlap WHERE Comparison='equal'").fetchone()==(1001,))
                new=schema(c);check('Existing schema unchanged',[x for x in new if x[1] not in names]==old);check('View definitions exact',all(c.execute('SELECT sql FROM sqlite_master WHERE name=?',(d['View'],)).fetchone()[0]==d['SQL'] for d in defs));check('Total views',sum(x[0]=='view' for x in new)==188);after=[fingerprint(c,t) for t in tables];reports['table_validation.json']=[dict(Before=a,After=b,Unchanged=a==b) for a,b in zip(base,after)];check('All table contents unchanged',base==after);check('Integrity before commit',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys before commit',c.execute('PRAGMA foreign_key_check').fetchone() is None);c.commit();committed=True
            except Exception:c.rollback();raise
        with closing(sqlite3.connect(dev.as_uri()+'?mode=ro',uri=True)) as c:
            check('Persisted schema',schema(c)==new);check('Persisted integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Persisted foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
        check('Development journal-free',clean(dev));reports['implemented_definitions.json']=defs
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        preservation=[]
        if before:
            try:
                for p,h in sorted(before.items()):
                    a=sha(p) if p.exists() else None;preservation.append(dict(File=str(p),Before_SHA256=h,After_SHA256=a,Unchanged=h==a))
                check('Historical evidence preserved',all(x['Unchanged'] for x in preservation));check('Database inventory',inventory(root)==original|({dev} if dev.exists() else set()));check('Production unchanged',clean(db) and sha(db)==DBPIN)
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports.update({'controls.json':controls,'preservation.json':preservation,'methodology.json':{'Cutoff':'2026-12-13','AmountScale':100,'Limitations':['Development only','Snapshot-specific precision','Budget sources nonadditive','No certified accounting metrics','Failed candidates retained; never promote without 51D approval']}})
        for n,obj in reports.items():(out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
        passed=committed and error is None and all(x['Status']=='PASS' for x in controls);summary=dict(Script='51C',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(x['Status']=='PASS' for x in controls),Controls_Failed=sum(x['Status']=='FAIL' for x in controls),Implementation_Passed=passed,Ready_For_Independent_Validation=passed,Development_Transaction_Committed=committed,Views_Implemented=24 if committed else 0,Production_Promoted=False,Business_KPIs_Certified=0,Public_Release_Approved=False,Production_Database_Write_Operations=0,Development_Database=str(dev),Development_SHA256=sha(dev) if dev.exists() else None,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.glob('*.json')});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
