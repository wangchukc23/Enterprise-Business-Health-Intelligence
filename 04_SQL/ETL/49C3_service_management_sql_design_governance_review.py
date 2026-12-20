"""49C3: read-only design review; synthetic tests use an in-memory database."""
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from datetime import datetime
from contextlib import closing
from collections import defaultdict

ROOT = Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence')
DB = ROOT / '04_SQL' / 'Database'
BACK = DB / 'Backups'
PREV = BACK / 'Service_Management_Independent_Aggregation_Validation_Runs' / '20261213_141450_008302'
BUILD = BACK / 'Service_Management_SQL_Development_Runs' / '20261213_135319_790089'
PROD = DB / 'enterprise_business_health.db'
DEV = DB / 'Development' / 'enterprise_business_health_service_dev.db'
RUN = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
OUT = BACK / 'Service_Management_SQL_Design_Review_Runs' / RUN
LOCK = DB / '49C3_service_design_review.lock'
PIN = '428D821A94E68DAA57A489B120E2F657AD84A9F9BE16B864A320C58DC7945417'
controls, events, evidence, databases, design, tests, governance = [], [], {}, {}, [], [], []
phase = 'Preflight'

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest().upper()

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def check(name, actual, expected=True):
    passed = type(actual) is type(expected) and actual == expected
    controls.append(dict(Control_ID=len(controls)+1, Phase=phase, Control=name, Expected=expected, Actual=actual, Status='PASS' if passed else 'FAIL'))
    if not passed:
        raise RuntimeError(name)

def stage(name):
    global phase
    phase = name
    events.append(dict(Phase=name, Timestamp=datetime.now().isoformat()))
    print(name, flush=True)

def authenticate(p, h):
    check('SHA256: '+str(p), sha(p), h)
    evidence[p] = h

def sidecars(p):
    for suffix in ('-wal','-shm','-journal'):
        check('Sidecar absent: '+str(p)+suffix, Path(str(p)+suffix).exists(), False)

def ro(p):
    c = sqlite3.connect(p.resolve().as_uri()+'?mode=ro', uri=True)
    c.execute('PRAGMA query_only=ON')
    return c

def q(name):
    return '"'+name.replace('"','""')+'"'

