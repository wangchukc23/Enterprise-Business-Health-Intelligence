"""53B1 v1.0 — read-only capacity relationship resolution; Python standard library."""
import argparse, datetime as dt, hashlib, json, sqlite3, sys, re
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal, localcontext, ROUND_HALF_UP, ROUND_HALF_EVEN
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='3D14D162B7EF0692AB04883F415FC1E949BC7CC2BF11070A6BDC0BF056A182F8'
DB='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
T='RoughCutCapacityPlan'
COLS='RoughCutCapacityPlanID BucketWeekStartDate BucketWeekEndDate WorkCenterID ItemID SupplyPlanRecommendationID PlannedLoadHours AvailableHours UtilizationPct CapacityStatus'.split()
CUTOFF=dt.date(2026,12,13)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and re.search(r'\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$',p.name,re.I)}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-wal','-shm','-journal'))
def dec(v):
    if v is None or not re.fullmatch(r'[+-]?\d+(?:\.\d+)?',str(v)):return None
    return Decimal(str(v))
def date(v):
    try:return dt.date.fromisoformat(v) if re.fullmatch(r'\d{4}-\d{2}-\d{2}',v or '') else None
    except ValueError:return None

def assess(c,check):
    c.row_factory=sqlite3.Row
    def rows(t):return [dict(r) for r in c.execute('SELECT * FROM '+q(t))]
    def index(t,k):
        rr=rows(t);d={r[k]:r for r in rr};check('Unique '+t,len(d)==len(rr) and None not in d);return d
    rr=rows(T);check('Capacity inventory',len(rr)==55051 and len({r[COLS[0]] for r in rr})==55051)
    rec=index('SupplyPlanRecommendation','SupplyPlanRecommendationID');wc=index('WorkCenter','WorkCenterID');items=index('Item','ItemID');routes=index('Routing','RoutingID')
    groups=defaultdict(list);byrec=defaultdict(list);relations=Counter();routeby=defaultdict(list);ops=defaultdict(list)
    for r in routes.values():routeby[r['ParentItemID']].append(r)
    for o in rows('RoutingOperation'):ops[(o['RoutingID'],o['WorkCenterID'])].append(o)
    cal=defaultdict(list)
    for r in rows('WorkCenterCalendar'):cal[(r['WorkCenterID'],r['CalendarDate'])].append(r)
    demand=Counter((r['ItemID'],r['WarehouseID'],r['ForecastWeekStartDate'],r['ForecastWeekEndDate']) for r in rows('DemandForecast') if r['IsCurrent']==1)
    routing=Counter();dem=Counter();precision=Counter();status=Counter();ratio=Counter();weekly=[];calendar=Counter();threshold=Counter();recgrain=Counter()
    for r in rr:
        p=rec.get(r['SupplyPlanRecommendationID']);checkrow=p is not None and r['WorkCenterID'] in wc and r['ItemID'] in items
        relations['Matched_all']+=int(checkrow)
        if not checkrow:raise ValueError('Unmatched capacity parent')
        relations['Item_or_bucket_mismatch']+=int(any(r[k]!=p[k] for k in COLS[1:3]+['ItemID']))
        a,b=date(r[COLS[1]]),date(r[COLS[2]]);l,h,u=(dec(r[k]) for k in COLS[6:9]);
        if not a or not b or (b-a).days!=6 or a.weekday()!=0 or any(v is None or v<=0 for v in (l,h,u)):raise ValueError('Invalid capacity source')
        for k,v,scale in zip(COLS[6:9],(l,h,u),(100,100,10000)):
            if v*scale!=int(v*scale):raise ValueError('Precision exceeds scale')
            precision[k]+=1
        groups[(r['WorkCenterID'],a,b)].append((r,l,h,u));byrec[r['SupplyPlanRecommendationID']].append(r)
        status[r['CapacityStatus']]+=1
        for t in (Decimal('.8'),Decimal('.85'),Decimal('.9'),Decimal('.95')):
            predicted='Over Capacity' if u>1 else 'Tight' if u>=t else 'Within Capacity';threshold[str(t)]+=int(predicted==r['CapacityStatus'])
        n=demand[(r['ItemID'],p['WarehouseID'],r[COLS[1]],r[COLS[2]])];dem['Capacity_rows']+=1;dem['Matched_rows']+=int(n>0);dem['Multiple_current_forecasts']+=int(n>1);dem['Naive_inner_join_rows']+=n
        eligible=[x for x in routeby[r['ItemID']] if x['Status']=='Active' and date(x['EffectiveStartDate']) and date(x['EffectiveStartDate'])<=a and (not x['EffectiveEndDate'] or (date(x['EffectiveEndDate']) and date(x['EffectiveEndDate'])>=b))]
        routing['No_active_full_week_route']+=int(not eligible);routing['Multiple_active_routes']+=int(len(eligible)>1)
        if len(eligible)!=1:continue
        oo=ops[(eligible[0]['RoutingID'],r['WorkCenterID'])];routing['No_matching_operation']+=int(not oo)
        if not oo:continue
        qty=dec(p['RecommendedOrderQuantity']);times=[(dec(o['StandardSetupHours']),dec(o['StandardRunHoursPerUnit'])) for o in oo]
        if qty is None or qty<0 or any(x is None or y is None or x<0 or y<0 for x,y in times):routing['Invalid_inputs']+=1;continue
        routing['Comparable']+=1
        for label,v in [('Run_only',sum(y*qty for x,y in times)),('Setup_plus_run',sum(x+y*qty for x,y in times))]:routing[label+'_match']+=int(v.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==l)
    for rs in byrec.values():recgrain[str(len(rs))]+=1
    check('Composite grain',len({(r['WorkCenterID'],r['SupplyPlanRecommendationID']) for r in rr})==len(rr));check('Parent consistency',relations['Matched_all']==55051 and relations['Item_or_bucket_mismatch']==0)
    for (w,a,b),g in sorted(groups.items()):
        hs={h for r,l,h,u in g};check('Consistent availability '+w+' '+str(a),len(hs)==1);h=next(iter(hs));l=sum(x[1] for x in g);u=l/h
        days=[cal[(w,str(a+dt.timedelta(days=i)))] for i in range(7)];valid=all(len(d)==1 and dec(d[0]['AvailableHours']) is not None and dec(d[0]['AvailableHours'])>=0 for d in days);ch=sum(dec(d[0]['AvailableHours']) for d in days) if valid else None
        calendar['Groups']+=1;calendar['Complete_unique_days']+=int(valid);calendar['Exact_hours_match']+=int(valid and ch==h)
        running=Decimal(0)
        for r,load,_,recorded in sorted(g,key=lambda x:int(x[0][COLS[0]])):
            running+=load;ratio['Comparable']+=1
            for name,v in [('Row',load/h),('Weekly',u),('Cumulative_numeric_ID',running/h)]:
                for mode,rounding in [('Half_up',ROUND_HALF_UP),('Half_even',ROUND_HALF_EVEN)]:ratio[name+'_'+mode]+=int(v.quantize(Decimal('.0001'),rounding=rounding)==recorded)
        weekly.append(dict(WorkCenterID=w,WeekStart=str(a),WeekEnd=str(b),Rows=len(g),PlannedLoad=str(l),AvailabilityOnce=str(h),CalendarHours=str(ch) if valid else None,CandidateOverload=l>h,RecordedStatusCounts=dict(Counter(x[0]['CapacityStatus'] for x in g)),Future=a>CUTOFF))
    check('Weekly group count',len(weekly)==804);check('Precision coverage',all(v==55051 for v in precision.values()) and len(precision)==3)
    return {'relationships.json':dict(relations,Recommendation_WorkCenter_Count_Distribution=dict(recgrain)), 'precision.json':dict(precision),'weekly_capacity.json':weekly,'utilization_candidates.json':dict(ratio),'status_thresholds.json':dict(Recorded=dict(status),Candidate_Matches=dict(threshold),Over_Threshold='>1; tight inclusive lower threshold'), 'calendar_reconciliation.json':dict(calendar),'routing_reconciliation.json':dict(routing),'demand_grain.json':dict(dem),'governance.json':dict(Load_Additivity_Approved=False,Availability_Policy_Approved=False,Utilization_Formula_Approved=False,Status_Threshold_Approved=False,Routing_Selection_Approved=False,Demand_Attribution_Approved=False)}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve();prod=root/'enterprise_business_health.db'
    out=root/'Backups'/'Manufacturing_Capacity_Relationship_Resolution_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};initial=None;error=None
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        folder=root/'Backups'/'Manufacturing_Capacity_Source_Assessment_Runs'/'20261215_045558_149006';p=folder/'summary.json';before[p]=sha(p);check('53A pinned summary',before[p]==PIN);s=load(p)
        check('53A approval',s['Script']=='53A' and s['Source_Assessment_Passed'] and s['Ready_For_Relationship_Review'] and s['Controls_Assessed']==s['Controls_Passed']==128 and s['Controls_Failed']==0 and s['Execution_Error'] is None and s['Production_SHA256']==DB and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'])
        check('Manifest size',len(s['Report_SHA256'])==12)
        for n,h in s['Report_SHA256'].items():
            check('Safe report '+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report hash '+n,before[p]==h)
        ctl=load(folder/'controls.json');check('Historical controls',len(ctl)==len({r['ID'] for r in ctl})==128 and all(r['Status']=='PASS' for r in ctl))
        base=load(folder/'evidence_authentication.json')['Prior_Baseline'];check('Prior coverage',base['Remaining_Tables']==[T] and base['Remaining_Records']==55051 and base['Tables_Referenced']==81 and base['Columns_Referenced']==794)
        check('Production fingerprint',before.get(prod)==DB);check('Production journals absent',clean(prod))
        reports['evidence_authentication.json']=dict(Summary_SHA256=PIN,Report_SHA256=s['Report_SHA256'],Prior_Baseline=base)
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();check('Schema totals',Counter(t for t,n in schema)=={'table':85,'index':82,'view':218})
            tables=[n for t,n in schema if t=='table' and not n.startswith('audit_')];check('Business totals',len(tables)==82 and sum(c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0] for t in tables)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in tables)==922)
            reports.update(assess(c,check))
        reports['methodology.json']=dict(Cutoff=str(CUTOFF),Limitations=['Read-only source assessment; no KPI certification','Exact Decimal diagnostics; ratio rounding candidates not approved','Group availability counted once only when identical; no approved aggregation policy','Future buckets are not automatically errors','Weekly work-centre identifiers exported; no recommendation-level records exported','Historical evidence authenticated, not historical computations repeated; cumulative numeric ID order is hypothetical; routing uses active full-week versions only; demand join is diagnostic, not adopted'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.is_file() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Production journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
    reports['controls.json']=controls
    for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
    passed=error is None and 'weekly_capacity.json' in reports and all(r['Status']=='PASS' for r in controls)
    summary=dict(Script='53B1',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Relationship_Assessment_Passed=passed,Ready_For_SQL_Design_Review=passed,Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
