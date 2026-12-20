"""51G v1.0: evidence-based technical closure and read-only coverage refresh."""
import argparse, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from collections import Counter, defaultdict
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DEV='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
OLD='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
HISTORY=[('Supplementary_Financial_SQL_Implementation_Runs','20261213_205425_640537','A18C548F005B56254BD389F514A6883BEE338B3080B42FD80C54D85C07C4B6F3',8),('Supplementary_Financial_Independent_Validation_Runs','20261214_042300_823866','22CDCC527BE13FFEDA77239F45947BAEB54489CD78155131640FD9A84292EE69',8),('Supplementary_Financial_Production_Promotion_Runs','20261214_043214_327314','FAFCBD522D602FE90BB254876E365D05222CD64D9743A9D1508CCA9795F627E2',7),('Supplementary_Financial_Production_Promotion_Runs','20261214_045226_758783','770F0A1D7C62B32C227D24C271B0A779996DD0B673AE5F8996BCBC8C79C9B741',7),('Supplementary_Financial_Post_Promotion_Validation_Runs','20261214_051253_819691','96D4102AEB9A2AB75FB9EE5CDC77002186AA3D5298B0C41A579798F70CAC1717',10)]
DEPTS={'fin':32,'sales':20,'prc':20,'mfg':24,'inv':25,'hr':25,'payroll':26,'service':16}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm'))}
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
    out=root/'Backups'/'Supplementary_Financial_Technical_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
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
        impl,ind,reh,commit,f=folders
        check('Approval chain',load(impl/'summary.json')['Implementation_Passed'] and load(ind/'summary.json')['Independent_Validation_Passed'] and load(reh/'summary.json')['Promotion_Rehearsal_Passed'] and load(commit/'summary.json')['Production_Promoted'])
        check('51F closure approval',s['Script']=='51F' and s['Post_Promotion_Validation_Passed'] and s['Ready_For_Technical_Closure'] and s['Controls_Assessed']==s['Controls_Passed']==527 and s['Views_Validated']==24 and s['Cells_Validated']==707261 and s['Regression_Views']==188 and s['Production_SHA256']==DEV and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'])
        ctl=load(f/'controls.json');check('527 control records',len(ctl)==527 and len({r['Control'] for r in ctl})==527 and all(r['Status']=='PASS' for r in ctl))
        tv=load(f/'table_validation.json');vv=load(f/'view_validation.json');reg=load(f/'regression.json');precision=load(f/'precision.json');pres=load(f/'preservation.json');defs=load(impl/'implemented_definitions.json');names={r['View'] for r in defs}
        check('Table evidence',len(tv)==len({r['Table'] for r in tv})==85 and all(r['Equal'] for r in tv) and sum(r['Rows'] for r in tv)==2270350)
        check('View evidence',len(vv)==len(names)==len(defs)==24 and {r['View'] for r in vv}==names and all(r['ExactMatch'] and r['Cells']==r['Rows']*r['Columns'] for r in vv) and sum(r['Cells'] for r in vv)==707261)
        check('Regression evidence',len(reg)==len({r['View'] for r in reg})==188 and reg==load(commit/'view_validation.json'))
        check('Precision evidence',len(precision)==21 and precision==load(ind/'precision.json') and sum(r['Rows'] for r in precision)==1721565 and all(r['Nulls']==0 for r in precision))
        tests=load(f/'synthetic_tests.json');check('Helper tests',len(tests)==5 and all(r['Passed'] for r in tests))
        check('Historical preservation evidence',len(pres)==len({r['File'] for r in pres})==106 and all(r['Before_SHA256']==r['After_SHA256'] for r in pres))
        for r in pres:
            p=Path(r['File']);check('Preserved '+str(p),p in before and before[p]==r['After_SHA256'])
        gov=load(f/'governance.json');status=load(f/'promotion_status.json');check('Governance retained',gov==load(commit/'governance.json') and len(gov)==16 and sum(r['Status'] is True for r in gov)==2 and status['Current_Production_Promoted'] and status['Historical_Governance_Flag_Retained'] and status['Production_SHA256']==DEV and status['Business_KPIs_Certified']==0 and not status['Public_Release_Approved']);reports['governance.json']=gov;reports['promotion_status.json']=status
        backup=commit/'enterprise_business_health_before_supplementary_financial.db';candidate=commit/'production_candidate.db';development=root/'Development'/'enterprise_business_health_supplementary_financial_20261213_205425_640537_dev.db';operational=[prod,backup,candidate,development]
        check('Operational fingerprints',before[backup]==OLD and all(before[p]==DEV for p in (prod,candidate,development)));check('Operational journal absence',all(clean(p) for p in operational))
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall();check('Schema totals',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':188});views={n:sql for t,n,sql in schema if t=='view'};tables={n for t,n,sql in schema if t=='table' and not n.startswith('audit_')};check('Department counts',Counter(v.split('_')[1] for v in views)==DEPTS);check('Approved SQL',all(views.get(r['View'])==r['SQL'] for r in defs));check('Regression inventory',set(views)=={r['View'] for r in reg})
            counts={r['Table']:r['Rows'] for r in tv};cols={};bytable=defaultdict(set);bycol=defaultdict(set);vr=[]
            for t in sorted(tables):
                cols[t]=[r[1] for r in c.execute('PRAGMA table_info('+q(t)+')')];check('Source count '+t,c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0]==counts[t])
            check('Business totals',len(tables)==82 and sum(counts[t] for t in tables)==2270230 and sum(map(len,cols.values()))==922)
            for v in sorted(views):
                reads=trace(c,v);ts={t for t,col,ctx in reads if t in tables}
                for t,col,ctx in reads:
                    if t in tables:
                        bytable[t].add(v)
                        if col in cols[t]:bycol[t,col].add(v)
                vr.append(dict(View=v,Department=v.split('_')[1],Source_Tables=sorted(ts),Supplementary=v in names))
            reports['view_coverage.json']=vr;reports['table_coverage.json']=[dict(Table=t,Rows=counts[t],Columns=len(cols[t]),Referenced_Columns=sum(bool(bycol[t,col]) for col in cols[t]),Views=sorted(bytable[t])) for t in sorted(tables)];reports['column_coverage.json']=[dict(Table=t,Column=col,Views=sorted(bycol[t,col])) for t in sorted(tables) for col in cols[t]]
            remaining=sorted(t for t in tables if not bytable[t]);expected={'PriceList','PriceListLine','PriceOverrideApproval','CreditMemoLine','PromotionProgram','RoughCutCapacityPlan'};check('Remaining table scope',set(remaining)==expected)
            reports['production_baseline.json']=dict(Production_SHA256=DEV,Tables=85,Business_Tables=82,Business_Records=2270230,Business_Columns=922,Indexes=82,Views=188,Supplementary_Financial_Views=24,Department_View_Counts=DEPTS,Tables_Referenced=82-len(remaining),Columns_Referenced=sum(bool(v) for v in bycol.values()),Remaining_Tables=remaining,Remaining_Records=sum(counts[t] for t in remaining))
        reports['methodology.json']=dict(Method='Authenticated historical evidence, live read-only schema and count checks, SQLite EXPLAIN authorizer source references',Limitations=['Coverage means observed compiled references, not semantic lineage or KPI completeness','Historical financial cell reconciliation is authenticated, not repeated','Historical journals hashed without opening','Currency, accounting policy, business certification and public release remain unapproved'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent',bool(operational) and all(clean(p) for p in operational))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'production_baseline.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='51G',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Technical_Closure_Passed=passed,Ready_For_Commercial_Source_Assessment=passed,Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
