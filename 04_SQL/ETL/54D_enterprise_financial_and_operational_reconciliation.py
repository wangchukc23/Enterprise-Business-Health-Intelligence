"""54D: read-only enterprise reconciliation; no KPI approval."""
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

def units(v,scale=100):
    if v is None or isinstance(v,(bytes,bool)):raise ValueError('missing or invalid numeric value')
    d=Decimal(str(v)); x=d*scale
    if not d.is_finite() or x!=x.to_integral_value():raise ValueError('invalid precision: '+str(v))
    return int(x)

def grouped(c,sql,scale):
    totals=defaultdict(int); counts=Counter(); invalid=Counter(); nullkeys=0
    for key,value in c.execute(sql):
        if key is None: nullkeys+=1;continue
        counts[key]+=1
        try:totals[key]+=units(value,scale)
        except (ValueError,InvalidOperation,OverflowError):invalid[key]+=1
    return totals,counts,invalid,nullkeys

def compare(c,name,left,right,scale=100,unique_left=False,unique_right=False,policy='Candidate comparison; business policy unapproved'):
    a,ac,ai,an=grouped(c,left,scale);b,bc,bi,bn=grouped(c,right,1 if name.startswith("HR–Service:") else scale)
    result=[]
    for k in sorted(ac.keys()|bc.keys(),key=str):
        av=a.get(k);bv=b.get(k);diff=None
        if k in ai or k in bi:status='INVALID_NUMERIC'
        elif (unique_left and ac[k]>1) or (unique_right and bc[k]>1):status='GRAIN_INCOMPATIBLE'
        elif k not in ac or k not in bc:status='UNMATCHED_REFERENCE'
        else:diff=av-bv;status='EXACT' if diff==0 else 'OBSERVED_DIFFERENCE'
        result.append(dict(Key=str(k),Left_Rows=ac[k],Right_Rows=bc[k],Left_Units=av if k not in ai else None,Right_Units=bv if k not in bi else None,Difference_Units=diff,Status=status))
    return dict(Module=name,Left_SQL=left,Right_SQL=right,Scale=scale,Left_Null_Keys=an,Right_Null_Keys=bn,Left_Invalid_Values=sum(ai.values()),Right_Invalid_Values=sum(bi.values()),Left_Max_Multiplicity=max(ac.values(),default=0),Right_Max_Multiplicity=max(bc.values(),default=0),Status_Counts=dict(Counter(r['Status'] for r in result)),Comparable_Net_Difference=sum(r['Difference_Units'] for r in result if r['Difference_Units'] is not None),Comparable_Absolute_Difference=sum(abs(r['Difference_Units']) for r in result if r['Difference_Units'] is not None),Policy=policy,Approved=False),result

def sel(t,k,v):return f'SELECT {q(k)}, {q(v)} FROM {q(t)}'

