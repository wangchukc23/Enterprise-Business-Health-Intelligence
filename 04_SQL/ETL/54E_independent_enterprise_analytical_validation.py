"""54E: independent read-only enterprise validation; no KPI approval."""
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


def units(v,scale=100):
    if v is None or isinstance(v,(bytes,bool)): raise ValueError('invalid')
    x=Decimal(str(v))
    if not x.is_finite(): raise ValueError('invalid')
    a,b=x.as_integer_ratio(); n,r=divmod(a*scale,b)
    if r: raise ValueError('precision')
    return n

def keycounts(c,t,cols):
    return Counter(tuple(r) for r in c.execute('SELECT '+','.join(map(q,cols))+' FROM '+q(t)))

def profile(c,r):
    a=keycounts(c,r['Child'],r['Child_Columns']); b=keycounts(c,r['Parent'],r['Parent_Columns'])
    total=sum(a.values()); pt=sum(b.values()); a={k:v for k,v in a.items() if None not in k}; b={k:v for k,v in b.items() if None not in k}
    eligible=sum(a.values()); pe=sum(b.values()); matched=sum(v for k,v in a.items() if k in b); joined=sum(v*b.get(k,0) for k,v in a.items()); mc=max(a.values(),default=0); mp=max((b.get(k,0) for k in a),default=0)
    return dict(Child_Rows=total,Null_Key_Rows=total-eligible,Eligible_Rows=eligible,Matched_Rows=matched,Orphan_Rows=eligible-matched,Child_Distinct_Keys=len(a),Matched_Child_Keys=sum(k in b for k in a),Parent_Rows=pt,Parent_Nonnull_Rows=pe,Parent_Distinct_Keys=len(b),Parent_Duplicate_Excess=pe-len(b),Max_Child_Rows_Per_Key=mc,Max_Parent_Matches=mp,Multi_Match_Child_Rows=sum(v for k,v in a.items() if b.get(k,0)>1),Inner_Join_Rows=joined,Left_Join_Rows=joined+total-matched,Extra_Join_Rows=joined-matched,Match_Rate=matched/eligible if eligible else None,Cardinality='unobserved' if not matched else ('many' if mc>1 else 'one')+'-to-'+('many' if mp>1 else 'one'))

def equal_fields(old,new):return all(old[k]==v for k,v in new.items())
def typed(x):return (type(x).__name__,x)
def grain(rows,ix):
    keys=[tuple(typed(r[i]) for i in ix) for r in rows if all(r[i] is not None for i in ix)]; keys.sort(key=repr)
    from itertools import groupby
    counts=[sum(1 for _ in g) for _,g in groupby(keys)]
    return dict(Eligible_Rows=len(keys),Null_Key_Rows=len(rows)-len(keys),Distinct_Keys=len(counts),Duplicate_Excess=len(keys)-len(counts),Maximum_Multiplicity=max(counts,default=0),Unique_Complete=bool(rows and len(keys)==len(rows)==len(counts)))
def aggregate(c,sql,scale):
    rows=defaultdict(list); null=0
    for k,v in c.execute(sql):
        if k is None:null+=1
        else:rows[k].append(v)
    out={}
    for k,vs in rows.items():
        vals=[]; bad=0
        for v in vs:
            try:vals.append(units(v,scale))
            except (ValueError,InvalidOperation,OverflowError):bad+=1
        out[k]=(len(vs),None if bad else sum(vals),bad)
    return out,null

def reconcile(c,spec):
    name,l,r,scale,ul,ur=spec;a,an=aggregate(c,l,scale);b,bn=aggregate(c,r,1 if name.startswith('HR–Service:') else scale);out=[]
    for k in sorted(a.keys()|b.keys(),key=str):
        ac,av,ai=a.get(k,(0,None,0));bc,bv,bi=b.get(k,(0,None,0));diff=None
        if ai or bi:status='INVALID_NUMERIC'
        elif (ul and ac>1) or (ur and bc>1):status='GRAIN_INCOMPATIBLE'
        elif not ac or not bc:status='UNMATCHED_REFERENCE'
        else:diff=av-bv;status='EXACT' if diff==0 else 'OBSERVED_DIFFERENCE'
        out.append(dict(Key=str(k),Left_Rows=ac,Right_Rows=bc,Left_Units=av,Right_Units=bv,Difference_Units=diff,Status=status))
    return out,dict(Left_Null_Keys=an,Right_Null_Keys=bn,Left_Invalid_Values=sum(x[2] for x in a.values()),Right_Invalid_Values=sum(x[2] for x in b.values()),Left_Max_Multiplicity=max((x[0] for x in a.values()),default=0),Right_Max_Multiplicity=max((x[0] for x in b.values()),default=0),Status_Counts=dict(Counter(x['Status'] for x in out)),Comparable_Net_Difference=sum(x['Difference_Units'] for x in out if x['Difference_Units'] is not None),Comparable_Absolute_Difference=sum(abs(x['Difference_Units']) for x in out if x['Difference_Units'] is not None))
