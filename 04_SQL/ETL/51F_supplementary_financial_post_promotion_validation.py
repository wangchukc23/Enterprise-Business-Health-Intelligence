"""51F: post-promotion validation; read-only databases."""
import argparse, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from decimal import Decimal
from collections import Counter, defaultdict
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='A18C548F005B56254BD389F514A6883BEE338B3080B42FD80C54D85C07C4B6F3'
PROD='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
DEV='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
RUN='20261213_205425_640537'; CUT='2026-12-13'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm'))}
def amount(x):
    if x is None:return None
    if isinstance(x,float):raise ValueError('Floating source amount')
    n=Decimal(str(x))*100
    if not n.is_finite() or n!=n.to_integral_value() or abs(n)>2**63-1:raise ValueError('Invalid scaled amount')
    return int(n)
def eligible(x):return x is not None and x<=CUT
def schema(c):return c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
def connect(p):
    c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');return c
def reconstruct(c):
    def rows(t,cols):return c.execute('SELECT '+cols+' FROM '+q(t))
    E={}; grains={}
    def put(n,r,k):E['vw_fin_'+n]=list(r);grains['vw_fin_'+n]=k
    budgets={}; monthly=Counter(); mapping=Counter(); planned=Counter(); centers={x[0] for x in rows('CostCenter','CostCenterID')}
    for t,n in [('Budget','budget_source_detail'),('BudgetLine','budget_line_detail')]:
        b=[]; totals=Counter()
        for id,y,m,a,cc,date,val in rows(t,t+'ID,FiscalYear,Month,AccountID,CostCenterID,ApprovedDate,BudgetAmount'):
            v=amount(val);flag=int(eligible(date));b.append((id,y,m,a,cc,date,v,flag));totals[y,m,a]+=v;monthly[t,y,m,flag]+=v;mapping[t,'null' if cc is None else 'matched' if cc in centers else 'unmatched']+=1
            if flag:planned[t,y,m,a]+=v
        budgets[t]=totals;put(n,b,1)
    b,l=budgets['Budget'],budgets['BudgetLine'];put('budget_source_overlap',[(*k,b.get(k),l.get(k),'line_only' if k not in b else 'budget_only' if k not in l else 'equal' if b[k]==l[k] else 'different') for k in b.keys()|l.keys()],3)
    put('budget_cost_center_quality',[(*k,v) for k,v in mapping.items()],2);put('budget_monthly_summary',[(*k,v) for k,v in monthly.items()],4)
    debt=list(rows('DebtScheduleLine','DebtScheduleLineID,DebtAgreementID,PaymentSequence,PaymentDate,JournalEntryID,Status,BeginningPrincipal,PrincipalAmount,InterestAmount,PaymentAmount,EndingPrincipal')); journal={r[4] for r in debt if r[4] is not None}; ledger=Counter(); debits=Counter(); docs=set()
    for y,m,a,date,doc,d,cr in rows('GLEntry','FiscalYear,FiscalPeriod,AccountID,PostingDate,SourceDocumentID,Debit,Credit'):
        dv,cv=amount(d),amount(cr);docs.add(doc)
        if eligible(date):ledger[y,m,a]+=dv-cv
        if doc in journal:debits[doc,a]+=dv
    put('budget_ledger_comparison',[(*k,v,ledger.get(k[1:]),'Unapproved period and sign alignment') for k,v in planned.items()],4)
    receipts={r[0]:(*r[:-1],amount(r[-1])) for r in rows('CashReceipt','CashReceiptID,ReceiptDate,CustomerID,PaymentMethod,DepositDate,Amount')};put('cash_receipt_detail',receipts.values(),1)
    invoices={r[0]:r for r in rows('SalesInvoice','SalesInvoiceID,InvoiceDate,CustomerID,GrandTotal')}; apps=[]; ar=Counter(); ai=Counter()
    for id,r,i,date,val in rows('CashReceiptApplication','CashReceiptApplicationID,CashReceiptID,SalesInvoiceID,ApplicationDate,AppliedAmount'):
        v=amount(val);rr=receipts[r];ii=invoices[i];apps.append((id,r,i,date,v,rr[1],ii[1],int(rr[2]!=ii[2])))
        if eligible(date):ar[r]+=v;ai[i]+=v
    put('cash_application_detail',apps,1); rec=[]; mc=Counter(); ms=Counter()
    for r in receipts.values():
        if eligible(r[1]):rec.append((*r,ar[r[0]],r[-1]-ar[r[0]]));mc[r[1][:7]]+=1;ms[r[1][:7]]+=r[-1]
    put('cash_receipt_reconciliation',rec,1);put('cash_collection_monthly',[(k,v,ms[k]) for k,v in mc.items()],1)
    put('invoice_allocation_diagnostic',[(i,date,amount(v),ai[i]) for i,date,customer,v in invoices.values() if eligible(date)],1)
    put('credit_memo_diagnostic',[(*r[:-1],amount(r[-1])) for r in rows('CreditMemo','CreditMemoID,OriginalSalesInvoiceID,CreditMemoDate,Status,GrandTotal')],1)
    put('customer_refund_diagnostic',[(*r[:-1],amount(r[-1])) for r in rows('CustomerRefund','CustomerRefundID,CreditMemoID,RefundDate,Amount')],1)
    agreements=list(rows('DebtAgreement','DebtAgreementID,OriginationDate,TermMonths,AnnualInterestRate,PrincipalAmount,ScheduledPaymentAmount,Status,NotesPayableAccountID,InterestExpenseAccountID')); accounts={r[0]:r[-2:] for r in agreements}
    put('debt_agreement_detail',[(*r[:4],amount(r[4]),amount(r[5]),r[6]) for r in agreements],1)
    ds=[(*r[:6],*(amount(x) for x in r[6:]),int(r[3] is not None and r[3]>CUT)) for r in debt];put('debt_schedule_detail',ds,1)
    dm=defaultdict(lambda:[0,0,0]); maturity={}; future=Counter(); dl=[]
    for id,a,seq,date,j,status,b,p,i,pay,end,flag in ds:
        k=(date[:7],flag);z=dm[k];z[0]+=pay;z[1]+=p;z[2]+=i;maturity[a]=max(date,maturity.get(a,date));future[a]+=pay if flag else 0;ac=accounts[a];dl.append((id,j,p,i,debits.get((j,ac[0])),debits.get((j,ac[1]))))
    put('debt_service_monthly',[(*k,*v) for k,v in dm.items()],2);put('debt_maturity_summary',[(a,date,future[a]) for a,date in maturity.items()],1);put('debt_ledger_diagnostic',dl,1)
    put('fixed_asset_detail',[(*r[:6],*(amount(x) for x in r[6:])) for r in rows('FixedAsset','FixedAssetID,AssetCategory,InServiceDate,DisposalDate,UsefulLifeMonths,Status,OriginalCost,OpeningAccumulatedDepreciation,ResidualValue')],1)
    ev=[(*r[:5],amount(r[5]),amount(r[6])) for r in rows('FixedAssetEvent','FixedAssetEventID,FixedAssetID,EventType,EventDate,JournalEntryID,Amount,ProceedsAmount')];put('fixed_asset_event_detail',ev,1); em=defaultdict(lambda:[0,0,0])
    for id,a,t,date,j,v,p in ev:
        z=em[t,date[:7]];z[0]+=1;z[1]+=v;z[2]+=p
    put('fixed_asset_lifecycle_summary',[(*k,*v) for k,v in em.items()],2);put('fixed_asset_ledger_diagnostic',[(r[0],r[4],int(r[4] is not None and r[4] in docs)) for r in ev],1)
    put('supplementary_quality_summary',[('receipt_allocation_difference',sum(r[-1]!=0 for r in rec)),('budget_cost_center_unmatched',sum(v for k,v in mapping.items() if k[1]=='unmatched')),('application_customer_mismatch',sum(r[-1]!=0 for r in apps))],1)
    put('supplementary_governance',[('Currency and monetary unit','Unconfirmed'),('Authoritative budget','Unconfirmed'),('Certified AR and asset carrying value','Blocked'),('Actual debt settlement','Not certified'),('Public release','Not approved')],1)
    return E,grains

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve();src=root/'Backups'/'Supplementary_Financial_SQL_Implementation_Runs'/RUN;commit=root/'Backups'/'Supplementary_Financial_Production_Promotion_Runs'/'20261214_045226_758783';prod=commit/'enterprise_business_health_before_supplementary_financial.db';dev=root/'enterprise_business_health.db';out=root/'Backups'/'Supplementary_Financial_Post_Promotion_Validation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);controls=[];reports={};before={};error=None
    def check(n,ok):
        controls.append(dict(Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        check('Pinned 51C summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('Implementation approved',s['Implementation_Passed'] and s['Ready_For_Independent_Validation'] and s['Controls_Failed']==0 and not s['Production_Promoted'] and len(s['Report_SHA256'])==8)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,Path(n).name==n and sha(src/n)==h)
        evidence={src/'summary.json'}|{src/n for n in s['Report_SHA256']}
        history=[(root/'Backups'/'Supplementary_Financial_Independent_Validation_Runs'/'20261214_042300_823866','22CDCC527BE13FFEDA77239F45947BAEB54489CD78155131640FD9A84292EE69',8),(commit.parent/'20261214_043214_327314','FAFCBD522D602FE90BB254876E365D05222CD64D9743A9D1508CCA9795F627E2',7),(commit,'770F0A1D7C62B32C227D24C271B0A779996DD0B673AE5F8996BCBC8C79C9B741',7)]
        for folder,pin,num in history:
            check('Pinned '+str(folder),sha(folder/'summary.json')==pin); h=load(folder/'summary.json'); evidence.add(folder/'summary.json');check('Historical controls '+folder.name,h['Controls_Failed']==0 and h['Execution_Error'] is None and len(h['Report_SHA256'])==num)
            for n,digest in h['Report_SHA256'].items():
                check('Evidence '+folder.name+'/'+n,Path(n).name==n and sha(folder/n)==digest);evidence.add(folder/n)
        check('Commit approved',h['Mode']=='commit' and h['Production_Promoted'] and h['Ready_For_Post_Promotion_Validation'] and h['Production_SHA256']==DEV and h['Candidate_SHA256']==DEV)
        candidate=commit/'production_candidate.db'; development=root/'Development'/('enterprise_business_health_supplementary_financial_'+RUN+'_dev.db')
        operational=[prod,dev,candidate,development]
        original=inventory(root);before={p:sha(p) for p in original|evidence};check('Pinned operational databases',before[prod]==PROD and all(before[p]==DEV for p in operational[1:]) and all(clean(p) for p in operational));defs=load(src/'implemented_definitions.json');specs=load(src/'view_validation.json');names={r['View'] for r in defs};check('24 definitions',len(names)==len(defs)==len(specs)==24)
        for r in load(commit/'preservation.json'):
            path=Path(r['File']);check('Commit preservation '+str(path),path in before and before[path]==r['After_SHA256'] and (r['Before_SHA256']==r['After_SHA256'] or (path==dev and r['Before_SHA256']==PROD and r['After_SHA256']==DEV)))
        reports['governance.json']=load(src/'governance.json');reports['table_validation.json']=[];reports['view_validation.json']=[];reports['precision.json']=[]
        with closing(connect(prod)) as p,closing(connect(dev)) as d:
            for c,label in [(p,'recovery backup'),(d,'production')]:check(label+' integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check(label+' foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            old,new=schema(p),schema(d);check('Exact schema delta',[r for r in new if r[1] not in names]==old and len(new)-len(old)==24 and sum(r[0]=='view' for r in old)==164);check('Approved definitions',all(d.execute('SELECT sql FROM sqlite_master WHERE name=?',(r['View'],)).fetchone()==(r['SQL'],) for r in defs));tables=[r[1] for r in old if r[0]=='table'];check('85 tables',len(tables)==85)
            from itertools import zip_longest
            sentinel=object()
            for t in tables:
                count=0
                for a,b in zip_longest(p.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),d.execute('SELECT * FROM '+q(t)+' ORDER BY rowid'),fillvalue=sentinel):
                    if a is sentinel or b is sentinel or repr(a)!=repr(b):raise ValueError('Table mismatch '+t)
                    count+=1
                reports['table_validation.json'].append(dict(Table=t,Rows=count,Equal=True));check('Exact table '+t,True)
            check('Business rows and columns',sum(r['Rows'] for r in reports['table_validation.json'] if not r['Table'].startswith('audit_'))==2270230 and sum(len(p.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in tables if not t.startswith('audit_'))==922)
            for r in load(src/'precision.json'):
                vals=[amount(x[0]) for x in p.execute('SELECT '+q(r['Column'])+' FROM '+q(r['Table']))];a=dict(Table=r['Table'],Column=r['Column'],Rows=len(vals),Nulls=vals.count(None),AbsoluteSum_x100=sum(abs(x or 0) for x in vals));reports['precision.json'].append(a);check('Decimal '+r['Table']+'.'+r['Column'],a==r)
            expected,grains=reconstruct(p);check('Independent coverage',set(expected)==names)
            for spec in specs:
                n=spec['View'];cur=d.execute('SELECT * FROM '+q(n));actual=list(cur);exp=expected[n];k=grains[n];cols=[x[0] for x in cur.description];check('Columns and count '+n,cols==spec['Columns'] and len(actual)==len(exp)==spec['Rows']);check('Grain '+n,len({r[:k] for r in actual})==len(actual));check('All cells '+n,Counter(map(repr,actual))==Counter(map(repr,exp)));reports['view_validation.json'].append(dict(View=n,Rows=len(actual),Columns=len(cols),Cells=len(actual)*len(cols),ExactMatch=True))
            check('Schema totals',sum(r[0]=='view' for r in new)==188 and sum(r[0]=='index' for r in new)==82 and sum(r[0]=='table' for r in new)==85)
            counts=Counter(r[1].split('_')[1] for r in new if r[0]=='view');check('Department counts',counts=={'fin':32,'sales':20,'prc':20,'mfg':24,'inv':25,'hr':25,'payroll':26,'service':16})
            reports['regression.json']=[]
            for spec in load(commit/'view_validation.json'):
                n=spec['View'];cur=d.execute('SELECT * FROM '+q(n));cols=[x[0] for x in cur.description];count=sum(1 for _ in cur);check('Regression '+n,cols==spec['Columns'] and count==spec['Rows']);reports['regression.json'].append(dict(View=n,Rows=count,Columns=cols))
            check('Regression coverage',len(reports['regression.json'])==188 and {r['View'] for r in reports['regression.json']}=={r[1] for r in new if r[0]=='view'})
            check('Governance retained',reports['governance.json']==load(commit/'governance.json'))
            reports['promotion_status.json']=dict(Current_Production_Promoted=True,Historical_Governance_Flag_Retained=True,Production_SHA256=DEV,Business_KPIs_Certified=0,Public_Release_Approved=False)
            check('Treasury independent totals',sum(r[-1] for r in expected['vw_fin_cash_receipt_reconciliation'])==33931355);check('Debt independent future total',sum(r[-1] for r in expected['vw_fin_debt_maturity_summary'])==43080553);check('Budget overlap independent',sum(r[-1]=='equal' for r in expected['vw_fin_budget_source_overlap'])==1001)
        tests=[('negative',amount('-0.01')==-1),('large',amount('9999999999999999.99')==999999999999999999),('zero',amount('0')==0),('null',amount(None) is None),('cutoff',eligible(CUT) and not eligible('2026-12-14') and not eligible(None))];reports['synthetic_tests.json']=[dict(Test=n,Passed=ok) for n,ok in tests]
        for n,ok in tests:check('Synthetic '+n,ok)
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        if before:
            try:
                reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('Preservation',all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Inventory unchanged',inventory(root)==original);check('Operational journals absent',all(clean(p) for p in operational))
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls;reports['methodology.json']=dict(Cutoff=CUT,Method='Independent Python Decimal and source-row reconstruction; exact typed row multisets',Limitations=['Snapshot only','Synthetic tests cover amount and cutoff helpers, not full SQL fixtures','Candidate ledger links are not accounting certification','No public release or KPI approval','Existing views regression checks compare row counts and columns, not independent semantic reconstruction','Historical journals preserved without opening'])
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and len(reports.get('view_validation.json',[]))==24 and len(reports.get('regression.json',[]))==188 and all(r['Status']=='PASS' for r in controls);summary=dict(Script='51F',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Post_Promotion_Validation_Passed=passed,Ready_For_Technical_Closure=passed,Views_Validated=len(reports.get('view_validation.json',[])),Cells_Validated=sum(r['Cells'] for r in reports.get('view_validation.json',[])),Production_Promoted=True,Production_SHA256=sha(dev) if dev.exists() else None,Regression_Views=len(reports.get('regression.json',[])),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
