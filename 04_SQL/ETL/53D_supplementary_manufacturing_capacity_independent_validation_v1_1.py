"""53D: read-only independent snapshot validation and in-memory SQL fixtures."""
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
    # Execute authenticated definitions, not rewritten expressions, in isolated memory.
    with closing(sqlite3.connect(':memory:')) as c:
        c.execute('CREATE TABLE RoughCutCapacityPlan(RoughCutCapacityPlanID TEXT,WorkCenterID TEXT,BucketWeekStartDate TEXT,BucketWeekEndDate TEXT,ItemID TEXT,SupplyPlanRecommendationID TEXT,PlannedLoadHours TEXT,AvailableHours TEXT,UtilizationPct TEXT,CapacityStatus TEXT)')
        c.execute('CREATE TABLE WorkCenterCalendar(WorkCenterCalendarID TEXT,WorkCenterID TEXT,CalendarDate TEXT,AvailableHours TEXT)')
        for x in defs: c.execute(x['SQL'])
        def row(i,center,a,l='10',u='0.5'): c.execute('INSERT INTO RoughCutCapacityPlan VALUES(?,?,?,?,?,?,?,?,?,?)',(i,center,'2026-12-14','2026-12-20','i','p',l,a,u,'Within Capacity'))
        row('1','missing',None); row('2','conflict','20'); row('3','conflict','30'); row('4','zero','0'); row('5','mixed',None); row('6','mixed','20'); row('7','normal','20'); row('8','negative','20','-1.25'); row('9','overflow','20','92233720368547758.08')
        results={r[0]:r[1:] for r in c.execute('SELECT WorkCenterID,Availability_x100,CandidateStatus FROM '+P+'weekly_diagnostic')}
        for k in ('missing','conflict','mixed'): check('Fixture '+k,results[k][0] is None and results[k][1] not in ('Within Capacity','Tight','Over Capacity'))
        check('Fixture zero ratio',c.execute('SELECT RowRatio_x10000 FROM '+P+"utilization_diagnostic WHERE RoughCutCapacityPlanID='4'").fetchone()[0] is None)
        check('Fixture normal',results['normal']==(2000,'Within Capacity'))
        check('Fixture incomplete calendar',c.execute('SELECT CalendarDays FROM '+P+"calendar_reconciliation WHERE WorkCenterID='normal'").fetchone()[0]==0)
        check('Fixture negative scaling',c.execute('SELECT PlannedLoadHours_x100 FROM '+P+"detail WHERE RoughCutCapacityPlanID='8'").fetchone()[0]==-125)
        check('Fixture overflow rejected',c.execute('SELECT PlannedLoadHours_x100 FROM '+P+"detail WHERE RoughCutCapacityPlanID='9'").fetchone()[0] is None)
        c.execute('CREATE TABLE Routing(RoutingID TEXT,ParentItemID TEXT,Status TEXT,EffectiveStartDate TEXT,EffectiveEndDate TEXT)'); c.execute('CREATE TABLE RoutingOperation(RoutingOperationID TEXT,RoutingID TEXT,WorkCenterID TEXT,StandardSetupHours TEXT,StandardRunHoursPerUnit TEXT)'); c.execute('CREATE TABLE SupplyPlanRecommendation(SupplyPlanRecommendationID TEXT,RecommendedOrderQuantity TEXT,WarehouseID TEXT)'); c.execute('CREATE TABLE DemandForecast(DemandForecastID TEXT,ItemID TEXT,WarehouseID TEXT,ForecastWeekStartDate TEXT,ForecastWeekEndDate TEXT,IsCurrent INTEGER)')
        c.executemany('INSERT INTO Routing VALUES(?,?,?,?,?)',[(x,'i','Active','2026-01-01',None) for x in ('r1','r2')]); c.execute("INSERT INTO SupplyPlanRecommendation VALUES('p','1','w')")
        check('Fixture overlapping routing',c.execute('SELECT Routes,Difference_x100 FROM '+P+"routing_reconciliation WHERE RoughCutCapacityPlanID='7'").fetchone()==(2,None))
        c.executemany('INSERT INTO DemandForecast VALUES(?,?,?,?,?,?)',[(x,'i','w','2026-12-14','2026-12-20',1) for x in ('f1','f2')]); check('Fixture multiple demand matches',c.execute('SELECT ForecastMatches FROM '+P+"demand_exceptions WHERE RoughCutCapacityPlanID='7'").fetchone()==(2,))