def specs():
    # All comparisons are independently grouped, never raw fact-to-fact joins.
    pairs=[
    ('Finance–Sales: invoice subtotal','SalesInvoice','SalesInvoiceID','SubTotal','SalesInvoiceLine','SalesInvoiceID','LineTotal',100,True,False),
    ('Finance–Sales: credit subtotal','CreditMemo','CreditMemoID','SubTotal','CreditMemoLine','CreditMemoID','LineTotal',100,True,False),
    ('Finance–Sales: receipt allocation','CashReceipt','CashReceiptID','Amount','CashReceiptApplication','CashReceiptID','AppliedAmount',100,True,False),
    ('Finance–Sales: credit versus refund','CreditMemo','CreditMemoID','GrandTotal','CustomerRefund','CreditMemoID','Amount',100,True,False),
    ('Finance–Procurement: invoice subtotal','PurchaseInvoice','PurchaseInvoiceID','SubTotal','PurchaseInvoiceLine','PurchaseInvoiceID','LineTotal',100,True,False),
    ('Finance–Procurement: invoice versus payment','PurchaseInvoice','PurchaseInvoiceID','GrandTotal','DisbursementPayment','PurchaseInvoiceID','Amount',100,True,False),
    ('Sales–Inventory: shipment quantity','vw_sales_shipment_line','ShipmentLineID','QuantityShipped','vw_inv_shipment','SourceLineID','RecordedQuantity',100,True,True),
    ('Procurement–Inventory: receipt quantity','vw_prc_receipt_line','GoodsReceiptLineID','QuantityReceived','vw_inv_goods_receipt_line','SourceLineID','RecordedQuantity',100,True,True),
    ('Manufacturing–Inventory: material quantity','vw_mfg_material_issue_line','MaterialIssueLineID','QuantityIssued','vw_inv_material_issue','SourceLineID','RecordedQuantity',100,True,True),
    ('Manufacturing–Inventory: completion quantity','vw_mfg_completion_line','ProductionCompletionLineID','QuantityCompleted','vw_inv_production_receipt','SourceLineID','RecordedQuantity',100,True,True),
    ('HR–Manufacturing: regular hours','vw_hr_manufacturing_labor','LaborTimeEntryID','RegularHours','vw_mfg_labor_entry','LaborTimeEntryID','RegularHours',100,True,True),
    ('HR–Manufacturing: overtime hours','vw_hr_manufacturing_labor','LaborTimeEntryID','OvertimeHours','vw_mfg_labor_entry','LaborTimeEntryID','OvertimeHours',100,True,True),
    ('Finance–Service: billing versus invoice line','SalesInvoiceLine','SalesInvoiceLineID','LineTotal','ServiceBillingLine','SalesInvoiceLineID','LineAmount',100,True,False),
    ('HR–Payroll: allocated labor cost versus payroll lines','LaborTimeEntry','LaborTimeEntryID','ExtendedLaborCost','PayrollRegisterLine','LaborTimeEntryID','Amount',100,True,False),
    ('Sales–Inventory: shipped versus invoiced quantity','ShipmentLine','ShipmentLineID','QuantityShipped','SalesInvoiceLine','ShipmentLineID','Quantity',100,True,False),
    ('Procurement–Inventory: received versus invoiced quantity','GoodsReceiptLine','GoodsReceiptLineID','QuantityReceived','PurchaseInvoiceLine','GoodsReceiptLineID','Quantity',100,True,False),
    ]
    for n,t,k,v,u,l,w,scale,x,y in pairs:yield n,sel(t,k,v),sel(u,l,w),scale,x,y
    for col in ('Billable','NonBillable'):
        yield 'HR–Service: '+col+' hours',sel('vw_hr_service_labor','ServiceTimeEntryID',col+'Hours'),sel('vw_service_labor_base','ServiceTimeEntryID',col+'Hours_S100'),100,True,True
    # Scaled service columns require normalization before comparison (handled below).

def ledger(c):
    groups=defaultdict(lambda:[0,0,0]); invalid=Counter()
    for typ,key,d,cr in c.execute('SELECT SourceDocumentType,SourceDocumentID,Debit,Credit FROM GLEntry'):
        k=(typ,key);groups[k][2]+=1
        try:du,cu=units(d),units(cr);groups[k][0]+=du;groups[k][1]+=cu
        except (ValueError,InvalidOperation):invalid[k]+=1
    out=[]
    for (typ,key),(d,cr,n) in groups.items():out.append(dict(Source_Type=typ,Source_ID=key,Rows=n,Debit_Minor=d,Credit_Minor=cr,Invalid_Values=invalid[(typ,key)],Difference_Minor=None if invalid[(typ,key)] else d-cr,Status='INVALID_NUMERIC' if invalid[(typ,key)] else 'EXACT' if d==cr else 'OBSERVED_DIFFERENCE'))
    return out

