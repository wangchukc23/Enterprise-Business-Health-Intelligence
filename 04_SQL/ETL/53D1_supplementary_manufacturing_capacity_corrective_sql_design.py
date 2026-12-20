"""53D1: isolated corrective design; no operational database writes."""
import argparse, json, sqlite3, hashlib, re, shutil, traceback
from pathlib import Path
from datetime import datetime
from collections import Counter
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
RUN='20261215_051948_083135'; VALID='20261215_053712_008206'
PROD='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'; DEV='7C6F0E80990FCA81AE6E86302AD65254E5982440241DE13B1E9B72E1EEF1A33F'
PIN='D9402A3948CE32B52F9CE4AB81BF36B9D11C4C8E775E2F4533F390EB09056BAD'
MANIFEST=dict(zip(['controls.json','table_validation.json','view_validation.json','regression.json','precision.json','preservation.json'],['4D5626F9C5F69E39AE390980FD1FC2571F79BFFE2037976EE1C2F3C8D59D1784','6F60D59E063DE81FCC6D97D8616A3619D475956B3EEA2738C44DE1E15EAE1D3D','9CAAB7B19A0CBA0DC307B8E966A2F07F2D3CB41DE8E34787F4ABC28F8CA398E0','14DD1E87775EDBE37178FAAC2F87B4F9B2F0CFF77BBF63298B45C8FF3F1C9394','B27C6618732FBCBACFEB2847B95240E977EB60F318BE25B5215BBAD2074D7D48','D7152BBDD292936100BD3A5484F2FBA9E43FA8983A170F54E9B787B7AFFDD798']))
P='vw_mfg_capacity_'; LIMIT=10**12
# Conservative domain: scaled values <= 10^12; larger values flagged, not saturated.
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def old_u(x,n):return f"CAST((CASE WHEN instr({x},'.')=0 THEN {x} ELSE substr({x},1,instr({x},'.')-1) END)||substr((CASE WHEN instr({x},'.')=0 THEN '' ELSE substr({x},instr({x},'.')+1) END)||'{ '0'*n}',1,{n}) AS INTEGER)"
def safe_u(x,n):
    # CAST saturation cannot pass conservative upper bound; grammar checked before conversion.
    v=old_u(x,n); t=f'CAST({x} AS TEXT)'; dot=f'instr({t},\'.\')'
    return f"(CASE WHEN {x} IS NOT NULL AND length({t})>0 AND {t} NOT GLOB '*[^0-9.]*' AND substr({t},1,1)<>'.' AND ({dot}=0 OR (length({t})-{dot} BETWEEN 1 AND {n} AND substr({t},{dot}+1) NOT GLOB '*.*')) AND {v} BETWEEN 0 AND {LIMIT} THEN {v} END)"
