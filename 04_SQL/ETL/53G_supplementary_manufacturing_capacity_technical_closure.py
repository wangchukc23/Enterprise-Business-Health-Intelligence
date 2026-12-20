"""53G v1.0: evidence-based technical closure and read-only coverage refresh."""
import argparse, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from collections import Counter, defaultdict
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DEV='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
OLD='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
HISTORY=[('Manufacturing_Capacity_SQL_Implementation_Runs', '20261215_051948_083135', 'D9402A3948CE32B52F9CE4AB81BF36B9D11C4C8E775E2F4533F390EB09056BAD', 8), ('Manufacturing_Capacity_Corrective_SQL_Implementation_Runs', '20261215_060936_531749', '7A6F217F01AA636A99D802FE24C21797242160CAB232AC9E20582AFAE7BF4A8E', 6), ('Manufacturing_Capacity_Independent_Revalidation_Runs', '20261215_063209_879582', 'C0AF685FB5B877019753FE0A946B01BF78B20826F677E8E8A50F5EAAE9C7ADBD', 8), ('Manufacturing_Capacity_Production_Promotion_Runs', '20261215_190855_048779', '1298A57EA634DBCE133A174F75BFC11F03EE61AAFA3168BA1920115867B0085E', 7), ('Manufacturing_Capacity_Production_Promotion_Runs', '20261215_193206_465024', '91BA6B791110794C5C750B9F9C33614385588882FA9DB443BC5CC555E9F47DB2', 7), ('Manufacturing_Capacity_Post_Promotion_Validation_Runs', '20261215_195823_215062', 'F36C47C693F5A17AD764F9675C9AA158931EFAAF8414DFE2163CB4C781B73C24', 8)]
DEPTS={'fin':32,'sales':50,'prc':20,'mfg':48,'inv':25,'hr':25,'payroll':26,'service':16}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm','.sqlite3','.sqlite3-journal','.sqlite3-wal','.sqlite3-shm'))}
def trace(c,v):
    reads=set()
    def auth(action,a,b,db,context):
        if action==sqlite3.SQLITE_READ:reads.add((a or '',b or '',context or ''))
        return sqlite3.SQLITE_OK
    c.set_authorizer(auth)
    try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
    finally:c.set_authorizer(None)
    return reads

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve()
    out=root/'Backups'/'Manufacturing_Capacity_Technical_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};error=None;initial=None;operational=[];prod=root/'enterprise_business_health.db'
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)};history=[];folders=[]
        for category,run,pin,num in HISTORY:
            folder=root/'Backups'/category/run;folders.append(folder);p=folder/'summary.json';before[p]=sha(p);check('Pinned summary '+run,before[p]==pin);s=load(p)
            check('Historical success '+run,s['Controls_Failed']==0 and s['Execution_Error'] is None and len(s['Report_SHA256'])==num)
            for n,h in s['Report_SHA256'].items():
                check('Safe report name '+run+'/'+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report fingerprint '+run+'/'+n,before[p]==h)
            history.append(dict(Run=run,Script=s['Script'],Summary_SHA256=pin,Reports=num))
        reports['closure_history.json']=history
        impl,corrected,reval,reh,commit,f=folders
        check('Approval chain',load(impl/'summary.json')['Implementation_Passed'] and load(corrected/'summary.json')['Corrective_Implementation_Passed'] and load(reval/'summary.json')['Independent_Revalidation_Passed'] and load(reh/'summary.json')['Promotion_Rehearsal_Passed'] and load(commit/'summary.json')['Production_Promoted'])
        check('53F closure approval',s['Script']=='53F' and s['Post_Promotion_Validation_Passed'] and s['Ready_For_Technical_Closure'] and s['Controls_Assessed']==s['Controls_Passed']==837 and s['Views_Validated']==24 and s['Cells_Compared']==1785767 and s['Regression_Views']==218 and s['Historical_Views_Compared']==242 and s['Synthetic_Tests']==26 and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'] and s['Production_SHA256']==DEV)
        ctl=load(f/'controls.json');check('837 control records',len(ctl)==837 and len({r['ID'] for r in ctl})==837 and all(r['Status']=='PASS' for r in ctl))
        tv=load(f/'table_validation.json');vv=load(f/'view_validation.json');reg=load(f/'regression.json');precision=load(f/'precision.json');pres=load(f/'preservation.json');defs=load(corrected/'implemented_definitions.json');names={r['View'] for r in defs};hist=load(f/'historical_comparisons.json');tests=load(f/'synthetic_tests.json')
        check('Table evidence',len(tv)==len({r['Table'] for r in tv})==85 and all(r['Equal'] for r in tv) and sum(r['Rows'] for r in tv)==2270350)
        check('View evidence',len(vv)==len(names)==len(defs)==24 and {r['View'] for r in vv}==names and all(r['Passed'] and r['UnexpectedRows']==r['MissingRows']==0 for r in vv) and sum(r['Cells'] for r in vv)==1785767 and sum(r['Rows'] for r in vv)==358144)
        check('Regression evidence',len(reg)==len({r['View'] for r in reg})==218 and all(r['Passed'] for r in reg) and not names.intersection(r['View'] for r in reg))
        check('Historical evidence',len(hist)==len({r['View'] for r in hist})==242 and all(r['Passed'] for r in hist) and {r['View'] for r in hist}==names|{r['View'] for r in reg})
        check('Synthetic evidence',len(tests)==len({r['Test'] for r in tests})==26 and all(r['Passed'] for r in tests))
        check('Precision evidence',len(precision)==7 and all(r['Passed'] for r in precision) and precision==load(reval/'precision.json') and sum(r['Values'] for r in precision)==190405)
        check('Historical preservation evidence',len(pres)==len({r['File'] for r in pres})==127 and all(r['Before_SHA256']==r['After_SHA256'] and r['Unchanged'] for r in pres))
        for r in pres:
            p=Path(r['File']);before.setdefault(p,sha(p));check('Preserved '+str(p),before[p]==r['After_SHA256'])
        gov=load(corrected/'governance.json');check('Governance retained',gov==load(commit/'governance.json')==load(reh/'governance.json') and len(gov)==6 and all(v is False for v in gov.values()));reports['governance.json']=gov
        backup=commit/'enterprise_business_health_before_supplementary_manufacturing_capacity_corrected.db';candidate=commit/'production_candidate.db';development=root/'Development'/'enterprise_business_health_supplementary_manufacturing_capacity_corrected_20261215_060936_531749_dev.db';operational=[prod,backup,candidate,development]
        check('Operational fingerprints',before[backup]==OLD and all(before[p]==DEV for p in (prod,candidate,development)));check('Operational journal absence',all(clean(p) for p in operational))
        reports['promotion_status.json']=dict(Current_Production_Promoted=True,Production_SHA256=DEV,Business_KPIs_Certified=0,Public_Release_Approved=False)
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall();check('Schema totals',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':242});views={n:sql for t,n,sql in schema if t=='view'};tables={n for t,n,sql in schema if t=='table' and not n.startswith('audit_')};check('Department counts',Counter(v.split('_')[1] for v in views)==DEPTS);check('Approved SQL',all(views.get(r['View'],'').strip().rstrip(';')==r['SQL'].strip().rstrip(';') for r in defs));check('Regression inventory',set(views)=={r['View'] for r in hist})
            restrictions=c.execute('SELECT * FROM vw_mfg_capacity_governance').fetchall();check('Manufacturing governance restrictions',len(restrictions)==6 and all(r[1]==0 for r in restrictions));reports['manufacturing_governance.json']=[list(r) for r in restrictions]
            counts={r['Table']:r['Rows'] for r in tv};cols={};bytable=defaultdict(set);bycol=defaultdict(set);vr=[]
            for t in sorted(tables):
                cols[t]=[r[1] for r in c.execute('PRAGMA table_info('+q(t)+')')];check('Source count '+t,c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0]==counts[t])
            check('Business totals',len(tables)==82 and sum(counts[t] for t in tables)==2270230 and sum(map(len,cols.values()))==922)
            edges=set(); observed=[]
            for v in sorted(views):
                reads=trace(c,v);ts={t for t,col,ctx in reads if t in tables}
                for t,col,ctx in reads:
                    observed.append(dict(Root_View=v,Object=t,Column=col,Context=ctx))
                    if t in views and t!=v: edges.add((v,t))
                    if t in tables:
                        bytable[t].add(v)
                        if col in cols[t]:bycol[t,col].add(v)
                vr.append(dict(View=v,Department=v.split('_')[1],Source_Tables=sorted(ts),Supplementary=v in names))
            reports['view_coverage.json']=vr;reports['table_coverage.json']=[dict(Table=t,Rows=counts[t],Columns=len(cols[t]),Referenced_Columns=sum(bool(bycol[t,col]) for col in cols[t]),Views=sorted(bytable[t])) for t in sorted(tables)];reports['column_coverage.json']=[dict(Table=t,Column=col,Views=sorted(bycol[t,col])) for t in sorted(tables) for col in cols[t]]
            reports['observed_reads.json']=observed
            reports['view_dependencies.json']=[dict(Root_View=a,Referenced_View=b,Cross_Department=a.split('_')[1]!=b.split('_')[1]) for a,b in sorted(edges)]
            reports['shared_tables.json']=[dict(Table=t,Departments=sorted({v.split('_')[1] for v in bytable[t]})) for t in sorted(tables) if len({v.split('_')[1] for v in bytable[t]})>1]
            reports['unreferenced_columns.json']=[dict(Table=t,Column=col) for t in sorted(tables) for col in cols[t] if not bycol[t,col]]
            check('All views compiled',len(vr)==242)
            remaining=sorted(t for t in tables if not bytable[t]);expected=set();check('Remaining table scope',set(remaining)==expected)
            reports['production_baseline.json']=dict(Production_SHA256=DEV,Tables=85,Business_Tables=82,Business_Records=2270230,Business_Columns=922,Indexes=82,Views=242,Supplementary_Manufacturing_Views=24,Department_View_Counts=DEPTS,Tables_Referenced=82-len(remaining),Columns_Referenced=sum(bool(v) for v in bycol.values()),Remaining_Tables=remaining,Remaining_Records=sum(counts[t] for t in remaining))
        reports['methodology.json']=dict(Method='Authenticated historical evidence, live read-only schema and count checks, SQLite EXPLAIN authorizer source references',Limitations=['Coverage means observed compiled references, not semantic lineage or KPI completeness; view dependencies are observed root-to-reference edges, not necessarily direct edges; count(*) may have an empty column; shared tables do not establish ownership','Historical manufacturing cell reconciliation is authenticated, not repeated','Historical journals hashed without opening','Currency, accounting policy, business certification and public release remain unapproved'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent',bool(operational) and all(clean(p) for p in operational))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'production_baseline.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='53G',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Technical_Closure_Passed=passed,Ready_For_Enterprise_Analytical_Validation=passed,Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
