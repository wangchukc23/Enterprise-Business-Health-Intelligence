"""54F: read-only enterprise technical closure; no KPI approval."""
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
HISTORY.append(('54C','Enterprise_Grain_Assessment_Runs','20261215_204714_796585','4576C3B56683B465A45B6B7FE9D324B87FEC1DEBB3A91468DE68E8E29A43B47A',323,12,'Grain_Assessment_Passed','Ready_For_Reconciliation'))

HISTORY.append(('54D','Enterprise_Reconciliation_Runs','20261215_213227_863127','4D88F04305ADEB88BF5056EE205C5DCE740BD217B841F5CE8D5EB6910E3AE648',127,13,'Reconciliation_Passed','Ready_For_Independent_Validation'))
HISTORY.append(('54E','Enterprise_Independent_Validation_Runs','20261215_213852_123370','DEA37E68005B39C6948B7971B58095FDF1F5A4E69B2A8119521781C16E2D7769',11848,14,'Independent_Validation_Passed','Ready_For_Technical_Closure'))
def trace(c,v):
    reads=set()
    def auth(action,t,col,db,ctx):
        if action==sqlite3.SQLITE_READ:reads.add((t or '',col or '',ctx or ''))
        return sqlite3.SQLITE_OK
    c.set_authorizer(auth)
    try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
    finally:c.set_authorizer(None)
    return reads

