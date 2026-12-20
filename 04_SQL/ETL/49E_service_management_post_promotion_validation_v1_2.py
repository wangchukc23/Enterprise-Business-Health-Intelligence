"""49E v1.2: read-only post-promotion audit; Python standard library only."""
import argparse, datetime, hashlib, json, pathlib, sqlite3, sys, time
from contextlib import ExitStack, closing
P=pathlib.Path
ROOT=P(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
RUN='20261213_171959_782770'
PIN='3783437DABB3922A1FF4B22D61C9556DD8A2394C78B73ABCCE163F07E68B3DB2'
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def qi(n): return '"'+n.replace('"','""')+'"'
def schema(c): return { (t,n):(tbl,sql) for t,n,tbl,sql in c.execute('SELECT type,name,tbl_name,sql FROM sqlite_schema') }
def fingerprint(c,n):
    cur=c.execute('SELECT * FROM '+qi(n)); rows=sorted(hashlib.sha256(repr(r).encode()).digest() for r in cur); h=hashlib.sha256()
    for r in rows: h.update(r)
    return dict(rows=len(rows),columns=[d[0] for d in cur.description],sha256=h.hexdigest())
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--root',type=P,default=ROOT); a=ap.parse_args(); root=a.root.resolve()
    ev=root/'Backups'/'Service_Management_Production_Promotion_Runs'/RUN
    out=root/'Backups'/'Service_Management_Post_Promotion_Validation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    start=time.monotonic(); controls=[]; tables=[]; views=[]; preservation=[]; governance=[]; aggregates=[]; error=None; before={}; journal_inventory={}; journal_exceptions=[]; dbs=[root/'enterprise_business_health.db',root/'Development'/'enterprise_business_health_service_dev.db',ev/'enterprise_business_health_before_service.db']
    def check(name,ok):
        controls.append(dict(Control=name,Status='PASS' if ok else 'FAIL')); print(controls[-1]['Status'],name,flush=True)
        if not ok: raise RuntimeError(name)
    def save(n,x): (out/n).write_text(json.dumps(x,indent=2),encoding='utf-8')
    def sidecars(p): return {P(str(p)+s) for s in ('-wal','-shm','-journal') if P(str(p)+s).exists()}
    print("49E v1.2: starting read-only validation", flush=True)
    try:
        check('Pinned commit summary',sha(ev/'summary.json')==PIN)
        s=load(ev/'summary.json'); check('Commit status',s['Mode']=='commit' and s['Production_Database_Promoted'] is True and s['Controls_Assessed']==s['Controls_Passed']==487 and s['Controls_Failed']==0 and s['Execution_Error'] is None and s['Business_KPIs_Certified']==0)
        for n,h in s['Report_SHA256'].items(): check('Evidence '+n,sha(ev/n)==h)
        check('Backup SHA256',sha(dbs[2])==s['Backup_SHA256']); cs=load(ev/'controls.json'); check('Control register',len(cs)==487 and all(x['Status']=='PASS' for x in cs))
        defs=load(ev/'approved_view_definitions.json'); base=load(ev/'source_baseline.json'); rec=load(ev/'view_reconciliation.json'); gov=load(ev/'governance.json')
        check('Evidence inventories',len(defs)==16 and len(base)==85 and len(rec)==16 and {r['View'] for r in rec}==set(defs) and all(n.startswith('vw_service_') for n in defs))
        check('Historical governance restrictions',len(gov)==14 and all(r['Status'] is False for r in gov)); governance=gov+[{'Rule':'Technical commit reported by authenticated 49D summary','Status':True},{'Rule':'Historical production flag retained without modification','Status':True}]
        # Protect all database files and commit evidence; earlier archives remain untouched.
        protected=set(root.rglob('*.db'))|set(dbs)|{ev/'summary.json'}|{ev/n for n in s['Report_SHA256']}
        check("Three distinct validation database paths",len({d.resolve() for d in dbs})==3)
        for p in sorted(protected):
            if p.suffix=='.db':
                journals=sidecars(p)
                journal_inventory[p]=journals
                strict=p.resolve() in {d.resolve() for d in dbs}
                if strict:
                    check('No journal sidecars on operational database '+str(p),not journals)
                else:
                    for j in sorted(journals):
                        before[j]=sha(j)
                    if journals:
                        journal_exceptions.append({'Database':str(p),'Policy':'Non-validation database; preserve without opening or recovering','Sidecars':[{'File':str(j),'SHA256':before[j]} for j in sorted(journals)]})
                    check('Historical database journal inventory recorded '+str(p),True)
            before[p]=sha(p)
        check('Development approved fingerprint',before[dbs[1]]=='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427')
        with ExitStack() as stack:
            con=[]
            for p in dbs:
                c=stack.enter_context(closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=30,isolation_level=None))); c.execute('PRAGMA query_only=ON'); c.execute('BEGIN'); con.append(c)
                check('Integrity '+p.name,c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check('Foreign keys '+p.name,c.execute('PRAGMA foreign_key_check').fetchone() is None)
            prod,dev,backup=con; ps,ds,bs=map(schema,con)
            expected=dict(bs); expected.update({('view',n):(n,sql) for n,sql in defs.items()})
            check('Exact production schema delta',ps==expected and not any(('view',n) in bs for n in defs))
            for typ,count in [('table',85),('index',82),('view',164)]: check('Production '+typ+' count',sum(t==typ for t,n in ps)==count)
            check('Prior views preserved',sum(t=='view' for t,n in bs)==148)
            check('Service inventory',{n for t,n in ps if t=='view' and n.startswith('vw_service_')}==set(defs))
            check('Table inventory',{n for t,n in ps if t=='table'}==set(base))
            for n,b in base.items():
                x,y=fingerprint(prod,n),fingerprint(backup,n); ok=x==y==b; tables.append({'Table':n,'Production':x,'Backup':y,'Passed':ok}); check('Full table fingerprint '+n,ok)
            business=[r for r in tables if not r['Table'].startswith('audit_')]; check('Business totals',len(business)==82 and sum(r['Production']['rows'] for r in business)==2270230 and sum(len(r['Production']['columns']) for r in business)==922); check('All records',sum(r['Production']['rows'] for r in tables)==2270350)
            for r in rec:
                n=r['View']; check('Exact development definition '+n,ds.get(('view',n))==ps[('view',n)])
                x,y=fingerprint(prod,n),fingerprint(dev,n); ok=x==y==r['Production']==r['Development']; views.append({'View':n,'Production':x,'Development':y,'Passed':ok}); check('Full view fingerprint '+n,ok)
            # Independent source-to-overview checks, not financial certification.
            def one(sql): return prod.execute(sql).fetchone()
            def agg(label,actual,expected):
                aggregates.append(dict(Control=label,Actual=actual,Expected=expected)); check(label,actual==expected)
            for table,view in [('ServiceEngagement','engagement'),('ServiceEngagementAssignment','assignment'),('ServiceTimeEntry','labor'),('ServiceBillingLine','billing')]: agg('Source grain '+table,one('SELECT COUNT(*) FROM '+qi(table)),one('SELECT COUNT(*) FROM vw_service_'+view+'_base'))
            agg('Overview counts',one('SELECT EngagementCount,AssignmentCount,TimeEntryCount,BillingLineCount FROM vw_service_enterprise_overview'),tuple(one('SELECT COUNT(*) FROM '+t)[0] for t in ('ServiceEngagement','ServiceEngagementAssignment','ServiceTimeEntry','ServiceBillingLine')))
            for field,table,col in [('RecordedBilling_S100','ServiceBillingLine','LineAmount'),('RecordedLaborCost_S100','ServiceTimeEntry','ExtendedCost')]: agg('Overview source amount '+field,one('SELECT '+field+' FROM vw_service_enterprise_overview'),one('SELECT SUM(CAST(ROUND(CAST('+col+' AS REAL)*100,0) AS INTEGER)) FROM '+table))
            agg('Contribution conservation',one('SELECT DiagnosticContribution_S100 FROM vw_service_enterprise_overview'),one('SELECT RecordedBilling_S100-RecordedLaborCost_S100 FROM vw_service_enterprise_overview'))
            agg('Monthly labor conservation',one('SELECT SUM(RecordedHours_S100),SUM(RecordedLaborCost_S100) FROM vw_service_monthly_labor'),one('SELECT RecordedHours_S100,RecordedLaborCost_S100 FROM vw_service_enterprise_overview'))
            agg('Monthly billing conservation',one('SELECT SUM(BilledHours_S100),SUM(RecordedBilling_S100) FROM vw_service_monthly_billing'),one('SELECT BilledHours_S100,RecordedBilling_S100 FROM vw_service_enterprise_overview'))
    except Exception as e: error=str(e)
    finally:
        if "protected" in locals():
            try:
                same_inventory=set(root.rglob("*.db"))=={p for p in protected if p.suffix==".db"}
                controls.append(dict(Control="Database file inventory unchanged",Status="PASS" if same_inventory else "FAIL"))
                if not same_inventory: error=error or "Database inventory changed"
            except Exception as e: error=error or str(e)
        for p,h in before.items():
            try: after=sha(p); ok=h==after and (p not in journal_inventory or sidecars(p)==journal_inventory[p])
            except Exception: after=None; ok=False
            preservation.append({'File':str(p),'Before_SHA256':h,'After_SHA256':after,'Unchanged':ok}); controls.append({'Control':'Preservation '+str(p),'Status':'PASS' if ok else 'FAIL'})
            if not ok: error=error or 'Preservation failure: '+str(p)
        for n,x in [('controls.json',controls),('table_validation.json',tables),('view_validation.json',views),('aggregation_validation.json',aggregates),('governance.json',governance),('preservation.json',preservation),('historical_journal_exceptions.json',journal_exceptions)]: save(n,x)
        passed=sum(r['Status']=='PASS' for r in controls); ready=error is None and passed==len(controls) and len(tables)==85 and len(views)==16
        result=dict(Script='49E',Version='1.2',Historical_Journal_Exceptions=len(journal_exceptions),Historical_Journal_Sidecars_Preserved=sum(len(x['Sidecars']) for x in journal_exceptions),Promotion_Run=RUN,Controls_Assessed=len(controls),Controls_Passed=passed,Controls_Failed=len(controls)-passed,Tables_Validated=len(tables),Service_Views_Validated=len(views),Post_Promotion_Validation_Passed=ready,Service_Management_Technical_Completion=ready,Business_KPIs_Certified=0,Database_Write_Operations_Performed=0,Execution_Error=error,Execution_Seconds=round(time.monotonic()-start,2),Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.glob('*.json')})
        save('summary.json',result); print(json.dumps(result,indent=2),flush=True)
    return 0 if ready else 1
if __name__=='__main__': sys.exit(main())
