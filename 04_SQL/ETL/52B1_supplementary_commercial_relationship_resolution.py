"""52B1: read-only commercial relationship diagnostics; no business certification."""
import argparse, datetime, hashlib, json, sqlite3, sys, re
from pathlib import Path
from collections import Counter
from decimal import Decimal, InvalidOperation
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='C066126DD219F03295932E52C110B8CE2C6F96C0587F380D90F9BE9A02C9D637'
DB='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
TARGET={'PriceList':(14,11),'PriceListLine':(2346,7),'PriceOverrideApproval':(412,13),'CreditMemoLine':(637,14),'PromotionProgram':(9,13)}
CUTOFF='2026-12-13'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm'))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))

from collections import defaultdict
from decimal import ROUND_HALF_UP, ROUND_HALF_EVEN

def assess(c,check):
    c.row_factory=sqlite3.Row
    def rows(t):return [dict(r) for r in c.execute('SELECT * FROM '+q(t))]
    data={t:rows(t) for t in list(TARGET)+['Customer','Item','Employee','SalesOrder','SalesOrderLine','SalesInvoiceLine','CreditMemo','SalesReturn','SalesReturnLine']}
    def idx(t,k):return {r[k]:r for r in data[t]}
    def d(v):return Decimal(str(v))
    def date(v):return datetime.date.fromisoformat(str(v)[:10]).isoformat() if v else None
    def active(r,dt):return bool(dt and date(r['EffectiveStartDate']) and date(r['EffectiveEndDate']) and date(r['EffectiveStartDate'])<=dt<=date(r['EffectiveEndDate']))
    customer=idx('Customer','CustomerID');item=idx('Item','ItemID');employee=idx('Employee','EmployeeID');pl=idx('PriceList','PriceListID');pll=idx('PriceListLine','PriceListLineID');ov=idx('PriceOverrideApproval','PriceOverrideApprovalID');promo=idx('PromotionProgram','PromotionID');orders=idx('SalesOrder','SalesOrderID');sol=idx('SalesOrderLine','SalesOrderLineID');cm=idx('CreditMemo','CreditMemoID');ret=idx('SalesReturn','SalesReturnID');rl=idx('SalesReturnLine','SalesReturnLineID')
    rel=[]
    for t,col,target,key,alt in [('PriceList','CustomerID','Customer','CustomerID','CustomerName'),('CreditMemoLine','PromotionID','PromotionProgram','PromotionID','PromotionCode'),('CreditMemoLine','PriceOverrideApprovalID','PriceOverrideApproval','PriceOverrideApprovalID','SalesOrderLineID')]+[(t,k,target,k,None) for t in ['SalesOrderLine','SalesInvoiceLine'] for k,target in [('PriceListLineID','PriceListLine'),('PromotionID','PromotionProgram'),('PriceOverrideApprovalID','PriceOverrideApproval')]]:
        dest=idx(target,key);v=[r[col] for r in data[t] if r[col] is not None];missing=[x for x in v if x not in dest];norm=Counter(str(x).strip().casefold() for x in dest);alts=Counter(str(r[alt]).strip().casefold() for r in data[target] if alt and r[alt] is not None);rel.append(dict(Table=t,Column=col,Target=target,Eligible=len(v),Exact=len(v)-len(missing),Unmatched=len(missing),Unique_Normalized_Candidates=sum(norm[str(x).strip().casefold()]==1 for x in missing),Alternative_Field=alt,Unique_Alternative_Candidates=sum(alts[str(x).strip().casefold()]==1 for x in missing)))
    check('Known unmatched references reproduced',[r['Unmatched'] for r in rel[:3]]==[7,53,16])
    numeric=[]
    fields={'PriceListLine':['MinimumQuantity','UnitPrice','MinimumUnitPrice'],'PriceOverrideApproval':['ReferenceUnitPrice','RequestedUnitPrice','ApprovedUnitPrice'],'CreditMemoLine':['Quantity','BaseListPrice','UnitPrice','Discount','LineTotal'],'PromotionProgram':['DiscountPct'],'CreditMemo':['SubTotal','FreightCreditAmount','TaxAmount','GrandTotal'],'SalesOrderLine':['Quantity','UnitPrice','LineTotal'],'SalesInvoiceLine':['Quantity','UnitPrice','LineTotal'],'SalesReturnLine':['QuantityReturned']}
    for t,fs in fields.items():
        for f in fs:
            vals=[d(r[f]) for r in data[t] if r[f] is not None];check('Finite numeric '+t+'.'+f,all(x.is_finite() for x in vals));numeric.append(dict(Table=t,Column=f,NonNull=len(vals),Nulls=len(data[t])-len(vals),Maximum_Decimal_Places=max((max(0,-x.as_tuple().exponent) for x in vals),default=0),Sum=str(sum(vals,Decimal(0)))))
    pricing=Counter();tiers=defaultdict(list)
    for r in pl.values():
        pricing['Invalid_Interval']+=date(r['EffectiveStartDate'])>date(r['EffectiveEndDate']);pricing['Effective_At_Cutoff']+=active(r,CUTOFF);pricing['Approval_Employee_Unmatched']+=r['ApprovedByEmployeeID'] is not None and r['ApprovedByEmployeeID'] not in employee
    for r in pll.values():
        pricing['Below_Minimum_Price']+=d(r['UnitPrice'])<d(r['MinimumUnitPrice']);pricing['Nonpositive_Threshold']+=d(r['MinimumQuantity'])<=0;tiers[r['PriceListID'],r['ItemID']].append(r)
    pricing['Unused_Lists']=len(set(pl)-{r['PriceListID'] for r in pll.values()});pricing['Repeated_Tier_Groups']=sum(len({r['MinimumQuantity'] for r in v})!=len(v) for v in tiers.values())
    for v in tiers.values():
        v.sort(key=lambda r:d(r['MinimumQuantity']));pricing['Increasing_Tier_Price_Pairs']+=sum(d(b['UnitPrice'])>d(a['UnitPrice']) for a,b in zip(v,v[1:]))
    for i,a in enumerate(pl.values()):
        for b in list(pl.values())[i+1:]:
            if (a['ScopeType'],a['CustomerID'],a['CustomerSegment'])==(b['ScopeType'],b['CustomerID'],b['CustomerSegment']):pricing['Same_Scope_Overlapping_Pairs']+=max(date(a['EffectiveStartDate']),date(b['EffectiveStartDate']))<=min(date(a['EffectiveEndDate']),date(b['EffectiveEndDate']))
    eligibility=Counter()
    for r in sol.values():
        l=pll.get(r['PriceListLineID']);o=orders.get(r['SalesOrderID']);eligibility['Order_Lines']+=1
        if not l or not o:eligibility['Missing_List_Or_Order']+=1;continue
        h=pl[l['PriceListID']];cu=customer.get(o['CustomerID'],{});eligibility['Matched_List_Line']+=1;eligibility['Item_Mismatch']+=r['ItemID']!=l['ItemID'];eligibility['Outside_Effective_Dates']+=not active(h,date(o['OrderDate']));eligibility['Below_Quantity_Threshold']+=d(r['Quantity'])<d(l['MinimumQuantity']);eligibility['Customer_Scope_Mismatch']+=h['CustomerID'] is not None and h['CustomerID']!=o['CustomerID'];eligibility['Segment_Mismatch']+=h['CustomerSegment'] is not None and h['CustomerSegment']!=cu.get('CustomerSegment');eligibility['Below_List_Minimum']+=d(r['UnitPrice'])<d(l['MinimumUnitPrice'])
    approvals=Counter();pending=Counter();authority=Counter();invoice_by_order=defaultdict(list)
    for r in data['SalesInvoiceLine']:invoice_by_order[r['SalesOrderLineID']].append(r)
    for r in ov.values():
        a=sol[r['SalesOrderLineID']];o=orders[a['SalesOrderID']];bucket=pending if r['Status']=='Pending' else approvals;bucket['Rows']+=1;bucket['Item_Mismatch']+=a['ItemID']!=r['ItemID'];bucket['Customer_Mismatch']+=o['CustomerID']!=r['CustomerID'];bucket['Order_Price_Equals_Recorded_Approved']+=d(a['UnitPrice'])==d(r['ApprovedUnitPrice']);bucket['Order_Price_Equals_Requested']+=d(a['UnitPrice'])==d(r['RequestedUnitPrice']);bucket['Order_Override_ID_Exact']+=a['PriceOverrideApprovalID']==r['PriceOverrideApprovalID'];bucket['Missing_Approval_Date']+=not r['ApprovedDate'];bucket['Missing_Approver']+=not r['ApprovedByEmployeeID'];bucket['Request_After_Cutoff']+=date(r['RequestDate'])>CUTOFF;bucket['Approval_Before_Request']+=bool(r['ApprovedDate'] and date(r['ApprovedDate'])<date(r['RequestDate']));bucket['Invoice_Lines']+=len(invoice_by_order[a['SalesOrderLineID']]);bucket['Invoice_Price_Equals_Recorded_Approved']+=sum(d(x['UnitPrice'])==d(r['ApprovedUnitPrice']) for x in invoice_by_order[a['SalesOrderLineID']]);e=employee.get(r['ApprovedByEmployeeID']);authority['Approver_Matched']+=e is not None;authority['Requester_Matched']+=r['RequestedByEmployeeID'] in employee
        if e and e['MaxApprovalAmount'] is not None:authority['Candidate_Quantity_Weighted_Reduction_Above_Recorded_Limit']+=max(Decimal(0),d(r['ReferenceUnitPrice'])-d(r['ApprovedUnitPrice']))*d(a['Quantity'])>d(e['MaxApprovalAmount'])
    credits=Counter();sums=defaultdict(Decimal);rounding=Counter()
    for r in data['CreditMemoLine']:
        h=cm[r['CreditMemoID']];sums[r['CreditMemoID']]+=d(r['LineTotal']);rr=rl.get(r['SalesReturnLineID']);credits['Return_Line_Matched']+=rr is not None
        if rr:credits['Return_Item_Mismatch']+=rr['ItemID']!=r['ItemID'];credits['Return_Header_Mismatch']+=rr['SalesReturnID']!=h['SalesReturnID'];credits['Credit_Quantity_Above_Return']+=d(r['Quantity'])>d(rr['QuantityReturned'])
        for name,v in [('Quantity_Times_Unit',d(r['Quantity'])*d(r['UnitPrice'])),('Quantity_Times_Unit_Less_Discount',d(r['Quantity'])*d(r['UnitPrice'])*(1-d(r['Discount'])))]:
            for mode in [ROUND_HALF_UP,ROUND_HALF_EVEN]:rounding[name+'_'+mode]+=v.quantize(Decimal('.01'),rounding=mode)==d(r['LineTotal'])
    diff=Decimal(0)
    for k,h in cm.items():
        credits['Headers']+=1;credits['Headers_With_Lines']+=k in sums;delta=sums[k]-d(h['SubTotal']);credits['Header_Subtotal_Exact']+=delta==0;credits['Header_Subtotal_Different']+=delta!=0;diff+=delta;credits['Header_Total_Arithmetic_Exact']+=d(h['SubTotal'])+d(h['FreightCreditAmount'])+d(h['TaxAmount'])==d(h['GrandTotal'])
    promotion=Counter()
    for r in promo.values():promotion['Programs']+=1;promotion['Invalid_Interval']+=date(r['EffectiveStartDate'])>date(r['EffectiveEndDate']);promotion['Effective_At_Cutoff']+=active(r,CUTOFF)
    for r in sol.values():
        if not r['PromotionID']:continue
        promotion['Order_Lines_With_Reference']+=1;pr=promo.get(r['PromotionID']);promotion['Exact_Reference']+=pr is not None
        if pr:
            o=orders[r['SalesOrderID']];cu=customer.get(o['CustomerID'],{});it=item.get(r['ItemID'],{});promotion['Outside_Dates']+=not active(pr,date(o['OrderDate']));promotion['Segment_Mismatch']+=pr['CustomerSegment'] is not None and pr['CustomerSegment']!=cu.get('CustomerSegment');promotion['Item_Group_Mismatch']+=pr['ItemGroup'] is not None and pr['ItemGroup']!=it.get('ItemGroup');promotion['Collection_Mismatch']+=pr['CollectionName'] is not None and pr['CollectionName']!=it.get('CollectionName')
    check('All commercial source rows assessed',sum(len(data[t]) for t in TARGET)==3418);check('Override population reconciled',pending['Rows']+approvals['Rows']==412);check('Credit population reconciled',credits['Headers']==612 and len(data['CreditMemoLine'])==637)
    return {'relationship_resolution.json':rel,'numeric_precision.json':numeric,'pricing_resolution.json':dict(pricing),'pricing_eligibility.json':dict(eligibility),'override_resolution.json':dict(Approved_or_other=dict(approvals),Pending=dict(pending),Authority_Diagnostics=dict(authority)),'credit_reconciliation.json':dict(Counts=dict(credits),Line_Total=str(sum(sums.values())),Net_Subtotal_Difference=str(diff),Rounding_Candidates=dict(rounding)),'promotion_resolution.json':dict(promotion),'design_readiness.json':dict(Technical_Diagnostics_Completed=True,Mapping_Approved=False,Price_Precedence_Approved=False,Approval_Policy_Confirmed=False,Promotion_Attribution_Certified=False,Credit_Accounting_Certified=False)}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve()
    out=root/'Backups'/'Commercial_Relationship_Resolution_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    reports={};controls=[];before={};initial=None;error=None;prod=root/'enterprise_business_health.db'
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        folder=root/'Backups'/'Supplementary_Commercial_Source_Assessment_Runs'/'20261214_052835_115482';p=folder/'summary.json';before[p]=sha(p);check('52A pinned summary',before[p]==PIN);s=load(p)
        check('52A approval',s['Script']=='52A' and s['Source_Assessment_Passed'] and s['Ready_For_Relationship_Review'] and s['Controls_Assessed']==s['Controls_Passed']==51 and s['Controls_Failed']==0 and s['Execution_Error'] is None and len(s['Report_SHA256'])==14)
        for n,h in s['Report_SHA256'].items():
            check('Safe report name '+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report hash '+n,before[p]==h)
        check('Production fingerprint',before[prod]==DB);check('Production journal absence',clean(prod))
        reports['governance.json']=load(folder/'governance.json');reports['promotion_status.json']=load(folder/'promotion_status.json')
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();check('Schema counts',Counter(t for t,n in schema)=={'table':85,'index':82,'view':188});tables={n for t,n in schema if t=='table' and not n.startswith('audit_')};cols={t:c.execute('PRAGMA table_info('+q(t)+')').fetchall() for t in tables};counts={t:c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0] for t in tables};check('Business baseline',len(tables)==82 and sum(counts.values())==2270230 and sum(map(len,cols.values()))==922)
            for r in load(folder/'table_profiles.json'):
                t=r['Table'];check('Source schema '+t,counts[t]==r['Rows'] and [x[1] for x in cols[t]]==[x['Column'] for x in r['Schema']])
            reports.update(assess(c,check))
        reports['methodology.json']=dict(Cutoff=CUTOFF,Limitations=['Exact identifier and alternative code matches are diagnostic only; no mapping is adopted.','Date eligibility uses inclusive date prefixes and current customer attributes, not historical master data.','No price precedence or approval authority policy assumed.','Decimal rounding comparisons are hypothetical half-up and half-even, not certified policy.','No revenue leakage, promotional ROI or accounting certification.','Historical files hashed only; no row-level identifiers exported.'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Production journal absence after assessment',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'design_readiness.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='52B1',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Relationship_Assessment_Passed=passed,Ready_For_SQL_Design_Review=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
