"""52G v1.0: evidence-based technical closure and read-only coverage refresh."""
import argparse, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from collections import Counter, defaultdict
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DEV='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
OLD='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
HISTORY=[('Supplementary_Commercial_SQL_Implementation_Runs', '20261214_182351_130555', '5A225FC443922B650376CC01F7183FBC2B38A8568708279C7AA34F3496185CB4', 8), ('Commercial_Independent_Validation_Runs', '20261214_183137_033211', '6A4E0C7848C7873C1ED7DF12F1651793B3CF9F59066ADA12BE250C9B0819E710', 6), ('Commercial_Supplementary_Regression_Runs', '20261214_185401_240888', 'FDE9E7E7794F2B62F1DECE13D57FDEDF6F312A10E456E3320E8CC9D40EF35B75', 4), ('Supplementary_Commercial_Production_Promotion_Runs', '20261214_192121_576410', '0B1B742CCC36AB0C0733191EAE1D3789FC0CC91202B6A1E18AD0B0D0A8FC7761', 7), ('Supplementary_Commercial_Production_Promotion_Runs', '20261214_193537_897557', 'D6075D6819295DD1B040514F9A9AE95DD77D3AC234E13805E409D096D9A76797', 7), ('Commercial_Post_Promotion_Validation_Runs', '20261214_194919_501906', 'E1B57774C86FC32FB17C71190176B578D728BDDC9A7B228BEE798873609FF157', 8)]
DEPTS={'fin':32,'sales':50,'prc':20,'mfg':24,'inv':25,'hr':25,'payroll':26,'service':16}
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
    out=root/'Backups'/'Supplementary_Commercial_Technical_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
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
        impl,ind,regfolder,reh,commit,f=folders
        check('Approval chain',load(impl/'summary.json')['Implementation_Passed'] and load(ind/'summary.json')['Independent_Validation_Passed'] and load(regfolder/'summary.json')['Regression_Validation_Passed'] and load(reh/'summary.json')['Promotion_Rehearsal_Passed'] and load(commit/'summary.json')['Production_Promoted'])
        check('52F closure approval',s['Script']=='52F' and s['Post_Promotion_Validation_Passed'] and s['Ready_For_Technical_Closure'] and s['Controls_Assessed']==s['Controls_Passed']==562 and s['Views_Validated']==30 and s['Cells_Compared']==421420 and s['Regression_Views']==218 and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved'])
        ctl=load(f/'controls.json');check('562 control records',len(ctl)==562 and len({r['Control'] for r in ctl})==562 and all(r['Status']=='PASS' for r in ctl))
        tv=load(f/'table_validation.json');vv=load(f/'view_validation.json');reg=load(f/'regression.json');precision=load(f/'precision.json');pres=load(f/'preservation.json');defs=load(impl/'implemented_definitions.json');names={r['View'] for r in defs}
        check('Table evidence',len(tv)==len({r['Table'] for r in tv})==85 and all(r['Exact'] for r in tv) and sum(r['Rows'] for r in tv)==2270350)
        check('View evidence',len(vv)==len(names)==len(defs)==30 and {r['View'] for r in vv}==names and all(r['Exact'] and r['Passed'] and r['Cells']==r['Rows']*r['Columns'] for r in vv) and sum(r['Cells'] for r in vv)==421420 and sum(r['Rows'] for r in vv)==64117)
        check('Regression evidence',len(reg)==len({r['View'] for r in reg})==218 and all(r['Passed'] for r in reg) and sum(r['Existing'] for r in reg)==188 and {r['View'] for r in reg if not r['Existing']}==names)
        check('Precision evidence',len(precision)==20 and precision==load(ind/'precision.json') and sum(r['Values'] for r in precision)==86507)
        check('Historical preservation evidence',len(pres)==len({r['File'] for r in pres})==115 and all(r['Before_SHA256']==r['After_SHA256'] and r['Unchanged'] for r in pres))
        for r in pres:
            p=Path(r['File']);check('Preserved '+str(p),p in before and before[p]==r['After_SHA256'])
        gov=load(f/'governance.json');check('Governance retained',gov==load(commit/'governance.json') and len(gov)==16 and sum(r['Status'] is True for r in gov)==2);reports['governance.json']=gov
        backup=commit/'enterprise_business_health_before_supplementary_commercial.db';candidate=commit/'production_candidate.db';development=root/'Development'/'enterprise_business_health_supplementary_commercial_20261214_182351_130555_dev.db';operational=[prod,backup,candidate,development]
        check('Operational fingerprints',before[backup]==OLD and all(before[p]==DEV for p in (prod,candidate,development)));check('Operational journal absence',all(clean(p) for p in operational))
        reports['promotion_status.json']=dict(Current_Production_Promoted=True,Production_SHA256=DEV,Business_KPIs_Certified=0,Public_Release_Approved=False)
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall();check('Schema totals',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':218});views={n:sql for t,n,sql in schema if t=='view'};tables={n for t,n,sql in schema if t=='table' and not n.startswith('audit_')};check('Department counts',Counter(v.split('_')[1] for v in views)==DEPTS);check('Approved SQL',all(views.get(r['View'],'').strip().rstrip(';')==r['SQL'].strip().rstrip(';') for r in defs));check('Regression inventory',set(views)=={r['View'] for r in reg})
            restrictions=c.execute('SELECT * FROM vw_sales_commercial_governance').fetchall();check('Commercial governance restrictions',len(restrictions)==6 and all(r[1]==0 for r in restrictions));reports['commercial_governance.json']=[list(r) for r in restrictions]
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
            remaining=sorted(t for t in tables if not bytable[t]);expected={'RoughCutCapacityPlan'};check('Remaining table scope',set(remaining)==expected)
            reports['production_baseline.json']=dict(Production_SHA256=DEV,Tables=85,Business_Tables=82,Business_Records=2270230,Business_Columns=922,Indexes=82,Views=218,Supplementary_Commercial_Views=30,Department_View_Counts=DEPTS,Tables_Referenced=82-len(remaining),Columns_Referenced=sum(bool(v) for v in bycol.values()),Remaining_Tables=remaining,Remaining_Records=sum(counts[t] for t in remaining))
        reports['methodology.json']=dict(Method='Authenticated historical evidence, live read-only schema and count checks, SQLite EXPLAIN authorizer source references',Limitations=['Coverage means observed compiled references, not semantic lineage or KPI completeness','Historical commercial cell reconciliation is authenticated, not repeated','Historical journals hashed without opening','Currency, accounting policy, business certification and public release remain unapproved'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent',bool(operational) and all(clean(p) for p in operational))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'production_baseline.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='52G',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Technical_Closure_Passed=passed,Ready_For_Manufacturing_Capacity_Source_Assessment=passed,Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
