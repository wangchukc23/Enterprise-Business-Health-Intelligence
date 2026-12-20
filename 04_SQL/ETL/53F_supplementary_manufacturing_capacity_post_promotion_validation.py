"""53F: read-only post-promotion validation and in-memory SQL fixtures."""
import argparse, sqlite3, json, hashlib, re, traceback
from pathlib import Path
from datetime import datetime,timedelta,date
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict, Counter
from itertools import zip_longest
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
RUN='20261215_051948_083135'
PROD='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
DEV='7C6F0E80990FCA81AE6E86302AD65254E5982440241DE13B1E9B72E1EEF1A33F'
PIN='D9402A3948CE32B52F9CE4AB81BF36B9D11C4C8E775E2F4533F390EB09056BAD'
P='vw_mfg_capacity_'
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s): return '"'+s.replace('"','""')+'"'
def ro(p):
    c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True); c.execute('PRAGMA query_only=ON'); c.execute('BEGIN'); return c
def units(v,s=100):
    d=Decimal(str(v))*s
    if not d.is_finite() or d!=d.to_integral_value() or abs(d)>2**63-1: raise ValueError(v)
    return int(d)
def rnd(v): return int(v.quantize(Decimal(1),rounding=ROUND_HALF_UP))
def group(rows,key):
    out=defaultdict(list)
    for r in rows: out[key(r)].append(r)
    return out