def selftest():
    assert units('90071992547409.91')==9007199254740991
    for v in ('0.001','NaN',None,'Infinity'):
        try:units(v)
        except (ValueError,InvalidOperation):continue
        raise AssertionError(v)
    assert grain([(1,),(1,),(None,),('1',)], [0])['Duplicate_Excess']==1
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript("CREATE TABLE a(k,v);CREATE TABLE b(k,v);INSERT INTO a VALUES('a','0.30'),('b','1'),('b','2'),('c','0.001'),(NULL,'1');INSERT INTO b VALUES('a','0.10'),('a','0.20'),('b','3'),('c','0'),('d','1');")
        rows,m=reconcile(c,('test','SELECT * FROM a','SELECT * FROM b',100,True,False));assert m['Status_Counts']=={'EXACT':1,'GRAIN_INCOMPATIBLE':1,'INVALID_NUMERIC':1,'UNMATCHED_REFERENCE':1};assert m['Left_Null_Keys']==1
        assert profile(c,dict(Child='a',Child_Columns=['k'],Parent='b',Parent_Columns=['k']))['Multi_Match_Child_Rows']==1
    print('Synthetic tests passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';out=root/'Backups'/'Enterprise_Independent_Validation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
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
        a,b,g,h=(paths[x] for x in ('54A','54B','54C','54D'))
        check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic tests',True)
        gov=load(a/'enterprise_governance_register.json');check('Governance',all(load(x/'governance.json')==gov for x in (b,g,h)) and all(r['Approved'] is False for r in gov));reports['governance.json']=gov
        catalog=load(a/'enterprise_view_catalog.json');decl=load(b/'declared_relationship_profiles.json');cand=load(b/'candidate_relationship_profiles.json');risks=load(b/'shared_parent_join_risks.json');exceptions=load(b/'relationship_exceptions.json');grains=load(g/'candidate_grain_profiles.json');measures=load(g/'measure_additivity.json');views=load(g/'view_grain_summary.json')
        check('Historical populations',tuple(map(len,(catalog,decl,cand,risks,exceptions,grains,measures,views)))==(242,98,103,600,49,7074,2524,242))
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name,sql FROM sqlite_master').fetchall();check('Schema',Counter(x[0] for x in schema)=={'table':85,'index':82,'view':242});check('Catalog SQL',{x['View']:x['SQL'] for x in catalog}=={n:s for t,n,s in schema if t=='view'})
            tables=[]
            for t,n,_ in sorted(schema):
                if t!='table' or n.startswith('audit_'):continue
                rows=c.execute('SELECT count(*) FROM '+q(n)).fetchone()[0];cols=len(c.execute('PRAGMA table_info('+q(n)+')').fetchall());tables.append(dict(Table=n,Rows=rows,Columns=cols))
            check('Business population',len(tables)==82 and sum(x['Rows'] for x in tables)==2270230 and sum(x['Columns'] for x in tables)==922);reports['table_validation.json']=tables
            for r in decl+cand:check('Relationship '+r['Child']+'/'+str(r['Child_Columns'])+'->'+r['Parent'],equal_fields(r,profile(c,r)))
            check('Exception inventory',exceptions==[r for r in decl+cand if any(r[k] for k in ('Null_Key_Rows','Orphan_Rows','Multi_Match_Child_Rows','Parent_Duplicate_Excess'))]);reports['relationship_validation.json']=decl+cand
            from functools import lru_cache
            @lru_cache(maxsize=8)
            def counts(t,k):return keycounts(c,t,[k])
            for i,r in enumerate(risks):
                p=counts(r['Parent'],r['Parent_Key']);a1=counts(r['Left'],r['Left_Key']);b1=counts(r['Right'],r['Right_Key']);ks=(p.keys() & a1.keys() & b1.keys())-{(None,)};common=sum(p[k] for k in ks);j=sum(p[k]*a1[k]*b1[k] for k in ks);ar=sum(p[k]*a1[k] for k in ks);br=sum(p[k]*b1[k] for k in ks);mm=sum(p[k] for k in ks if a1[k]>1 and b1[k]>1)
                check('Fanout '+str(i+1),equal_fields(r,dict(Common_Parent_Rows=common,Joined_Rows=j,Left_Group_Rows_Summed=ar,Right_Group_Rows_Summed=br,Many_To_Many_Parent_Rows=mm,Potential_Fanout=j>ar or j>br)))
            counts.cache_clear();check('Fanout population',sum(r['Potential_Fanout'] for r in risks)==397);reports['fanout_validation.json']=risks
            vg=defaultdict(list);vm=defaultdict(list)
            for r in grains:vg[r['View']].append(r)
            for r in measures:vm[r['View']].append(r)
            vmap={r['View']:r for r in views}
            for entry in catalog:
                v=entry['View'];cur=c.execute('SELECT * FROM '+q(v));cols=[x[0] for x in cur.description];rows=cur.fetchall();n=len(rows);full=Counter(tuple(map(typed,r)) for r in rows);old=vmap[v]
                check('View '+v,cols==entry['Columns'] and n==entry['Rows']==old['Rows'] and n-len(full)==old['Exact_Duplicate_Excess'] and sum(x>1 for x in full.values())==old['Duplicate_Groups'] and not old['Grain_Certified']);del full
                for r in vg[v]:check('Grain '+v+'/'+','.join(r['Columns']),equal_fields(r,grain(rows,[cols.index(k) for k in r['Columns']])))
                check('Measure inventory '+v,[r['Column'] for r in vm[v]]==cols)
                for r in vm[v]:
                    j=cols.index(r['Column']);nn=sum(x[j] is not None for x in rows);num=sum(numeric(x[j]) for x in rows);check('Measure '+v+'/'+r['Column'],equal_fields(r,dict(Rows=n,Null_Rows=n-nn,Numeric_Parseable=num,NonNumeric_Nonnull=nn-num,Classification=classify(r['Column']),Aggregation_Approved=False)))
            reports['view_validation.json']=views;reports['grain_validation.json']=grains;reports['measure_validation.json']=measures
            oldsum={r['Module']:r for r in load(h/'reconciliation_summary.json')};oldrows=load(h/'reconciliation_details.json');rs=[]
            for spec in specs():
                name=spec[0];rows,m=reconcile(c,spec);check('Reconciliation '+name,rows==oldrows[name] and equal_fields(oldsum[name],m) and oldsum[name]['Approved'] is False);rs.append(dict(Module=name,Groups=len(rows),**m))
            check('Reconciliation population',len(rs)==len(oldsum)==len(oldrows)==18);reports['reconciliation_validation.json']=rs
            gl=defaultdict(list)
            for t,k,dv,cv in c.execute('SELECT SourceDocumentType,SourceDocumentID,Debit,Credit FROM GLEntry'):gl[t,k].append((dv,cv))
            oldgl=load(h/'ledger_document_reconciliation.json');check('Ledger population',len(gl)==len(oldgl)==263006 and sum(map(len,gl.values()))==815921)
            for r in oldgl:
                vals=gl.pop((r['Source_Type'],r['Source_ID']));ds=cs=bad=0
                for dv,cv in vals:
                    try:x,y=units(dv),units(cv);ds+=x;cs+=y
                    except (ValueError,InvalidOperation):bad+=1
                diff=None if bad else ds-cs
                if not equal_fields(r,dict(Rows=len(vals),Debit_Minor=ds,Credit_Minor=cs,Invalid_Values=bad,Difference_Minor=diff,Status='INVALID_NUMERIC' if bad else 'EXACT' if diff==0 else 'OBSERVED_DIFFERENCE')):raise ValueError('Ledger mismatch '+str(r['Source_ID']))
            check('Ledger exact reconstruction',not gl);reports['ledger_validation.json']=dict(Groups=len(oldgl),Rows=815921,Passed=True)
            cap=defaultdict(list)
            for w,s,e,l,av in c.execute('SELECT WorkCenterID,BucketWeekStartDate,BucketWeekEndDate,PlannedLoadHours,AvailableHours FROM RoughCutCapacityPlan'):cap[w,s,e].append((l,av))
            oldcap=load(h/'capacity_grain_diagnostic.json');check('Capacity population',len(cap)==len(oldcap)==804 and sum(map(len,cap.values()))==55051)
            for r in oldcap:
                vals=cap.pop((r['WorkCenterID'],r['WeekStart'],r['WeekEnd']));bad=False;ls=[];avs=set()
                for l,av in vals:
                    try:ls.append(units(l));avs.add(units(av))
                    except (ValueError,InvalidOperation):bad=True
                check('Capacity '+str((r['WorkCenterID'],r['WeekStart'])),equal_fields(r,dict(Rows=len(vals),Load_Minor=None if bad else sum(ls),Availability_Once_Minor=next(iter(avs)) if len(avs)==1 and not bad else None,Status='POLICY_BLOCKED' if len(avs)==1 and not bad else 'GRAIN_INCOMPATIBLE')))
            check('Capacity exact reconstruction',not cap);reports['capacity_validation.json']=oldcap
        reports['policy_blockers.json']=load(h/'policy_blockers.json');check('Policy blockers retained',all(r['Approved'] is False for r in reports['policy_blockers.json']))
        reports['methodology.json']={'Scope':'Independent Python key counts, sorted typed grain groups, exact rational scaling and grouped reconciliation; historical candidate inventory reused; no new business approvals','Limitations':'Python equality may differ from SQLite affinity/collation; mismatch fails closed. Measure naming rules reused, not semantic certification. No independent reconstruction of all view SQL semantics or repeated-measure diagnostics. All dates included. Local reports not public.'}
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('reconciliation_validation.json',[]))==18 and len(reports.get('capacity_validation.json',[]))==804 and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='54E',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Independent_Validation_Passed=passed,Ready_For_Technical_Closure=passed,Reconciliation_Modules=len(reports.get('reconciliation_validation.json',[])),Ledger_Document_Groups=reports.get('ledger_validation.json',{}).get('Groups',0),Capacity_Groups=len(reports.get('capacity_validation.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