def operational_journals(*databases):
    found = [Path(str(db)+suffix) for db in databases for suffix in ('-wal','-shm','-journal') if Path(str(db)+suffix).exists()]
    for path in found: print('BLOCKING operational journal:',path,flush=True)
    return found

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,default=ROOT); args=ap.parse_args(); root=args.root; archive=root/'Backups'/'Manufacturing_Capacity_SQL_Implementation_Runs'/RUN; out=root/'Backups'/'Manufacturing_Capacity_Independent_Validation_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    controls=[]; tables=[]; views=[]; regression=[]; precision=[]; preservation=[]; before={}; error=None
    def check(n,ok,mandatory=True):
        controls.append({'ID':f'C{len(controls)+1:04}','Control':n,'Status':'PASS' if ok else 'FAIL'}); print(controls[-1]['Status'],n,flush=True)
        if mandatory and not ok: raise RuntimeError(n)
    def inventory(): return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower() in ('.db','.sqlite','.sqlite3') or p.name.endswith(('-wal','-shm','-journal')))}
    try:
        sp=archive/'summary.json'; check('Pinned implementation summary',sha(sp)==PIN); s=load(sp); check('Implementation accepted',s['Implementation_Passed'] and s['Ready_For_Independent_Validation'] and s['Development_Transaction_Committed'] and not s['Production_Promoted'] and s['Controls_Failed']==0)
        check('Eight evidence reports',len(s['Report_SHA256'])==8)
        for n,h in s['Report_SHA256'].items(): check('Evidence '+n,sha(archive/n)==h)
        defs=load(archive/'implemented_definitions.json'); specs=load(archive/'view_validation.json'); gov=load(archive/'governance.json'); check('Governance',len(gov)==6 and all(x is False for x in gov.values())); check('Definitions',len(defs)==len(specs)==24 and len({x['View'] for x in defs})==24)
        prod=root/'enterprise_business_health.db'; dev=root/'Development'/('enterprise_business_health_supplementary_manufacturing_capacity_'+RUN+'_dev.db'); files=inventory(); print('Historical sidecars retained:',*[str(p) for p in sorted(files) if p.name.endswith(('-wal','-shm','-journal'))],sep='\n',flush=True); check('No operational journals',not operational_journals(prod,dev)); before={p:sha(p) for p in files|{sp}|{archive/n for n in s['Report_SHA256']}}; check('Production fingerprint',before[prod]==PROD); check('Development fingerprint',before[dev]==DEV==s['Development_SHA256'])
        with closing(ro(prod)) as a, closing(ro(dev)) as b:
            for label,c in [('production',a),('development',b)]:
                check(label+' integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check(label+' foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall())
            schema=lambda c:{(t,n):(tbl,sql) for t,n,tbl,sql in c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master')}; sa,sb=schema(a),schema(b); check('Existing schema preserved',all(sb.get(k)==v for k,v in sa.items())); check('Exact schema delta',set(sb)-set(sa)=={('view',x['View']) for x in defs}); check('Baseline counts',Counter(k[0] for k in sa)['table']==85 and Counter(k[0] for k in sa)['index']==82 and Counter(k[0] for k in sa)['view']==218)
            for x in defs: check('Approved SQL '+x['View'],sb['view',x['View']][1].rstrip(';')==x['SQL'].rstrip(';'))
            for t,n in sorted(sa):
                if t!='table': continue
                count=0; equal=True; sentinel=object()
                for x,y in zip_longest(a.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),b.execute('SELECT * FROM '+q(n)+' ORDER BY rowid'),fillvalue=sentinel): count+=1; equal &= repr(x)==repr(y)
                tables.append({'Table':n,'Rows':count,'Equal':equal}); check('Table '+n,equal,False)
            check('Total source rows',sum(x['Rows'] for x in tables)==2270350,False)
            for x in load(archive/'precision.json'):
                vals=[units(r[0],x['Scale']) for r in a.execute('SELECT '+q(x['Column'])+' FROM '+q(x['Table']))]; ok=len(vals)==x['Values'] and max(map(abs,vals))==x['MaximumScaled']; precision.append({**x,'Passed':ok}); check('Precision '+x['Table']+'.'+x['Column'],ok,False)
            expected=reconstruct(a); check('Independent view inventory',set(expected)=={x['View'][len(P):] for x in defs})
            for x in specs:
                n=x['View']; cur=b.execute('SELECT * FROM '+q(n)); cols=[z[0] for z in cur.description]; actual=cur.fetchall(); exp=expected[n[len(P):]]; ix=[cols.index(k) for k in x['Grain']]; keys=[tuple(r[i] for i in ix) for r in actual]; ac=Counter(map(repr,actual)); ec=Counter(map(repr,exp)); ok=ac==ec and cols==x['Columns'] and len(actual)==x['Rows'] and len(set(keys))==len(keys) and all(None not in k for k in keys); views.append({'View':n,'Rows':len(actual),'Cells':len(actual)*len(cols),'Passed':ok,'UnexpectedRows':sum((ac-ec).values()),'MissingRows':sum((ec-ac).values())}); check('Independent '+n,ok,False)
            for t,n in sorted(sa):
                if t!='view': continue
                ca=a.execute('SELECT * FROM '+q(n)); cb=b.execute('SELECT * FROM '+q(n)); cols=[z[0] for z in ca.description]; ac=Counter(map(repr,ca)); bc=Counter(map(repr,cb)); ok=ac==bc and cols==[z[0] for z in cb.description]; regression.append({'View':n,'Rows':sum(ac.values()),'Passed':ok}); check('Regression '+n,ok,False)
        # Fixture failures are collected rather than aborting the remaining tests.
        fixtures(defs,lambda n,ok:check(n,ok,False))
    except Exception: error=traceback.format_exc(); print(error)
    finally:
        for p,h in before.items():
            after=sha(p) if p.exists() else None; preservation.append({'File':str(p),'Before_SHA256':h,'After_SHA256':after,'Unchanged':h==after}); check('Preservation '+str(p),h==after,False)
        if before:
            check('Database inventory unchanged',inventory()==files,False)
            check('No operational journals at exit',not operational_journals(prod,dev),False)
        check('Complete validation coverage',len(tables)==85 and len(views)==24 and sum(x['Cells'] for x in views)==1785767 and len(regression)==218 and sum(x['Values'] for x in precision)==190405,False)
        reports={'controls':controls,'table_validation':tables,'view_validation':views,'regression':regression,'precision':precision,'preservation':preservation}; manifest={}
        for n,data in reports.items():
            p=out/(n+'.json'); p.write_text(json.dumps(data,indent=2),encoding='utf-8'); manifest[p.name]=sha(p)
        passed=error is None and all(x['Status']=='PASS' for x in controls); summary={'Script':'53D','Version':'1.1','Controls_Assessed':len(controls),'Controls_Passed':sum(x['Status']=='PASS' for x in controls),'Controls_Failed':sum(x['Status']=='FAIL' for x in controls),'Independent_Validation_Passed':passed,'Ready_For_Production_Promotion':passed,'Views_Validated':len(views),'Cells_Compared':sum(x['Cells'] for x in views),'Regression_Views':len(regression),'Production_Promoted':False,'Database_Write_Operations_Performed':0,'Business_KPIs_Certified':0,'Public_Release_Approved':False,'Execution_Error':error,'Archive':str(out),'Report_SHA256':manifest}; (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__': raise SystemExit(main())