def selftest():
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript("CREATE TABLE a(k,v);CREATE TABLE b(k,v);INSERT INTO a VALUES('a','0.30'),('b','1'),('b','2'),('c','0.001'),(NULL,'1');INSERT INTO b VALUES('a','0.10'),('a','0.20'),('b','3'),('c','0'),('d','1');")
        s,r=compare(c,'test','SELECT * FROM a','SELECT * FROM b',100,True,False)
        assert s['Status_Counts']=={'EXACT':1,'GRAIN_INCOMPATIBLE':1,'INVALID_NUMERIC':1,'UNMATCHED_REFERENCE':1}
        assert s['Left_Null_Keys']==1 and s['Comparable_Net_Difference']==0
        assert units('90071992547409.91')==9007199254740991
    print('Synthetic reconciliation assertions passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';out=root/'Backups'/'Enterprise_Reconciliation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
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
        a,b,g=(paths[x] for x in ('54A','54B','54C'))
        check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic tests',True)
        catalog=load(a/'enterprise_view_catalog.json');gov=load(g/'governance.json');check('Governance retained',gov==load(b/'governance.json')==load(a/'enterprise_governance_register.json') and all(r['Approved'] is False for r in gov));reports['governance.json']=gov
        views=load(g/'view_grain_summary.json');grains=load(g/'candidate_grain_profiles.json');measures=load(g/'measure_additivity.json');repeats=load(g/'repeated_measure_diagnostics.json');risks=load(g/'fanout_review.json');exceptions=load(g/'relationship_exception_review.json')
        check('Grain evidence',len(views)==242 and len(grains)==7074 and len(measures)==2524 and {r['View'] for r in views}=={r['View'] for r in catalog} and all(not r['Grain_Certified'] for r in views) and all(not r['Aggregation_Approved'] for r in measures))
        check('Risk evidence',len(risks)==600 and sum(r['Potential_Fanout'] for r in risks)==397 and len(exceptions)==49 and all(not r['Resolved'] for r in exceptions))
        reports['grain_review.json']=dict(Views_With_Exact_Duplicates=sum(r['Exact_Duplicate_Excess']>0 for r in views),Views_With_Unique_Candidates=sum(bool(r['Unique_Complete_Candidates']) for r in views),Unique_Candidate_Count=sum(r['Unique_Complete'] for r in grains),Measure_Classes=dict(Counter(r['Classification'] for r in measures)),Repeated_Measure_Profiles=len(repeats),Fanout_Flagged=397,Unresolved_Relationships=49,Approved=False)
        reports['risk_review.json']=risks;reports['exception_review.json']=exceptions
        summaries=[];details={}
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master').fetchall();check('Schema inventory',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':242});check('Catalog SQL',len(catalog)==242 and {r['View']:r['SQL'] for r in catalog}=={n:s for t,n,s in schema if t=='view'})
            for n,l,r,scale,ul,ur in specs():
                summary,rows=compare(c,n,l,r,scale,ul,ur);summaries.append(summary);details[n]=rows;check('Reconciliation executed '+n,True)
            gl=ledger(c);check('Ledger population',sum(r['Rows'] for r in gl)==815921);reports['ledger_document_reconciliation.json']=gl
            reports['ledger_type_summary.json']=[dict(Source_Type=t,Documents=len(rs),Rows=sum(r['Rows'] for r in rs),Status_Counts=dict(Counter(r['Status'] for r in rs))) for t in sorted({r['Source_Type'] for r in gl},key=str) for rs in [[r for r in gl if r['Source_Type']==t]]]
            # Candidate planning grain: count capacity once per workcenter/week, never sum repeated availability.
            groups=defaultdict(lambda:[0,set(),0]);bad=Counter()
            for center,start,end,loadv,avail in c.execute('SELECT WorkCenterID,BucketWeekStartDate,BucketWeekEndDate,PlannedLoadHours,AvailableHours FROM RoughCutCapacityPlan'):
                k=(center,start,end);groups[k][2]+=1
                try:groups[k][0]+=units(loadv);groups[k][1].add(units(avail))
                except (ValueError,InvalidOperation):bad[k]+=1
            cap=[dict(WorkCenterID=k[0],WeekStart=k[1],WeekEnd=k[2],Rows=n,Load_Minor=l if not bad[k] else None,Availability_Once_Minor=next(iter(av)) if len(av)==1 and not bad[k] else None,Status='POLICY_BLOCKED' if len(av)==1 and not bad[k] else 'GRAIN_INCOMPATIBLE') for k,(l,av,n) in groups.items()];reports['capacity_grain_diagnostic.json']=cap;check('Capacity population',sum(r['Rows'] for r in cap)==55051)
        reports['reconciliation_summary.json']=summaries;reports['reconciliation_details.json']=details
        reports['policy_blockers.json']=[dict(Module=n,Status='POLICY_BLOCKED',Reason=r,Approved=False) for n,r in [('Finance–Payroll','Ledger account mapping, payroll recognition and employer liability policy not approved'),('Finance–Manufacturing','Cost absorption and variance posting mapping not approved'),('Finance–Service','Revenue recognition and labor cost attribution not approved'),('Manufacturing–Planning','Load additivity, availability and demand attribution not approved'),('Enterprise temporal reconciliation','Fiscal calendar and accounting cutoff not approved'),('Ledger document balance','Document grouping is diagnostic; balanced posting does not prove correct accounting')]]
        reports['methodology.json']=dict(Precision='Decimal from recorded values; integer hundredths; reject excess precision, no rounding; REAL values use Python string representation, not original source precision',Grain='Independent grouped sums; unique sides checked; null keys separate; no raw fact joins',Scope='All recorded dates; no approved cutoff; differences may reflect timing or distinct business concepts',Acceptance='Technical completion only; discrepancies retained, not forced to zero',Privacy='Local reports include transaction identifiers; not approved for public release')
        check('Complete reconciliation scope',len(summaries)==18 and len(details)==18)
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('reconciliation_summary.json',[]))==18 and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='54D',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Reconciliation_Passed=passed,Ready_For_Independent_Validation=passed,Reconciliation_Modules=len(reports.get('reconciliation_summary.json',[])),Ledger_Document_Groups=len(reports.get('ledger_document_reconciliation.json',[])),Capacity_Groups=len(reports.get('capacity_grain_diagnostic.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
