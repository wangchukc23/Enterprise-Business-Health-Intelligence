"""Read-only financial relationship diagnostics. No accounting certification."""
import argparse, datetime as dt, hashlib, json, sqlite3, re, sys
from pathlib import Path
from decimal import Decimal, getcontext
from collections import Counter, defaultdict
from contextlib import closing
getcontext().prec=200
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='7D36BD877B13E07325271F95D3D683B761B35FA6EBBC898865737B6CCBFC7CAA'
DBPIN='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
RUN='20261213_202657_370622'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dec(v):
    if isinstance(v,float) or not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)',str(v)) or len(str(v))>80:raise ValueError('Noncanonical decimal')
    return Decimal(str(v))
def day(v):return dt.date.fromisoformat(v)
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.db-wal','.db-shm','.db-journal'))}
def clean(db):return not any(Path(str(db)+s).exists() for s in ('-wal','-shm','-journal'))
def q(s):return '"'+s.replace('"','""')+'"'
def group(rows,keys,amount):
    d=defaultdict(Decimal)
    for r in rows:d[tuple(r[k] for k in keys)]+=dec(r[amount])
    return d
def compare(a,b):
    common=a.keys()&b.keys();return dict(Left_Groups=len(a),Right_Groups=len(b),Common=len(common),Left_Only=len(a.keys()-b.keys()),Right_Only=len(b.keys()-a.keys()),Equal=sum(a[k]==b[k] for k in common),Different=sum(a[k]!=b[k] for k in common))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT,help='Database directory');ap.add_argument('--as-of',type=day,default=day('2026-12-13'));args=ap.parse_args();root=args.root.resolve();db=root/'enterprise_business_health.db';src=root/'Backups'/'Supplementary_Financial_Source_Assessment_Runs'/RUN;out=root/'Backups'/'Financial_Relationship_Resolution_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];reports={};before={};pres=[];error=None;files=set();cut=args.as_of
    def check(name,ok):
        controls.append(dict(Control_ID=f'51B1-{len(controls)+1:04}',Control=name,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],name,flush=True)
        if not ok:raise RuntimeError(name)
    print('51B1 v1.0: read-only financial relationship resolution',flush=True)
    try:
        check('Pinned 51A summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('51A approved',s['Source_Assessment_Passed'] and s['Controls_Failed']==0 and len(s['Report_SHA256'])==11)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,sha(src/n)==h)
        files=inventory(root);before={p:sha(p) for p in sorted(files|{src/'summary.json'}|{src/n for n in s['Report_SHA256']})};check('Production journal-free',clean(db));check('Production fingerprint',before[db]==DBPIN)
        reports['governance.json']=load(src/'governance.json')
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as con:
            con.row_factory=sqlite3.Row;con.execute('PRAGMA query_only=ON');con.execute('BEGIN')
            check('Integrity',con.execute('PRAGMA integrity_check').fetchall()[0][0]=='ok');check('Foreign keys',con.execute('PRAGMA foreign_key_check').fetchone() is None);check('164 views',con.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()[0]==164)
            data={}
            for t in load(src/'table_profiles.json')+load(src/'supporting_schema.json'):
                name=t['Table'];schema=[dict(r) for r in con.execute('PRAGMA table_info('+q(name)+')')];check('Schema '+name,schema==t['Schema']);check('Count '+name,con.execute('SELECT count(*) FROM '+q(name)).fetchone()[0]==t['Rows'])
                if name in {'Budget','BudgetLine','CostCenter','Account','CashReceipt','CashReceiptApplication','SalesInvoice','CreditMemo','CustomerRefund','DebtAgreement','DebtScheduleLine','JournalEntry','FixedAsset','FixedAssetEvent'}:data[name]=[dict(r) for r in con.execute('SELECT * FROM '+q(name))]
            b,l=data['Budget'],data['BudgetLine'];cc={r['CostCenterID'] for r in data['CostCenter']};names=defaultdict(set)
            for r in data['CostCenter']:names[str(r['CostCenterName']).strip().casefold()].add(r['CostCenterID'])
            def ccprofile(rows):
                vals=[r['CostCenterID'] for r in rows];return dict(Rows=len(vals),Null=sum(v is None for v in vals),Exact=sum(v in cc for v in vals),Unique_Name_Candidate=sum(v is not None and v not in cc and len(names[str(v).strip().casefold()])==1 for v in vals),Distinct_Unmatched=len({v for v in vals if v is not None and v not in cc}))
            budget={'CostCenter':{'Budget':ccprofile(b),'BudgetLine':ccprofile(l)},'Alternative_Grains':[]}
            for keys in [('FiscalYear','Month','AccountID','CostCenterID'),('FiscalYear','Month','AccountID'),('FiscalYear','AccountID'),('FiscalYear','Month')]:budget['Alternative_Grains'].append(dict(Keys=keys,**compare(group(b,keys,'BudgetAmount'),group(l,keys,'BudgetAmount'))))
            budget['Approved_By_Cutoff']={t:sum(day(r['ApprovedDate'])<=cut for r in data[t]) for t in ('Budget','BudgetLine')};reports['budget_resolution.json']=budget
            accounts={r['AccountID']:r for r in data['Account']};gl=defaultdict(Decimal);glcc=defaultdict(Decimal);sign=Counter();bad=0;doc=defaultdict(lambda:[Decimal(0),Decimal(0)]);journals={r['JournalEntryID']:r for r in data['JournalEntry']};journalids=set(journals);docmatches=Counter();glrows=0
            for r in con.execute('SELECT FiscalYear,FiscalPeriod,AccountID,CostCenterID,Debit,Credit,PostingDate,SourceDocumentID,VoucherNumber FROM GLEntry'):
                glrows+=1
                try:d,c=dec(r['Debit']),dec(r['Credit']);date=day(r['PostingDate'])
                except (ValueError,TypeError):bad+=1;continue
                ac=accounts.get(r['AccountID']);normal=str(ac['NormalBalance']).strip().casefold() if ac else '';sign[normal if normal in ('debit','credit') else 'other_or_missing']+=1
                if date<=cut:
                    k=(r['FiscalYear'],r['FiscalPeriod'],r['AccountID']);gl[k]+=d-c;glcc[k+(r['CostCenterID'],)]+=d-c
                if r['SourceDocumentID'] in journalids:
                    key=(r['SourceDocumentID'],r['AccountID']);doc[key][0]+=d;doc[key][1]+=c;docmatches[r['SourceDocumentID']]+=1
            reports['ledger_alignment.json']={'Rows':glrows,'Invalid_Amount_Or_Date':bad,'Normal_Balance_Row_Counts':dict(sign),'Budget_Account_Period':compare(group([r for r in b if day(r['ApprovedDate'])<=cut],('FiscalYear','Month','AccountID'),'BudgetAmount'),gl),'BudgetLine_Account_Period':compare(group([r for r in l if day(r['ApprovedDate'])<=cut],('FiscalYear','Month','AccountID'),'BudgetAmount'),gl),'BudgetLine_CostCenter_Period':compare(group([r for r in l if day(r['ApprovedDate'])<=cut],('FiscalYear','Month','AccountID','CostCenterID'),'BudgetAmount'),glcc),'Interpretation':'Debit minus credit diagnostic only; fiscal period equivalence and sign policy not approved.'}
            receipts={r['CashReceiptID']:r for r in data['CashReceipt']};invoices={r['SalesInvoiceID']:r for r in data['SalesInvoice']};alloc=defaultdict(Decimal);invalloc=defaultdict(Decimal);exceptions=Counter()
            for r in data['CashReceiptApplication']:
                rr=receipts[r['CashReceiptID']];ii=invoices[r['SalesInvoiceID']];ad=day(r['ApplicationDate']);rd=day(rr['ReceiptDate']);idate=day(ii['InvoiceDate']);exceptions['Customer_Mismatch']+=rr['CustomerID']!=ii['CustomerID'];exceptions['Before_Receipt']+=ad<rd;exceptions['Before_Invoice']+=ad<idate
                if ad<=cut:
                    exceptions['Application_Before_Cutoff_Receipt_After']+=rd>cut;exceptions['Application_Before_Cutoff_Invoice_After']+=idate>cut
                    alloc[r['CashReceiptID']]+=dec(r['AppliedAmount']);invalloc[r['SalesInvoiceID']]+=dec(r['AppliedAmount'])
            eligible={k:dec(r['Amount']) for k,r in receipts.items() if day(r['ReceiptDate'])<=cut};diff={k:v-alloc[k] for k,v in eligible.items()};reports['treasury_resolution.json']={'Cutoff':str(cut),'Eligible_Receipts':len(eligible),'Receipt_Total':sum(eligible.values(),Decimal(0)),'Applications_To_Eligible_Receipts':sum((alloc[k] for k in eligible),Decimal(0)),'Unallocated_Positive_Groups':sum(v>0 for v in diff.values()),'Overallocated_Groups':sum(v<0 for v in diff.values()),'Equal_Groups':sum(v==0 for v in diff.values()),'Net_Difference':sum(diff.values(),Decimal(0)),'Exceptions':dict(exceptions),'Invoices_Overallocated_Before_Credits':sum(v>dec(invoices[k]['GrandTotal']) for k,v in invalloc.items()),'Interpretation':'Not certified receivables or bank balance.'}
            cm={r['CreditMemoID']:r for r in data['CreditMemo']};credit=Counter();refund=Counter()
            for r in cm.values():
                i=invoices.get(r['OriginalSalesInvoiceID']);credit['Null_Invoice']+=r['OriginalSalesInvoiceID'] is None;credit['Unmatched_Nonnull_Invoice']+=i is None and r['OriginalSalesInvoiceID'] is not None;credit['Customer_Mismatch']+=i is not None and i['CustomerID']!=r['CustomerID']
            for r in data['CustomerRefund']:
                c=cm.get(r['CreditMemoID']);refund['Unmatched_CreditMemo']+=c is None;refund['Customer_Mismatch']+=c is not None and c['CustomerID']!=r['CustomerID']
            reports['credit_refund_resolution.json']={'CreditMemo_Rows':len(cm),'Refund_Rows':len(data['CustomerRefund']),'Credit_Exceptions':dict(credit),'Refund_Exceptions':dict(refund),'Treatment':'Do not subtract credits and refunds together without accounting review.'}
            debt=[]
            for a in data['DebtAgreement']:
                rows=sorted([r for r in data['DebtScheduleLine'] if r['DebtAgreementID']==a['DebtAgreementID']],key=lambda r:dec(r['PaymentSequence']));n=len(rows);linked=[r for r in rows if r['JournalEntryID'] is not None];debt.append({'Schedule_Rows':n,'Term_Matches':n==dec(a['TermMonths']),'Sequence_Gaps':sum(dec(r['PaymentSequence'])!=i for i,r in enumerate(rows,1)),'Continuity_Differences':sum(dec(x['EndingPrincipal'])!=dec(y['BeginningPrincipal']) for x,y in zip(rows,rows[1:])),'Date_Order_Exceptions':sum(day(x['PaymentDate'])>=day(y['PaymentDate']) for x,y in zip(rows,rows[1:])),'Opening_Matches':bool(rows) and dec(rows[0]['BeginningPrincipal'])==dec(a['PrincipalAmount']),'Final_Zero':bool(rows) and dec(rows[-1]['EndingPrincipal'])==0,'Future_Scheduled_Service':sum((dec(r['PaymentAmount']) for r in rows if day(r['PaymentDate'])>cut),Decimal(0)),'Journal_Linked':len(linked),'Journal_SourceDocument_Matches':sum(r['JournalEntryID'] in docmatches for r in linked),'Principal_Debit_Exact_Candidates':sum(doc[(r['JournalEntryID'],a['NotesPayableAccountID'])][0]==dec(r['PrincipalAmount']) and r['JournalEntryID'] in docmatches for r in linked),'Interest_Debit_Exact_Candidates':sum(doc[(r['JournalEntryID'],a['InterestExpenseAccountID'])][0]==dec(r['InterestAmount']) and r['JournalEntryID'] in docmatches for r in linked)})
            reports['debt_resolution.json']=debt
            assets={r['FixedAssetID']:r for r in data['FixedAsset']};events=Counter();assetex=Counter()
            for r in data['FixedAssetEvent']:
                a=assets[r['FixedAssetID']];typ=str(r['EventType']).strip().casefold();events[typ if typ in {'acquisition','purchase','disposal','depreciation','opening','addition','sale','retirement','capitalization','opening balance'} else 'other_or_unclassified']+=1;assetex['Before_InService']+=day(r['EventDate'])<day(a['InServiceDate']);assetex['After_Disposal']+=a['DisposalDate'] is not None and day(r['EventDate'])>day(a['DisposalDate']);assetex['Journal_Linked']+=r['JournalEntryID'] is not None;assetex['Journal_SourceDocument_Match']+=r['JournalEntryID'] in docmatches
            reports['asset_resolution.json']={'Assets':len(assets),'Event_Types':dict(events),'Exceptions':dict(assetex),'Opening_Depreciation_Above_Cost':sum(dec(r['OpeningAccumulatedDepreciation'])>dec(r['OriginalCost']) for r in assets.values()),'Carrying_Value_Status':'Blocked pending opening date, depreciation and posting policy'}
            reports['design_readiness.json']=[{'Module':'Budget','Status':'Separate source diagnostics only; authority and mapping unresolved'},{'Module':'Treasury','Status':'Receipt and allocation diagnostics; certified AR blocked'},{'Module':'Debt','Status':'Contractual schedule diagnostics; actual payments not certified'},{'Module':'Fixed assets','Status':'Lifecycle diagnostics; carrying value blocked'},{'Module':'SQL precision','Status':'Use validated scaled integers for amounts with at most two decimal places; check range and aggregate overflow; rates separate; no rounding policy inferred'}]
            check('All diagnostic modules generated',all(n in reports for n in ('budget_resolution.json','ledger_alignment.json','treasury_resolution.json','credit_refund_resolution.json','debt_resolution.json','asset_resolution.json','design_readiness.json')));con.rollback()
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        if before:
            try:
                for p,h in before.items():
                    after=sha(p) if p.exists() else None;pres.append(dict(File=str(p),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
                check('Preservation',all(r['Unchanged'] for r in pres));check('Database inventory unchanged',inventory(root)==files);check('Production journal-free at exit',clean(db))
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports.update({'controls.json':controls,'preservation.json':pres,'methodology.json':{'Cutoff':str(cut),'Limitations':['Provisional cutoff, not accounting close','Exact decimal diagnostics, no currency assumption','Name matches are candidates only','Ledger SourceDocumentID match is a candidate, not proof of posting','No raw identifiers exported; no source changes','No authoritative budget or certified KPI selected']}})
        for n,v in reports.items():(out/n).write_text(json.dumps(v,indent=2,default=str),encoding='utf-8')
        passed=error is None and bool(controls) and all(c['Status']=='PASS' for c in controls);summary=dict(Script='51B1',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(c['Status']=='PASS' for c in controls),Controls_Failed=sum(c['Status']=='FAIL' for c in controls),Relationship_Assessment_Passed=passed,Ready_For_Design_Review=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.iterdir() if p.is_file()});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