def complete_sum(x):return f'CASE WHEN COUNT({x})=COUNT(*) THEN SUM({x}) END'
def ratio(l,a):return f'CASE WHEN {a}>0 AND {l} BETWEEN 0 AND 461168601842738 AND {a}<=461168601842738 AND {l}<= (9223372036854775807-{a})/20000 THEN ({l}*20000+{a})/(2*{a}) END'
def correct(defs):
    out=[]
    for d in defs:
        s=d['SQL']; n=d['View'][len(P):]
        for x,k in [('PlannedLoadHours',2),('AvailableHours',2),('UtilizationPct',4),('c.AvailableHours',2),('o.StandardSetupHours',2),('o.StandardRunHoursPerUnit',2),('p.RecommendedOrderQuantity',2)]:s=s.replace(old_u(x,k),safe_u(x,k))
        if n=='weekly':s=s.replace('SUM(PlannedLoadHours_x100)',complete_sum('PlannedLoadHours_x100')).replace('WHEN MIN(AvailableHours_x100)', 'WHEN COUNT(AvailableHours_x100)=COUNT(*) AND MIN(AvailableHours_x100)')
        if n=='weekly_diagnostic':s=s.replace("CASE WHEN Load_x100>Availability_x100", "CASE WHEN Load_x100 IS NULL OR Availability_x100 IS NULL THEN 'Unknown Capacity' WHEN Availability_x100=0 THEN CASE WHEN Load_x100>0 THEN 'Over Capacity' ELSE 'No Capacity' END WHEN Load_x100>Availability_x100").replace('Load_x100*10>=Availability_x100*9','Load_x100>=Availability_x100-Availability_x100/10')
        if n=='status_detail':s=s.replace('CASE WHEN RecordedUtilization_x10000>','CASE WHEN RecordedUtilization_x10000 IS NULL THEN \'Unknown Capacity\' WHEN RecordedUtilization_x10000>')
        if n=='utilization_diagnostic':
            for l,a in [('d.PlannedLoadHours_x100','d.AvailableHours_x100'),('w.Load_x100','w.Availability_x100')]:s=s.replace(f'({l}*20000+{a})/(2*{a})',ratio(l,a))
        if n in ('workcenter_summary','enterprise_weekly','period_summary','center_period_summary','recommendation_summary','item_weekly_load','availability_repetition'):
            for x in ('Load_x100','Availability_x100','Shortfall_x100','Shortfall_x100>0','PlannedLoadHours_x100','AvailableHours_x100'):s=s.replace('SUM('+x+')',complete_sum(x))
        if n=='calendar_reconciliation':
            x=safe_u('c.AvailableHours',2); s=s.replace('SUM('+x+')',f'CASE WHEN COUNT({x})=COUNT(c.WorkCenterCalendarID) AND COUNT(c.WorkCenterCalendarID)=7 AND COUNT(DISTINCT c.CalendarDate)=7 THEN SUM({x}) END')
        if n=='routing_reconciliation':
            x=safe_u('o.StandardSetupHours',2)+'*100+'+safe_u('o.StandardRunHoursPerUnit',2)+'*'+safe_u('p.RecommendedOrderQuantity',2)
            s=s.replace('SUM('+x+')',f'CASE WHEN COUNT(o.RoutingOperationID)>0 AND COUNT(CASE WHEN typeof({x})=\'integer\' AND ({x})<=9223372036854775757 THEN 1 END)=COUNT(o.RoutingOperationID) THEN SUM(CASE WHEN typeof({x})=\'integer\' THEN ({x}) END) END')
            s=s.replace('(Raw_x10000+50)/100','(Raw_x10000/100+CASE WHEN Raw_x10000%100>=50 THEN 1 ELSE 0 END)')
        out.append({**d,'SQL':s})
    return out

def install(c,defs,drop=False):
    if drop:
        for d in reversed(defs):c.execute('DROP VIEW '+q(d['View']))
    for d in defs:c.execute(d['SQL'])