def schema(c):
    return {(t,n):s for t,n,s in c.execute("SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}

def one(c, sql):
    return c.execute(sql).fetchone()[0]

def test(name, actual, expected):
    check(name, actual, expected)
    tests.append(dict(Test=name, Passed=True))

def synthetic(defs):
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript('''
        CREATE TABLE ServiceEngagement(ServiceEngagementID TEXT, Status TEXT, PlannedHours TEXT, HourlyRate TEXT);
        CREATE TABLE ServiceEngagementAssignment(ServiceEngagementAssignmentID TEXT, ServiceEngagementID TEXT, EmployeeID TEXT, AssignedRole TEXT, Status TEXT, AssignedHours TEXT);
        CREATE TABLE ServiceTimeEntry(ServiceTimeEntryID TEXT, ServiceEngagementAssignmentID TEXT, ServiceEngagementID TEXT, EmployeeID TEXT, WorkDate TEXT, BillingStatus TEXT, BillableHours TEXT, NonBillableHours TEXT, CostRateUsed TEXT, ExtendedCost TEXT);
        CREATE TABLE ServiceBillingLine(ServiceBillingLineID TEXT, ServiceEngagementID TEXT, SalesInvoiceLineID TEXT, BillingPeriodStartDate TEXT, BillingPeriodEndDate TEXT, Status TEXT, BilledHours TEXT, HourlyRate TEXT, LineAmount TEXT);
        INSERT INTO ServiceEngagement VALUES ('E','Billed','10','100'),('Z','Open','0','0');
        INSERT INTO ServiceEngagementAssignment VALUES ('A','E','X','Designer','Completed','5'),('B','E','X','Designer','Completed','5'),('C','Z','Y','Designer','Open','0');
        INSERT INTO ServiceTimeEntry VALUES ('T1','A','E','X','2024-01-01','Billed','2','1','10','30'),('T2','A','E','X','2024-01-15','Billed','3','0','10','30'),('T3','B','E','X','2024-02-01','Unbilled','0','1','10','10'),('T4','C','Z','Y','2024-01-01','Unbilled','0','0','0','0');
        INSERT INTO ServiceBillingLine VALUES ('L1','E','I1','2024-01-01','2024-01-31','Invoiced','2','100','200'),('L2','E','I2','2024-01-15','2024-01-31','Invoiced','0','100','0');
        ''')
        for d in defs: c.execute(d['SQL_Definition'])
        test('Synthetic engagement fan-out prevention',list(c.execute("SELECT AssignmentCount,TimeEntryCount,BillingLineCount,AssignedHours_S100,RecordedHours_S100 FROM vw_service_engagement_hours WHERE ServiceEngagementID='E'").fetchone()),[2,3,2,1000,700])
        test('Synthetic allocation boundary and ambiguity', [list(r) for r in c.execute('SELECT ServiceTimeEntryID,AllocationStatus,AllocatedBillingLineID FROM vw_service_time_billing_allocation ORDER BY ServiceTimeEntryID')],[['T1','UNIQUE','L1'],['T2','AMBIGUOUS',None],['T3','UNMATCHED',None],['T4','UNMATCHED',None]])
        test('Synthetic unique allocation only',one(c,'SELECT SUM(AllocatedTimeEntryCount) FROM vw_service_billing_period_reconciliation'),1)
        test('Synthetic zero billing ratio',one(c,"SELECT DiagnosticContributionRatio FROM vw_service_engagement_contribution WHERE ServiceEngagementID='Z'"),None)
        test('Synthetic contribution conservation',one(c,'SELECT DiagnosticContribution_S100 FROM vw_service_enterprise_overview'),13000)
        test('Synthetic distinct employees by role',one(c,'SELECT ObservedEmployeeCount FROM vw_service_role_diagnostic'),2)
        c.execute("INSERT INTO ServiceEngagement VALUES ('N','Open','0','0')")
        test('Synthetic no-child engagement retained',one(c,"SELECT TimeEntryCount FROM vw_service_engagement_hours WHERE ServiceEngagementID='N'"),0)
        c.execute('DELETE FROM ServiceTimeEntry'); c.execute('DELETE FROM ServiceBillingLine')
        test('Synthetic zero denominator enterprise labor',one(c,'SELECT BillableShareOfRecordedHours FROM vw_service_enterprise_overview'),None)
        test('Synthetic zero denominator enterprise billing',one(c,'SELECT DiagnosticContributionRatio FROM vw_service_enterprise_overview'),None)
        c.execute('DELETE FROM ServiceEngagementAssignment'); c.execute('DELETE FROM ServiceEngagement')
        test('Synthetic empty enterprise singleton',one(c,'SELECT COUNT(*) FROM vw_service_enterprise_overview'),1)
        test('Synthetic empty enterprise count',one(c,'SELECT EngagementCount FROM vw_service_enterprise_overview'),0)

def main():
    stage('1. Evidence authentication')
    p=PREV/'1130_service_independent_aggregation_summary.json'; authenticate(p,PIN); s=load(p)
    for k,v in {'Script':'49C2','Controls_Assessed':1566,'Controls_Passed':1566,'Controls_Failed':0,'Ready_For_Script_49C3':True,'Combined_Independent_Validation_Passed':True,'Production_Database_Promoted':False,'Execution_Error':None}.items(): check(k,s[k],v)
    check('Registered reports',len(s['Report_SHA256']),17)
    for n,h in s['Report_SHA256'].items():
        check('Local filename',Path(n).name,n); authenticate(PREV/n,h)
    for n,j in [('controls.jsonl','1128_service_independent_aggregation_controls.json'),('events.jsonl','1129_service_independent_aggregation_events.json')]:
        check('JSONL consistency '+n,[json.loads(l) for l in (PREV/n).read_text(encoding='utf-8-sig').splitlines() if l.strip()]==load(PREV/j))
    cc=load(PREV/'1128_service_independent_aggregation_controls.json'); check('Control IDs',[r['Control_ID'] for r in cc],list(range(1,1567))); check('All prior controls passed',all(r['Status']=='PASS' for r in cc))
    stage('2. Historical chain and database protection')
    hist=load(PREV/'1127_service_independent_aggregation_file_preservation.json'); check('Historical count',len(hist),105); check('Unique historical paths',len({r['File'] for r in hist}),105)
    for r in hist:
        check('Historical preservation',r['Unchanged'] and r['Before_SHA256']==r['After_SHA256']); authenticate(Path(r['File']),r['After_SHA256'])
    check('Total evidence',len(evidence),123)
    dr=load(PREV/'1126_service_independent_aggregation_database_preservation.json'); check('Protected databases',len(dr),11)
    for r in dr:
        p=Path(r['Database']); sidecars(p); check('Prior database preservation',r['Unchanged'] and r['Before_SHA256']==r['After_SHA256']); check('Database hash '+p.name,sha(p),r['After_SHA256']); databases[p]=r['After_SHA256']
    check('Production pin',databases[PROD],s['Production_SHA256']); check('Development pin',databases[DEV],s['Development_SHA256'])
    defs=load(BUILD/'1093_service_sql_definitions.json'); inv=load(BUILD/'1090_service_sql_view_inventory.json'); deps=load(BUILD/'1092_service_sql_dependencies.json'); cols=load(BUILD/'1091_service_sql_column_inventory.json')
    names={d['View'] for d in defs}; check('Service view count',len(names),16); check('Inventory count',len(inv),16); check('Column count',len(cols),142)
    stage('3. Schema, grain, dependencies and numeric storage')
    with closing(ro(PROD)) as p, closing(ro(DEV)) as d:
        ps,ds=schema(p),schema(d)
        for c,label,n in [(p,'Production',148),(d,'Development',164)]:
            check(label+' tables',one(c,"SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"),85)
            check(label+' views',one(c,"SELECT COUNT(*) FROM sqlite_schema WHERE type='view'"),n)
            check(label+' integrity',list(c.execute('PRAGMA integrity_check')),[('ok',)])
            check(label+' foreign keys',len(list(c.execute('PRAGMA foreign_key_check'))),0)
        check('Existing schema preserved',all(ds.get(k)==v for k,v in ps.items())); check('Only registered views added',set(ds)-set(ps)=={('view',n) for n in names})
        check('Production source/audit rows',sum(one(p,'SELECT COUNT(*) FROM '+q(n)) for t,n in ps if t=='table'),2270350)
        check('Development source/audit rows',sum(one(d,'SELECT COUNT(*) FROM '+q(n)) for t,n in ds if t=='table'),2270350)
        graph=defaultdict(set)
        for r in deps: graph[r['View']].add(r['Dependency'])
        check('Registered dependency edges',sum(map(len,graph.values())),29)
        def visit(n, trail):
            check('No dependency cycle at '+n,n not in trail)
            for child in graph.get(n,()):
                if child in names: visit(child,trail|{n})
                else: check('Source dependency exists '+child,('table',child) in ds)
        for r in defs:
            n=r['View']; sql=r['SQL_Definition']; check('Definition digest '+n,hashlib.sha256(sql.encode()).hexdigest().upper(),r['Definition_SHA256']); check('Exact SQL '+n,ds['view',n],sql); visit(n,set())
            # SQLite authorizer independently observes direct read dependencies.
            observed=set()
            def auth(action,a,b,db,source):
                if action==sqlite3.SQLITE_READ: observed.add(a)
                return sqlite3.SQLITE_OK
            d.set_authorizer(auth)
            try: d.execute('EXPLAIN SELECT * FROM '+q(n)).fetchall()
            finally: d.set_authorizer(None)
            def closure(v):
                return set(graph.get(v,())) | set().union(*(closure(x) for x in graph.get(v,()) if x in names))
            check('Resolved dependency closure '+n,sorted(observed-{n}),sorted(closure(n)))
        for r in inv:
            n=r['View']; keys=r['Key_Columns']; key=','.join(map(q,keys)); null=' OR '.join(q(k)+' IS NULL' for k in keys)
            check('Rows '+n,one(d,'SELECT COUNT(*) FROM '+q(n)),r['Rows']); check('Null keys '+n,one(d,'SELECT COUNT(*) FROM '+q(n)+' WHERE '+null),0)
            check('Duplicate keys '+n,one(d,'SELECT COUNT(*) FROM (SELECT '+key+' FROM '+q(n)+' GROUP BY '+key+' HAVING COUNT(*)>1)'),0)
            actual=[x[1] for x in d.execute('PRAGMA table_info('+q(n)+')')]; expected=[x['Column'] for x in sorted((x for x in cols if x['View']==n),key=lambda x:x['Ordinal'])]; check('Column order '+n,actual,expected)
            for col in actual:
                if col.endswith('_S100'): check('Integer storage '+n+'.'+col,one(d,'SELECT COUNT(*) FROM '+q(n)+' WHERE typeof('+q(col)+") <> 'integer'"),0)
            design.append(dict(View=n,Grain=r['Grain'],Classification=r['Classification'],Dependencies=sorted(graph[n]),Passed=True))
        check('Labor product integer range',one(d,'SELECT COUNT(*) FROM vw_service_labor_base WHERE typeof(RecordedHours_S100*CostRate_S100+50) <> \'integer\''),0)
        check('Billing product integer range',one(d,'SELECT COUNT(*) FROM vw_service_billing_base WHERE typeof(BilledHours_S100*BillingHourlyRate_S100+50) <> \'integer\''),0)
        check('Exception counts',[list(r) for r in d.execute('SELECT ExceptionCode,ObservedOccurrences FROM vw_service_operational_exceptions ORDER BY ExceptionCode')],[[f'SRV-D{i:02}',v] for i,v in enumerate([1,14,1,0,0,0],1)])
    stage('4. Synthetic design tests'); synthetic(defs)
    stage('5. Governance and readiness')
    for k in ['Currency_Confirmed','Monetary_Unit_Confirmed','Historical_Rounding_Algorithm_Confirmed','Business_Rounding_Policy_Approved','Recognized_Revenue_Certified','Service_Profitability_Certified','Service_To_Finance_Reconciled','Employee_Utilization_Certified','Business_Approval_Completed','Public_Release_Approved']:
        check(k,s[k],False); governance.append(dict(Rule=k,Status=False))
    check('Business KPIs',s['Business_KPIs_Certified'],0)
    check('All classifications restricted or internal',all(r['Classification']=='INTERNAL' or r['Classification'].startswith('RESTRICTED_') for r in inv))
    governance.extend([dict(Rule=x,Status=False) for x in ['OS permissions verified','Anonymization verified','Future source domain guaranteed','Production promoted']])

if __name__=='__main__':
    start=time.monotonic(); OUT.mkdir(parents=True,exist_ok=False); error=None; locked=False
    try:
        with LOCK.open('x') as f: f.write(RUN)
        locked=True; main()
    except Exception as e: error=str(e)
    finally:
        preservation=[]; stage('6. Final preservation')
        for kind,registry in [('Database',databases),('File',evidence)]:
            for p,h in registry.items():
                try: after=sha(p); unchanged=after==h
                except Exception: after=None; unchanged=False
                if kind=='Database' and any(Path(str(p)+x).exists() for x in ('-wal','-shm','-journal')): unchanged=False
                preservation.append({kind:str(p),'Before_SHA256':h,'After_SHA256':after,'Unchanged':unchanged})
                if not unchanged: error=error or 'Preservation failure: '+str(p)
        if locked: LOCK.unlink()
        passed=error is None and all(r['Status']=='PASS' for r in controls)
        reports={'1131_service_design_evidence.json':[{'File':str(p),'SHA256':h} for p,h in evidence.items()], '1132_service_design_review.json':design,'1133_service_design_synthetic_tests.json':tests,'1134_service_design_governance.json':governance,'1135_service_design_preservation.json':preservation,'1136_service_design_controls.json':controls,'1137_service_design_events.json':events}
        hashes={}
        for n,data in reports.items():
            p=OUT/n; p.write_text(json.dumps(data,indent=2,default=str),encoding='utf-8'); hashes[n]=sha(p)
        summary=dict(Script='49C3',Version='1.0',Run_ID=RUN,Previous_Summary_SHA256=PIN,Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Historical_Evidence_Files=len(evidence),Protected_Databases=len(databases),Views_Reviewed=len(design),Synthetic_Tests_Passed=len(tests),SQL_Design_Review_Passed=passed,Ready_For_Independent_Evidence_Review=passed,Ready_For_Script_49D=False,Technical_Prerequisites_For_49D=passed,Production_Database_Promoted=False,Business_KPIs_Certified=0,Execution_Error=error,Execution_Time_Seconds=round(time.monotonic()-start,2),Archive=str(OUT),Report_SHA256=hashes)
        p=OUT/'1138_service_design_summary.json'; p.write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2)); print('Summary SHA256:',sha(p))
    raise SystemExit(0 if passed else 1)
