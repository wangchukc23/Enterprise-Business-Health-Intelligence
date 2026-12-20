"""53A v1.0 — read-only capacity source assessment; Python standard library."""
import argparse, datetime as dt, hashlib, json, sqlite3, sys, re
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal, localcontext, ROUND_HALF_UP, ROUND_HALF_EVEN
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='B922A55A2DB774D2541265B4FBE905085C5C8E50D78054857975FE017F4ADCB2'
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
    info=[dict(r) for r in c.execute('PRAGMA table_info('+q(T)+')')];check('Capacity schema', [r['name'] for r in info]==COLS)
    rows=[dict(r) for r in c.execute('SELECT * FROM '+q(T))];check('Capacity row count',len(rows)==55051)
    check('Declared primary key',[r['name'] for r in info if r['pk']]==[COLS[0]])
    check('Primary key unique and nonblank',len({r[COLS[0]] for r in rows})==len(rows) and all(str(r[COLS[0]] or '').strip() for r in rows))
    out={'source_schema.json':dict(Columns=info,SQL=c.execute('SELECT sql FROM sqlite_master WHERE name=?',(T,)).fetchone()[0],Foreign_Keys=[dict(r) for r in c.execute('PRAGMA foreign_key_list('+q(T)+')')])}
    profiles=[];numeric=[];dates=[]
    for col in COLS:
        vals=[r[col] for r in rows];profiles.append(dict(Column=col,Nulls=sum(v is None for v in vals),Blanks=sum(isinstance(v,str) and not v.strip() for v in vals),Distinct_Nonnull=len(set(vals)-{None}),Storage_Types=dict(Counter(type(v).__name__ for v in vals))))
        if col in COLS[6:9]:
            ds=[dec(v) for v in vals];good=[v for v in ds if v is not None];numeric.append(dict(Column=col,Valid=len(good),Nulls=vals.count(None),Invalid=sum(v is not None and d is None for v,d in zip(vals,ds)),Negative=sum(v<0 for v in good),Zero=sum(v==0 for v in good),Max_Decimal_Places=max((max(0,-v.as_tuple().exponent) for v in good),default=0),Minimum=str(min(good)) if good else None,Maximum=str(max(good)) if good else None,Raw_Sum=str(sum(good)) if col=='PlannedLoadHours' else None))
        if col in COLS[1:3]:
            ds=[date(v) for v in vals];good=[v for v in ds if v];dates.append(dict(Column=col,Nulls=vals.count(None),Invalid=sum(v is not None and d is None for v,d in zip(vals,ds)),Minimum=str(min(good)) if good else None,Maximum=str(max(good)) if good else None,After_Provisional_Cutoff=sum(v>CUTOFF for v in good),Weekdays=dict(Counter(v.strftime('%A') for v in good))))
    out.update({'column_profiles.json':profiles,'numeric_profiles.json':numeric,'date_profiles.json':dates})
    grains=[]
    for keys in [COLS[1:4],COLS[1:5],COLS[1:6],['WorkCenterID','SupplyPlanRecommendationID']]:
        counts=Counter(tuple(r[k] for k in keys) for r in rows);grains.append(dict(Columns=keys,Groups=len(counts),Repeated_Groups=sum(n>1 for n in counts.values()),Rows_In_Repeated_Groups=sum(n for n in counts.values() if n>1),Null_Key_Rows=sum(any(r[k] is None for k in keys) for r in rows),Maximum_Group_Size=max(counts.values())))
    out['grain_assessment.json']=grains
    rel=[];parents={}
    for col,table in [('WorkCenterID','WorkCenter'),('ItemID','Item'),('SupplyPlanRecommendationID','SupplyPlanRecommendation')]:
        parent=[dict(r) for r in c.execute('SELECT * FROM '+q(table))];lookup={r[col]:r for r in parent};parents[table]=lookup;check('Unique parent key '+table,len(lookup)==len(parent) and None not in lookup)
        vals=[r[col] for r in rows];rel.append(dict(Column=col,Parent=table,Declared=table=='WorkCenter',Nulls=vals.count(None),Matched=sum(v in lookup for v in vals),Unmatched=sum(v is not None and v not in lookup for v in vals),Distinct_Unmatched=len({v for v in vals if v is not None and v not in lookup})))
    out['relationship_candidates.json']=rel
    exceptions=Counter();groups=defaultdict(list);statuses=Counter();ratio=Counter();cross=Counter()
    with localcontext() as ctx:
        ctx.prec=50
        for r in rows:
            a,b=date(r[COLS[1]]),date(r[COLS[2]]);exceptions['Invalid_Or_Missing_Bucket']+=int(not a or not b)
            if a and b:
                exceptions['Reversed_Bucket']+=int(b<a);exceptions['Not_Seven_Day_Inclusive']+=int((b-a).days!=6);exceptions['Not_Monday_Start']+=int(a.weekday()!=0)
            l,h,u=(dec(r[k]) for k in COLS[6:9]);statuses[str(r['CapacityStatus'])]+=1
            if l is not None and h is not None and u is not None and h>0:
                ratio['Comparable']+=1;ratio['Fraction_Half_Up_4dp_Match']+=int((l/h).quantize(Decimal('.0001'),rounding=ROUND_HALF_UP)==u);ratio['Fraction_Half_Even_4dp_Match']+=int((l/h).quantize(Decimal('.0001'),rounding=ROUND_HALF_EVEN)==u);ratio['Percent_Half_Up_2dp_Match']+=int((100*l/h).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==u)
            if l is not None and h is not None:cross[(str(r['CapacityStatus']), 'Above' if l>h else 'At' if l==h else 'Below')]+=1
            groups[(r[COLS[1]],r[COLS[2]],r['WorkCenterID'])].append((l,h))
            p=parents['SupplyPlanRecommendation'].get(r['SupplyPlanRecommendationID'])
            if p:
                exceptions['Matched_Recommendation']+=1
                for k in ['ItemID',COLS[1],COLS[2]]:exceptions['Recommendation_Mismatch_'+k]+=int(r[k]!=p[k])
        gc=Counter();load_sum=Decimal(0);capacity_sum=Decimal(0)
        for key,values in groups.items():
            gc['Groups']+=1;gc['Multirow_Groups']+=int(len(values)>1)
            hs={h for l,h in values};gc['Multiple_Availability_Values']+=int(len(hs)>1)
            if None in key or not date(key[0]) or not date(key[1]) or key[2] not in parents['WorkCenter'] or any(l is None or h is None or l<0 or h<0 for l,h in values) or len(hs)!=1:
                gc['Excluded_Groups']+=1;continue
            h=next(iter(hs));l=sum(l for l,h in values);gc['Comparable_Groups']+=1;gc['Candidate_Overloaded_Groups']+=int(l>h);gc['Zero_Availability_Groups']+=int(h==0);load_sum+=l;capacity_sum+=h
    out['capacity_diagnostics.json']=dict(Temporal_And_Recommendation_Exceptions=dict(exceptions),Status_Counts=dict(statuses),Ratio_Candidates=dict(ratio),Row_Status_Comparison=[dict(Status=s,Load_vs_Available=k,Rows=n) for (s,k),n in sorted(cross.items())],WorkCenter_Bucket_Diagnostics=dict(gc),Candidate_Load_Hours=str(load_sum),Candidate_Available_Hours_Once_Per_Group=str(capacity_sum),Warning='Diagnostic only: repeated availability is not additive; load additivity, denominator grain, snapshot semantics and ratio convention are unapproved.')
    out['analytical_opportunities.json']=[dict(Module=m,Requirement=r) for m,r in [('Capacity detail','Validate recorded grain and units'),('Weekly work-center load','Resolve repeated availability and load additivity'),('Overload diagnostics','Confirm status and ratio convention'),('Supply planning linkage','Resolve item and bucket mismatches'),('Routing and demand integration','Validate temporal and dimensional grain before joins')]]
    check('Profile completeness',len(profiles)==10 and len(numeric)==3 and len(dates)==2 and len(rel)==3 and sum(statuses.values())==len(rows));return out

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve();prod=root/'enterprise_business_health.db'
    out=root/'Backups'/'Manufacturing_Capacity_Source_Assessment_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};initial=None;error=None
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        folder=root/'Backups'/'Supplementary_Commercial_Technical_Closure_Runs'/'20261215_044245_265767';p=folder/'summary.json';before[p]=sha(p);check('52G pinned summary',before[p]==PIN);s=load(p)
        check('52G approval',s['Script']=='52G' and s['Technical_Closure_Passed'] and s['Ready_For_Manufacturing_Capacity_Source_Assessment'] and s['Controls_Assessed']==s['Controls_Passed']==312 and s['Controls_Failed']==0 and s['Execution_Error'] is None and s['Production_SHA256']==DB and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'])
        check('Manifest size',len(s['Report_SHA256'])==11)
        for n,h in s['Report_SHA256'].items():
            check('Safe report '+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report hash '+n,before[p]==h)
        ctl=load(folder/'controls.json');check('Historical controls',len(ctl)==len({r['ID'] for r in ctl})==312 and all(r['Status']=='PASS' for r in ctl))
        base=load(folder/'production_baseline.json');check('Prior coverage',base['Remaining_Tables']==[T] and base['Remaining_Records']==55051 and base['Tables_Referenced']==81 and base['Columns_Referenced']==794)
        check('Production fingerprint',before.get(prod)==DB);check('Production journals absent',clean(prod))
        reports['evidence_authentication.json']=dict(Summary_SHA256=PIN,Report_SHA256=s['Report_SHA256'],Prior_Baseline=base)
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();check('Schema totals',Counter(t for t,n in schema)=={'table':85,'index':82,'view':218});tables={n for t,n in schema if t=='table' and not n.startswith('audit_')};views={n for t,n in schema if t=='view'};check('View inventory',views=={r['View'] for r in load(folder/'view_coverage.json')})
            prior=load(folder/'table_coverage.json');check('Business inventory',len(tables)==82 and tables=={r['Table'] for r in prior})
            for r in prior:
                t=r['Table'];check('Source inventory '+t,c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0]==r['Rows'] and len(c.execute('PRAGMA table_info('+q(t)+')').fetchall())==r['Columns'])
            check('Business totals',sum(r['Rows'] for r in prior)==2270230 and sum(r['Columns'] for r in prior)==922)
            reports.update(assess(c,check))
        reports['methodology.json']=dict(Cutoff=str(CUTOFF),Limitations=['Read-only source assessment; no KPI certification','Exact Decimal diagnostics; ratio rounding candidates not approved','Group availability counted once only when identical; no approved aggregation policy','Future buckets are not automatically errors','No row-level identifiers exported','Historical evidence authenticated, not historical computations repeated'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.is_file() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Production journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
    reports['controls.json']=controls
    for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
    passed=error is None and 'capacity_diagnostics.json' in reports and all(r['Status']=='PASS' for r in controls)
    summary=dict(Script='53A',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Source_Assessment_Passed=passed,Ready_For_Relationship_Review=passed,Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
