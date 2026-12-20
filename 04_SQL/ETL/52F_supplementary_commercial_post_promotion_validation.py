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
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args();root=args.root.resolve();archive=root/'Backups'/'Commercial_Post_Promotion_Validation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');archive.mkdir(parents=True);reports={};controls=[];error=None;before={};connections=[]
 def check(n,ok):
  controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
  if not ok:raise RuntimeError(n)
 def inventory():return {x for x in root.rglob('*') if x.is_file() and (x.suffix.lower() in ('.db','.sqlite','.sqlite3') or x.name.endswith(('-wal','-shm','-journal')))}
 def clean(f):return not any(Path(str(f)+ext).exists() for ext in ('-wal','-shm','-journal'))
 try:
  evidence=set();hist=[]
  for folder,rid,pin in PINS:
   a=root/'Backups'/folder/rid;f=a/'summary.json';check('Summary '+rid,sha(f)==pin);z=load(f);hist.append((a,z));evidence.add(f)
   check('Historical success '+rid,z['Controls_Failed']==0 and z['Execution_Error'] is None)
   for n,h in z['Report_SHA256'].items():
    check('Safe report name '+rid+' '+n,Path(n).name==n);f=a/n;check('Evidence '+rid+' '+n,sha(f)==h);evidence.add(f)
  a,impl=hist[0];commit,co=hist[-1];check('Implementation approved',impl['Implementation_Passed']);check('Independent validation approved',hist[1][1]['Independent_Validation_Passed']);check('Regression approved',hist[2][1]['Regression_Validation_Passed'] and hist[2][1]['Existing_Views_Validated']==188);check('Rehearsal approved',hist[3][1]['Promotion_Rehearsal_Passed']);check('Commit approved',co['Mode']=='commit' and co['Production_Promoted'] and co['Ready_For_Post_Promotion_Validation'] and co['Production_SHA256']==DEV)
  prod=root/'enterprise_business_health.db';dev=root/'Development'/'enterprise_business_health_supplementary_commercial_20261214_182351_130555_dev.db';backup=commit/'enterprise_business_health_before_supplementary_commercial.db';candidate=commit/'production_candidate.db';dbfiles=inventory();print('Fingerprinting historical files...',flush=True);before={x:sha(x) for x in dbfiles|evidence}
  for f,h in [(prod,DEV),(dev,DEV),(backup,BASE),(candidate,DEV)]:check('Operational fingerprint '+str(f),clean(f) and before[f]==h)
  changes=[]
  for r in load(commit/'preservation.json'):
   f=Path(r['File']);check('Commit preservation '+str(f),f in before and before[f]==r['After_SHA256']);
   if r['Before_SHA256']!=r['After_SHA256']:changes.append(f)
  check('Only authorized replacement',changes==[prod])
  for f in (backup,prod):
   c=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True);connections.append(c);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity '+f.name,c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys '+f.name,not c.execute('PRAGMA foreign_key_check').fetchall())
  b,c=connections
  def schema(x):return {(t,n):(tbl,sql) for t,n,tbl,sql in x.execute('SELECT type,name,tbl_name,sql FROM sqlite_master')}
  bs,cs=schema(b),schema(c);defs=load(a/'implemented_definitions.json');specs=load(a/'view_validation.json');names={x['View'] for x in defs};check('Approved inventory',len(names)==30 and names=={x['View'] for x in specs});check('Schema preservation',all(k in cs and cs[k]==v for k,v in bs.items()));check('Exact schema delta',set(cs)-set(bs)=={('view',n) for n in names});check('Approved SQL',all(cs['view',x['View']][1].strip().rstrip(';')==x['SQL'].strip().rstrip(';') for x in defs));check('Index counts',sum(t=='index' for t,n in bs)==sum(t=='index' for t,n in cs)==82);check('View counts',sum(t=='view' for t,n in bs)==188 and sum(t=='view' for t,n in cs)==218)
  tables=sorted(n for t,n in bs if t=='table');check('Table count',len(tables)==85);reports['table_validation']=[];sentinel=object()
  for t in tables:
   n=0;ok=True
   for x,y in itertools.zip_longest(b.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),c.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),fillvalue=sentinel):
    if x is sentinel or y is sentinel or repr(x)!=repr(y):ok=False;break
    n+=1
   reports['table_validation'].append(dict(Table=t,Rows=n,Exact=ok));check('Source rows '+t,ok)
  business=[t for t in tables if not t.startswith('audit_')];check('Business inventory',len(business)==82 and sum(r['Rows'] for r in reports['table_validation'] if r['Table'] in business)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in business)==922);check('Total records',sum(r['Rows'] for r in reports['table_validation'])==2270350)
  reports['precision']=[]
  for r in load(a/'precision.json'):
   vs=[u(x[0]) for x in c.execute('SELECT '+q(r['Column'])+' FROM '+q(r['Table'])) if x[0] is not None];actual=dict(Table=r['Table'],Column=r['Column'],Values=len(vs),AbsoluteSum=sum(map(abs,vs)),Maximum=max(map(abs,vs)));reports['precision'].append(actual);check('Precision '+r['Table']+'.'+r['Column'],actual==r)
  check('Precision coverage',len(reports['precision'])==20 and sum(r['Values'] for r in reports['precision'])==86507)
  V=reconstruct(b);check('Independent view inventory',set(V)==names);reports['view_validation']=compare(c,V,specs,check);check('Exact commercial coverage',len(reports['view_validation'])==30 and sum(r['Cells'] for r in reports['view_validation'])==421420);del V;b.row_factory=None
  expected={r['View']:r for r in load(commit/'view_validation.json')};reports['regression']=[]
  for t,n in sorted(cs):
   if t!='view':continue
   cur=c.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];h=collections.Counter(repr(tuple(r)) for r in cur);existing=(t,n) in bs;ok=True
   if existing:
    cur=b.execute('SELECT * FROM '+q(n));ok=cols==[x[0] for x in cur.description] and h==collections.Counter(repr(tuple(r)) for r in cur)
   count=sum(h.values());ok=ok and cols==expected[n]['Columns'] and count==expected[n]['Rows'];reports['regression'].append(dict(View=n,Rows=count,Columns=cols,Existing=existing,Passed=ok));check('Regression '+n,ok)
  check('Full regression coverage',len(reports['regression'])==218 and sum(r['Existing'] for r in reports['regression'])==188)
  reports['governance']=load(a/'governance.json');check('Historical governance preserved',reports['governance']==load(commit/'governance.json'));check('Commercial restrictions',len(c.execute('SELECT * FROM vw_sales_commercial_governance').fetchall())==6 and all(r[1]==0 for r in c.execute('SELECT * FROM vw_sales_commercial_governance')))
  reports['methodology']={'Cutoff':'2026-12-13','Limitations':['Snapshot-specific validation; no business KPI certification','Exclusive access required; read-only connections','Existing views compared as typed row multisets; no independent reconstruction of historical views']}
 except Exception as e:error=repr(e);print(error,flush=True)
 finally:
  for c in connections:c.close()
  reports['preservation']=[]
  for f,h in before.items():
   after=sha(f) if f.exists() else None;reports['preservation'].append(dict(File=str(f),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
  if before:
   ok=all(r['Unchanged'] for r in reports['preservation']) and inventory()==dbfiles and all(clean(f) for f in (prod,dev,backup,candidate));controls.append(dict(Control='Final file preservation',Status='PASS' if ok else 'FAIL'))
   if not ok:error=error or 'File preservation failed'
 reports['controls']=controls;manifest={}
 for n,r in reports.items():
  f=archive/(n+'.json');f.write_text(json.dumps(r,indent=2),encoding='utf-8');manifest[f.name]=sha(f)
 passed=error is None and len(reports.get('regression',[]))==218 and all(r['Status']=='PASS' for r in controls);summary=dict(Script='52F',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Post_Promotion_Validation_Passed=passed,Ready_For_Technical_Closure=passed,Views_Validated=len(reports.get('view_validation',[])),Cells_Compared=sum(r['Cells'] for r in reports.get('view_validation',[])),Regression_Views=len(reports.get('regression',[])),Database_Write_Operations_Performed=0,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(archive),Report_SHA256=manifest);(archive/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return 0 if passed else 1

PINS=[('Supplementary_Commercial_SQL_Implementation_Runs', '20261214_182351_130555', '5A225FC443922B650376CC01F7183FBC2B38A8568708279C7AA34F3496185CB4'), ('Commercial_Independent_Validation_Runs', '20261214_183137_033211', '6A4E0C7848C7873C1ED7DF12F1651793B3CF9F59066ADA12BE250C9B0819E710'), ('Commercial_Supplementary_Regression_Runs', '20261214_185401_240888', 'FDE9E7E7794F2B62F1DECE13D57FDEDF6F312A10E456E3320E8CC9D40EF35B75'), ('Supplementary_Commercial_Production_Promotion_Runs', '20261214_192121_576410', '0B1B742CCC36AB0C0733191EAE1D3789FC0CC91202B6A1E18AD0B0D0A8FC7761'), ('Supplementary_Commercial_Production_Promotion_Runs', '20261214_193537_897557', 'D6075D6819295DD1B040514F9A9AE95DD77D3AC234E13805E409D096D9A76797')]
if __name__=="__main__":raise SystemExit(main())
