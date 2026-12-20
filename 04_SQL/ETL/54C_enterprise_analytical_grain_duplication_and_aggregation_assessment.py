"""54C: read-only empirical grain and aggregation diagnostics; no KPI approval."""
import argparse, datetime, hashlib, json, sqlite3, sys, re
from pathlib import Path
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal, InvalidOperation
from itertools import combinations
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DB='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
HISTORY=[('54A','Enterprise_Analytical_Baseline_Runs','20261215_203232_673522','FF4978005CF33D35A3EA418AFD8BC68E7E3347FBC01AC1F187DFCC399A9258A5',677,19,'Enterprise_Baseline_Passed','Ready_For_Cross_Departmental_Validation'),('54B','Enterprise_Relationship_Validation_Runs','20261215_204049_242489','C5E2F9642C8D270ED008634F03B8CB53C3854293271175FA4547517FD6A8FA72',260,11,'Relationship_Validation_Passed','Ready_For_Grain_Assessment')]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(tuple(x+y for x in ('.db','.sqlite','.sqlite3') for y in ('','-journal','-wal','-shm')))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def classify(n):
    s=n.lower().replace('_','')
    if re.search(r'(^id$|id$|code$|key$|year$|month$|week$|date$|period$|number$|status$|flag$|approved$)',s):return 'identifier_or_dimension'
    if re.search(r'ratio|percent|pct|margin|rate|average|avg|unitprice|unitcost|perunit|utilization|variancepct',s):return 'non_additive_candidate'
    if re.search(r'balance|stock|onhand|available|headroom|capacity|headcount|outstanding|opening|closing|backlog',s):return 'semi_additive_or_repeated_candidate'
    if re.search(r'amount|cost|revenue|sales|profit|expense|quantity|qty|hours|count|total|debit|credit|payment|tax|freight|discount|load|principal|interest|wage|salary|variance',s):return 'additive_candidate_requires_grain_and_policy'
    return 'unclassified'
def numeric(v):
    if isinstance(v,(bytes,bool)) or v is None:return False
    try:return Decimal(str(v)).is_finite()
    except (InvalidOperation,ValueError):return False

def assess_view(c,entry):
    v=entry['View'];cur=c.execute('SELECT * FROM '+q(v));cols=[d[0] for d in cur.description];rows=cur.fetchall();n=len(rows)
    if cols!=entry['Columns'] or n!=entry['Rows']:raise ValueError('Catalog mismatch '+v)
    # Typed exact equality: distinguish integer, real, text, blob and null.
    def typed(x):return (type(x).__name__,x)
    full=Counter(tuple(map(typed,r)) for r in rows)
    keys=[i for i,x in enumerate(cols) if x in entry.get('Candidate_Grain_Fields',[]) or classify(x)=='identifier_or_dimension' and re.search(r'id$|key$|code$|date$|year$|month$|week$|period$',x,re.I)]
    # Bound search: all single keys, pairs among first 12, triples among first 8, full candidate tuple.
    trials=[(i,) for i in keys]+list(combinations(keys[:12],2))+list(combinations(keys[:8],3))
    if keys:trials.append(tuple(keys))
    profiles=[];unique=[]
    for ix in dict.fromkeys(trials):
        counts=Counter(tuple(typed(r[i]) for i in ix) for r in rows if all(r[i] is not None for i in ix));eligible=sum(counts.values());dup=eligible-len(counts)
        p=dict(View=v,Columns=[cols[i] for i in ix],Eligible_Rows=eligible,Null_Key_Rows=n-eligible,Distinct_Keys=len(counts),Duplicate_Excess=dup,Maximum_Multiplicity=max(counts.values(),default=0),Unique_Complete=bool(n and eligible==n and dup==0));profiles.append(p)
        if p['Unique_Complete']:unique.append(p['Columns'])
    measures=[];repeats=[]
    for j,col in enumerate(cols):
        nonnull=sum(r[j] is not None for r in rows);num=sum(numeric(r[j]) for r in rows);kind=classify(col)
        measures.append(dict(View=v,Column=col,Rows=n,Null_Rows=n-nonnull,Numeric_Parseable=num,NonNumeric_Nonnull=nonnull-num,Classification=kind,Aggregation_Approved=False,Recommended_Default='Do not sum without approved grain, unit and business policy'))
        if not num or kind in ('identifier_or_dimension','unclassified'):continue
        for i in keys:
            if i==j:continue
            groups=defaultdict(Counter)
            for r in rows:
                if r[i] is not None and numeric(r[j]):groups[typed(r[i])][typed(r[j])]+=1
            repeated=sum(1 for g in groups.values() if len(g)==1 and sum(g.values())>1)
            if repeated:repeats.append(dict(View=v,Parent_Candidate=cols[i],Measure=col,Constant_Repeated_Groups=repeated,Repeated_Rows=sum(sum(g.values()) for g in groups.values() if len(g)==1 and sum(g.values())>1),Interpretation='Possible repeated measure; not proof of header-level duplication'))
    temporal=[x for x in cols if re.search(r'date|year|month|week|period|timestamp',x,re.I)]
    return dict(View=v,Rows=n,Columns=cols,Exact_Duplicate_Excess=n-len(full),Duplicate_Groups=sum(x>1 for x in full.values()),Candidate_Keys_Tested=len(profiles),Unique_Complete_Candidates=unique,Grain_Certified=False,Temporal_Fields=temporal,Temporal_Compatibility_Approved=False),profiles,measures,repeats

