"""55D1: independent measurement reconciliation and conservative eligibility resolution."""
import argparse, sqlite3, hashlib, json, csv, datetime, pathlib, sys, re
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_EVEN
from fractions import Fraction
ROOT=pathlib.Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence')
BASE='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
PINS=[('Enterprise_KPI_Architecture_Runs','20261216_042929_601608','F427F0C07EE41786CC4541F0249EF1E43030D2345CC950CCCBE3F1074CAB221E',20,2808,'Architecture_Passed','Ready_For_KPI_Dictionary'),('Enterprise_KPI_Dictionary_Runs','20261216_044000_314534','EE2F3898D7A16AAD695F106B11345845F7BBAA74C7D7A6DE872ED8ABE1B56EC7',9,107,'Dictionary_Passed','Ready_For_Source_Mapping')]
PINS.append(('Enterprise_KPI_Source_Mapping_Runs','20261216_044617_872628','0071C4335271693CC5796AE53D3718214310C7E71177EF76ED1E4D4078F86DCB',20,309,'Source_Mapping_Passed','Ready_For_KPI_Calculation_Design'))
POLICY=set('FIN-001 FIN-002 FIN-003 FIN-004 FIN-007 MFG-002 MFG-004 PAYROLL-001 PAYROLL-003 PAYROLL-004 SERVICE-001'.split())
DIAG=set('SALES-003 SALES-005 INV-002 PAYROLL-002'.split())
OVERLAP=[['fin','sales','service'],['hr','payroll','mfg','service'],['sales','inv','prc','mfg']]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p:sha(p) for p in root.rglob('*') if p.is_file() and re.search(r'\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$',p.name,re.I)}
def number(x):
    if x is None or isinstance(x,(bytes,bool)):return None
    try:
        d=Decimal(str(x));return d if d.is_finite() else None
    except (InvalidOperation,ValueError):return None

PINS.append(("Enterprise_KPI_Calculation_Runs","20261216_045556_650020","E3DF3B49282BB92561A574015B8574FE660CF19292552EADCBE5A1AFA1728164",35,434,"Calculation_Passed","Ready_For_Independent_Calculation_Review"))
from collections import defaultdict
ALLOW=set('FIN-005 FIN-006 SALES-005 INV-001 INV-002 INV-004 SERVICE-003'.split())
DIAGNOSTICS={'SALES-003','PAYROLL-002'}
REASONS={
'SALES-001':'Currency and cutoff not approved', 'SALES-002':'Currency and order scope not approved',
'SALES-004':'Item/unit and shipment cohort cutoff not established', 'SALES-006':'Return observation window and unit compatibility unresolved',
'PRC-001':'Require complete recorded order dates and independent completion counts',
'PRC-002':'Currency and order scope unresolved','PRC-003':'Receipt eligibility and unit compatibility unresolved',
'PRC-004':'Require valid settlement/due dates and independent counts; existing diagnostic allocation only',
'MFG-001':'Eligible order and overproduction policy unresolved','MFG-003':'Require independently reconstructed cycle days and single-item monthly cohort',
'INV-003':'Forecast horizon overlap and unit policy unresolved','HR-001':'Recorded employee events only; historical population completeness unresolved',
'HR-002':'Absence eligibility and raw hours completeness unresolved','HR-003':'Employee/date schedule matching unresolved',
'HR-004':'Clock completeness and overtime policy unresolved','SERVICE-002':'Billing period matching unresolved','SERVICE-004':'Comparable completed engagement scope unresolved'}
FLAGS=['Approved','Score_Eligible','Currency_Approved','Cutoff_Approved','Rollup_Approved']
def key(r):return (r['KPI_ID'],tuple(sorted(json.loads(r['Grain']).items())))
def exact(n,d=None,kind='ratio'):
    x=Fraction(Decimal(n)); y=Fraction(Decimal(d)) if d is not None else Fraction(1)
    if y<=0:raise ValueError('nonpositive denominator')
    z={'ratio':lambda:x*100/y,'direct':lambda:x,'scaled':lambda:x/100,'absolute':lambda:abs(x)/100,'mean':lambda:x/y}[kind]()
    i=round(z*10**12); sign='-' if i<0 else ''; a,b=divmod(abs(i),10**12)
    return str(z),f'{sign}{a}.{b:012d}'
