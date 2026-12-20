"""51A: read-only supplementary financial assessment; diagnostic, not certified accounting."""
import argparse, datetime as dt, hashlib, json, pathlib, sqlite3, re, sys
from decimal import Decimal, localcontext
from collections import Counter, defaultdict
from contextlib import closing
P=pathlib.Path
ROOT=P(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='2F7F06984A43375EEB20246D0B652C1F2DB3C7C3898B28C0249C645EE815A561'
DBPIN='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
COUNTS=dict(Budget=1385,BudgetLine=31426,CashReceipt=7409,CashReceiptApplication=27117,DebtAgreement=2,DebtScheduleLine=108,FixedAsset=18,FixedAssetEvent=20)
MEASURES={'Budget':['BudgetAmount'],'BudgetLine':['Quantity','UnitAmount','BudgetAmount'],'CashReceipt':['Amount'],'CashReceiptApplication':['AppliedAmount'],'DebtAgreement':['PrincipalAmount','AnnualInterestRate','ScheduledPaymentAmount','TermMonths'],'DebtScheduleLine':['BeginningPrincipal','PrincipalAmount','InterestAmount','PaymentAmount','EndingPrincipal','PaymentSequence'],'FixedAsset':['OriginalCost','OpeningAccumulatedDepreciation','ResidualValue','UsefulLifeMonths'],'FixedAssetEvent':['Amount','ProceedsAmount']}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inv(root):return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower()=='.db' or p.name.lower().endswith(('.db-wal','.db-shm','.db-journal')))}
def journal(db):return any(P(str(db)+s).exists() for s in ('-wal','-shm','-journal'))
def dec(v):
    if v is None:return None
    if isinstance(v,float):raise ValueError('REAL storage not exact')
    s=str(v)
    if not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)',s) or len(s)>80:raise ValueError('invalid decimal format')
    return Decimal(s)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=P,default=ROOT);ap.add_argument('--as-of',type=dt.date.fromisoformat,default=dt.date(2026,12,13));a=ap.parse_args();root=a.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Enterprise_Gap_Classification_Runs'/'20261213_201913_072735';out=root/'Backups'/'Supplementary_Financial_Source_Assessment_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];reports={};before={};pres=[];error=None;tables=[];numeric=[];dates=[];joins=[];diagnostics=[];support=[];grains=[]
    def check(n,ok):
        controls.append(dict(Control_ID=f'51A-{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    print('51A v1.0: starting read-only financial source assessment',flush=True)
    try:
        check('Pinned 50B summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('50B passed',s['Gap_Assessment_Passed'] and s['Controls_Failed']==0 and len(s['Report_SHA256'])==10)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,sha(src/n)==h)
        files=inv(root);protected=files|{src/n for n in s['Report_SHA256']}|{src/'summary.json'};check('Production journal-free',not journal(db));before={p:sha(p) for p in sorted(protected)};check('Production fingerprint',before[db]==DBPIN)
        profiles=load(src/'column_gap_profiles.json');prior=load(src/'table_gap_profiles.json');reports['governance.json']=load(src/'governance.json')
        with localcontext() as ctx, closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as con:
            ctx.prec=200;con.row_factory=sqlite3.Row;con.execute('PRAGMA query_only=ON');con.execute('BEGIN')
            check('Integrity',[tuple(r) for r in con.execute('PRAGMA integrity_check')]==[('ok',)]);check('Foreign keys',not con.execute('PRAGMA foreign_key_check').fetchone());check('164 views',con.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()[0]==164)
            schema={r[0]:[dict(x) for x in con.execute('PRAGMA table_info('+q(r[0])+')')] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            data={}
            for t,n in COUNTS.items():
                cols=schema[t];check('Schema '+t,{(x['name'],x['type']) for x in cols}=={(x['Column'],x['Declared_Type']) for x in profiles if x['Table']==t});rows=[dict(r) for r in con.execute('SELECT * FROM '+q(t))];data[t]=rows;check('Count '+t,len(rows)==n);pk=next(x['Primary_Key'] for x in prior if x['Table']==t);keys=[tuple(r[k] for k in pk) for r in rows];check('Primary key '+t,len(set(keys))==n and all(all(v is not None for v in k) for k in keys));tables.append(dict(Table=t,Rows=n,Columns=len(cols),Primary_Key=pk,Schema=cols))
                for c in MEASURES[t]:
                    vals=[];bad=0;null=0
                    for r in rows:
                        try:
                            v=dec(r[c]);null+=v is None
                            if v is not None:vals.append(v)
                        except ValueError:bad+=1
                    numeric.append(dict(Table=t,Column=c,Valid=len(vals),Invalid=bad,Null=null,Negative=sum(v<0 for v in vals),Zero=sum(v==0 for v in vals),Max_Decimal_Places=max((max(0,-v.as_tuple().exponent) for v in vals),default=0),Exact_Valid_Subset_Total=str(sum(vals,Decimal(0))),Total_Complete=bad==0 and null==0))
                for c in [x['name'] for x in cols if x['name'].lower().endswith('date')]:
                    valid=[];bad=0;null=0
                    for r in rows:
                        v=r[c]
                        if v is None:null+=1;continue
                        try:
                            if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise ValueError()
                            valid.append(dt.date.fromisoformat(v))
                        except ValueError:bad+=1
                    dates.append(dict(Table=t,Column=c,Valid=len(valid),Invalid=bad,Null=null,Earliest=str(min(valid)) if valid else None,Latest=str(max(valid)) if valid else None,After_Cutoff=sum(v>a.as_of for v in valid)))
            for t in ['Account','CostCenter','GLEntry','JournalEntry','Customer','SalesInvoice','CreditMemo','CustomerRefund','DisbursementPayment','Item','Warehouse','WorkCenter','PurchaseInvoice','PurchaseOrder']:
                if t in schema:support.append(dict(Table=t,Rows=con.execute('SELECT count(*) FROM '+q(t)).fetchone()[0],Schema=schema[t]))
            candidates=[('Budget','AccountID','Account','AccountID'),('BudgetLine','AccountID','Account','AccountID'),('Budget','CostCenterID','CostCenter','CostCenterID'),('BudgetLine','CostCenterID','CostCenter','CostCenterID'),('CashReceipt','CustomerID','Customer','CustomerID'),('CashReceipt','SalesInvoiceID','SalesInvoice','SalesInvoiceID'),('CashReceiptApplication','CashReceiptID','CashReceipt','CashReceiptID'),('CashReceiptApplication','SalesInvoiceID','SalesInvoice','SalesInvoiceID'),('DebtScheduleLine','DebtAgreementID','DebtAgreement','DebtAgreementID'),('DebtScheduleLine','JournalEntryID','JournalEntry','JournalEntryID'),('DebtAgreement','FixedAssetID','FixedAsset','FixedAssetID'),('FixedAssetEvent','FixedAssetID','FixedAsset','FixedAssetID'),('FixedAssetEvent','JournalEntryID','JournalEntry','JournalEntryID')]
            for t,c,u,k in candidates:
                if u not in schema or k not in {x['name'] for x in schema[u]}:joins.append(dict(Source=t,Column=c,Target=u,Status='Unavailable'));continue
                target=Counter(r[0] for r in con.execute(f'SELECT {q(k)} FROM {q(u)}') if r[0] is not None);v=[r[c] for r in data[t]];joins.append(dict(Source=t,Column=c,Target=u,Target_Column=k,Null=sum(x is None for x in v),Unmatched=sum(x is not None and target[x]==0 for x in v),Unique_Match=sum(x is not None and target[x]==1 for x in v),Multiple_Match=sum(x is not None and target[x]>1 for x in v),Declared=any(r[2]==u and r[3]==c and r[4]==k for r in con.execute('PRAGMA foreign_key_list('+q(t)+')'))))
            def group(t,keys,amount):
                g=defaultdict(lambda:Decimal(0));counts=Counter();bad=0
                for r in data[t]:
                    k=tuple(r[x] for x in keys);counts[k]+=1
                    try:
                        v=dec(r[amount]);
                        if v is None:raise ValueError()
                        g[k]+=v
                    except ValueError:bad+=1
                grains.append(dict(Table=t,Keys=keys,Groups=len(counts),Repeated_Groups=sum(n>1 for n in counts.values()),Null_Key_Rows=sum(n for k,n in counts.items() if None in k),Invalid_Amount_Rows=bad));return g,bad
            keys=['FiscalYear','Month','AccountID','CostCenterID'];b,bi=group('Budget',keys,'BudgetAmount');l,li=group('BudgetLine',keys,'BudgetAmount');diagnostics.append(dict(Test='Budget versus BudgetLine at common candidate grain',Common_Groups=len(b.keys()&l.keys()),Header_Only=len(b.keys()-l.keys()),Line_Only=len(l.keys()-b.keys()),Equal_Common_Groups=sum(b[k]==l[k] for k in b.keys()&l.keys()),Invalid_Amounts=bi+li,Interpretation='Do not add sources or select authoritative budget without review'))
            r,ri=group('CashReceipt',['CashReceiptID'],'Amount');p,pi=group('CashReceiptApplication',['CashReceiptID'],'AppliedAmount');diagnostics.append(dict(Test='Receipt allocation all recorded dates',Receipt_Groups=len(r),Application_Groups=len(p),Unallocated_Receipt_Groups=len(r.keys()-p.keys()),Orphan_Application_Groups=len(p.keys()-r.keys()),Overallocated_Groups=sum(p[k]>r[k] for k in r.keys()&p.keys()),Equal_Groups=sum(p[k]==r[k] for k in r.keys()&p.keys()),Invalid_Amounts=ri+pi,Interpretation='Not an as-of receivables balance'))
            for name,fields in [('Payment decomposition',['PaymentAmount','PrincipalAmount','InterestAmount']),('Principal roll-forward',['BeginningPrincipal','PrincipalAmount','EndingPrincipal'])]:
                equal=bad=diff=0
                for row in data['DebtScheduleLine']:
                    try:
                        x,y,z=[dec(row[c]) for c in fields];ok=x==y+z if name=='Payment decomposition' else x-y==z;equal+=ok;diff+=not ok
                    except (ValueError,TypeError):bad+=1
                diagnostics.append(dict(Test=name,Equal=equal,Different=diff,Invalid=bad,Interpretation='Exact source arithmetic; rounding policy not assumed'))
            group('DebtScheduleLine',['DebtAgreementID','PaymentSequence'],'PaymentAmount');group('FixedAssetEvent',['FixedAssetID','EventDate','EventType'],'Amount')
            diagnostics.append(dict(Test='Actual ledger and asset carrying value mapping',Status='Pending semantic review',Interpretation='Inspect supporting schema, account signs, opening balances, event types and posting scope before reconciliation; no certified actuals calculated'))
            con.rollback()
        check('Complete target profiling',len(tables)==8 and sum(t['Rows'] for t in tables)==67485 and len(numeric)==sum(map(len,MEASURES.values())))
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        if before:
            try:
                for p,h in before.items():
                    after=sha(p) if p.exists() else None;pres.append(dict(File=str(p),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
                check('Preservation',all(r['Unchanged'] for r in pres));check('Database inventory unchanged',inv(root)==files);check('Production journal-free at exit',not journal(db))
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports.update({'controls.json':controls,'table_profiles.json':tables,'numeric_profiles.json':numeric,'date_profiles.json':dates,'relationship_profiles.json':joins,'grain_profiles.json':grains,'reconciliation_diagnostics.json':diagnostics,'supporting_schema.json':support,'preservation.json':pres,'methodology.json':{'Cutoff':str(a.as_of),'Cutoff_Policy':'Provisional calendar cutoff; not accounting close','Limitations':['Exact decimal parsing rejects REAL and noncanonical text; totals are valid-subset diagnostics','No currency or rounding policy assumed','All-date receipt comparison is not an as-of balance','Actual ledger mapping and asset carrying value require further review','No row identifiers or free text values exported']}})
        for n,v in reports.items():(out/n).write_text(json.dumps(v,indent=2),encoding='utf-8')
        passed=error is None and len(tables)==8 and all(c['Status']=='PASS' for c in controls);summary=dict(Script='51A',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(c['Status']=='PASS' for c in controls),Controls_Failed=sum(c['Status']=='FAIL' for c in controls),Tables_Profiled=len(tables),Rows_Profiled=sum(t['Rows'] for t in tables),Numeric_Fields_Profiled=len(numeric),Invalid_Numeric_Values=sum(r['Invalid'] for r in numeric),Source_Assessment_Passed=passed,Ready_For_Financial_Design_Review=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.iterdir() if p.is_file()});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