def review(risks,exceptions):
    rr=[];ee=[]
    for r in risks:
        j,a,b=r['Joined_Rows'],r['Left_Group_Rows_Summed'],r['Right_Group_Rows_Summed'];flag=j>a or j>b
        if flag!=r['Potential_Fanout']:raise ValueError('Fanout flag mismatch')
        rr.append(dict(r,Left_Repetition=j/a if a else None,Right_Repetition=j/b if b else None,Review='Block direct fact join; aggregate separately at validated shared grain' if flag else 'No observed fanout in tested path; not join approval',Review_Approved=False))
    for r in exceptions:
        tags=[k for k in ('Null_Key_Rows','Orphan_Rows','Multi_Match_Child_Rows','Parent_Duplicate_Excess') if r[k]]
        if not tags:raise ValueError('Empty exception profile')
        ee.append(dict(r,Exception_Types=tags,Review='Resolve optionality, mapping and cardinality before integration',Resolved=False))
    return rr,ee

def selftest():
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript("CREATE TABLE t(OrderID TEXT,LineID TEXT,Total TEXT,Rate TEXT); INSERT INTO t VALUES ('a','1','10','0.2'),('a','2','10','0.2'),('a','2','10','0.2'),(NULL,'3','5','0.1');")
        a,p,m,r=assess_view(c,dict(View='t',Columns=['OrderID','LineID','Total','Rate'],Rows=4,Candidate_Grain_Fields=['OrderID','LineID']))
        assert a['Exact_Duplicate_Excess']==1 and not a['Unique_Complete_Candidates']
        assert next(x for x in p if x['Columns']==['OrderID'])['Null_Key_Rows']==1
        assert any(x['Measure']=='Total' and x['Constant_Repeated_Groups']==1 for x in r)
        assert next(x for x in m if x['Column']=='Rate')['Classification']=='non_additive_candidate'
    print('4 synthetic assertions passed')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';out=root/'Backups'/'Enterprise_Grain_Assessment_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};initial=None;error=None;paths={}
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        for script,folder,run,pin,count,files,flag,ready in HISTORY:
            base=root/'Backups'/folder/run;paths[script]=base;p=base/'summary.json';before[p]=sha(p);check(script+' summary fingerprint',before[p]==pin);s=load(p)
            check(script+' acceptance',s['Script']==script and s['Controls_Assessed']==s['Controls_Passed']==count and s['Controls_Failed']==0 and s[flag] is True and s[ready] is True and s['Production_SHA256']==DB and s['Execution_Error'] is None and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False and len(s['Report_SHA256'])==files)
            for n,h in s['Report_SHA256'].items():
                check('Safe report '+script+'/'+n,Path(n).name==n and '/' not in n and '\\' not in n and n.endswith('.json'));p=base/n;before[p]=sha(p);check('Fingerprint '+script+'/'+n,before[p]==h)
            ctl=load(base/'controls.json');check(script+' control register',len(ctl)==len({r['ID'] for r in ctl})==count and all(r['Status']=='PASS' for r in ctl))
        a,b=paths['54A'],paths['54B'];check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic tests',True)
        catalog=load(a/'enterprise_view_catalog.json');decl=load(b/'declared_relationship_profiles.json');cand=load(b/'candidate_relationship_profiles.json');risks=load(b/'shared_parent_join_risks.json');exceptions=load(b/'relationship_exceptions.json')
        check('Relationship inventory',len(decl)==98 and len(cand)==103);check('Risk inventory',len(risks)==600 and sum(r['Potential_Fanout'] for r in risks)==397);check('Exception inventory',len(exceptions)==49 and exceptions==[r for r in decl+cand if any(r[k] for k in ('Null_Key_Rows','Orphan_Rows','Multi_Match_Child_Rows','Parent_Duplicate_Excess'))]);rr,ee=review(risks,exceptions);reports['fanout_review.json']=rr;reports['relationship_exception_review.json']=ee
        gov=load(b/'governance.json');check('Governance retained',gov==load(a/'enterprise_governance_register.json') and all(r['Approved'] is False for r in gov));reports['governance.json']=gov
        views=[];grains=[];measures=[];repeats=[]
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master').fetchall();check('Schema inventory',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':242});check('Catalog SQL',len(catalog)==242 and {r['View']:r['SQL'] for r in catalog}=={n:s for t,n,s in schema if t=='view'})
            for entry in catalog:
                v,g,m,r=assess_view(c,entry);views.append(v);grains.extend(g);measures.extend(m);repeats.extend(r);check('View grain assessment '+v['View'],len(m)==len(v['Columns']))
            check('Complete view coverage',len(views)==len({r['View'] for r in views})==242)
        reports.update({'view_grain_summary.json':views,'candidate_grain_profiles.json':grains,'measure_additivity.json':measures,'repeated_measure_diagnostics.json':repeats,'temporal_assessment.json':[dict(View=r['View'],Fields=r['Temporal_Fields'],Compatibility_Approved=False,Rule='Validate calendar, cutoff, period boundaries and snapshot versus flow before combining') for r in views],'aggregation_safeguards.json':{'Default':'No automatic SUM or fact-to-fact joins','Rules':['Aggregate each fact independently at validated common grain','Use validated dimensions; do not infer business keys from uniqueness','Recompute ratios from approved numerator and denominator','Do not sum snapshots across time','Keep currency, units, date basis and governance explicit','Never deduplicate without business rule']},'methodology.json':{'Grain':'Typed exact Python equality; NULL excluded from eligible key tests; bounded candidate combinations; no exhaustive key search','Measures':'Name-based provisional classification and Decimal parseability; no unit or semantic approval','Repeated_values':'Constant numeric values within candidate key groups are diagnostic only','Temporal':'Field inventory only; no calendar compatibility certification','Risk_review':'Reclassifies authenticated 54B grouped join metrics; no new exhaustive view-to-view joins','Memory':'One full view materialized at a time; runtime and RAM depend on view size'}})
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('view_grain_summary.json',[]))==242 and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='54C',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Grain_Assessment_Passed=passed,Ready_For_Reconciliation=passed,Views_Assessed=len(reports.get('view_grain_summary.json',[])),Candidate_Grains_Tested=len(reports.get('candidate_grain_profiles.json',[])),Measure_Columns_Profiled=len(reports.get('measure_additivity.json',[])),Fanout_Assessments_Reviewed=len(reports.get('fanout_review.json',[])),Potential_Fanout_Reviewed=sum(r['Potential_Fanout'] for r in reports.get('fanout_review.json',[])),Relationship_Exceptions_Reviewed=len(reports.get('relationship_exception_review.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