def reconstruct(c):
    def read(t):
        cur=c.execute('SELECT * FROM '+q(t)); names=[x[0] for x in cur.description]; return [dict(zip(names,r)) for r in cur]
    rec={r['SupplyPlanRecommendationID']:r for r in read('SupplyPlanRecommendation')}; items={r['ItemID'] for r in read('Item')}; centers={r['WorkCenterID'] for r in read('WorkCenter')}
    routes=group(read('Routing'),lambda r:r['ParentItemID']); ops=group(read('RoutingOperation'),lambda r:(r['RoutingID'],r['WorkCenterID']))
    cal=group(read('WorkCenterCalendar'),lambda r:(r['WorkCenterID'],r['CalendarDate']))
    forecasts=Counter((r['ItemID'],r['WarehouseID'],r['ForecastWeekStartDate'],r['ForecastWeekEndDate']) for r in read('DemandForecast') if str(r['IsCurrent'])=='1')
    v={}; d=v['detail']=[(r['RoughCutCapacityPlanID'],r['WorkCenterID'],r['BucketWeekStartDate'],r['BucketWeekEndDate'],r['ItemID'],r['SupplyPlanRecommendationID'],units(r['PlannedLoadHours']),units(r['AvailableHours']),units(r['UtilizationPct'],10000),r['CapacityStatus'],int(r['BucketWeekStartDate']>'2026-12-13')) for r in read('RoughCutCapacityPlan')]
    g=group(d,lambda r:r[1:4]); w=v['weekly']=[(*k,len(a),sum(r[6] for r in a),a[0][7] if len({r[7] for r in a})==1 else None,max(r[10] for r in a)) for k,a in g.items()]; wm={r[:3]:r for r in w}
    status=lambda l,a:'Over Capacity' if l>a else 'Tight' if l*10>=a*9 else 'Within Capacity'
    wd=v['weekly_diagnostic']=[(*r,r[5]-r[4],max(r[4]-r[5],0),status(r[4],r[5])) for r in w]; v['overloaded_weeks']=[r for r in wd if r[8]>0]
    v['calendar_reconciliation']=[]
    for r in w:
        days=[(date.fromisoformat(r[1])+timedelta(days=i)).isoformat() for i in range((date.fromisoformat(r[2])-date.fromisoformat(r[1])).days+1)]; a=[x for day in days for x in cal.get((r[0],day),[])]; v['calendar_reconciliation'].append((*r[:3],r[5],len(a),len({x['CalendarDate'] for x in a}),sum(units(x['AvailableHours']) for x in a) if a else None))
    sums=lambda a,i:sum(r[i] for r in a)
    v['workcenter_summary']=[(k,len(a),sums(a,4),sums(a,5),sums(a,8),sum(r[8]>0 for r in a)) for k,a in group(wd,lambda r:r[0]).items()]
    v['enterprise_weekly']=[(*k,len(a),sums(a,4),sums(a,5),sums(a,8)) for k,a in group(wd,lambda r:r[1:3]).items()]
    v['period_summary']=[(k,len(a),sums(a,3),sums(a,4),sums(a,5),sums(a,8),sum(r[8]>0 for r in a)) for k,a in group(wd,lambda r:r[6]).items()]
    v['center_period_summary']=[(*k,sums(a,4),sums(a,5),sums(a,8),len(a)) for k,a in group(wd,lambda r:(r[0],r[6])).items()]
    v['availability_repetition']=[(*k,len(a),sums(a,7),min(r[7] for r in a),max(r[7] for r in a)) for k,a in g.items()]
    v['status_detail']=[(r[0],r[9],r[8],status(r[8],10000)) for r in d]; v['status_summary']=[(*k,n) for k,n in Counter(r[1:2]+r[3:4] for r in v['status_detail']).items()]
    v['parent_quality']=[]; v['utilization_diagnostic']=[]; v['routing_reconciliation']=[]; v['demand_reference']=[]
    for r in d:
        rid,center,start,end,item,pid,l,a,u,_,future=r; p=rec.get(pid); ww=wm[r[1:4]]
        v['parent_quality'].append((rid,int(bool(p and p['ItemID']==item and p['BucketWeekStartDate']==start and p['BucketWeekEndDate']==end and item in items and center in centers))))
        ratio=lambda x,y:rnd(Decimal(x)*10000/y) if y else None
        v['utilization_diagnostic'].append((rid,u,ratio(l,a),ratio(ww[4],ww[5])))
        rr=[x for x in routes.get(item,[]) if x['Status']=='Active' and x['EffectiveStartDate']<=start and (not x['EffectiveEndDate'] or x['EffectiveEndDate']>=end)]
        oo=ops.get((rr[0]['RoutingID'],center),[]) if len(rr)==1 else []
        raw=sum(units(x['StandardSetupHours'])*100+units(x['StandardRunHoursPerUnit'])*units(p['RecommendedOrderQuantity']) for x in oo) if oo and p else None
        candidate=rnd(Decimal(raw)/100) if raw is not None else None
        v['routing_reconciliation'].append((rid,len(rr),len(oo),l,raw,candidate,candidate-l if candidate is not None else None))
        v['demand_reference'].append((rid,forecasts[(item,p['WarehouseID'],start,end)] if p else 0))
    v['routing_exceptions']=[r for r in v['routing_reconciliation'] if r[-1]!=0]; v['routing_summary']=list(Counter('MATCH' if r[-1]==0 else 'UNRESOLVED' if r[-1] is None else 'DIFFERENCE' for r in v['routing_reconciliation']).items())
    v['demand_exceptions']=[r for r in v['demand_reference'] if r[1]!=1]; v['demand_summary']=list(Counter(r[1] for r in v['demand_reference']).items())
    v['recommendation_summary']=[(k,len(a),len({r[1] for r in a}),sums(a,6)) for k,a in group(d,lambda r:r[5]).items()]
    v['item_weekly_load']=[(*k,sums(a,6),len(a)) for k,a in group(d,lambda r:(r[4],r[2],r[3])).items()]
    v['quality_summary']=[('Routing differences',len(v['routing_exceptions'])),('Demand reference exceptions',len(v['demand_exceptions'])),('Calendar exceptions',sum(r[4]!=7 or r[5]!=7 or r[6]!=r[3] for r in v['calendar_reconciliation']))]
    v['governance']=[(k,0) for k in ['Load_Additivity_Approved','Availability_Policy_Approved','Utilization_Formula_Approved','Status_Threshold_Approved','Routing_Selection_Approved','Demand_Attribution_Approved']]; return v