def selftest():
    with closing(sqlite3.connect(':memory:',cached_statements=0)) as c:
        c.executescript('CREATE TABLE t(a,b);CREATE VIEW v AS SELECT a FROM t;')
        assert any(t=='t' and k=='a' for t,k,_ in trace(c,'v'))
        assert not any(t=='t' and k=='b' for t,k,_ in trace(c,'v'))
    print('Synthetic coverage tests passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';out=root/'Backups'/'Enterprise_Technical_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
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
        a,b,g,h,e=(paths[x] for x in ('54A','54B','54C','54D','54E'))
        check('Historical totals',sum(x[4] for x in HISTORY)==13235 and sum(x[5] for x in HISTORY)==69)
        check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic tests',True)
        gov=load(a/'enterprise_governance_register.json');check('Governance retained',all(load(x/'governance.json')==gov for x in (b,g,h,e)) and all(r['Approved'] is False for r in gov));reports['governance.json']=gov
        catalog=load(a/'enterprise_view_catalog.json');decl=load(b/'declared_relationship_profiles.json');cand=load(b/'candidate_relationship_profiles.json');risks=load(b/'shared_parent_join_risks.json');exceptions=load(b/'relationship_exceptions.json');grains=load(g/'candidate_grain_profiles.json');measures=load(g/'measure_additivity.json');views=load(g/'view_grain_summary.json')
        check('Historical populations',tuple(map(len,(catalog,decl,cand,risks,exceptions,grains,measures,views)))==(242,98,103,600,49,7074,2524,242))
        for name,data in [('relationship',decl+cand),('fanout',risks),('grain',grains),('measure',measures),('view',views)]:check('Independent evidence agreement '+name,load(e/(name+'_validation.json'))==data)
        check('Fanout and exceptions',sum(r['Potential_Fanout'] for r in risks)==397 and exceptions==[r for r in decl+cand if any(r[k] for k in ('Null_Key_Rows','Orphan_Rows','Multi_Match_Child_Rows','Parent_Duplicate_Excess'))])
        check('No relationship or grain approval',all(r['Business_Approved'] is False for r in decl+cand+risks) and all(r['Grain_Certified'] is False for r in views) and all(r['Aggregation_Approved'] is False for r in measures))
        reports['fanout_restrictions.json']=[r for r in risks if r['Potential_Fanout']];reports['relationship_exceptions.json']=exceptions
        reports['grain_register.json']=grains;reports['measure_register.json']=measures;reports['repeated_measure_diagnostics.json']=load(g/'repeated_measure_diagnostics.json');reports['aggregation_safeguards.json']=load(g/'aggregation_safeguards.json')
        reports['policy_blockers.json']=load(h/'policy_blockers.json');check('Policy blockers retained',reports['policy_blockers.json']==load(e/'policy_blockers.json') and all(r['Approved'] is False for r in reports['policy_blockers.json']))
        old=load(h/'reconciliation_summary.json');new=load(e/'reconciliation_validation.json');details=load(h/'reconciliation_details.json');check('Reconciliation inventory',len(old)==len(new)==len(details)==18 and len({r['Module'] for r in old})==18)
        for r in new:
            o=next(x for x in old if x['Module']==r['Module']);d=details[r['Module']];check('Reconciliation evidence '+r['Module'],o['Approved'] is False and all(o[k]==v for k,v in r.items() if k!='Groups') and r['Groups']==len(d) and r['Status_Counts']==dict(Counter(x['Status'] for x in d)) and r['Comparable_Net_Difference']==sum(x['Difference_Units'] for x in d if x['Difference_Units'] is not None) and r['Comparable_Absolute_Difference']==sum(abs(x['Difference_Units']) for x in d if x['Difference_Units'] is not None))
        reports['reconciliation_register.json']=old;del details
        gl=load(h/'ledger_document_reconciliation.json');check('Ledger evidence',len(gl)==263006 and sum(r['Rows'] for r in gl)==815921 and load(e/'ledger_validation.json')==dict(Groups=263006,Rows=815921,Passed=True));reports['ledger_summary.json']=dict(Groups=len(gl),Rows=sum(r['Rows'] for r in gl),Status_Counts=dict(Counter(r['Status'] for r in gl)));del gl
        cap=load(h/'capacity_grain_diagnostic.json');check('Capacity evidence',cap==load(e/'capacity_validation.json') and len(cap)==804 and sum(r['Rows'] for r in cap)==55051);reports['capacity_register.json']=cap
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master').fetchall();check('Schema',Counter(x[0] for x in schema)=={'table':85,'index':82,'view':242});check('Catalog SQL',{x['View']:x['SQL'] for x in catalog}=={n:s for t,n,s in schema if t=='view'})
            tables=[];cols={};bytable=defaultdict(set);bycol=defaultdict(set);observed=[];vr=[]
            for t,n,_ in sorted(schema):
                if t!='table' or n.startswith('audit_'):continue
                rows=c.execute('SELECT count(*) FROM '+q(n)).fetchone()[0];cols[n]=[r[1] for r in c.execute('PRAGMA table_info('+q(n)+')')];tables.append(dict(Table=n,Rows=rows,Columns=len(cols[n])))
            check('Business population',len(tables)==82 and sum(x['Rows'] for x in tables)==2270230 and sum(x['Columns'] for x in tables)==922 and tables==load(e/'table_validation.json'));reports['table_validation.json']=tables
            for entry in catalog:
                v=entry['View'];reads=trace(c,v)
                for t,col,ctx in reads:
                    observed.append((v,t,col,ctx))
                    if t in cols:
                        bytable[t].add(v)
                        if col in cols[t]:bycol[t,col].add(v)
                cur=c.execute('SELECT * FROM '+q(v));names=[x[0] for x in cur.description];n=sum(1 for _ in cur);check('View execution '+v,names==entry['Columns'] and n==entry['Rows']);vr.append(dict(View=v,Rows=n,Columns=names,Department=entry['Department']))
            check('Observed read agreement',set(observed)=={(r['Root_View'],r['Object'],r['Column'],r['Context']) for r in load(a/'observed_reads.json')})
            check('Coverage',len(bytable)==82 and len(bycol)==805);check('Department counts',Counter(r['Department'] for r in vr)==dict(fin=32,sales=50,prc=20,mfg=48,inv=25,hr=25,payroll=26,service=16))
            reports['view_validation.json']=vr;reports['column_coverage.json']=[dict(Table=t,Column=k,Views=sorted(bycol.get((t,k),set()))) for t in sorted(cols) for k in cols[t]]
            check('Column coverage agreement',reports['column_coverage.json']==load(a/'column_coverage.json'))
            reports['production_baseline.json']=load(a/'production_baseline.json');check('Baseline agreement',reports['production_baseline.json']['Production_SHA256']==DB and reports['production_baseline.json']['Columns_Referenced']==805 and reports['production_baseline.json']['Tables_Referenced']==82)
        reports['kpi_eligibility_register.json']=[dict(View=r['View'],Column=r['Column'],Classification=r['Classification'],Eligibility='DESIGN_REVIEW_ONLY' if r['Classification']=='additive_candidate_requires_grain_and_policy' else 'RESTRICTED_PENDING_SEMANTIC_REVIEW',Approved=False,Required='Validate grain, units, date basis, policy, lineage and reconciliation before KPI use') for r in measures]
        reports['methodology.json']=dict(Scope='Technical closure only; authenticated historical evidence plus live source counts, full view execution and compiled reference coverage',Limitations=['Repeated measure diagnostics authenticated only, not independently reconstructed','No business semantic or accounting policy certification','Candidate grain and additivity not approved','No public release or KPI certification','Historical control counts are cumulative, not unique business tests'],Next='Stage 55 KPI design and governance review only')
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('kpi_eligibility_register.json',[]))==2524 and len(reports.get('view_validation.json',[]))==242 and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='54F',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Technical_Closure_Passed=passed,Ready_For_KPI_Framework=passed,Historical_Controls=13235,Historical_Reports=69,Views_Validated=len(reports.get('view_validation.json',[])),KPI_Candidates_Reviewed=len(reports.get('kpi_eligibility_register.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
