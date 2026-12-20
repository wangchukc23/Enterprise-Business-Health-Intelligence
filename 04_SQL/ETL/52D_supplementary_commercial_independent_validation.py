"""Read-only independent commercial validation. Python standard library only."""
import sqlite3, json, hashlib, argparse, datetime, itertools, collections, re
from pathlib import Path
from decimal import Decimal, ROUND_HALF_EVEN
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
BASE='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
DEV='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def q(s):return '"'+s.replace('"','""')+'"'
def u(v):
 if v is None:return None
 assert re.fullmatch(r'[+-]?\d+(?:\.\d{1,2})?',str(v)),repr(v)
 return int(Decimal(str(v))*100)
def d(v):return v[:10] if v is not None else None
def cmp(a,b,op):return None if a is None or b is None else int(op(a,b))
def eq(a,b):return cmp(a,b,lambda x,y:x==y)
def lt(a,b):return cmp(a,b,lambda x,y:x<y)
def outside(v,a,b):return None if None in (v,a,b) else int(not d(a)<=d(v)<=d(b))
def status(v,m):return 'MISSING' if v is None else 'EXACT' if v in m else 'UNMATCHED'
def groups(rows,key):
 out=collections.defaultdict(list)
 for r in rows:out[key(r)].append(r)
 return out
