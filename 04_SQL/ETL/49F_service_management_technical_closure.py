"""49F v1.0: internal technical closure; standard library, no database writes."""
import argparse, datetime, hashlib, json, pathlib, sqlite3, sys
from contextlib import closing
from collections import Counter
P=pathlib.Path
ROOT=P(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
STAGES=[('49C3','Service_Management_SQL_Design_Review_Runs','20261213_164151_526718','1138_service_design_summary.json','DD27D3F9AA079A38A18EB8685B8CBDD3BCF79FFD554F6EFE6E7F95D9EE961BAD'),('49D','Service_Management_Production_Promotion_Runs','20261213_171959_782770','summary.json','3783437DABB3922A1FF4B22D61C9556DD8A2394C78B73ABCCE163F07E68B3DB2'),('49E','Service_Management_Post_Promotion_Validation_Runs','20261213_175332_968385','summary.json','74DCECFEDA3F7D0DCB16FBDAA68C2064AD78A23AFFB0AFFEEFFD57B2A6BB709A')]
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--root',type=P,default=ROOT); a=ap.parse_args(); root=a.root.resolve()
    out=root/'Backups'/'Service_Management_Technical_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    controls=[]; evidence=[]; preservation=[]; register=[]; gov=[]; baseline={}; error=None; protected={}; stages={}
    def check(n,ok):
        controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL')); print(controls[-1]['Status'],n,flush=True)
        if not ok: raise RuntimeError(n)
    def protect(p,h):
        actual=sha(p); check('Fingerprint '+str(p),actual==h.upper()); protected[p]=actual
    def sidecars(p): return [str(p)+s for s in ('-journal','-wal','-shm') if P(str(p)+s).exists()]
    print('49F v1.0: starting internal technical closure',flush=True)
    try:
        for stage,folder,run,name,pin in STAGES:
            directory=root/'Backups'/folder/run; p=directory/name; protect(p,pin); s=load(p); stages[stage]=(directory,s)
            check(stage+' successful controls',s['Controls_Assessed']==s['Controls_Passed'] and s['Controls_Failed']==0 and s['Execution_Error'] is None and s['Business_KPIs_Certified']==0)
            for n,h in s['Report_SHA256'].items():
                check('Safe report name '+n,P(n).name==n and n.endswith('.json')); protect(directory/n,h)
            evidence.append(dict(Stage=stage,Run=run,Summary_SHA256=pin,Reports=s['Report_SHA256'],Controls=s['Controls_Passed']))
        cdir,c=stages['49C3']; ddir,d=stages['49D']; edir,e=stages['49E']
        check('Design approval',c['SQL_Design_Review_Passed'] is True and c['Controls_Passed']==644 and c['Views_Reviewed']==16)
        check('Commit approval',d['Mode']=='commit' and d['Production_Database_Promoted'] is True and d['Controls_Passed']==487)
        check('Post-promotion approval',e['Version']=='1.2' and e['Promotion_Run']==STAGES[1][2] and e['Controls_Passed']==290 and e['Post_Promotion_Validation_Passed'] is True and e['Service_Management_Technical_Completion'] is True and e['Database_Write_Operations_Performed']==0)
        for directory,name,count in [(ddir,'controls.json',487),(edir,'controls.json',290)]:
            r=load(directory/name); check('Control register '+str(directory),len(r)==count and all(x['Status']=='PASS' for x in r))
        defs=load(ddir/'approved_view_definitions.json'); base=load(ddir/'source_baseline.json'); rec=load(ddir/'view_reconciliation.json'); tables=load(edir/'table_validation.json'); views=load(edir/'view_validation.json'); agg=load(edir/'aggregation_validation.json'); gov=load(edir/'governance.json'); pres=load(edir/'preservation.json'); exc=load(edir/'historical_journal_exceptions.json')
        check('Source reconciliation',len(tables)==len(base)==85 and len({r['Table'] for r in tables})==85 and all(r['Passed'] is True and r['Production']==r['Backup']==base[r['Table']] for r in tables))
        business=[r for r in tables if not r['Table'].startswith('audit_')]; check('Business totals',len(business)==82 and sum(r['Production']['rows'] for r in business)==2270230 and sum(len(r['Production']['columns']) for r in business)==922 and sum(r['Production']['rows'] for r in tables)==2270350)
        rm={r['View']:r for r in rec}; check('Service reconciliation',len(views)==len(rm)==len(defs)==16 and {r['View'] for r in views}==set(defs)==set(rm) and all(r['Passed'] is True and r['Production']==r['Development']==rm[r['View']]['Production']==rm[r['View']]['Development'] for r in views))
        check('Aggregation evidence',len(agg)==10 and all(r['Actual']==r['Expected'] for r in agg))
        check('Governance continuity',gov[:14]==load(ddir/'governance.json') and len(gov)==16 and all(r['Status'] is False for r in gov[:14]) and all(r['Status'] is True for r in gov[14:]))
        pm={r['File']:r for r in pres}; check('Preservation evidence',len(pres)==len(pm)==72 and all(r['Unchanged'] is True and r['Before_SHA256']==r['After_SHA256'] for r in pres))
        check('Historical journals',len(exc)==4 and sum(len(r['Sidecars']) for r in exc)==4 and all(pm[j['File']]['After_SHA256']==j['SHA256'] for r in exc for j in r['Sidecars']))
        # Resolve original Windows paths relative to the approved database root.
        for r in pres:
            rel=pathlib.PureWindowsPath(r['File']).relative_to(pathlib.PureWindowsPath(str(ROOT))); p=root.joinpath(*rel.parts); protect(p,r['After_SHA256'])
        prod=root/'enterprise_business_health.db'; backup=ddir/'enterprise_business_health_before_service.db'; protect(backup,d['Backup_SHA256']); check('Production pinned by 49E',prod in protected); check('Operational journals absent',not sidecars(prod) and not sidecars(backup))
        def schema(p):
            with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as conn:
                conn.execute('PRAGMA query_only=ON'); conn.execute('BEGIN'); check('Integrity '+p.name,conn.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check('Foreign keys '+p.name,conn.execute('PRAGMA foreign_key_check').fetchone() is None)
                return {(t,n):(tbl,sql) for t,n,tbl,sql in conn.execute('SELECT type,name,tbl_name,sql FROM sqlite_schema')}
        ps,bs=schema(prod),schema(backup); expected=dict(bs); expected.update({('view',n):(n,sql) for n,sql in defs.items()}); check('Exact schema delta',ps==expected and not any(('view',n) in bs for n in defs)); check('Production inventory',Counter(t for t,n in ps)=={'table':85,'index':82,'view':164})
        register=[dict(View=n,SQL=sql,**rm[n]['Production']) for n,sql in defs.items()]; baseline=dict(Production_SHA256=protected[prod],Tables=85,Business_Tables=82,Business_Records=2270230,Business_Columns=922,Indexes=82,Views=164,Service_Views=16,Department_View_Counts=dict(Counter(n.split('_')[1] for t,n in ps if t=='view')))
    except Exception as ex: error=str(ex)
    finally:
        for p,h in protected.items():
            try: after=sha(p); ok=after==h
            except Exception: after=None; ok=False
            preservation.append(dict(File=str(p),Before_SHA256=h,After_SHA256=after,Unchanged=ok)); controls.append(dict(Control='Final preservation '+str(p),Status='PASS' if ok else 'FAIL'))
            if not ok: error=error or 'Preservation failure '+str(p)
        if 'prod' in locals() and (sidecars(prod) or sidecars(backup)): error=error or 'Operational journal appeared'
        passed=error is None and all(r['Status']=='PASS' for r in controls)
        reports={'controls.json':controls,'evidence_register.json':evidence,'production_baseline.json':baseline,'service_view_register.json':register,'governance.json':gov,'preservation.json':preservation,'closure_history.json':{'49E_v1_0':'Historical payroll journal classification interrupted validation','49E_v1_1':'Preserved development journal classification interrupted validation','49E_v1_2':'Explicit three-database allowlist; successful validation','Basis':'Prior execution logs; failed-run archives not independently reauthenticated by 49F'}}
        for n,obj in reports.items(): (out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
        summary=dict(Script='49F',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Technical_Closure_Passed=passed,Ready_For_Enterprise_Coverage_Assessment=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports}); (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__': sys.exit(main())
