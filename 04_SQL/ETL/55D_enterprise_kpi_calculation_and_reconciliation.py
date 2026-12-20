"""55D: read-only native-grain provisional calculations and reconciliation."""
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
def profile(values,field):
    nums=[number(x) for x in values]; valid=[x for x in nums if x is not None]; scaled=field.endswith(('Minor','_S100','_x100','Scaled'))
    return dict(Field=field,Rows=len(values),Nulls=sum(x is None for x in values),Invalid=sum(x is not None and y is None for x,y in zip(values,nums)),Storage_Types=dict(Counter(type(x).__name__ for x in values)),Negative=sum(x<0 for x in valid),Zero=sum(x==0 for x in valid),Max_Decimal_Places=max((max(0,-x.as_tuple().exponent) for x in valid),default=0),Scaled_Integer_Candidate=scaled,Noninteger_Scaled=sum(x!=x.to_integral_value() for x in valid) if scaled else 0,Float_Storage=sum(isinstance(x,float) for x in values),Unit_Approved=False)
def assess(c,k):
    fields=list(dict.fromkeys(k['Grain']+[k['Numerator']]+([k['Denominator']] if k['Denominator'] else [])))
    rows=c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(k['View'])).fetchall(); pos={x:i for i,x in enumerate(fields)}
    keys=[tuple(r[pos[x]] for x in k['Grain']) for r in rows]; counts=Counter(keys); nullkeys=sum(any(x is None for x in key) for key in keys); dup=sum(v-1 for v in counts.values()); measures=[profile([r[pos[f]] for r in rows],f) for f in fields if f in (k['Numerator'],k['Denominator'])]; den=next((p for p in measures if p['Field']==k['Denominator']),None)
    blocked=not rows or nullkeys or dup or any(p['Invalid'] or p['Noninteger_Scaled'] for p in measures)
    incomplete=any(p['Nulls'] for p in measures) or bool(den and (den['Zero'] or den['Negative']))
    kid=k['KPI_ID']; status='TECHNICALLY_BLOCKED' if blocked else 'POLICY_BLOCKED' if kid in POLICY else 'DIAGNOSTIC_CALCULATION_ELIGIBLE' if kid in DIAG and not incomplete else 'CONDITIONAL_ELIGIBILITY'
    temporal=[]
    for f in k['Grain']:
        if re.search('date|month|year|period|week|cutoff|future',f,re.I):
            vals=[r[pos[f]] for r in rows]; distinct=sorted({str(x) for x in vals if x is not None}); temporal.append(dict(Field=f,Distinct=len(distinct),First_Lexical=distinct[0] if distinct else None,Last_Lexical=distinct[-1] if distinct else None,Nulls=sum(x is None for x in vals),Calendar_Approved=False))
    return dict(KPI_ID=kid,Department=k['Department'],Name=k['Name'],View=k['View'],Formula=k['Formula'],Grain=k['Grain'],Rows=len(rows),Distinct_Keys=len(counts),Null_Key_Rows=nullkeys,Duplicate_Excess=dup,Numeric_Profiles=measures,Incomplete_Or_Nonpositive_Denominator=bool(incomplete),Temporal_Profile=temporal,Condition=k['Condition'],Aggregation=k['Aggregation'],Eligibility=status,Native_Grain_Only=True,Suppress_Invalid_Or_Nonpositive_Denominator=True,Rollup_Approved=False,Unit_Approved=False,Currency_Approved=False,Cutoff_Approved=False,Semantic_Lineage_Approved=False,Approved=False,Score_Eligible=False)