def fixtures(defs,check):
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript('''CREATE TABLE RoughCutCapacityPlan(RoughCutCapacityPlanID TEXT,WorkCenterID TEXT,BucketWeekStartDate TEXT,BucketWeekEndDate TEXT,ItemID TEXT,SupplyPlanRecommendationID TEXT,PlannedLoadHours TEXT,AvailableHours TEXT,UtilizationPct TEXT,CapacityStatus TEXT); CREATE TABLE WorkCenterCalendar(WorkCenterCalendarID TEXT,WorkCenterID TEXT,CalendarDate TEXT,AvailableHours TEXT); CREATE TABLE Routing(RoutingID TEXT,ParentItemID TEXT,Status TEXT,EffectiveStartDate TEXT,EffectiveEndDate TEXT); CREATE TABLE RoutingOperation(RoutingOperationID TEXT,RoutingID TEXT,WorkCenterID TEXT,StandardSetupHours TEXT,StandardRunHoursPerUnit TEXT); CREATE TABLE SupplyPlanRecommendation(SupplyPlanRecommendationID TEXT,RecommendedOrderQuantity TEXT,WarehouseID TEXT); CREATE TABLE DemandForecast(DemandForecastID TEXT,ItemID TEXT,WarehouseID TEXT,ForecastWeekStartDate TEXT,ForecastWeekEndDate TEXT,IsCurrent INTEGER);''')
        install(c,defs)
        def row(i,a,l='10',u='0.5',center=None):c.execute('INSERT INTO RoughCutCapacityPlan VALUES(?,?,?,?,?,?,?,?,?,?)',(i,center or i,'2026-12-14','2026-12-20','i','p',l,a,u,'Within Capacity'))
        row('missing',None);row('conflict1','20',center='conflict');row('conflict2','30',center='conflict');row('mixed1',None,center='mixed');row('mixed2','20',center='mixed');row('normal','20');row('zero','0');row('zerozero','0','0');row('negative','20','-1.25');row('overflow','20','92233720368547758.08');row('malformed','20','1x');row('fraction','20','1.234');row('badutil','20',u='x');row('tight','20','18');row('over','20','21')
        r={x[0]:x[1:] for x in c.execute('SELECT WorkCenterID,Availability_x100,CandidateStatus FROM '+P+'weekly_diagnostic')}
        for k in ('missing','conflict','mixed'):check('Fixture '+k,r[k]==(None,'Unknown Capacity'))
        for k in ('negative','overflow','malformed','fraction'):check('Fixture '+k,c.execute('SELECT PlannedLoadHours_x100 FROM '+P+'detail WHERE RoughCutCapacityPlanID=?',(k,)).fetchone()==(None,) and r[k][1]=='Unknown Capacity')
        for k,v in [('normal','Within Capacity'),('zero','Over Capacity'),('zerozero','No Capacity'),('tight','Tight'),('over','Over Capacity')]:check('Fixture '+k,r[k][1]==v)
        check('Fixture zero ratio',c.execute('SELECT RowRatio_x10000 FROM '+P+"utilization_diagnostic WHERE RoughCutCapacityPlanID='zero'").fetchone()==(None,))
        check('Fixture invalid utilization',c.execute('SELECT CandidateStatus FROM '+P+"status_detail WHERE RoughCutCapacityPlanID='badutil'").fetchone()==('Unknown Capacity',))
        check('Fixture incomplete calendar',c.execute('SELECT CalendarHours_x100 FROM '+P+"calendar_reconciliation WHERE WorkCenterID='normal'").fetchone()==(None,))
        check('Fixture enterprise incomplete',c.execute('SELECT Availability_x100,Load_x100,Shortfall_x100 FROM '+P+'enterprise_weekly').fetchone()==(None,None,None))
        check('Fixture period incomplete',c.execute('SELECT Availability_x100,OverloadedWeeks FROM '+P+'period_summary').fetchone()==(None,None))
        c.execute("INSERT INTO SupplyPlanRecommendation VALUES('p','1','w')");c.executemany('INSERT INTO Routing VALUES(?,?,?,?,?)',[(x,'i','Active','2026-01-01',None) for x in ('r1','r2')]);check('Fixture overlapping routing',c.execute('SELECT Routes,Difference_x100 FROM '+P+"routing_reconciliation WHERE RoughCutCapacityPlanID='normal'").fetchone()==(2,None))
        c.execute("DELETE FROM Routing WHERE RoutingID='r2'");c.execute("INSERT INTO RoutingOperation VALUES('o','r1','normal','0','10000000000')");c.execute("UPDATE SupplyPlanRecommendation SET RecommendedOrderQuantity='10000000000'");check('Fixture routing product overflow',c.execute('SELECT Difference_x100 FROM '+P+"routing_reconciliation WHERE RoughCutCapacityPlanID='normal'").fetchone()==(None,))
        c.executemany('INSERT INTO DemandForecast VALUES(?,?,?,?,?,?)',[(x,'i','w','2026-12-14','2026-12-20',1) for x in ('f1','f2')]);check('Fixture multiple forecasts',c.execute('SELECT ForecastMatches FROM '+P+"demand_exceptions WHERE RoughCutCapacityPlanID='normal'").fetchone()==(2,))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve();out=root/'Backups'/'Manufacturing_Capacity_Corrective_SQL_Design_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[]; comparisons=[]; preservation=[]; defs=[]; before={}; error=None; files=set();copy=out/'isolated_corrective_design.sqlite'
    def check(n,ok,mandatory=True):
        controls.append({'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if mandatory and not ok:raise RuntimeError(n)
    def inventory():return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower() in ('.db','.sqlite','.sqlite3') or p.name.endswith(('-wal','-shm','-journal')))}
    prod=root/'enterprise_business_health.db';dev=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_'+RUN+'_dev.db');a=root/'Backups'/'Manufacturing_Capacity_SQL_Implementation_Runs'/RUN;b=root/'Backups'/'Manufacturing_Capacity_Independent_Validation_Runs'/VALID
    def clean():return not any(Path(str(p)+s).exists() for p in (prod,dev) for s in ('-wal','-shm','-journal'))
    try:
        check('Implementation summary pin',sha(a/'summary.json')==PIN);s=load(a/'summary.json');v=load(b/'summary.json');check('Validation manifest pinned to supplied log',v['Report_SHA256']==MANIFEST);check('Validation outcome',all(v.get(k)==x for k,x in {'Script':'53D','Version':'1.1','Controls_Assessed':485,'Controls_Passed':481,'Controls_Failed':4,'Views_Validated':24,'Cells_Compared':1785767,'Regression_Views':218,'Execution_Error':None,'Ready_For_Production_Promotion':False}.items()))
        evidence={a/'summary.json',b/'summary.json'}
        for folder,manifest in [(a,s['Report_SHA256']),(b,MANIFEST)]:
            for n,h in manifest.items():check('Evidence '+folder.name+'/'+n,Path(n).name==n and sha(folder/n)==h);evidence.add(folder/n)
        check('Exactly four expected failures',{x['Control'] for x in load(b/'controls.json') if x['Status']=='FAIL'}=={'Fixture missing','Fixture conflict','Fixture mixed','Fixture overflow rejected'})
        check('Operational journals absent',clean());files=inventory();before={p:sha(p) for p in files|evidence};check('Production fingerprint',before[prod]==PROD);check('Development fingerprint',before[dev]==DEV)
        original=load(a/'implemented_definitions.json');defs=correct(original);check('24 definitions',len(defs)==24 and len({x['View'] for x in defs})==24);gov=load(a/'governance.json');check('Governance unchanged',len(gov)==6 and all(x is False for x in gov.values()))
        fixtures(defs,lambda n,ok:check(n,ok,False));shutil.copyfile(dev,copy);check('Isolated copy authenticated',sha(copy)==DEV)
        with closing(ro(dev)) as old,closing(sqlite3.connect(copy)) as c:
            c.execute('BEGIN IMMEDIATE');install(c,defs,True)
            schema=lambda db:{(t,n):sql for t,n,sql in db.execute('SELECT type,name,sql FROM sqlite_master')};sa,sb=schema(old),schema(c);changed={('view',x['View']) for x in defs};check('Schema inventory unchanged',set(sa)==set(sb));check('Only authorized definitions changed',all(sa[k]==sb[k] for k in sa if k not in changed));check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall())
            for t,n in sorted(sa):
                if t!='view':continue
                x=old.execute('SELECT * FROM '+q(n));y=c.execute('SELECT * FROM '+q(n));cols=[z[0] for z in x.description];xx=Counter(map(repr,x));yy=Counter(map(repr,y));ok=xx==yy and cols==[z[0] for z in y.description];comparisons.append({'View':n,'Rows':sum(xx.values()),'Cells':sum(xx.values())*len(cols),'Supplementary':(t,n) in changed,'Passed':ok});check('Historical exact '+n,ok,False)
            c.rollback()
        check('Isolated rollback fingerprint',sha(copy)==DEV);check('Coverage',len(comparisons)==242 and sum(x['Cells'] for x in comparisons if x['Supplementary'])==1785767)
    except Exception:error=traceback.format_exc();print(error)
    finally:
        for p,h in before.items():
            after=sha(p) if p.exists() else None;preservation.append({'File':str(p),'Before':h,'After':after,'Unchanged':h==after});check('Preserve '+str(p),h==after,False)
        if before:check('Inventory preserved',inventory()==files|({copy} if copy.exists() else set()),False);check('Operational journals absent at exit',clean(),False)
        reports={'controls':controls,'historical_comparisons':comparisons,'preservation':preservation,'corrected_definitions':defs};manifest={}
        for n,data in reports.items():p=out/(n+'.json');p.write_text(json.dumps(data,indent=2),encoding='utf-8');manifest[p.name]=sha(p)
        p=out/'corrected_views.sql';p.write_text(';\n\n'.join(x['SQL'] for x in defs)+';\n',encoding='utf-8');manifest[p.name]=sha(p)
        passed=error is None and len(comparisons)==242 and all(x['Status']=='PASS' for x in controls);summary={'Script':'53D1','Version':'1.0','Controls_Assessed':len(controls),'Controls_Failed':sum(x['Status']=='FAIL' for x in controls),'Corrective_Design_Passed':passed,'Ready_For_Corrective_Implementation':passed,'Historical_Views_Compared':len(comparisons),'Production_Promoted':False,'Business_KPIs_Certified':0,'Public_Release_Approved':False,'Execution_Error':error,'Archive':str(out),'Report_SHA256':manifest};(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
