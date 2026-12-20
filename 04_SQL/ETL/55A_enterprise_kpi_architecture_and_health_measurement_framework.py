"""55A: authenticated, read-only KPI architecture; no business certification."""
import argparse, csv, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from collections import Counter
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='4A049CECA13D73E9CEE6D30C3DA1279B3ECF2CE90AFF34C2779BE33B0374C5CF'
DB='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
RUN='20261216_041824_283737'
DEPTS={'fin':(32,'Finance',['Profitability','Liquidity','Cost efficiency','Financial stability','Budget performance']), 'sales':(50,'Sales and Commercial',['Revenue performance','Customer performance','Fulfilment','Pricing effectiveness','Returns']), 'prc':(20,'Procurement',['Supplier reliability','Purchasing efficiency','Delivery performance','Payment management']), 'mfg':(48,'Manufacturing',['Production attainment','Capacity utilization','Productivity','Cost variance']), 'inv':(25,'Inventory',['Availability','Movement efficiency','Shortage exposure','Replenishment effectiveness']), 'hr':(25,'Human Resources',['Workforce stability','Attendance','Productivity','Overtime']), 'payroll':(26,'Payroll',['Compensation efficiency','Payment accuracy','Labour cost','Liability management']), 'service':(16,'Service Management',['Service contribution','Billing efficiency','Resource utilization','Service delivery'])}
FILES=set('governance fanout_restrictions relationship_exceptions grain_register measure_register repeated_measure_diagnostics aggregation_safeguards policy_blockers reconciliation_register ledger_summary capacity_register table_validation view_validation column_coverage production_baseline kpi_eligibility_register methodology preservation controls'.split())
FILES={x+'.json' for x in FILES}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(tuple(x+y for x in ('.db','.sqlite','.sqlite3') for y in ('','-journal','-wal','-shm')))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def classify(r):
    k=r['Classification']
    if k=='additive_candidate_requires_grain_and_policy':return 'DESIGN_REVIEW_ONLY'
    return 'RESTRICTED_PENDING_SEMANTIC_REVIEW'
def trace(c,v):
    reads=set()
    def auth(a,t,k,d,ctx):
        if a==sqlite3.SQLITE_READ:reads.add((t,k))
        return sqlite3.SQLITE_OK
    c.set_authorizer(auth)
    try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
    finally:c.set_authorizer(None)
    return reads
