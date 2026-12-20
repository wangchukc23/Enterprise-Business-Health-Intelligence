"""53D2: controlled corrective implementation on a new development copy."""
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


DESIGN_RUN='20261215_055229_056072'
DESIGN_MANIFEST={'controls.json': 'B4C76471D5D525A187020DBDA46E016DE7D1186A90339EB3328D6520FB94522C', 'historical_comparisons.json': 'C4A4D84BC2FB6056E60236BEC9E0106CE54D2D877426A7E3F0EEDA4276374FD7', 'preservation.json': '5D3BF7F8C4C07AF922C6AD798A61A583619DE312305616D6448D64A580B76303', 'corrected_definitions.json': 'DD79859D5C6230C756E7AF4CA118EC3C54FB1082573B3241729BCFAA3FFDD1F2', 'corrected_views.sql': 'D7B0B12F894FAEEF5F1C37A9B81DF16725F0C79C0C07282D6A4DCEBC2F92B7F2'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve()
    run=datetime.now().strftime('%Y%m%d_%H%M%S_%f');out=root/'Backups'/'Manufacturing_Capacity_Corrective_SQL_Implementation_Runs'/run;out.mkdir(parents=True)
    prod=root/'enterprise_business_health.db';old=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_'+RUN+'_dev.db');new=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_corrected_'+run+'_dev.db')
    a=root/'Backups'/'Manufacturing_Capacity_SQL_Implementation_Runs'/RUN;b=root/'Backups'/'Manufacturing_Capacity_Corrective_SQL_Design_Runs'/DESIGN_RUN
    controls=[]; comparisons=[]; tables=[]; preservation=[]; defs=[]; before={}; files=set();error=None;committed=False;newhash=None;created=False
    def check(n,ok):
        controls.append({'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    def inventory():return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower() in ('.db','.sqlite','.sqlite3') or p.name.endswith(('-wal','-shm','-journal')))}
    def clean():return not any(Path(str(p)+s).exists() for p in (prod,old,new) for s in ('-wal','-shm','-journal'))
    def schema(c):return {(t,n):(tbl,sql) for t,n,tbl,sql in c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master')}
    def integrity(c):return c.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not c.execute('PRAGMA foreign_key_check').fetchall()
    try:
        check('Implementation summary pin',sha(a/'summary.json')==PIN);s=load(a/'summary.json');d=load(b/'summary.json')
        check('Design manifest pinned to execution log',d['Report_SHA256']==DESIGN_MANIFEST)
        check('Design outcome',all(d.get(k)==v for k,v in {'Script':'53D1','Version':'1.0','Controls_Assessed':390,'Controls_Failed':0,'Corrective_Design_Passed':True,'Ready_For_Corrective_Implementation':True,'Historical_Views_Compared':242,'Production_Promoted':False,'Business_KPIs_Certified':0,'Public_Release_Approved':False,'Execution_Error':None}.items()))
        evidence={a/'summary.json',b/'summary.json'}
        for folder,manifest in [(a,s['Report_SHA256']),(b,DESIGN_MANIFEST)]:
            for n,h in manifest.items():
                check('Evidence '+folder.name+'/'+n,Path(n).name==n and sha(folder/n)==h);evidence.add(folder/n)
        dc=load(b/'controls.json');check('390 design controls passed',len(dc)==390 and all(x['Status']=='PASS' for x in dc))
        hc=load(b/'historical_comparisons.json');expected={x['View']:x for x in hc};check('Design comparison coverage',len(hc)==len(expected)==242 and all(x['Passed'] for x in hc) and sum(x['Cells'] for x in hc if x['Supplementary'])==1785767)
        check('Design preservation',all(x['Unchanged'] and x['Before']==x['After'] for x in load(b/'preservation.json')))
        defs=load(b/'corrected_definitions.json');original=load(a/'implemented_definitions.json');check('Corrected definitions independently regenerated',defs==correct(original) and len(defs)==24 and len({x['View'] for x in defs})==24)
        check('SQL artifact agrees', (b/'corrected_views.sql').read_text(encoding='utf-8')==';\n\n'.join(x['SQL'] for x in defs)+';\n')
        gov=load(a/'governance.json');check('Governance unchanged',len(gov)==6 and all(x is False for x in gov.values()))
        check('Operational journals absent',clean());files=inventory();before={p:sha(p) for p in files|evidence};check('Production fingerprint',before[prod]==PROD);check('Original development fingerprint',before[old]==DEV)
        fixtures(defs,check)
        check('New path unused',not new.exists());shutil.copyfile(old,new);created=True;check('Copy fingerprint',sha(new)==DEV)
        with closing(ro(old)) as ref,closing(sqlite3.connect(new)) as c:
            ref.execute('PRAGMA query_only=ON');ref.execute('BEGIN');c.execute('PRAGMA foreign_keys=ON');c.execute('BEGIN IMMEDIATE')
            check('Original integrity',integrity(ref));sa=schema(ref);check('Baseline schema counts',sum(t=='table' for t,n in sa)==85 and sum(t=='view' for t,n in sa)==242 and sum(t=='index' for t,n in sa)==82)
            install(c,defs,True);sb=schema(c);changed={('view',x['View']) for x in defs};check('Schema inventory unchanged',set(sa)==set(sb));check('Only authorized SQL changed',all(sa[k]==sb[k] for k in sa if k not in changed));check('Corrected SQL exact',all(sb['view',x['View']][1]==x['SQL'] for x in defs))
            from itertools import zip_longest
            sentinel=object()
            for t,n in sorted(sa):
                if t!='table':continue
                count=0;ok=True
                for x,y in zip_longest(ref.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),c.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),fillvalue=sentinel):
                    if x is sentinel or y is sentinel or repr(x)!=repr(y):ok=False;break
                    count+=1
                tables.append({'Table':n,'Rows':count,'Passed':ok});check('Exact table '+n,ok)
            check('Source coverage',len(tables)==85 and sum(x['Rows'] for x in tables)==2270350)
            for t,n in sorted(sa):
                if t!='view':continue
                x=ref.execute('SELECT * FROM '+q(n));y=c.execute('SELECT * FROM '+q(n));cols=[z[0] for z in x.description];xx=Counter(map(repr,x));yy=Counter(map(repr,y));r={'View':n,'Rows':sum(xx.values()),'Cells':sum(xx.values())*len(cols),'Supplementary':(t,n) in changed,'Passed':xx==yy and cols==[z[0] for z in y.description]};comparisons.append(r);check('Exact historical '+n,r['Passed'] and r==expected[n])
            check('View coverage',len(comparisons)==242 and sum(x['Supplementary'] for x in comparisons)==24 and sum(x['Cells'] for x in comparisons if x['Supplementary'])==1785767)
            check('Corrective integrity and foreign keys',integrity(c));check('Original files unchanged before commit',all(sha(p)==h for p,h in before.items()));c.commit();committed=True
        with closing(ro(new)) as c:
            check('Committed integrity and foreign keys',integrity(c));check('Committed schema exact',schema(c)==sb)
        check('Operational journals absent after commit',clean());newhash=sha(new)
    except Exception:
        error=traceback.format_exc();print(error)
    finally:
        for p,h in sorted(before.items()):
            try:after=sha(p) if p.exists() else None
            except OSError:after=None
            preservation.append({'File':str(p),'Before':h,'After':after,'Unchanged':h==after});controls.append({'Control':'Preserve '+str(p),'Status':'PASS' if h==after else 'FAIL'})
        if before:
            controls.append({'Control':'Inventory preserved','Status':'PASS' if inventory()==files|({new} if created else set()) else 'FAIL'})
            controls.append({'Control':'Operational journals absent at exit','Status':'PASS' if clean() else 'FAIL'})
        reports={'controls':controls,'historical_comparisons':comparisons,'table_validation':tables,'preservation':preservation,'implemented_definitions':defs,'governance':load(a/'governance.json') if defs else {}};manifest={}
        for n,data in reports.items():
            p=out/(n+'.json');p.write_text(json.dumps(data,indent=2),encoding='utf-8');manifest[p.name]=sha(p)
        passed=error is None and committed and newhash is not None and len(comparisons)==242 and len(tables)==85 and all(x['Status']=='PASS' for x in controls)
        summary={'Script':'53D2','Version':'1.0','Controls_Assessed':len(controls),'Controls_Passed':sum(x['Status']=='PASS' for x in controls),'Controls_Failed':sum(x['Status']=='FAIL' for x in controls),'Corrective_Implementation_Passed':passed,'Ready_For_Independent_Revalidation':passed,'Development_Transaction_Committed':committed,'Development_Database':str(new),'Development_SHA256':newhash,'Historical_Views_Compared':len(comparisons),'Source_Tables_Compared':len(tables),'Production_Promoted':False,'Production_Database_Write_Operations':0,'Business_KPIs_Certified':0,'Public_Release_Approved':False,'Execution_Error':error,'Archive':str(out),'Report_SHA256':manifest};p=out/'summary.json';p.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(p))
    return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