def fixtures(defs,check):
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript('''CREATE TABLE RoughCutCapacityPlan(RoughCutCapacityPlanID TEXT,WorkCenterID TEXT,BucketWeekStartDate TEXT,BucketWeekEndDate TEXT,ItemID TEXT,SupplyPlanRecommendationID TEXT,PlannedLoadHours TEXT,AvailableHours TEXT,UtilizationPct TEXT,CapacityStatus TEXT); CREATE TABLE WorkCenterCalendar(WorkCenterCalendarID TEXT,WorkCenterID TEXT,CalendarDate TEXT,AvailableHours TEXT); CREATE TABLE Routing(RoutingID TEXT,ParentItemID TEXT,Status TEXT,EffectiveStartDate TEXT,EffectiveEndDate TEXT); CREATE TABLE RoutingOperation(RoutingOperationID TEXT,RoutingID TEXT,WorkCenterID TEXT,StandardSetupHours TEXT,StandardRunHoursPerUnit TEXT); CREATE TABLE SupplyPlanRecommendation(SupplyPlanRecommendationID TEXT,RecommendedOrderQuantity TEXT,WarehouseID TEXT); CREATE TABLE DemandForecast(DemandForecastID TEXT,ItemID TEXT,WarehouseID TEXT,ForecastWeekStartDate TEXT,ForecastWeekEndDate TEXT,IsCurrent INTEGER);''')
        
        for definition in defs: c.execute(definition['SQL'])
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


def extra_fixtures(defs,check):
    # Independently chosen boundary cases, using actual committed SQL definitions.
    with closing(sqlite3.connect(':memory:')) as c:
        c.execute('CREATE TABLE RoughCutCapacityPlan(RoughCutCapacityPlanID TEXT,WorkCenterID TEXT,BucketWeekStartDate TEXT,BucketWeekEndDate TEXT,ItemID TEXT,SupplyPlanRecommendationID TEXT,PlannedLoadHours TEXT,AvailableHours TEXT,UtilizationPct TEXT,CapacityStatus TEXT)')
        for x in defs: c.execute(x['SQL'])
        for i,l,a in [('below','17.99','20'),('at','18','20'),('equal','20','20'),('above','20.01','20'),('limit','10000000000','10000000000'),('beyond','10000000000.01','20')]:
            c.execute('INSERT INTO RoughCutCapacityPlan VALUES(?,?,?,?,?,?,?,?,?,?)',(i,i,'2026-12-14','2026-12-20','i','p',l,a,'0.5','Within Capacity'))
        for i,status in [('below','Within Capacity'),('at','Tight'),('equal','Tight'),('above','Over Capacity'),('limit','Tight'),('beyond','Unknown Capacity')]:
            check('Independent boundary '+i,c.execute('SELECT CandidateStatus FROM '+P+'weekly_diagnostic WHERE WorkCenterID=?',(i,)).fetchone()==(status,))

def operational_journals(*databases):
    found = [Path(str(db)+suffix) for db in databases for suffix in ('-wal','-shm','-journal') if Path(str(db)+suffix).exists()]
    for path in found: print('BLOCKING operational journal:',path,flush=True)
    return found