# Only conditions supported by the pinned view definitions are allowed here.
ALLOW={'FIN-005','FIN-006','SALES-005','INV-001','INV-002','INV-004','SERVICE-003'}
SUBSET={'FIN-005','SALES-005','INV-001','INV-002','INV-004','SERVICE-003'}
DIAGNOSTICS={'SALES-003','PAYROLL-002'}
def calculate(k,a,n,d):
    if a['Eligibility']=='POLICY_BLOCKED':return 'POLICY_BLOCKED',None,None
    if a['Eligibility']=='TECHNICALLY_BLOCKED':return 'TECHNICALLY_BLOCKED',None,None
    if n is None or (k['Denominator'] and d is None):return 'MISSING_COMPONENT',None,None
    x=number(n);y=number(d) if k['Denominator'] else Decimal(1)
    if x is None or y is None:return 'INVALID_COMPONENT',None,None
    if y<=0:return 'INVALID_DENOMINATOR',None,None
    kid=k['KPI_ID']
    if kid not in ALLOW|DIAGNOSTICS:return 'CONDITION_NOT_SATISFIED',None,None
    if kid in SUBSET and not (0<=x<=y):return 'CONDITION_NOT_SATISFIED',None,None
    if kid=='SALES-003' and (x<0 or x!=x.to_integral_value()):return 'INVALID_COMPONENT',None,None
    formula=k['Formula'];absolute='ABS(' in formula
    scale=100 if formula.endswith('/ 100') else 1
    mult=100 if formula.startswith('100 *') else 1
    z=Fraction(abs(x) if absolute else x)*mult/(Fraction(y)*scale)
    # Independent Decimal arithmetic, checked against exact rational rounded to 12 places.
    with localcontext() as ctx:
        ctx.prec=80
        v=((abs(x) if absolute else x)*mult/y/scale).quantize(Decimal('0.000000000001'),rounding=ROUND_HALF_EVEN)
    rounded=round(z*10**12)
    if Fraction(v)!=Fraction(rounded,10**12):raise ValueError('Formula reconciliation mismatch')
    return ('DIAGNOSTIC_CALCULATED' if kid in DIAGNOSTICS else 'CONDITIONAL_CALCULATED'),format(v,'f'),str(z)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:
        assert number('NaN') is None and number('1.25')==Decimal('1.25');assert profile([1,None,'bad',1.5],'AmountMinor')['Noninteger_Scaled']==1
        c=sqlite3.connect(':memory:');c.execute('create table t(id,n,d)');c.executemany('insert into t values(?,?,?)',[(1,2,3),(1,4,0)]);k=dict(KPI_ID='X',Department='x',Name='x',View='t',Grain=['id'],Numerator='n',Denominator='d',Formula='n/d',Condition='test',Aggregation='ratio');assert assess(c,k)['Eligibility']=='TECHNICALLY_BLOCKED';c.close();assert calculate(dict(KPI_ID='PAYROLL-002',Denominator=None,Formula='SUM(ABS(Difference_S100)) / 100'),dict(Eligibility='DIAGNOSTIC_CALCULATION_ELIGIBLE'),-123,None)[1]=='1.230000000000';assert calculate(dict(KPI_ID='INV-001',Denominator='d',Formula='100 * SUM(n) / SUM(d) / 1'),dict(Eligibility='CONDITIONAL_ELIGIBILITY'),1,3)[1]=='33.333333333333';assert calculate(dict(KPI_ID='INV-001',Denominator='d',Formula='100 * SUM(n) / SUM(d) / 1'),dict(Eligibility='CONDITIONAL_ELIGIBILITY'),1,0)[0]=='INVALID_DENOMINATOR';print('Self-test passed');return 0
    dbdir=args.root/'04_SQL'/'Database';db=dbdir/'enterprise_business_health.db';back=dbdir/'Backups';out=back/'Enterprise_KPI_Calculation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);controls=[];manifest={};error=None;before={};evidence={};results=[];c=None
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');manifest[p.name]=sha(p)
    try:
        data=[]
        for folder,run,pin,n,ct,flag,ready in PINS:
            src=back/folder/run;p=src/'summary.json';check(folder+' summary fingerprint',sha(p)==pin);evidence[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[ready] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False);check(folder+' manifest count',len(s['Report_SHA256'])==n);d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe filename '+name,pathlib.Path(name).name==name);p=src/name;check(folder+' hash '+name,sha(p)==h);evidence[p]=h
                if name.endswith('.json'):d[name[:-5]]=load(p)
            cc=d['controls'];check(folder+' historical controls',len(cc)==ct and len({x['Control'] for x in cc})==ct and all(x.get('Passed',x.get('Status')=='PASS') is True for x in cc));data.append(d)
        a,b,hist=data;ks=b['kpi_dictionary'];check('37 unique definitions',len(ks)==len({k['KPI_ID'] for k in ks})==37);check('27 views',len({k['View'] for k in ks})==27);check('96 fields',len({(f['View'],f['Column']) for k in ks for f in k['Source_Fields']})==96);check('34 dimensions',len({(k['Department'],k['Dimension']) for k in ks})==34);check('Department counts',dict(Counter(k['Department'] for k in ks))==b['department_summary'] and len(b['department_summary'])==8);check('Queue agreement',b['source_review_queue']==[dict(KPI_ID=k['KPI_ID'],View=k['View'],Fields=[f['Column'] for f in k['Source_Fields']],Approved=False) for k in ks]);idx={(x['View'],x['Column']):x for x in a['candidate_assessment']};check('Candidate inventory',len(idx)==2524);check('Governance preserved',all(a[n]==b[n] for n in ('governance','policy_blockers','health_architecture')) and all(x['Approved'] is False for x in b['governance']+b['policy_blockers']));check('Reconciliation evidence',len(a['reconciliation_register'])==18 and all(x['Approved'] is False for x in a['reconciliation_register']));check('Risk inventory',len(a['fanout_restrictions'])==397 and len(a['relationship_exceptions'])==49 and len(a['grain_register'])==7074)
        before=inventory(args.root);check('Production hash',before.get(db)==BASE);check('No operational sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,cached_statements=0);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute("SELECT type,name,sql FROM sqlite_master WHERE type IN ('table','view','index')").fetchall();tables={n for t,n,s in schema if t=='table' and not n.startswith('sqlite_')};views={n:s for t,n,s in schema if t=='view'};check('Schema baseline',len(tables)==85 and len(views)==242 and sum(t=='index' for t,n,s in schema)==82);business={n for n in tables if not n.startswith('audit_')};check('Business baseline',len(business)==82 and sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        lineage=[]
        for v in sorted({k['View'] for k in ks}):
            check('View exists '+v,v in views);fields={r[1] for r in c.execute('PRAGMA table_info('+q(v)+')')};reads=set()
            def auth(action,arg1,arg2,dbn,context):
                if action==sqlite3.SQLITE_READ:reads.add((arg1 or '',arg2 or '',context or ''))
                return sqlite3.SQLITE_OK
            c.set_authorizer(auth)
            try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
            finally:c.set_authorizer(None)
            lineage.append(dict(View=v,SQL=views[v],Observed_Reads=sorted(reads),Business_Tables=sorted({r[0] for r in reads if r[0] in business}),Semantic_Lineage_Approved=False));check('Observed source '+v,bool(lineage[-1]['Business_Tables']))
            for f in sorted({f['Column'] for k in ks if k['View']==v for f in k['Source_Fields']}):check('Source field '+v+'.'+f,f in fields and (v,f) in idx)
        check('Lineage unchanged',json.loads(json.dumps(lineage))==hist['source_lineage'])
        check('Dictionary unchanged',ks==hist['kpi_dictionary'])
        check('Historical eligibility counts',hist['eligibility_summary']=={'POLICY_BLOCKED':11,'CONDITIONAL_ELIGIBILITY':24,'DIAGNOSTIC_CALCULATION_ELIGIBLE':2})
        check('Historical restrictions unchanged',all(hist[n]==a[n] for n in ('governance','policy_blockers','health_architecture','reconciliation_register','fanout_restrictions','relationship_exceptions','grain_register','aggregation_safeguards','repeated_measure_diagnostics','ledger_summary','capacity_register')))
        prior={r['KPI_ID']:r for r in hist['measurement_eligibility']};check('Eligibility inventory',len(prior)==37)
        detail=[];recon=[]
        for k in ks:
            kid=k['KPI_ID'];assessment=assess(c,k);check(kid+' assessment reproduced',assessment==prior[kid]);fields=k['Grain']+[k['Numerator']]+([k['Denominator']] if k['Denominator'] else [])
            rows=c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(k['View'])).fetchall();g=len(k['Grain']);check(kid+' native grain',len(rows)==assessment['Rows'] and len({r[:g] for r in rows})==len(rows))
            # Independently query the native grain and source components with SQL grouping.
            cols=','.join(map(q,k['Grain'])); measures=','.join('MIN('+q(f)+')' for f in fields[g:]);other=c.execute('SELECT '+cols+','+measures+',COUNT(*) FROM '+q(k['View'])+' GROUP BY '+cols).fetchall();check(kid+' source component reconciliation',Counter(rows)==Counter(r[:-1] for r in other) and all(r[-1]==1 for r in other))
            counts=Counter()
            for r in rows:
                n=r[g];d=r[g+1] if k['Denominator'] else None;status,value,exact=calculate(k,assessment,n,d)
                if value is not None and kid=='FIN-006' and (r[1] not in (0,1) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',str(r[0]))):status,value,exact='CONDITION_NOT_SATISFIED',None,None
                if value is not None and kid=='SALES-005' and r[0]!='ORDER':status,value,exact='CONDITION_NOT_SATISFIED',None,None
                counts[status]+=1
                detail.append(dict(KPI_ID=kid,Department=k['Department'],Name=k['Name'],View=k['View'],Grain=json.dumps(dict(zip(k['Grain'],r[:g])),ensure_ascii=False),Numerator=str(n) if n is not None else None,Denominator=str(d) if d is not None else None,Value=value,Exact_Rational=exact,Unit=k['Unit'],Status=status,Eligibility=assessment['Eligibility'],Condition=k['Condition'],Precision='FLOAT_REPRESENTATION' if isinstance(n,float) or isinstance(d,float) else 'EXACT_RETURNED_COMPONENTS',Approved=False,Score_Eligible=False,Currency_Approved=False,Cutoff_Approved=False,Rollup_Approved=False))
            check(kid+' result accounting',sum(counts.values())==len(rows));results.append(dict(KPI_ID=kid,Department=k['Department'],Eligibility=assessment['Eligibility'],Rows=len(rows),Statuses=dict(counts),Approved=False,Score_Eligible=False));recon.append(dict(KPI_ID=kid,Source_Components_Matched=len(rows),Formula_Checks=sum(v for st,v in counts.items() if st.endswith('_CALCULATED')),Scope='View-level components; not independent base-table semantic reconstruction'))
        check('All blocked results withheld',all(r['Value'] is None for r in detail if r['Eligibility']=='POLICY_BLOCKED'));check('No score authorization',all(not r['Approved'] and not r['Score_Eligible'] for r in detail))
        save('measurement_summary',results);save('formula_reconciliation',recon);save('measurement_results',detail);save('source_lineage',lineage);save('kpi_dictionary',ks)
        for dept in sorted({k['Department'] for k in ks}):
            rr=[r for r in detail if r['Department']==dept];save(dept+'_results',rr);p=out/(dept+'_results.csv')
            with p.open('w',newline='',encoding='utf-8-sig') as f:
                w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
            manifest[p.name]=sha(p)
        for n in ('governance','policy_blockers','health_architecture','reconciliation_register','fanout_restrictions','relationship_exceptions','grain_register','aggregation_safeguards','repeated_measure_diagnostics','ledger_summary','capacity_register'):save(n,a[n])
        save('methodology',dict(Conditional_Allowlist=sorted(ALLOW),Scope='Provisional native-grain diagnostics only; all other conditions withheld',Precision='Exact rational of returned decimal representation; 12 decimal places half-even; upstream rounding not independently validated',Reconciliation='SQL grouped components versus direct rows and rational versus Decimal arithmetic; not base-table reconstruction',Scoring='None',Cutoff='Existing view scope only; no new cutoff approval'))
    except Exception as e:error=repr(e);print('ERROR',error)
    finally:
        if c is not None:c.close()
        try:
            after=inventory(args.root);pres=[dict(File=str(p),Before=h,After=after.get(p)) for p,h in before.items()];save('preservation',pres);check('Database inventory and hashes unchanged',bool(before) and before==after);check('Historical evidence unchanged',len(evidence)==52 and all(sha(p)==h for p,h in evidence.items()));check('Production sidecars absent at exit',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')))
        except Exception as e:error=error or repr(e)
    save('controls',controls);passed=error is None and len(results)==37 and all(x['Passed'] for x in controls);summary=dict(Script='55D',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(x['Passed'] for x in controls),Controls_Failed=sum(not x['Passed'] for x in controls),Calculation_Passed=passed,Ready_For_Independent_Calculation_Review=passed,Measurements_Assessed=len(results),Historical_Reports_Authenticated=max(0,len(evidence)-3),Eligibility_Counts=dict(Counter(x['Eligibility'] for x in results)),Calculation_Status_Counts=dict(Counter(r['Status'] for r in locals().get('detail',[]))),Production_SHA256=before.get(db),Business_KPIs_Certified=0,Health_Scores_Calculated=0,Database_Write_Operations_Performed=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(out),Report_SHA256=manifest);p=out/'summary.json';p.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(p));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