def reconstruct(c):
 c.row_factory=sqlite3.Row
 def rows(t):return [dict(r) for r in c.execute('SELECT * FROM '+q(t))]
 def idx(t):return {r['PromotionID' if t=='PromotionProgram' else t+'ID']:r for r in rows(t)}
 P,L,C,O,S,I,A,E,M,H,R,T=[idx(t) for t in ('PriceList','PriceListLine','Customer','SalesOrder','SalesOrderLine','SalesInvoiceLine','PriceOverrideApproval','Employee','PromotionProgram','CreditMemo','SalesReturnLine','Item')]
 B=idx('CreditMemoLine'); V={}
 def put(n,rs):V['vw_sales_'+n]=list(rs)
 def get(n):return V['vw_sales_'+n]
 def vals(r,*ks):return tuple(r.get(k) for k in ks)
 def scope(a,b,k):return int(a.get(k) is not None and a.get(k)!=b.get(k))
 put('price_list_detail',((*vals(p,'PriceListID','ScopeType','CustomerID','CustomerSegment','CurrencyCode','Status','EffectiveStartDate','EffectiveEndDate','ApprovedDate'),'NOT_SPECIFIED' if p['CustomerID'] is None else status(p['CustomerID'],C)) for p in P.values()))
 put('price_list_line_detail',((*vals(l,'PriceListLineID','PriceListID','ItemID','MinimumQuantity'),u(l['UnitPrice']),u(l['MinimumUnitPrice']),l['Status']) for l in L.values()))
 def validity(p):return (int(d(p['EffectiveStartDate'])>d(p['EffectiveEndDate'])),1-outside('2026-12-13',p['EffectiveStartDate'],p['EffectiveEndDate']))
 used={l['PriceListID'] for l in L.values()}
 put('price_list_validity',((k,*validity(p),int(k not in used)) for k,p in P.items()))
 put('price_list_overlap',((a,b) for a,b in itertools.combinations(sorted(P),2) if vals(P[a],'ScopeType','CustomerID','CustomerSegment')==vals(P[b],'ScopeType','CustomerID','CustomerSegment') and max(d(P[a]['EffectiveStartDate']),d(P[b]['EffectiveStartDate']))<=min(d(P[a]['EffectiveEndDate']),d(P[b]['EffectiveEndDate']))))
 tier=[]
 for g in groups(L.values(),lambda r:vals(r,'PriceListID','ItemID')).values():
  prev=None
  for l in sorted(g,key=lambda r:vals(r,'MinimumQuantity','PriceListLineID')):
   price=u(l['UnitPrice']);tier.append((*vals(l,'PriceListLineID','PriceListID','ItemID','MinimumQuantity'),price,prev));prev=price
 put('price_quantity_tier_analysis',tier)
 put('product_pricing_summary',((k,len(g),min(u(r['UnitPrice']) for r in g),max(u(r['UnitPrice']) for r in g)) for k,g in groups(L.values(),lambda r:r['ItemID']).items()))
 rr=[]
 for k,s in S.items():
  l=L.get(s['PriceListLineID']);o=O.get(s['SalesOrderID']);p=P.get(l['PriceListID'],{}) if l else {};c=C.get(o['CustomerID'],{}) if o else {}; both=l is not None and o is not None
  rr.append((k,s['PriceListLineID'],int(not both),outside(o['OrderDate'],p.get('EffectiveStartDate'),p.get('EffectiveEndDate')) if both else None,scope(p,o,'CustomerID') if both else None,scope(p,c,'CustomerSegment') if both else None,int(s['ItemID']!=l['ItemID']) if l else None,lt(u(s['Quantity']),u(l['MinimumQuantity'])) if l else None,lt(u(s['UnitPrice']),u(l['MinimumUnitPrice'])) if l else None))
 put('order_pricing_eligibility',rr)
 rr=[]
 for k,i in I.items():
  s=S.get(i['SalesOrderLineID'],{});ref=s.get('PriceListLineID');l=L.get(ref,{})
  rr.append((k,i['PriceListLineID'],status(i['PriceListLineID'],L),ref,int(bool(s) and bool(l) and s['ItemID']==i['ItemID']==l['ItemID'])))
 put('invoice_pricing_reference_quality',rr)
 def total(rs,j):return sum(r[j] for r in rs if r[j] is not None)
 r=get('order_pricing_eligibility');put('pricing_exception_summary',[('ORDER',len(r),*(total(r,j) for j in (2,3,4,8))),('INVOICE',len(rr),sum(x[2]!='EXACT' for x in rr),None,None,None)])
 put('price_override_detail',((*vals(a,'PriceOverrideApprovalID','SalesOrderLineID','ItemID','CustomerID','Status','RequestDate','ApprovedDate','ReasonCode'),*(u(a[k]) for k in ('ReferenceUnitPrice','RequestedUnitPrice','ApprovedUnitPrice')),int(a['ApprovedByEmployeeID'] is None)) for a in A.values()))
 rr=[];ir=[];ar=[];ig=groups(I.values(),lambda r:r['SalesOrderLineID'])
 for k,a in A.items():
  s=S.get(a['SalesOrderLineID'],{});p=u(a['ApprovedUnitPrice']);sp=u(s.get('UnitPrice'));e=E.get(a['ApprovedByEmployeeID'],{});limit=u(e.get('MaxApprovalAmount'))
  rr.append((k,a['Status'],s.get('SalesOrderLineID'),sp,p,eq(sp,p),int(s.get('PriceOverrideApprovalID')==k)))
  for i in ig.get(a['SalesOrderLineID'],[]):ir.append((k,i['SalesInvoiceLineID'],a['Status'],u(i['UnitPrice']),p,eq(u(i['UnitPrice']),p)))
  ar.append((k,a['Status'],int(bool(e)),int(max(0,u(a['ReferenceUnitPrice'])-p)*u(s['Quantity'])>limit*100) if limit is not None else None))
 put('override_order_reconciliation',rr);put('override_invoice_reconciliation',ir);put('override_authority_diagnostic',ar)
 g=groups(ir,lambda r:r[0]);put('pending_override_exposure',((r[0],r[5],len(g[r[0]]),sum(i[5]==1 for i in g[r[0]])) for r in rr if r[1]=='Pending'))
 put('override_monthly_summary',((*k,v) for k,v in collections.Counter((a['RequestDate'][:7],a['Status']) for a in A.values()).items()))
 put('promotion_program_detail',((*vals(p,'PromotionID','PromotionCode','ScopeType','CustomerSegment','ItemGroup','CollectionName'),u(p['DiscountPct']),*vals(p,'EffectiveStartDate','EffectiveEndDate','Status')) for p in M.values()))
 put('promotion_validity',((k,*validity(p)) for k,p in M.items()))
 rr=[]
 for k,s in S.items():
  ref=s['PromotionID']
  if ref is None:continue
  p=M.get(ref);o=O.get(s['SalesOrderID'],{});c=C.get(o.get('CustomerID'),{});i=T.get(s['ItemID'],{})
  rr.append((k,ref,int(p is not None),outside(o.get('OrderDate'),p['EffectiveStartDate'],p['EffectiveEndDate']) if p else None,scope(p,c,'CustomerSegment') if p else None,scope(p,i,'ItemGroup') if p else None,scope(p,i,'CollectionName') if p else None))
 put('promotion_order_eligibility',rr);put('promotion_invoice_reference',((k,i['PromotionID'],int(i['PromotionID'] in M)) for k,i in I.items() if i['PromotionID'] is not None))
 put('promotion_transaction_summary',((src,k,v) for src,n in [('ORDER','promotion_order_eligibility'),('INVOICE','promotion_invoice_reference')] for k,v in collections.Counter(r[1] for r in get(n)).items()))
 put('promotion_exception_summary',[('ORDER',len(rr),total(rr,3),total(rr,6))])
 put('credit_memo_line_detail',((*vals(b,'CreditMemoLineID','CreditMemoID','SalesReturnLineID','ItemID'),*(u(b[k]) for k in ('Quantity','UnitPrice','Discount','LineTotal')),*vals(b,'PriceListLineID','PromotionID','PriceOverrideApprovalID','PricingMethod')) for b in B.values()))
 rr=[];rounds=[]
 for k,b in B.items():
  r=R.get(b['SalesReturnLineID'],{});h=H.get(b['CreditMemoID'],{});rr.append((k,r.get('SalesReturnLineID'),int(r.get('ItemID')!=b['ItemID']),int(r.get('SalesReturnID')!=h.get('SalesReturnID')),lt(u(r.get('QuantityReturned')),u(b['Quantity']))))
  recorded=u(b['LineTotal']);candidate=int((Decimal(str(b['Quantity']))*Decimal(str(b['UnitPrice']))*(1-Decimal(str(b['Discount'])))*100).quantize(Decimal('1'),rounding=ROUND_HALF_EVEN));rounds.append((k,recorded,candidate,recorded-candidate))
 put('credit_return_reconciliation',rr);put('credit_rounding_diagnostic',rounds)
 g=groups(B.values(),lambda b:b['CreditMemoID']);rr=[]
 for k,h in H.items():
  sub=u(h['SubTotal']);line=sum(u(b['LineTotal']) for b in g[k]);rr.append((k,sub,line,line-sub,sub+u(h['FreightCreditAmount'])+u(h['TaxAmount'])-u(h['GrandTotal'])))
 put('credit_header_reconciliation',rr)
 for name,key in [('credit_product_summary',lambda b:b['ItemID']),('credit_monthly_summary',lambda b:H[b['CreditMemoID']]['CreditMemoDate'][:7])]:put(name,((k,len(g),sum(u(b['LineTotal']) for b in g)) for k,g in groups(B.values(),key).items()))
 put('credit_reference_quality',((k,status(b['PromotionID'],M),status(b['PriceOverrideApprovalID'],A)) for k,b in B.items()))
 put('commercial_quality_summary',[('INVOICE_PRICE_REFERENCE_UNMATCHED',sum(r[2]=='UNMATCHED' for r in get('invoice_pricing_reference_quality'))),('PENDING_OVERRIDE',len(get('pending_override_exposure'))),('CREDIT_ROUNDING_DIFFERENCE',sum(r[3]!=0 for r in rounds))])
 put('commercial_governance',((k,0) for k in ('MAPPING_APPROVED','PRICE_PRECEDENCE_APPROVED','APPROVAL_POLICY_CONFIRMED','PROMOTION_ATTRIBUTION_CERTIFIED','CREDIT_ACCOUNTING_CERTIFIED','PUBLIC_RELEASE_APPROVED')))
 return V