CORRECTED_RUN='20261215_060936_531749'
CORRECTED_SHA='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
CORRECTED_PIN='7A6F217F01AA636A99D802FE24C21797242160CAB232AC9E20582AFAE7BF4A8E'
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,default=ROOT); args=ap.parse_args(); root=args.root; archive=root/'Backups'/'Manufacturing_Capacity_SQL_Implementation_Runs'/RUN; out=root/'Backups'/'Manufacturing_Capacity_Post_Promotion_Validation_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    controls=[]; tables=[]; views=[]; regression=[]; precision=[]; preservation=[]; before={}; error=None; historical=[]; synthetic=[]
    def check(n,ok,mandatory=True):
        controls.append({'ID':f'C{len(controls)+1:04}','Control':n,'Status':'PASS' if ok else 'FAIL'}); print(controls[-1]['Status'],n,flush=True)
        if mandatory and not ok: raise RuntimeError(n)
    def inventory(): return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower() in ('.db','.sqlite','.sqlite3') or p.name.endswith(('-wal','-shm','-journal')))}
    try:
        sp=archive/'summary.json'; check('Pinned implementation summary',sha(sp)==PIN); s=load(sp); check('Implementation accepted',s['Implementation_Passed'] and s['Ready_For_Independent_Validation'] and s['Development_Transaction_Committed'] and not s['Production_Promoted'] and s['Controls_Failed']==0)
        check('Eight evidence reports',len(s['Report_SHA256'])==8)
        for n,h in s['Report_SHA256'].items(): check('Evidence '+n,sha(archive/n)==h)
        defs=load(archive/'implemented_definitions.json'); specs=load(archive/'view_validation.json'); gov=load(archive/'governance.json'); check('Governance',len(gov)==6 and all(x is False for x in gov.values())); check('Definitions',len(defs)==len(specs)==24 and len({x['View'] for x in defs})==24)
        corrected_archive=root/'Backups'/'Manufacturing_Capacity_Corrective_SQL_Implementation_Runs'/CORRECTED_RUN
        cp=corrected_archive/'summary.json'; check('Corrective implementation summary pin',sha(cp)==CORRECTED_PIN); cs=load(cp)
        check('Corrective implementation accepted',cs['Corrective_Implementation_Passed'] and cs['Ready_For_Independent_Revalidation'] and cs['Development_Transaction_Committed'] and cs['Controls_Failed']==0 and cs['Controls_Assessed']==484 and not cs['Production_Promoted'])
        check('Six corrective reports',set(cs['Report_SHA256'])=={'controls.json','historical_comparisons.json','table_validation.json','preservation.json','implemented_definitions.json','governance.json'})
        for n,h in cs['Report_SHA256'].items(): check('Corrective evidence '+n,sha(corrected_archive/n)==h)
        corrected=load(corrected_archive/'implemented_definitions.json'); check('Corrected definition inventory',len(corrected)==24 and {x['View'] for x in corrected}=={x['View'] for x in defs}); check('Corrected definition pin',sha(corrected_archive/'implemented_definitions.json')=='DD79859D5C6230C756E7AF4CA118EC3C54FB1082573B3241729BCFAA3FFDD1F2'); check('Corrected governance',load(corrected_archive/'governance.json')==gov)
        evidence=set()
        def authenticate(folder,pin,count,manifest):
            path=folder/'summary.json'; check('Pinned '+str(path),sha(path)==pin); summary=load(path)
            check('Manifest '+str(folder),set(summary['Report_SHA256'])==set(manifest))
            evidence.add(path)
            for n,h in summary['Report_SHA256'].items():
                check('Authenticated '+str(folder/n),sha(folder/n)==h); evidence.add(folder/n)
            rows=load(folder/'controls.json')
            check('Historical controls '+str(folder),len(rows)==count==summary['Controls_Assessed']==summary['Controls_Passed'] and summary['Controls_Failed']==0 and all(r['Status']=='PASS' for r in rows) and summary['Execution_Error'] is None)
            return summary
        reval=root/'Backups'/'Manufacturing_Capacity_Independent_Revalidation_Runs'/'20261215_063209_879582'
        rs=authenticate(reval,'C0AF685FB5B877019753FE0A946B01BF78B20826F677E8E8A50F5EAAE9C7ADBD',766,['controls.json','table_validation.json','view_validation.json','regression.json','precision.json','preservation.json','historical_comparisons.json','synthetic_tests.json'])
        check('Revalidation accepted',rs['Independent_Revalidation_Passed'] and rs['Development_SHA256']==CORRECTED_SHA and rs['Cells_Compared']==1785767 and rs['Regression_Views']==218 and rs['Synthetic_Tests']==26)
        base=root/'Backups'/'Manufacturing_Capacity_Production_Promotion_Runs'
        manifest=['governance.json','table_validation.json','view_validation.json','controls.json','preservation.json','recovery.json','methodology.json']
        rehearsal=base/'20261215_190855_048779'; commit=base/'20261215_193206_465024'
        rr=authenticate(rehearsal,'1298A57EA634DBCE133A174F75BFC11F03EE61AAFA3168BA1920115867B0085E',852,manifest)
        ps=authenticate(commit,'91BA6B791110794C5C750B9F9C33614385588882FA9DB443BC5CC555E9F47DB2',869,manifest)
        check('Rehearsal accepted',rr['Mode']=='rehearsal' and rr['Promotion_Rehearsal_Passed'] and not rr['Production_Promoted'] and rr['Production_SHA256']==PROD and rr['Candidate_SHA256']==CORRECTED_SHA)
        check('Commit accepted',ps['Mode']=='commit' and ps['Production_Promoted'] and ps['Ready_For_Post_Promotion_Validation'] and ps['Production_SHA256']==ps['Candidate_SHA256']==CORRECTED_SHA)
        check('Governance preserved',load(commit/'governance.json')==gov and load(rehearsal/'governance.json')==gov and ps['Business_KPIs_Certified']==0 and ps['Public_Release_Approved'] is False)
        original=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_'+RUN+'_dev.db')
        prod=root/'enterprise_business_health.db'; dev=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_corrected_'+CORRECTED_RUN+'_dev.db')
        backupname='enterprise_business_health_before_supplementary_manufacturing_capacity_corrected.db'
        backup=commit/backupname; candidate=commit/'production_candidate.db'
        pins={prod:CORRECTED_SHA,dev:CORRECTED_SHA,original:DEV,backup:PROD,candidate:CORRECTED_SHA,rehearsal/backupname:PROD,rehearsal/'production_candidate.db':CORRECTED_SHA}
        check('No operational journals',not operational_journals(*pins)); files=inventory()
        before={p:sha(p) for p in files|evidence|{sp,cp}|{archive/n for n in s['Report_SHA256']}|{corrected_archive/n for n in cs['Report_SHA256']}}
        for p,h in pins.items(): check('Database fingerprint '+str(p),before[p]==h)
        with closing(ro(dev)) as d, closing(ro(prod)) as b:
            check('Corrective schema identical',d.execute('SELECT * FROM sqlite_master ORDER BY type,name').fetchall()==b.execute('SELECT * FROM sqlite_master ORDER BY type,name').fetchall())
        with closing(ro(backup)) as a, closing(ro(prod)) as b:
            for label,c in [('recovery backup',a),('production',b)]:
                check(label+' integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check(label+' foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall())
            schema=lambda c:{(t,n):(tbl,sql) for t,n,tbl,sql in c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master')}; sa,sb=schema(a),schema(b); check('Existing schema preserved',all(sb.get(k)==v for k,v in sa.items())); check('Exact schema delta',set(sb)-set(sa)=={('view',x['View']) for x in defs}); check('Baseline counts',Counter(k[0] for k in sa)['table']==85 and Counter(k[0] for k in sa)['index']==82 and Counter(k[0] for k in sa)['view']==218)
            for x in corrected: check('Approved SQL '+x['View'],sb['view',x['View']][1].rstrip(';')==x['SQL'].rstrip(';'))
            for t,n in sorted(sa):
                if t!='table': continue
                count=0; equal=True; sentinel=object()
                for x,y in zip_longest(a.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),b.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),fillvalue=sentinel): count+=1; equal &= repr(x)==repr(y)
                tables.append({'Table':n,'Rows':count,'Equal':equal}); check('Table '+n,equal,False)
            check('Total source rows',sum(x['Rows'] for x in tables)==2270350,False)
            business=[x for x in tables if not x['Table'].startswith('audit_')]
            check('Business inventory',len(business)==82 and sum(x['Rows'] for x in business)==2270230 and sum(len(b.execute('PRAGMA table_info('+q(x['Table'])+')').fetchall()) for x in business)==922)
            check('Production schema counts',Counter(k[0] for k in sb)['table']==85 and Counter(k[0] for k in sb)['index']==82 and Counter(k[0] for k in sb)['view']==242)
            for x in load(archive/'precision.json'):
                vals=[units(r[0],x['Scale']) for r in b.execute('SELECT '+q(x['Column'])+' FROM '+q(x['Table']))]; ok=len(vals)==x['Values'] and max(map(abs,vals))==x['MaximumScaled']; precision.append({**x,'Passed':ok}); check('Precision '+x['Table']+'.'+x['Column'],ok,False)
            expected=reconstruct(b); check('Independent view inventory',set(expected)=={x['View'][len(P):] for x in defs})
            for x in specs:
                n=x['View']; cur=b.execute('SELECT * FROM '+q(n)); cols=[z[0] for z in cur.description]; actual=cur.fetchall(); exp=expected[n[len(P):]]; ix=[cols.index(k) for k in x['Grain']]; keys=[tuple(r[i] for i in ix) for r in actual]; ac=Counter(map(repr,actual)); ec=Counter(map(repr,exp)); ok=ac==ec and cols==x['Columns'] and len(actual)==x['Rows'] and len(set(keys))==len(keys) and all(None not in k for k in keys); views.append({'View':n,'Rows':len(actual),'Cells':len(actual)*len(cols),'Passed':ok,'UnexpectedRows':sum((ac-ec).values()),'MissingRows':sum((ec-ac).values())}); check('Independent '+n,ok,False)
            for t,n in sorted(sa):
                if t!='view': continue
                ca=a.execute('SELECT * FROM '+q(n)); cb=b.execute('SELECT * FROM '+q(n)); cols=[z[0] for z in ca.description]; ac=Counter(map(repr,ca)); bc=Counter(map(repr,cb)); ok=ac==bc and cols==[z[0] for z in cb.description]; regression.append({'View':n,'Rows':sum(ac.values()),'Passed':ok}); check('Regression '+n,ok,False)
        # Fixture failures are collected rather than aborting the remaining tests.
        with closing(ro(original)) as a, closing(ro(prod)) as b:
            check('Original integrity',a.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
            for (n,) in a.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name"):
                ca=a.execute('SELECT * FROM '+q(n)); cb=b.execute('SELECT * FROM '+q(n)); ac=Counter(map(repr,ca)); bc=Counter(map(repr,cb)); ok=ac==bc and ca.description==cb.description; historical.append({'View':n,'Rows':sum(ac.values()),'Passed':ok}); check('Historical '+n,ok,False)
        def test(n,ok):
            synthetic.append({'Test':n,'Passed':bool(ok)}); check(n,ok,False)
        fixtures(corrected,test)
        extra_fixtures(corrected,test)
    except Exception: error=traceback.format_exc(); print(error)
    finally:
        for p,h in before.items():
            after=sha(p) if p.exists() else None; preservation.append({'File':str(p),'Before_SHA256':h,'After_SHA256':after,'Unchanged':h==after}); check('Preservation '+str(p),h==after,False)
        if before:
            check('Database inventory unchanged',inventory()==files,False)
            check('No operational journals at exit',not operational_journals(*pins),False)
        check('Complete validation coverage',len(historical)==242 and len(synthetic)==26 and len(tables)==85 and len(views)==24 and sum(x['Rows'] for x in views)==358144 and sum(x['Cells'] for x in views)==1785767 and len(regression)==218 and sum(x['Values'] for x in precision)==190405,False)
        reports={'controls':controls,'table_validation':tables,'view_validation':views,'regression':regression,'precision':precision,'preservation':preservation,'historical_comparisons':historical,'synthetic_tests':synthetic}; manifest={}
        for n,data in reports.items():
            p=out/(n+'.json'); p.write_text(json.dumps(data,indent=2),encoding='utf-8'); manifest[p.name]=sha(p)
        passed=error is None and all(x['Status']=='PASS' for x in controls); summary={'Script':'53F','Version':'1.0','Controls_Assessed':len(controls),'Controls_Passed':sum(x['Status']=='PASS' for x in controls),'Controls_Failed':sum(x['Status']=='FAIL' for x in controls),'Post_Promotion_Validation_Passed':passed,'Ready_For_Technical_Closure':passed,'Historical_Views_Compared':len(historical),'Synthetic_Tests':len(synthetic),'Development_SHA256':CORRECTED_SHA,'Production_SHA256':sha(prod) if 'prod' in locals() and prod.exists() else None,'Views_Validated':len(views),'Cells_Compared':sum(x['Cells'] for x in views),'Regression_Views':len(regression),'Production_Promoted':True,'Database_Write_Operations_Performed':0,'Business_KPIs_Certified':0,'Public_Release_Approved':False,'Execution_Error':error,'Archive':str(out),'Report_SHA256':manifest}; (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2)); print("Summary SHA256:",sha(out/"summary.json"))
    return 0 if passed else 1
if __name__=='__main__': raise SystemExit(main())