def selftest():
    assert classify({'Classification':'additive_candidate_requires_grain_and_policy'})=='DESIGN_REVIEW_ONLY'
    for k in ('unknown','non_additive_candidate','identifier_or_dimension','semi_additive_or_repeated_candidate'):assert classify({'Classification':k})=='RESTRICTED_PENDING_SEMANTIC_REVIEW'
    with closing(sqlite3.connect(':memory:',cached_statements=0)) as c:
        c.executescript('CREATE TABLE t(a,b); CREATE VIEW v AS SELECT a FROM t;')
        assert ('t','a') in trace(c,'v') and ('t','b') not in trace(c,'v')
    assert sum(x[0] for x in DEPTS.values())==242
    print('Synthetic tests passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';base=root/'Backups'/'Enterprise_Technical_Closure_Runs'/RUN
    out=root/'Backups'/'Enterprise_KPI_Architecture_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};initial=None;error=None
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:05}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        p=base/'summary.json';before[p]=sha(p);check('54F summary fingerprint',before[p]==PIN);s=load(p)
        check('54F acceptance',s['Script']=='54F' and s['Version']=='1.0' and s['Controls_Assessed']==s['Controls_Passed']==443 and s['Controls_Failed']==0 and s['Technical_Closure_Passed'] is True and s['Ready_For_KPI_Framework'] is True and s['Historical_Controls']==13235 and s['Historical_Reports']==69 and s['Views_Validated']==242 and s['KPI_Candidates_Reviewed']==2524 and s['Production_SHA256']==DB and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False and s['Database_Write_Operations_Performed']==0 and s['Execution_Error'] is None)
        check('Exact manifest',set(s['Report_SHA256'])==FILES)
        evidence=[]
        for n,h in sorted(s['Report_SHA256'].items()):
            p=base/n;before[p]=sha(p);check('Fingerprint '+n,before[p]==h);evidence.append(dict(File=n,SHA256=h))
        reports['authenticated_evidence.json']=evidence
        ctl=load(base/'controls.json');check('443 historical controls',len(ctl)==len({r['ID'] for r in ctl})==443 and all(r['Status']=='PASS' for r in ctl))
        check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic tests',True)
        gov=load(base/'governance.json');block=load(base/'policy_blockers.json');check('Governance retained',bool(gov) and bool(block) and all(r['Approved'] is False for r in gov+block))
        for n in ('governance','policy_blockers','fanout_restrictions','relationship_exceptions','grain_register','aggregation_safeguards','repeated_measure_diagnostics','reconciliation_register','ledger_summary','capacity_register'):
            reports[n+'.json']=load(base/(n+'.json'))
        check('Risk populations',len(reports['fanout_restrictions.json'])==397 and len(reports['relationship_exceptions.json'])==49 and len(reports['grain_register.json'])==7074 and len(reports['reconciliation_register.json'])==18 and len(reports['capacity_register.json'])==804)
        check('Reconciliation not approved',all(r['Approved'] is False for r in reports['reconciliation_register.json']))
        baseline=load(base/'production_baseline.json');views=load(base/'view_validation.json');tables=load(base/'table_validation.json');coverage=load(base/'column_coverage.json')
        check('Baseline evidence',baseline['Production_SHA256']==DB and baseline['Tables_Referenced']==82 and baseline['Columns_Referenced']==805)
        vc={r['View']:r for r in views};check('View catalog',len(views)==len(vc)==242 and Counter(r['Department'] for r in views)=={k:v[0] for k,v in DEPTS.items()})
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();check('Schema',Counter(t for t,n in schema)=={'table':85,'index':82,'view':242});check('View names',set(vc)=={n for t,n in schema if t=='view'})
            actual=[];cols={}
            for t,n in sorted(schema):
                if t=='table' and not n.startswith('audit_'):
                    cols[n]=[r[1] for r in c.execute('PRAGMA table_info('+q(n)+')')];actual.append(dict(Table=n,Rows=c.execute('SELECT count(*) FROM '+q(n)).fetchone()[0],Columns=len(cols[n])))
            check('Source population',actual==tables and len(actual)==82 and sum(r['Rows'] for r in actual)==2270230 and sum(r['Columns'] for r in actual)==922)
            bycol={};bytable=set()
            for v,r in vc.items():
                names=[x[0] for x in c.execute('SELECT * FROM '+q(v)+' LIMIT 0').description];check('View structure '+v,names==r['Columns'])
                for t,k in trace(c,v):
                    if t in cols:
                        bytable.add(t)
                        if k in cols[t]:bycol.setdefault((t,k),set()).add(v)
            actualcov=[dict(Table=t,Column=k,Views=sorted(bycol.get((t,k),set()))) for t in sorted(cols) for k in cols[t]]
            check('Observed coverage',len(bytable)==82 and len(bycol)==805 and actualcov==coverage)
        reports['production_baseline.json']=baseline
        measures=load(base/'measure_register.json');eligible=load(base/'kpi_eligibility_register.json');key=lambda r:(r['View'],r['Column']);em={key(r):r for r in eligible};mm={key(r):r for r in measures}
        check('Candidate population',len(measures)==len(eligible)==len(em)==len(mm)==2524 and set(em)==set(mm))
        rows=[]
        for k,m in mm.items():
            e=em[k];v,col=k;status=classify(m)
            check('Candidate '+v+'.'+col,v in vc and col in vc[v]['Columns'] and m['Aggregation_Approved'] is False and e['Approved'] is False and e['Classification']==m['Classification'] and e['Eligibility']==status)
            rows.append(dict(View=v,Column=col,Department=vc[v]['Department'],Classification=m['Classification'],Eligibility=status,Approved=False,Score_Eligible=False,Required=e['Required'],Formula=None,Unit=None,Reporting_Grain=None,Target=None,Weight=None))
        reports['candidate_assessment.json']=rows
        reports['department_framework.json']=[dict(Department=k,Name=name,Views=n,Proposed_Dimensions=d,Candidates=sum(r['Department']==k for r in rows),Eligibility_Counts=dict(Counter(r['Eligibility'] for r in rows if r['Department']==k)),Approved=False) for k,(n,name,d) in DEPTS.items()]
        reports['eligibility_summary.json']=dict(Total=len(rows),By_Eligibility=dict(Counter(r['Eligibility'] for r in rows)),By_Classification=dict(Counter(r['Classification'] for r in rows)),Score_Eligible=0)
        reports['health_architecture.json']=dict(Status='PROPOSED_ONLY',Approved=False,Layers=['Authenticated sources','KPI dictionary and source mapping','Grain and policy validation','KPI calculation','Normalization and thresholds','Departmental scoring','Enterprise scoring','Sensitivity analysis','Executive recommendations'],Normalization='Proposed bounded 0–100 scale with KPI-specific direction and approved anchors; no anchors assigned',Department_Score='Proposed weighted mean of eligible normalized KPIs; weights nonnegative and sum to one',Enterprise_Score='Proposed weighted mean of eligible department scores; weights nonnegative and sum to one',Missing_Data='No zero substitution; report coverage separately; suppress score until approved minimum coverage and critical KPI rules are met',Weights=None,Thresholds=None,Score=None,Double_Counting='Review overlapping HR/payroll and other cross-department metrics before weighting',Required=['Business definition','Source lineage','Grain','Units and currency','Period and cutoff','Numerator and denominator','Null and zero handling','Aggregation policy','Reconciliation','Direction','Targets','Weight','Owner and approval'])
        reports['methodology.json']=dict(Scope='Architecture only; inherited classification, live schema and source coverage checks',Limitations=['54F historical authentication is relied upon for earlier reports; not rehashed directly','No full view output reconstruction in 55A','Name-based classification is not semantic validation','No KPI formula, target, weight or score approved','No company performance conclusions'],Next='55B departmental KPI dictionary and mathematical definitions')
        check('No score or approval',all(not r['Approved'] and not r['Score_Eligible'] for r in rows))
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2,ensure_ascii=False),encoding='utf-8')
        rows=reports.get('candidate_assessment.json',[])
        if rows:
            with (out/'candidate_assessment.csv').open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        passed=error is None and len(rows)==2524 and all(r['Status']=='PASS' for r in controls)
        manifest={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}
        summary=dict(Script='55A',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Architecture_Passed=passed,Ready_For_KPI_Dictionary=passed,Historical_Reports_Authenticated=len(reports.get('authenticated_evidence.json',[])),Candidates_Assessed=len(rows),Department_Frameworks=len(reports.get('department_framework.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Health_Scores_Calculated=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=manifest)
        (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