def compare(c,V,specs,check):
 out=[]
 for s in specs:
  n=s['View'];cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];actual=[tuple(r) for r in cur];expected=V[n];g=[cols.index(k) for k in s['Grain']];keys=[tuple(r[j] for j in g) for r in actual]
  same=collections.Counter(map(repr,actual))==collections.Counter(map(repr,expected));ok=same and cols==s['Columns'] and len(actual)==s['Rows'] and len(set(keys))==len(keys) and all(None not in k for k in keys)
  out.append(dict(View=n,Rows=len(actual),Columns=len(cols),Cells=len(actual)*len(cols),Exact=same,Passed=ok));check(n,ok)
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args();root=args.root.resolve();run=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');archive=root/'Backups'/'Commercial_Independent_Validation_Runs'/run;archive.mkdir(parents=True);reports={};controls=[];error=None;before={};connections=[]
 def check(n,ok):
  controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL'))
  if not ok:raise RuntimeError(n)
 def inventory():return {x for x in root.rglob('*') if x.is_file() and (x.suffix.lower() in ('.db','.sqlite','.sqlite3') or x.name.endswith(('-wal','-shm','-journal')))}
 try:
  summaries=[];evidence=set()
  for folder,rid,h in [('Supplementary_Commercial_SQL_Design_Runs','20261214_181314_090013','94DA3616EA37D39876535EA0561C0555E36FA322AA0EF92219D352BD6DFFE9A1'),('Supplementary_Commercial_SQL_Implementation_Runs','20261214_182351_130555','5A225FC443922B650376CC01F7183FBC2B38A8568708279C7AA34F3496185CB4')]:
   a=root/'Backups'/folder/rid;f=a/'summary.json';check('Summary '+rid,sha(f)==h);s=load(f);summaries.append((a,s));evidence.add(f)
   for n,h in s['Report_SHA256'].items():f=a/n;check('Evidence '+rid+' '+n,sha(f)==h);evidence.add(f)
  a,s=summaries[1];check('Implementation approved',s['Implementation_Passed'] and s['Ready_For_Independent_Validation'] and s['Development_Transaction_Committed'] and not s['Production_Promoted'])
  prod=root/'enterprise_business_health.db';dev=root/'Development'/'enterprise_business_health_supplementary_commercial_20261214_182351_130555_dev.db';dbfiles=inventory();before={x:sha(x) for x in dbfiles|evidence};check('Production fingerprint',before[prod]==BASE);check('Development fingerprint',before[dev]==DEV)
  for f in (prod,dev):
   check('Clean journal '+f.name,not any(Path(str(f)+ext).exists() for ext in ('-wal','-shm','-journal')));c=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True);connections.append(c);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity '+f.name,c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys '+f.name,not c.execute('PRAGMA foreign_key_check').fetchall())
  b,c=connections
  def schema(x):return { (t,n):sql for t,n,sql in x.execute('SELECT type,name,sql FROM sqlite_master') if not n.startswith('sqlite_')}
  bs,cs=schema(b),schema(c);defs=load(a/'implemented_definitions.json');specs=load(a/'view_validation.json');check('Design definitions match',defs==load(summaries[0][0]/'design_definitions.json'));check('Design specifications match',specs==load(summaries[0][0]/'view_specifications.json'));check('Schema preservation',all(cs.get(k)==v for k,v in bs.items()));check('Exact schema delta',set(cs)-set(bs)=={('view',x['View']) for x in defs});check('Definitions persisted',all(cs['view',x['View']].strip().rstrip(';')==x['SQL'].strip().rstrip(';') for x in defs))
  tables=sorted(n for t,n in bs if t=='table');check('Table count',len(tables)==85);reports['table_validation']=[];sentinel=object()
  for t in tables:
   n=0;ok=True
   for x,y in itertools.zip_longest(b.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),c.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),fillvalue=sentinel):
    n+=1
    if repr(x)!=repr(y):ok=False;break
   reports['table_validation'].append(dict(Table=t,Rows=n,Exact=ok));check('Source rows '+t,ok)
  check('Total source records',sum(r['Rows'] for r in reports['table_validation'])==2270350)
  reports['precision']=[]
  for r in load(a/'precision.json'):
   vs=[u(x[0]) for x in b.execute('SELECT '+q(r['Column'])+' FROM '+q(r['Table'])) if x[0] is not None];actual=dict(Table=r['Table'],Column=r['Column'],Values=len(vs),AbsoluteSum=sum(map(abs,vs)),Maximum=max(map(abs,vs)));reports['precision'].append(actual);check('Precision '+r['Table']+'.'+r['Column'],actual==r)
  V=reconstruct(b);check('Independent view inventory',set(V)=={x['View'] for x in specs});reports['view_validation']=compare(c,V,specs,check)
  reports['regression']=[];b.row_factory=None
  for t,n in sorted(cs):
   if t!='view':continue
   cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];h=collections.Counter(repr(tuple(r)) for r in cur);ok=True
   if (t,n) in bs:
    cur=b.execute('SELECT * FROM '+q(n));ok=cols==[x[0] for x in cur.description] and h==collections.Counter(repr(tuple(r)) for r in cur)
   reports['regression'].append(dict(View=n,Rows=sum(h.values()),Existing=(t,n) in bs,Exact=ok));check('Regression '+n,ok)
  check('Regression count',len(reports['regression'])==218)
  reports['synthetic_tests']=[dict(Test=n,Passed=ok) for n,ok in [('Negative scale',u('-1.25')==-125),('Null scale',u(None) is None),('Inclusive boundary',outside('2026-12-13','2026-12-13','2026-12-13')==0),('Missing reference',status('x',{})=='UNMATCHED'),('Half even',Decimal('2.5').quantize(Decimal('1'),rounding=ROUND_HALF_EVEN)==2),('Negative half even',Decimal('-2.5').quantize(Decimal('1'),rounding=ROUND_HALF_EVEN)==-2)]]
  for r in reports['synthetic_tests']:check(r['Test'],r['Passed'])
  reports['governance']=load(a/'governance.json');reports['methodology']={'Cutoff':'2026-12-13','Limitations':['Snapshot-specific Python reconstruction; helper tests only, not full SQL fixtures','No business policy certification','Read-only database access; report files written separately']}
 except Exception as e:error=repr(e)
 finally:
  for c in connections:c.close()
  reports['preservation']=[]
  for f,h in before.items():
   after=sha(f) if f.exists() else None;reports['preservation'].append(dict(File=str(f),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
  if before:
   ok=all(r['Unchanged'] for r in reports['preservation']) and inventory()==dbfiles;controls.append(dict(Control='Final file preservation',Status='PASS' if ok else 'FAIL'))
   if not ok:error=error or 'File preservation failed'
  reports['controls']=controls;manifest={}
  for n,r in reports.items():
   f=archive/(n+'.json');f.write_text(json.dumps(r,indent=2),encoding='utf-8');manifest[f.name]=sha(f)
  passed=error is None and all(r['Status']=='PASS' for r in controls);summary=dict(Script='52D',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Independent_Validation_Passed=passed,Ready_For_Production_Promotion=passed,Views_Validated=len(reports.get('view_validation',[])),Cells_Compared=sum(r['Cells'] for r in reports.get('view_validation',[])),Production_Promoted=False,Database_Write_Operations_Performed=0,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(archive),Report_SHA256=manifest);(archive/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
