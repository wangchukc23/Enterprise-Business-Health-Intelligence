"""53C: authenticate 53B2 and commit approved views to a new development copy only."""
import argparse, datetime, hashlib, json, re, shutil, sqlite3, sys
from pathlib import Path
from decimal import Decimal, localcontext
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='C10741B889B59B3F50C7B0AB1AE444C1358F4F46CD71D510BA22169275FD973C'
DBPIN='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
RUN='20261215_051135_649902'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm','.sqlite3','.sqlite3-wal','.sqlite3-shm','.sqlite3-journal'))}
def q(s):return '"'+s.replace('"','""')+'"'
def schema(c):return c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
def fingerprint(c,t):
    h=hashlib.sha256();count=0
    for row in c.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'):
        h.update(repr(row).encode('utf-8'));h.update(b'\n');count+=1
    return {'Table':t,'Rows':count,'SHA256':h.hexdigest().upper()}
def u(x,n=2):
 # Validated nonnegative decimal strings; no REAL arithmetic.
 return f"CAST((CASE WHEN instr({x},'.')=0 THEN {x} ELSE substr({x},1,instr({x},'.')-1) END)||substr((CASE WHEN instr({x},'.')=0 THEN '' ELSE substr({x},instr({x},'.')+1) END)||'{ '0'*n}',1,{n}) AS INTEGER)"
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);args=ap.parse_args();root=args.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Manufacturing_Capacity_SQL_Design_Runs'/RUN;run=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out=root/'Backups'/'Manufacturing_Capacity_SQL_Implementation_Runs'/run;out.mkdir(parents=True);dev=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_'+run+'_dev.db');controls=[];reports={};before={};original=set();error=None;committed=False
    def check(n,ok):
        controls.append({'ID':f'C{len(controls)+1:04}', 'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        check('Pinned design summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('Design approval',s['Script']=='53B2' and s['Design_Passed'] and s['Ready_For_Implementation'] and s['Controls_Failed']==0 and s['Views_Designed']==24 and len(s['Report_SHA256'])==9 and s['Controls_Assessed']==s['Controls_Passed']==87 and s['Production_SHA256']==DBPIN and s['Execution_Error'] is None and s['Production_Write_Operations']==0 and not s['Production_Promoted'] and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'])
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,Path(n).name==n and sha(src/n)==h)
        defs=load(src/'design_definitions.json');specs=load(src/'view_specifications.json');names={d['View'] for d in defs};check('Unique definitions and specifications',len(defs)==len(specs)==len(names)==24 and names=={x['View'] for x in specs});check('SQL artifact matches definitions',(src/'supplementary_manufacturing_capacity_views.sql').read_text(encoding='utf-8-sig').strip()=='\n\n'.join(d['SQL']+';' for d in defs));reports['governance.json']=load(src/'governance.json')
        check('Prior controls',len(load(src/'controls.json'))==87 and len({x['ID'] for x in load(src/'controls.json')})==87 and all(x['Status']=='PASS' for x in load(src/'controls.json')));check('Governance',reports['governance.json']=={'Load_Additivity_Approved': False, 'Availability_Policy_Approved': False, 'Utilization_Formula_Approved': False, 'Status_Threshold_Approved': False, 'Routing_Selection_Approved': False, 'Demand_Attribution_Approved': False});original=inventory(root);before={p:sha(p) for p in original|{src/'summary.json'}|{src/n for n in s['Report_SHA256']}};check('Production baseline',clean(db) and before[db]==DBPIN);check('New development path',not dev.exists());dev.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(db,dev);check('Copy fingerprint',sha(dev)==DBPIN)
        with closing(sqlite3.connect(dev)) as c:
            c.execute('PRAGMA foreign_keys=ON');check('Initial integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Initial foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);old=schema(c);tables=[x[1] for x in old if x[0]=='table'];business=[t for t in tables if not t.startswith('audit_')];check('Baseline schema',len(tables)==85 and len(business)==82 and sum(x[0]=='index' for x in old)==82 and sum(x[0]=='view' for x in old)==218 and not names.intersection(x[1] for x in old));check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in business)==922)
            base=[fingerprint(c,t) for t in tables];check('Business records',sum(x['Rows'] for x in base if x['Table'] in business)==2270230);check('Total records',sum(x['Rows'] for x in base)==2270350)
            precision=[]; total=0; maxima={}
            for p in load(src/'precision.json'):
                t,col,scale=p['Table'],p['Column'],p['Scale']; n=len(str(scale))-1; count=maximum=0
                for raw,sql in c.execute(f'SELECT {q(col)},{u(q(col),n)} FROM {q(t)}'):
                    if raw is None or not re.fullmatch(r'\d+(?:\.\d{1,'+str(n)+r'})?',str(raw)):raise ValueError('Invalid decimal '+t+'.'+col)
                    value=Decimal(str(raw))*scale
                    if value!=sql or value!=int(value):raise ValueError('Precision mismatch '+t+'.'+col)
                    count+=1;maximum=max(maximum,int(value));total+=int(value)
                actual=dict(Table=t,Column=col,Scale=scale,Values=count,MaximumScaled=maximum);precision.append(actual);maxima[t,col]=maximum;check('Precision '+t+'.'+col,actual==p)
            check('Precision coverage',len(precision)==7 and sum(p['Values'] for p in precision)==190405)
            check('Overflow bound',total*20000<2**63 and (maxima['RoutingOperation','StandardSetupHours']*100+maxima['RoutingOperation','StandardRunHoursPerUnit']*maxima['SupplyPlanRecommendation','RecommendedOrderQuantity'])*c.execute('SELECT COUNT(*) FROM RoutingOperation').fetchone()[0]+50<2**63);reports['precision.json']=precision
            c.execute('BEGIN IMMEDIATE')
            try:
                for d in defs:
                    n=d['View'];check('Definition type '+n,bool(re.fullmatch(r'vw_mfg_capacity_[a-z_]+',n)) and d['SQL'].startswith('CREATE VIEW '+n+' AS '));c.execute(d['SQL'])
                results=[]
                for p in specs:
                    n=p['View'];cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];data=cur.fetchall();rows=len(data);idx=[cols.index(k) for k in p['Grain']];keys=[tuple(r[i] for i in idx) for r in data];check('Unique nonnull grain '+n,len(set(keys))==rows and all(None not in k for k in keys));actual=dict(View=n,Grain=p['Grain'],Columns=cols,Rows=rows);results.append(actual);check('View specification '+n,actual==p)
                reports['view_validation.json']=results
                def one(sql):return c.execute(sql).fetchone()
                check('Detail coverage',one('SELECT COUNT(*) FROM vw_mfg_capacity_detail')==(55051,))
                check('Parent consistency',one('SELECT SUM(ParentMatch) FROM vw_mfg_capacity_parent_quality')==(55051,))
                check('Calendar reconciliation',one('SELECT COUNT(*) FROM vw_mfg_capacity_calendar_reconciliation WHERE CalendarRows=7 AND CalendarDays=7 AND CalendarHours_x100=Availability_x100')==(804,))
                check('Routing matches',one('SELECT COUNT(*) FROM vw_mfg_capacity_routing_reconciliation WHERE Difference_x100=0')==(54811,))
                check('Quality exceptions',dict(c.execute('SELECT * FROM vw_mfg_capacity_quality_summary'))=={'Routing differences':240,'Demand reference exceptions':4,'Calendar exceptions':0})
                check('Status reproduction',one('SELECT COUNT(*) FROM vw_mfg_capacity_status_detail WHERE CapacityStatus=CandidateStatus')==(55051,))
                check('Utilization diagnostics',one('SELECT SUM(RecordedUtilization_x10000=RowRatio_x10000),SUM(RecordedUtilization_x10000=WeeklyRatio_x10000) FROM vw_mfg_capacity_utilization_diagnostic')==(1623,184))
                check('Overload groups',one('SELECT COUNT(*) FROM vw_mfg_capacity_overloaded_weeks')==(67,))
                check('Governance view',dict(c.execute('SELECT * FROM vw_mfg_capacity_governance'))==reports['governance.json'])
                new=schema(c);check('Existing schema unchanged',[x for x in new if x[1] not in names]==old);check('View definitions exact',all(c.execute('SELECT sql FROM sqlite_master WHERE name=?',(d['View'],)).fetchone()[0]==d['SQL'] for d in defs));check('Total views',sum(x[0]=='view' for x in new)==242);after=[fingerprint(c,t) for t in tables];reports['table_validation.json']=[dict(Before=a,After=b,Unchanged=a==b) for a,b in zip(base,after)];check('All table contents unchanged',base==after);check('Integrity before commit',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys before commit',c.execute('PRAGMA foreign_key_check').fetchone() is None);c.commit();committed=True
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
        reports.update({'controls.json':controls,'preservation.json':preservation,'methodology.json':{'Cutoff':'2026-12-13','Limitations':['Development only','Snapshot-specific precision','Provisional load additivity and availability policy','No certified manufacturing metrics','Failed candidates retained; never promote without 53D approval']}})
        for n,obj in reports.items():(out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
        passed=committed and error is None and all(x['Status']=='PASS' for x in controls);summary=dict(Script='53C',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(x['Status']=='PASS' for x in controls),Controls_Failed=sum(x['Status']=='FAIL' for x in controls),Implementation_Passed=passed,Ready_For_Independent_Validation=passed,Development_Transaction_Committed=committed,Views_Implemented=24 if committed else 0,Production_Promoted=False,Business_KPIs_Certified=0,Public_Release_Approved=False,Production_Database_Write_Operations=0,Development_Database=str(dev),Development_SHA256=sha(dev) if dev.exists() else None,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.glob('*.json')});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