def old_expected(r,k):
    kid=r['KPI_ID']; n=r['Numerator']; d=r['Denominator']; e=r['Eligibility']; g=json.loads(r['Grain'])
    if e=='POLICY_BLOCKED':return 'POLICY_BLOCKED',None,None
    if n is None or (k['Denominator'] and d is None):return 'MISSING_COMPONENT',None,None
    x=number(n);y=number(d) if k['Denominator'] else Decimal(1)
    if x is None or y is None:return 'INVALID_COMPONENT',None,None
    if y<=0:return 'INVALID_DENOMINATOR',None,None
    if kid not in ALLOW|DIAGNOSTICS:return 'CONDITION_NOT_SATISFIED',None,None
    if kid in ALLOW-{'FIN-006'} and not 0<=x<=y:return 'CONDITION_NOT_SATISFIED',None,None
    if kid=='SALES-003' and (x<0 or x!=int(x)):return 'INVALID_COMPONENT',None,None
    if kid=='FIN-006' and (g['FutureScheduled'] not in (0,1) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',str(g['PaymentMonth']))):return 'CONDITION_NOT_SATISFIED',None,None
    if kid=='SALES-005' and g['Population']!='ORDER':return 'CONDITION_NOT_SATISFIED',None,None
    z,v=exact(n,d,{'SALES-003':'direct','PAYROLL-002':'absolute','FIN-006':'scaled'}.get(kid,'ratio'))
    return ('DIAGNOSTIC_CALCULATED' if kid in DIAGNOSTICS else 'CONDITIONAL_CALCULATED'),v,z

def day(x):
    try:return datetime.date.fromisoformat(x) if isinstance(x,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',x) else None
    except ValueError:return None

def supporting(c):
    # Independently reconstruct selected measures from lower-level transaction views.
    # No assumption of management-approved dates, currency or historical completeness.
    groups=defaultdict(list); evidence={}
    specs=[('PRC-001','SELECT SupplierID,PurchaseOrderID,AllLinesCompleted,OrderDate,ExpectedDeliveryDate,CompletionDate FROM vw_prc_delivery_performance'),('PRC-004','SELECT SupplierID,PurchaseInvoiceID,SettlementDate,InvoiceDate,DueDate,InvoiceAmountMinor,AllocatedPaymentMinor FROM vw_prc_invoice_balance'),('MFG-003','SELECT WorkOrderID,ItemID,ReleasedDate,CompletedDate FROM vw_mfg_work_order')]
    for kid,sql in specs:
        rows=c.execute(sql).fetchall(); seen=Counter(r[1] if kid.startswith('PRC') else r[0] for r in rows)
        for r in rows:
            if kid=='PRC-001':
                supplier,ident,completed,start,due,end=r
                if completed!=1:continue
                a,b,z=map(day,(start,due,end)); valid=bool(a and b and z and a<=z and a<=b and seen[ident]==1 and supplier is not None)
                groups[kid,supplier].append((valid,int(z<=b) if valid else 0,None))
            elif kid=='PRC-004':
                supplier,ident,end,start,due,amount,paid=r
                if end is None:continue
                a,b,z=map(day,(start,due,end)); x,y=number(amount),number(paid); valid=bool(a and b and z and a<=z and a<=b and seen[ident]==1 and supplier is not None and x is not None and y is not None and x>0 and y>=x)
                groups[kid,supplier].append((valid,int(z<=b) if valid else 0,None))
            else:
                ident,item,start,end=r; a,z=map(day,(start,end))
                if not z:continue
                valid=bool(a and a<=z and seen[ident]==1 and item is not None)
                groups[kid,(z.year,z.month)].append((valid,(z-a).days if valid else 0,item))
        evidence[kid]={'SQL':sql,'Rows_Inspected':len(rows),'Scope':'Lower-level transaction views; not full base-table reconstruction'}
    return groups,evidence

def resolve(r,groups):
    kid=r['KPI_ID'];g=json.loads(r['Grain']); group=g.get('SupplierID') if kid.startswith('PRC') else (g.get('CalendarYear'),g.get('CalendarMonth'))
    rows=groups.get((kid,group),[]); n=number(r['Numerator']);d=number(r['Denominator']); total=sum(x[1] for x in rows)
    valid=bool(rows and all(x[0] for x in rows) and n==total and d==len(rows))
    if kid=='MFG-003':valid=valid and len({x[2] for x in rows})==1
    return valid,dict(Source_Rows=len(rows),Invalid_Rows=sum(not x[0] for x in rows),Reconstructed_Numerator=total,Reconstructed_Denominator=len(rows),Components_Match=n==total and d==len(rows),Distinct_Items=len({x[2] for x in rows}) if kid=='MFG-003' else None)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:
        assert exact('1','3')==('100/3','33.333333333333');assert exact('-123',kind='absolute')==('123/100','1.230000000000');assert day('2026-02-30') is None
        r=dict(KPI_ID='PRC-001',Grain='{"SupplierID":"S"}',Numerator='1',Denominator='2');assert resolve(r,{('PRC-001','S'):[(True,1,None),(True,0,None)]})[0];assert not resolve(r,{('PRC-001','S'):[(False,1,None),(True,0,None)]})[0];print('Self-test passed');return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_KPI_Independent_Calculation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];manifest={};pins={};before={};error=None;c=None;revised=[];detail=[];review=[];phase=0
    def stage(n,title):
        nonlocal phase;phase=n;print(f'\nPHASE {n}: {title}')
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');manifest[p.name]=sha(p)
    def csvsave(n,rows):
        p=out/(n+'.csv')
        with p.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        manifest[p.name]=sha(p)
    try:
        stage(1,'Authenticate historical archives');data=[]
        for folder,run,pin,n,ct,flag,ready in PINS:
            src=back/folder/run;p=src/'summary.json';check(folder+' summary',sha(p)==pin);pins[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[ready] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False);check(folder+' manifest',len(s['Report_SHA256'])==n);d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe '+name,pathlib.Path(name).name==name and '/' not in name and '\\' not in name);p=src/name;check(folder+' hash '+name,sha(p)==h);pins[p]=h
                if name.endswith('.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('88 historical files',len(pins)==88)
        stage(2,'Historical controls');check('3658 controls',sum(len(d['controls']) for d in data)==3658)
        for i,d in enumerate(data):check('Historical controls '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        a,b,h,prev=data
        stage(3,'Production baseline');before=inventory(args.root);check('Production fingerprint',before.get(db)==BASE);check('No sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,cached_statements=0);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name,sql FROM sqlite_master').fetchall();tables=[n for t,n,s in schema if t=='table' and not n.startswith('sqlite_')];views={n:s for t,n,s in schema if t=='view'};business=[n for n in tables if not n.startswith('audit_')];check('Schema',len(tables)==85 and len(views)==242 and sum(t=='index' for t,n,s in schema)==82);check('Business inventory',len(business)==82 and sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(4,'Dictionary and eligibility');ks=b['kpi_dictionary'];check('Dictionary agreement',ks==h['kpi_dictionary']==prev['kpi_dictionary']);K={k['KPI_ID']:k for k in ks};E={r['KPI_ID']:r for r in h['measurement_eligibility']};check('Definitions',len(K)==len(ks)==len(E)==37 and set(K)==set(E));check('Views and fields',len({k['View'] for k in ks})==27 and len({(f['View'],f['Column']) for k in ks for f in k['Source_Fields']})==96);check('Governance',all(k['Approved'] is False and k['Score_Eligible'] is False for k in ks));check('Policy set',{i for i,e in E.items() if e['Eligibility']=='POLICY_BLOCKED'}==POLICY)
        stage(5,'Independent live source reconciliation');detail=prev['measurement_results'];idx={key(r):r for r in detail};check('Observation uniqueness',len(idx)==len(detail)==124932);seen=set();lineage=[]
        for v in sorted({k['View'] for k in ks}):
            reads=set()
            def auth(action,arg1,arg2,dbn,context):
                if action==sqlite3.SQLITE_READ:reads.add((arg1 or '',arg2 or '',context or ''))
                return sqlite3.SQLITE_OK
            c.set_authorizer(auth)
            try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
            finally:c.set_authorizer(None)
            lineage.append(dict(View=v,SQL=views[v],Observed_Reads=sorted(reads),Business_Tables=sorted({r[0] for r in reads if r[0] in business}),Semantic_Lineage_Approved=False))
        check('Lineage agreement',json.loads(json.dumps(lineage))==h['source_lineage']==prev['source_lineage'])
        for k in ks:
            kid=k['KPI_ID'];g=k['Grain'];fields=g+[k['Numerator']]+([k['Denominator']] if k['Denominator'] else []);rows=c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(k['View'])).fetchall();local=set();ok=True
            for row in rows:
                ident=(kid,tuple(sorted(zip(g,row[:len(g)]))));r=idx.get(ident);n=row[len(g)];d=row[-1] if k['Denominator'] else None
                ok=ok and ident not in local and None not in row[:len(g)] and r is not None and r['Numerator']==(str(n) if n is not None else None) and r['Denominator']==(str(d) if d is not None else None) and r['Eligibility']==E[kid]['Eligibility'] and r['View']==k['View'] and r['Department']==k['Department'] and r['Name']==k['Name'] and r['Unit']==k['Unit'] and r['Condition']==k['Condition'] and all(r[f] is False for f in FLAGS);local.add(ident)
            check(kid+' live components',ok and len(rows)==E[kid]['Rows']);seen.update(local)
        check('All observations matched',seen==set(idx))
        stage(6,'Independent formula and status reproduction');counts=Counter();recon=[]
        for kid,k in K.items():
            rr=[r for r in detail if r['KPI_ID']==kid];ok=True;cnt=Counter()
            for r in rr:
                status,value,z=old_expected(r,k);ok=ok and (status,value,z)==(r['Status'],r['Value'],r['Exact_Rational']);cnt[status]+=1
            check(kid+' historical formula and status',ok);counts.update(cnt);recon.append(dict(KPI_ID=kid,Rows=len(rr),Statuses=dict(cnt)))
        check('Historical per-measurement summary',all(next(x for x in prev['measurement_summary'] if x['KPI_ID']==r['KPI_ID'])['Statuses']==r['Statuses'] and next(x for x in prev['measurement_summary'] if x['KPI_ID']==r['KPI_ID'])['Rows']==r['Rows'] for r in recon));check('Historical formula register',all(next(x for x in prev['formula_reconciliation'] if x['KPI_ID']==r['KPI_ID'])['Source_Components_Matched']==r['Rows'] and next(x for x in prev['formula_reconciliation'] if x['KPI_ID']==r['KPI_ID'])['Formula_Checks']==sum(v for st,v in r['Statuses'].items() if st.endswith('_CALCULATED')) for r in recon));check('Historical status totals',counts==Counter({'POLICY_BLOCKED':14678,'CONDITIONAL_CALCULATED':7547,'CONDITION_NOT_SATISFIED':94412,'DIAGNOSTIC_CALCULATED':8233,'MISSING_COMPONENT':46,'INVALID_DENOMINATOR':16}));save('independent_reconciliation',recon)
        stage(7,'Review all withheld definitions');check('17 withheld definitions',len(REASONS)==17 and set(REASONS)==set(K)-POLICY-ALLOW-DIAGNOSTICS)
        stage(8,'Transaction population and date tests');groups,source_evidence=supporting(c);save('transaction_source_evidence',source_evidence)
        # Profile all withheld definitions without pretending numeric validity establishes policy.
        profiles=[]
        for kid,reason in REASONS.items():
            rr=[r for r in detail if r['KPI_ID']==kid]; nums=[number(r['Numerator']) for r in rr]; dens=[number(r['Denominator']) for r in rr] if K[kid]['Denominator'] else []
            profiles.append(dict(KPI_ID=kid,View=K[kid]['View'],Grain=K[kid]['Grain'],Rows=len(rr),Missing_Numerator=sum(x is None for x in nums),Negative_Numerator=sum(x is not None and x<0 for x in nums),Missing_Denominator=sum(x is None for x in dens),Nonpositive_Denominator=sum(x is not None and x<=0 for x in dens),Float_Representation_Rows=sum(r['Precision']=='FLOAT_REPRESENTATION' for r in rr),Source_Tables=next(x['Business_Tables'] for x in lineage if x['View']==K[kid]['View']),Unresolved_Condition=reason,Approved=False))
        save('withheld_definition_profiles',profiles)
        # HR evidence is diagnostic only: no historical roster or absence policy assumed.
        hr={}
        for name,sql in {'employment_events':"SELECT EventType,COUNT(*),SUM(CASE WHEN date(EventDate) IS NULL THEN 1 ELSE 0 END) FROM vw_hr_employment_events GROUP BY EventType",'absence':"SELECT YearMonth,AbsenceRecords,MissingAbsenceHoursRecords FROM vw_hr_monthly_absence",'attendance':"SELECT YearMonth,ClockRecords,IncompleteClockRecords,MissingTotalHoursRecords FROM vw_hr_monthly_attendance"}.items():
            hr[name]={'SQL':sql,'Rows':c.execute(sql).fetchall(),'Policy_Approved':False}
        save('hr_population_diagnostics',hr)
        stage(9,'Historical reconciliation and restrictions');names=('reconciliation_register','fanout_restrictions','relationship_exceptions','grain_register','aggregation_safeguards','repeated_measure_diagnostics','ledger_summary','capacity_register','governance','policy_blockers','health_architecture');check('Historical restrictions',all(a[n]==h[n]==prev[n] for n in names));save('preserved_restrictions',{n:a[n] for n in names})
        stage(10,'Exception review');exceptions=[dict(KPI_ID=r['KPI_ID'],Grain=r['Grain'],Status=r['Status'],Numerator=r['Numerator'],Denominator=r['Denominator'],Reason='Missing returned component; cause not inferred' if r['Status']=='MISSING_COMPONENT' else 'Zero denominator' if number(r['Denominator'])==0 else 'Negative denominator',Resolved=False) for r in detail if r['Status'] in ('MISSING_COMPONENT','INVALID_DENOMINATOR')];check('62 exceptions',len(exceptions)==62);save('exceptions',exceptions)
        stage(11,'Policy preservation');check('Blocked rows',sum(r['Eligibility']=='POLICY_BLOCKED' and r['Value'] is None for r in detail)==14678)
        stage(12,'Conservative conditional resolution');new=Counter();tested=Counter()
        for r in detail:
            x=dict(r);x['Previous_Status']=r['Status'];x['Resolution_Reason']='Historical result preserved';kid=r['KPI_ID']
            if r['Status']=='CONDITION_NOT_SATISFIED' and kid in REASONS:
                x['Resolution_Reason']=REASONS[kid]
                if kid in source_evidence:
                    valid,ev=resolve(r,groups);tested[kid]+=1;review.append(dict(KPI_ID=kid,Grain=r['Grain'],Eligible=valid,**ev))
                    if valid:
                        z,v=exact(r['Numerator'],r['Denominator'],'mean' if kid=='MFG-003' else 'ratio');x.update(Status='CONDITIONAL_CALCULATED',Value=v,Exact_Rational=z,Resolution_Reason='Reconstructed lower-level recorded cohort; provisional only; no cutoff or policy approval');new[kid]+=1
            revised.append(x)
        check('No blocked release',all(x['Value'] is None for x in revised if x['Eligibility']=='POLICY_BLOCKED'));check('Historical values preserved',all(r['Value']==x['Value'] for r,x in zip(detail,revised) if r['Value'] is not None));save('conditional_row_review',review);save('eligibility_resolution',[dict(KPI_ID=k,Restriction=v,Rows_Tested=tested[k],New_Values=new[k],Approved=False,Score_Eligible=False) for k,v in REASONS.items()])
        stage(13,'Departmental CSV and JSON reconciliation');src=back/PINS[-1][0]/PINS[-1][1]
        for dept in sorted({k['Department'] for k in ks}):
            rr=[r for r in detail if r['Department']==dept];check(dept+' JSON',rr==prev[dept+'_results']);
            with (src/(dept+'_results.csv')).open(encoding='utf-8-sig',newline='') as f: cr=list(csv.DictReader(f))
            check(dept+' CSV',cr==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rr])
        stage(14,'Coverage assessment');coverage=[]
        for dept in sorted({k['Department'] for k in ks}):
            rr=[r for r in revised if r['Department']==dept];coverage.append(dict(Department=dept,Rows=len(rr),Calculated=sum(r['Value'] is not None for r in rr),Previously_Calculated=sum(r['Value'] is not None for r in detail if r['Department']==dept),Definitions_With_Values=len({r['KPI_ID'] for r in rr if r['Value'] is not None}),Score_Eligible=False))
        save('department_coverage',coverage)
        stage(15,'Revised datasets');save('measurement_results',revised);save('measurement_summary',[dict(KPI_ID=k,Rows=sum(r['KPI_ID']==k for r in revised),Statuses=dict(Counter(r['Status'] for r in revised if r['KPI_ID']==k))) for k in K]);save('kpi_dictionary',ks)
        for dept in sorted({k['Department'] for k in ks}):
            rr=[r for r in revised if r['Department']==dept];save(dept+'_results',rr);csvsave(dept+'_results',rr)
        check('No governance approval',all(all(r[f] is False for f in FLAGS) for r in revised));check('All observations preserved',len(revised)==124932 and {key(r) for r in revised}==seen)
        save('methodology',dict(Scope='Read-only view-level reconciliation; selected lower-level transaction view reconstruction; not complete base-table semantic audit',New_Release_Rules=source_evidence,Other_Conditions='Withheld; no assumed policy approval',Scoring='Prohibited',Precision='Exact rational of returned components, 12-place half-even output',Cutoff='Existing view scope only',Manufacturing='Single-item cohort required; no product mix comparability claim'))
    except Exception as e:error=repr(e);print('ERROR',error)
    finally:
        if c is not None:c.close()
        try:
            stage(16,'Evidence preservation');after=inventory(args.root);save('preservation',dict(Database_Inventory_Unchanged=bool(before) and before==after,Historical_Files=len(pins),Historical_Unchanged=len(pins)==88 and all(sha(p)==h for p,h in pins.items())));check('Database preservation',bool(before) and before==after);check('Historical preservation',len(pins)==88 and all(sha(p)==h for p,h in pins.items()));check('No sidecars at exit',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')))
        except Exception as e:error=error or repr(e)
    stage(17,'Readiness decision');passed=error is None and len(revised)==124932 and all(r['Passed'] for r in controls);save('controls',controls);summary=dict(Script='55D1',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),Independent_Validation_Passed=passed,Ready_For_Normalization_Design=passed,Health_Scoring_Authorized=False,Historical_Reports_Authenticated=max(0,len(pins)-4),Observations=len(revised),Calculated_Observations=sum(r['Value'] is not None for r in revised),Additional_Calculated_Observations=sum(r['Value'] is not None and r['Previous_Status']=='CONDITION_NOT_SATISFIED' for r in revised),Production_SHA256=before.get(db),Business_KPIs_Certified=0,Health_Scores_Calculated=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=manifest);p=out/'summary.json';p.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(p));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
