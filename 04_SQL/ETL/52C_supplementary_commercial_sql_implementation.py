"""52C: authenticate 52B2 and commit approved views to a new development copy only."""
import argparse, datetime, hashlib, json, re, shutil, sqlite3, sys
from pathlib import Path
from decimal import Decimal, localcontext
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='94DA3616EA37D39876535EA0561C0555E36FA322AA0EF92219D352BD6DFFE9A1'
DBPIN='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
RUN='20261214_181314_090013'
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);args=ap.parse_args();root=args.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Supplementary_Commercial_SQL_Design_Runs'/RUN;run=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out=root/'Backups'/'Supplementary_Commercial_SQL_Implementation_Runs'/run;out.mkdir(parents=True);dev=root/'Development'/('enterprise_business_health_supplementary_commercial_'+run+'_dev.db');controls=[];reports={};before={};original=set();error=None;committed=False
    def check(n,ok):
        controls.append({'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        check('Pinned design summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('Design approval',s['Script']=='52B2' and s['Design_Passed'] and s['Ready_For_Implementation'] and s['Controls_Failed']==0 and s['Views_Designed']==30 and len(s['Report_SHA256'])==8)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,Path(n).name==n and sha(src/n)==h)
        defs=load(src/'design_definitions.json');specs=load(src/'view_specifications.json');names={d['View'] for d in defs};check('Unique definitions and specifications',len(defs)==len(specs)==len(names)==30 and names=={x['View'] for x in specs});check('SQL artifact matches definitions',(src/'supplementary_commercial_views.sql').read_text(encoding='utf-8-sig').strip()=='\n\n'.join(d['SQL']+';' for d in defs));reports['governance.json']=load(src/'governance.json')
        original=inventory(root);before={p:sha(p) for p in original|{src/'summary.json'}|{src/n for n in s['Report_SHA256']}};check('Production baseline',clean(db) and before[db]==DBPIN);check('New development path',not dev.exists());dev.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(db,dev);check('Copy fingerprint',sha(dev)==DBPIN)
        with closing(sqlite3.connect(dev)) as c:
            c.execute('PRAGMA foreign_keys=ON');check('Initial integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Initial foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);old=schema(c);tables=[x[1] for x in old if x[0]=='table'];business=[t for t in tables if not t.startswith('audit_')];check('Baseline schema',len(tables)==85 and len(business)==82 and sum(x[0]=='index' for x in old)==82 and sum(x[0]=='view' for x in old)==188 and not names.intersection(x[1] for x in old));check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in business)==922)
            base=[fingerprint(c,t) for t in tables];check('Business records',sum(x['Rows'] for x in base if x['Table'] in business)==2270230)
            precision=[]
            for p in load(src/'precision.json'):
                t,col=p['Table'],p['Column'];count=nulls=absolute=maximum=0
                for raw,sql in c.execute(f'SELECT {q(col)},{u(q(col))} FROM {q(t)}'):
                    n=units(raw);count+=1;nulls+=n is None;absolute+=abs(n or 0);maximum=max(maximum,abs(n or 0))
                    if n!=sql:raise ValueError('Precision mismatch '+t+'.'+col)
                actual=dict(Table=t,Column=col,Values=count,AbsoluteSum=absolute,Maximum=maximum);precision.append(actual);check('Precision '+t+'.'+col,actual==p)
            check('Overflow bound',sum(p['AbsoluteSum'] for p in precision)<2**63-1);reports['precision.json']=precision
            c.execute('BEGIN IMMEDIATE')
            try:
                for d in defs:
                    n=d['View'];check('Definition type '+n,bool(re.fullmatch(r'vw_sales_[a-z_]+',n)) and d['SQL'].startswith('CREATE VIEW '+n+' AS '));c.execute(d['SQL'])
                results=[]
                for p in specs:
                    n=p['View'];cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];data=cur.fetchall();rows=len(data);idx=[cols.index(k) for k in p['Grain']];keys=[tuple(r[i] for i in idx) for r in data];check('Unique nonnull grain '+n,len(set(keys))==rows and all(None not in k for k in keys));actual=dict(View=n,Grain=p['Grain'],Columns=cols,Rows=rows);results.append(actual);check('View specification '+n,actual==p)
                reports['view_validation.json']=results
                def one(sql):return c.execute(sql).fetchone()
                check('Pricing diagnostics',one('SELECT count(*),sum(MissingListOrOrder),sum(OutsideDates),sum(CustomerMismatch),sum(BelowMinimum) FROM vw_sales_order_pricing_eligibility')==(22269,239,8135,1877,412))
                check('Invoice unmatched',one("SELECT count(*) FROM vw_sales_invoice_pricing_reference_quality WHERE DirectStatus='UNMATCHED'")== (24560,))
                check('Pending override diagnostics',one('SELECT count(*),sum(OrderPriceMatches),sum(MatchingInvoiceLines) FROM vw_sales_pending_override_exposure')==(3,3,4))
                check('Credit reconciliation',one('SELECT count(*),sum(LineSubtotal_x100),sum(abs(Difference_x100)),sum(abs(HeaderArithmeticDifference_x100)) FROM vw_sales_credit_header_reconciliation')==(612,58952429,0,0))
                check('Credit rounding',one('SELECT count(*) FROM vw_sales_credit_rounding_diagnostic WHERE Difference_x100=0')==(635,))
                check('Promotion diagnostics',one('SELECT count(*),sum(OutsideDates),sum(CollectionMismatch) FROM vw_sales_promotion_order_eligibility')==(1650,178,2))
                new=schema(c);check('Existing schema unchanged',[x for x in new if x[1] not in names]==old);check('View definitions exact',all(c.execute('SELECT sql FROM sqlite_master WHERE name=?',(d['View'],)).fetchone()[0]==d['SQL'] for d in defs));check('Total views',sum(x[0]=='view' for x in new)==218);after=[fingerprint(c,t) for t in tables];reports['table_validation.json']=[dict(Before=a,After=b,Unchanged=a==b) for a,b in zip(base,after)];check('All table contents unchanged',base==after);check('Integrity before commit',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys before commit',c.execute('PRAGMA foreign_key_check').fetchone() is None);c.commit();committed=True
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
        reports.update({'controls.json':controls,'preservation.json':preservation,'methodology.json':{'Cutoff':'2026-12-13','AmountScale':100,'Limitations':['Development only','Snapshot-specific precision','Order-derived pricing references are candidates only','No certified accounting metrics','Failed candidates retained; never promote without 52D approval']}})
        for n,obj in reports.items():(out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
        passed=committed and error is None and all(x['Status']=='PASS' for x in controls);summary=dict(Script='52C',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(x['Status']=='PASS' for x in controls),Controls_Failed=sum(x['Status']=='FAIL' for x in controls),Implementation_Passed=passed,Ready_For_Independent_Validation=passed,Development_Transaction_Committed=committed,Views_Implemented=30 if committed else 0,Production_Promoted=False,Business_KPIs_Certified=0,Public_Release_Approved=False,Production_Database_Write_Operations=0,Development_Database=str(dev),Development_SHA256=sha(dev) if dev.exists() else None,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.glob('*.json')});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
