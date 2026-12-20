"""51B2: generate and test 24 diagnostic views on an isolated SQLite copy."""
import argparse, datetime as dt, hashlib, json, sqlite3, re, shutil, sys
from pathlib import Path
from decimal import Decimal, localcontext
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='E3C557DCD46DAACDB8EB3E935DFB28EA6DAF1AD8D03639D253B1E6FDE9188780'
DBPIN='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
CUT='2026-12-13'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def inv(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.db-journal','.db-wal','.db-shm'))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def units(v):
    if v is None:return None
    if not re.fullmatch(r'[+-]?\d+(?:\.\d{1,2})?',str(v)):raise ValueError('Unsupported amount format')
    with localcontext() as c:
        c.prec=100; n=int(Decimal(str(v))*100)
    if abs(n)>2**63-1:raise OverflowError('Amount range')
    return n
# Pure SQLite expression, exact for the validated lexical domain; no floating point.
def u(c):
    s=f"ltrim(CAST({c} AS TEXT),'+-')"; whole=f"CASE WHEN instr({s},'.')=0 THEN {s} ELSE substr({s},1,instr({s},'.')-1) END"; frac=f"CASE WHEN instr({s},'.')=0 THEN '00' ELSE substr(substr({s},instr({s},'.')+1)||'00',1,2) END"
    return f"(CASE WHEN {c} IS NULL THEN NULL ELSE (CASE WHEN substr(CAST({c} AS TEXT),1,1)='-' THEN -1 ELSE 1 END)*CAST(({whole})||({frac}) AS INTEGER) END)"
V={}; G={}
def add(n,sql,grain):V['vw_fin_'+n]=sql;G['vw_fin_'+n]=grain
def v(n):return 'vw_fin_'+n
for t,n,pk in [('Budget','budget_source_detail','BudgetID'),('BudgetLine','budget_line_detail','BudgetLineID')]:
    add(n,f"SELECT {pk},FiscalYear,Month,AccountID,CostCenterID,ApprovedDate,{u('BudgetAmount')} AS Amount_x100,CASE WHEN ApprovedDate<='{CUT}' THEN 1 ELSE 0 END AS ByCutoff FROM {t}",pk)
b=v('budget_source_detail');l=v('budget_line_detail')
add('budget_source_overlap',f"WITH b AS (SELECT FiscalYear,Month,AccountID,SUM(Amount_x100) b FROM {b} GROUP BY 1,2,3), l AS (SELECT FiscalYear,Month,AccountID,SUM(Amount_x100) l FROM {l} GROUP BY 1,2,3), k AS (SELECT FiscalYear,Month,AccountID FROM b UNION SELECT FiscalYear,Month,AccountID FROM l) SELECT k.*,b.b AS Budget_x100,l.l AS BudgetLine_x100,CASE WHEN b.b IS NULL THEN 'line_only' WHEN l.l IS NULL THEN 'budget_only' WHEN b.b=l.l THEN 'equal' ELSE 'different' END AS Comparison FROM k LEFT JOIN b ON k.FiscalYear IS b.FiscalYear AND k.Month IS b.Month AND k.AccountID IS b.AccountID LEFT JOIN l ON k.FiscalYear IS l.FiscalYear AND k.Month IS l.Month AND k.AccountID IS l.AccountID",'year/month/account')
add('budget_cost_center_quality',f"SELECT 'Budget' Source,CASE WHEN b.CostCenterID IS NULL THEN 'null' WHEN c.CostCenterID IS NULL THEN 'unmatched' ELSE 'matched' END Mapping,COUNT(*) Records FROM {b} b LEFT JOIN CostCenter c ON b.CostCenterID=c.CostCenterID GROUP BY 1,2 UNION ALL SELECT 'BudgetLine',CASE WHEN b.CostCenterID IS NULL THEN 'null' WHEN c.CostCenterID IS NULL THEN 'unmatched' ELSE 'matched' END,COUNT(*) FROM {l} b LEFT JOIN CostCenter c ON b.CostCenterID=c.CostCenterID GROUP BY 1,2",'source/mapping')
add('budget_monthly_summary',f"SELECT 'Budget' Source,FiscalYear,Month,ByCutoff,SUM(Amount_x100) Amount_x100 FROM {b} GROUP BY 1,2,3,4 UNION ALL SELECT 'BudgetLine',FiscalYear,Month,ByCutoff,SUM(Amount_x100) FROM {l} GROUP BY 1,2,3,4",'source/year/month/cutoff flag')
add('budget_ledger_comparison',f"WITH p AS (SELECT 'Budget' Source,FiscalYear,Month,AccountID,SUM(Amount_x100) Budget_x100 FROM {b} WHERE ByCutoff=1 GROUP BY 1,2,3,4 UNION ALL SELECT 'BudgetLine',FiscalYear,Month,AccountID,SUM(Amount_x100) FROM {l} WHERE ByCutoff=1 GROUP BY 1,2,3,4), g AS (SELECT FiscalYear,FiscalPeriod,AccountID,SUM({u('Debit')})-SUM({u('Credit')}) Ledger_x100 FROM GLEntry WHERE PostingDate<='{CUT}' GROUP BY 1,2,3) SELECT p.*,g.Ledger_x100,'Unapproved period and sign alignment' AS Limitation FROM p LEFT JOIN g ON p.FiscalYear IS g.FiscalYear AND p.Month IS g.FiscalPeriod AND p.AccountID IS g.AccountID",'source/year/month/account; budget-led only')
add('cash_receipt_detail',f"SELECT CashReceiptID,ReceiptDate,CustomerID,PaymentMethod,DepositDate,{u('Amount')} Amount_x100 FROM CashReceipt",'receipt')
add('cash_application_detail',f"SELECT a.CashReceiptApplicationID,a.CashReceiptID,a.SalesInvoiceID,a.ApplicationDate,{u('a.AppliedAmount')} Applied_x100,r.ReceiptDate,i.InvoiceDate,CASE WHEN r.CustomerID IS i.CustomerID THEN 0 ELSE 1 END CustomerMismatch FROM CashReceiptApplication a JOIN CashReceipt r ON a.CashReceiptID=r.CashReceiptID JOIN SalesInvoice i ON a.SalesInvoiceID=i.SalesInvoiceID",'application')
r=v('cash_receipt_detail');a=v('cash_application_detail')
add('cash_receipt_reconciliation',f"WITH a AS (SELECT CashReceiptID,SUM(Applied_x100) Applied_x100 FROM {a} WHERE ApplicationDate<='{CUT}' GROUP BY 1) SELECT r.*,COALESCE(a.Applied_x100,0) Applied_x100,r.Amount_x100-COALESCE(a.Applied_x100,0) Difference_x100 FROM {r} r LEFT JOIN a ON r.CashReceiptID=a.CashReceiptID WHERE r.ReceiptDate<='{CUT}'",'eligible receipt')
add('cash_collection_monthly',f"SELECT substr(ReceiptDate,1,7) ReceiptMonth,COUNT(*) Receipts,SUM(Amount_x100) Amount_x100 FROM {r} WHERE ReceiptDate<='{CUT}' GROUP BY 1",'receipt month through cutoff')
add('invoice_allocation_diagnostic',f"WITH a AS (SELECT SalesInvoiceID,SUM(Applied_x100) Applied_x100 FROM {a} WHERE ApplicationDate<='{CUT}' GROUP BY 1) SELECT i.SalesInvoiceID,i.InvoiceDate,{u('i.GrandTotal')} Invoice_x100,COALESCE(a.Applied_x100,0) Applied_x100 FROM SalesInvoice i LEFT JOIN a ON i.SalesInvoiceID=a.SalesInvoiceID WHERE i.InvoiceDate<='{CUT}'",'eligible invoice; before credits')
add('credit_memo_diagnostic',f"SELECT CreditMemoID,OriginalSalesInvoiceID,CreditMemoDate,Status,{u('GrandTotal')} Credit_x100 FROM CreditMemo",'credit memo')
add('customer_refund_diagnostic',f"SELECT CustomerRefundID,CreditMemoID,RefundDate,{u('Amount')} Refund_x100 FROM CustomerRefund",'refund')
add('debt_agreement_detail',f"SELECT DebtAgreementID,OriginationDate,TermMonths,AnnualInterestRate,{u('PrincipalAmount')} Principal_x100,{u('ScheduledPaymentAmount')} ScheduledPayment_x100,Status FROM DebtAgreement",'agreement')
add('debt_schedule_detail',f"SELECT DebtScheduleLineID,DebtAgreementID,PaymentSequence,PaymentDate,JournalEntryID,Status,{','.join(u(c)+' '+c+'_x100' for c in ['BeginningPrincipal','PrincipalAmount','InterestAmount','PaymentAmount','EndingPrincipal'])},CASE WHEN PaymentDate>'{CUT}' THEN 1 ELSE 0 END FutureScheduled FROM DebtScheduleLine",'schedule line')
d=v('debt_schedule_detail')
add('debt_service_monthly',f"SELECT substr(PaymentDate,1,7) PaymentMonth,FutureScheduled,SUM(PaymentAmount_x100) ScheduledService_x100,SUM(PrincipalAmount_x100) Principal_x100,SUM(InterestAmount_x100) Interest_x100 FROM {d} GROUP BY 1,2",'scheduled month/cutoff flag')
add('debt_maturity_summary',f"SELECT DebtAgreementID,MAX(PaymentDate) FinalScheduledDate,SUM(CASE WHEN FutureScheduled=1 THEN PaymentAmount_x100 ELSE 0 END) FutureService_x100 FROM {d} GROUP BY 1",'agreement')
add('debt_ledger_diagnostic',f"WITH g AS (SELECT SourceDocumentID,AccountID,SUM({u('Debit')}) Debit_x100 FROM GLEntry WHERE SourceDocumentID IN (SELECT JournalEntryID FROM DebtScheduleLine) GROUP BY 1,2) SELECT s.DebtScheduleLineID,s.JournalEntryID,s.PrincipalAmount_x100,s.InterestAmount_x100,p.Debit_x100 PrincipalDebitCandidate_x100,i.Debit_x100 InterestDebitCandidate_x100 FROM {d} s JOIN DebtAgreement a ON s.DebtAgreementID=a.DebtAgreementID LEFT JOIN g p ON s.JournalEntryID=p.SourceDocumentID AND a.NotesPayableAccountID=p.AccountID LEFT JOIN g i ON s.JournalEntryID=i.SourceDocumentID AND a.InterestExpenseAccountID=i.AccountID",'schedule line; candidate only')
add('fixed_asset_detail',f"SELECT FixedAssetID,AssetCategory,InServiceDate,DisposalDate,UsefulLifeMonths,Status,{u('OriginalCost')} OriginalCost_x100,{u('OpeningAccumulatedDepreciation')} OpeningDepreciation_x100,{u('ResidualValue')} Residual_x100 FROM FixedAsset",'asset')
add('fixed_asset_event_detail',f"SELECT FixedAssetEventID,FixedAssetID,EventType,EventDate,JournalEntryID,{u('Amount')} Amount_x100,{u('ProceedsAmount')} Proceeds_x100 FROM FixedAssetEvent",'asset event')
e=v('fixed_asset_event_detail')
add('fixed_asset_lifecycle_summary',f"SELECT EventType,substr(EventDate,1,7) EventMonth,COUNT(*) Events,SUM(Amount_x100) RecordedAmount_x100,SUM(Proceeds_x100) RecordedProceeds_x100 FROM {e} GROUP BY 1,2",'event type/month')
add('fixed_asset_ledger_diagnostic',f"SELECT e.FixedAssetEventID,e.JournalEntryID,CASE WHEN EXISTS(SELECT 1 FROM GLEntry g WHERE g.SourceDocumentID=e.JournalEntryID) THEN 1 ELSE 0 END SourceDocumentCandidate FROM {e} e",'asset event')
add('supplementary_quality_summary',f"SELECT 'receipt_allocation_difference' Diagnostic,COUNT(*) Records FROM {v('cash_receipt_reconciliation')} WHERE Difference_x100<>0 UNION ALL SELECT 'budget_cost_center_unmatched',COALESCE(SUM(Records),0) FROM {v('budget_cost_center_quality')} WHERE Mapping='unmatched' UNION ALL SELECT 'application_customer_mismatch',COUNT(*) FROM {a} WHERE CustomerMismatch<>0",'diagnostic')
add('supplementary_governance',"SELECT 'Currency and monetary unit' Restriction,'Unconfirmed' Status UNION ALL SELECT 'Authoritative budget','Unconfirmed' UNION ALL SELECT 'Certified AR and asset carrying value','Blocked' UNION ALL SELECT 'Actual debt settlement','Not certified' UNION ALL SELECT 'Public release','Not approved'",'restriction')
FIELDS={'Budget':['BudgetAmount'],'BudgetLine':['BudgetAmount'],'CashReceipt':['Amount'],'CashReceiptApplication':['AppliedAmount'],'SalesInvoice':['GrandTotal'],'CreditMemo':['GrandTotal'],'CustomerRefund':['Amount'],'GLEntry':['Debit','Credit'],'DebtAgreement':['PrincipalAmount','ScheduledPaymentAmount'],'DebtScheduleLine':['BeginningPrincipal','PrincipalAmount','InterestAmount','PaymentAmount','EndingPrincipal'],'FixedAsset':['OriginalCost','OpeningAccumulatedDepreciation','ResidualValue'],'FixedAssetEvent':['Amount','ProceedsAmount']}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);args=ap.parse_args();root=args.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Financial_Relationship_Resolution_Runs'/'20261213_203433_404372';out=root/'Backups'/'Supplementary_Financial_SQL_Design_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);candidate=out/'isolated_design.sqlite';controls=[];reports={};before={};error=None;original=set()
    def check(n,ok):
        controls.append({'Control':n,'Status':'PASS' if ok else 'FAIL'});print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        check('Pinned 51B1 summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('Prior assessment approved',s['Ready_For_Design_Review'] and s['Controls_Failed']==0 and len(s['Report_SHA256'])==11)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,sha(src/n)==h)
        original=inv(root);before={p:sha(p) for p in original|{src/'summary.json'}|{src/n for n in s['Report_SHA256']}};check('Production baseline',clean(db) and before[db]==DBPIN);shutil.copyfile(db,candidate);check('Isolated copy fingerprint',sha(candidate)==DBPIN)
        reports['governance.json']=load(src/'governance.json');precision=[];results=[]
        with closing(sqlite3.connect(candidate)) as c:
            check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);check('Existing views',c.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()[0]==164)
            bound=0
            for t,cols in FIELDS.items():
                for col in cols:
                    count=0;absolute=0;nulls=0
                    for raw,sql in c.execute(f'SELECT {col},{u(col)} FROM {t}'):
                        exact=units(raw);count+=1;nulls+=exact is None
                        if exact!=sql:raise ValueError(f'Exact conversion mismatch {t}.{col}')
                        absolute+=abs(exact or 0)
                    bound+=absolute;precision.append(dict(Table=t,Column=col,Rows=count,Nulls=nulls,AbsoluteSum_x100=absolute))
                print('Precision verified',t,flush=True)
            check('Conservative aggregate and difference overflow bound',bound<2**63-1);reports['precision.json']=precision
            c.execute('BEGIN')
            for n,sql in V.items():c.execute(f'CREATE VIEW {n} AS {sql}')
            for n in V:
                cur=c.execute('SELECT * FROM '+n);cols=[x[0] for x in cur.description];count=sum(1 for _ in cur);results.append(dict(View=n,Grain=G[n],Columns=cols,Rows=count));check('Execute '+n,len(cols)==len(set(cols)))
            for n,t in [('budget_source_detail','Budget'),('budget_line_detail','BudgetLine'),('cash_receipt_detail','CashReceipt'),('cash_application_detail','CashReceiptApplication'),('credit_memo_diagnostic','CreditMemo'),('customer_refund_diagnostic','CustomerRefund'),('debt_agreement_detail','DebtAgreement'),('debt_schedule_detail','DebtScheduleLine'),('debt_ledger_diagnostic','DebtScheduleLine'),('fixed_asset_detail','FixedAsset'),('fixed_asset_event_detail','FixedAssetEvent'),('fixed_asset_ledger_diagnostic','FixedAssetEvent')]:check('Row preservation '+n,c.execute('SELECT count(*) FROM '+v(n)).fetchone()==c.execute('SELECT count(*) FROM '+t).fetchone())
            check('Cutoff treasury reconciliation',c.execute('SELECT count(*),sum(Amount_x100),sum(Applied_x100),sum(Difference_x100),sum(Difference_x100>0),sum(Difference_x100<0) FROM '+v('cash_receipt_reconciliation')).fetchone()==(7320,8667200160,8633268805,33931355,44,0));check('Future debt service',c.execute('SELECT sum(FutureService_x100) FROM '+v('debt_maturity_summary')).fetchone()==(43080553,));check('Budget overlap',c.execute("SELECT count(*) FROM "+v('budget_source_overlap')+" WHERE Comparison='equal'").fetchone()==(1001,));check('Total views',c.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()==(188,));c.rollback()
        reports['view_specifications.json']=results;reports['design_definitions.json']=[dict(View=n,SQL='CREATE VIEW '+n+' AS '+sql,Grain=G[n]) for n,sql in V.items()];(out/'supplementary_financial_views.sql').write_text('\n\n'.join('CREATE VIEW '+n+' AS '+sql+';' for n,sql in V.items()),encoding='utf-8')
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        preservation=[]
        if before:
            try:
                for p,h in before.items():
                    after=sha(p) if p.exists() else None;preservation.append(dict(File=str(p),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
                check('Preservation',all(x['Unchanged'] for x in preservation));check('Database inventory unchanged',inv(root)==original);check('Production journal-free',clean(db))
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports.update({'controls.json':controls,'preservation.json':preservation,'methodology.json':{'Cutoff':CUT,'AmountScale':100,'Limitations':['Validated snapshot only; future inputs require revalidation','No currency or rounding policy inferred','Budget sources nonadditive','Ledger comparison budget-led only','No certified AR, carrying value or actual debt settlement','Isolated copy only; SQL transaction rolled back']}})
        for n,obj in reports.items():(out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
        passed=error is None and bool(controls) and all(x['Status']=='PASS' for x in controls);summary=dict(Script='51B2',Version='1.0',Controls_Assessed=len(controls),Controls_Failed=sum(x['Status']=='FAIL' for x in controls),Design_Passed=passed,Ready_For_Implementation=passed,Views_Designed=len(V),Business_KPIs_Certified=0,Public_Release_Approved=False,Production_Database_Write_Operations=0,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.iterdir() if p.suffix in ('.json','.sql')});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
