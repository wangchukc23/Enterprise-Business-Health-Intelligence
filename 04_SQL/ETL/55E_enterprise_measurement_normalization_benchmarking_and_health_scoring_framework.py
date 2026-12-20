"""55E: enterprise normalization design; read-only; synthetic scoring only."""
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


PINS.append(('Enterprise_KPI_Independent_Calculation_Runs','20261216_051204_899058','FF7A1CF1B31BD40063BCFA285A5180FBB8040DA1518B49075E7DB466615215D0',31,304,'Independent_Validation_Passed','Ready_For_Normalization_Design'))

PINS.append(('Enterprise_KPI_Supplementary_Eligibility_Runs','20261216_052548_167002','A70720C863F9AE8336AA3CE2A9C80AE4FD038863421822D4905C140990FD4337',35,494,'Independent_Validation_Passed','Ready_For_Normalization_Design'))
def normalize(x,lo,hi,direction):
    x,lo,hi=map(Fraction,(x,lo,hi))
    if hi<=lo or direction not in ('higher','lower'):raise ValueError('Invalid bounds or direction')
    return 100*max(Fraction(0),min(Fraction(1),(x-lo if direction=='higher' else hi-x)/(hi-lo)))
def weighted(scores,weights):
    if len(scores)!=len(weights) or not scores or any(w<0 for w in weights) or sum(weights)!=1:raise ValueError('Invalid weights')
    if any(s is None for s in scores):return None
    if any(not 0<=s<=100 for s in scores):raise ValueError('Invalid score')
    return sum(s*w for s,w in zip(scores,weights))
def tests():
    results=[]
    for direction in ('higher','lower'):
        for x in (-10,0,25,50,100,110):
            expected=max(0,min(100,x if direction=='higher' else 100-x));results.append((direction+str(x),normalize(x,0,100,direction)==expected))
    for lo,hi,d in [(1,1,'higher'),(2,1,'lower'),(0,1,'unknown')]:
        try:normalize(0,lo,hi,d);ok=False
        except ValueError:ok=True
        results.append(('reject '+str((lo,hi,d)),ok))
    results.append(('missing',weighted([None,80],[Fraction(1,2)]*2) is None))
    results.append(('weighted',weighted([20,80],[Fraction(1,2)]*2)==50))
    return results

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:
        assert all(v for _,v in tests());print('Self-test passed');return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_KPI_Normalization_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];manifest={};pins={};before={};error=None;c=None;data=[];detail=[]
    def stage(n,title):print(f'\nPHASE {n}: {title}')
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');manifest[p.name]=sha(p)
    try:
        stage(1,'Authenticate six execution summaries');summaries=[]
        for folder,run,pin,n,ct,flag,ready in PINS:
            src=back/folder/run;p=src/'summary.json';check(folder+' summary',sha(p)==pin);pins[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[ready] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False);check(folder+' manifest',len(s['Report_SHA256'])==n);summaries.append(s)
        stage(2,'Authenticate 150 supporting reports')
        for (folder,run,*_),s in zip(PINS,summaries):
            src=back/folder/run;d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe '+name,pathlib.Path(name).name==name and '/' not in name and '\\' not in name);p=src/name;check(folder+' hash '+name,sha(p)==h);pins[p]=h
                if name.endswith('.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('156 historical files',len(pins)==156)
        stage(3,'Historical controls');check('4456 controls',sum(len(d['controls']) for d in data)==4456)
        for i,d in enumerate(data):check('Historical controls '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        a,b,h,original,prior,last=data
        stage(4,'Production baseline');before=inventory(args.root);check('Production fingerprint',before.get(db)==BASE);check('No sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();tables=[n for t,n in schema if t=='table' and not n.startswith('sqlite_')];business=[n for n in tables if not n.startswith('audit_')];check('Schema',len(tables)==85 and sum(t=='view' for t,n in schema)==242 and sum(t=='index' for t,n in schema)==82);check('Business inventory',len(business)==82 and sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(5,'Dictionary');ks=b['kpi_dictionary'];K={k['KPI_ID']:k for k in ks};check('Dictionary agreement',len(K)==len(ks)==37 and ks==last['kpi_dictionary']==original['kpi_dictionary']);check('Dictionary governance',all(k['Approved'] is False and k['Score_Eligible'] is False and k['Target'] is None and k['Weight'] is None for k in ks))
        stage(6,'Live components and arithmetic');detail=last['measurement_results'];idx={key(r):r for r in detail};oldidx={key(r):r for r in prior['measurement_results']};check('Unique observations',len(idx)==len(detail)==124932 and set(idx)==set(oldidx));seen=set();counts=Counter();changes=Counter();by=defaultdict(list)
        for k in ks:
            kid=k['KPI_ID'];g=k['Grain'];fields=g+[k['Numerator']]+([k['Denominator']] if k['Denominator'] else []);rows=c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(k['View'])).fetchall();ok=True;local=set()
            for row in rows:
                ident=(kid,tuple(sorted(zip(g,row[:len(g)]))));r=idx[ident];o=oldidx[ident];n=row[len(g)];d=row[-1] if k['Denominator'] else None;ok=ok and ident not in local and r['Numerator']==(str(n) if n is not None else None) and r['Denominator']==(str(d) if d is not None else None) and all(r[f] is False for f in FLAGS);local.add(ident);counts[r['Status']]+=1;by[kid].append(r)
                if r['Value'] is not None:
                    kind={'SALES-003':'direct','PAYROLL-002':'absolute','FIN-006':'scaled','HR-001':'direct','HR-002':'direct'}.get(kid,'ratio');z,v=exact(r['Numerator'],r['Denominator'],kind);ok=ok and (z,v)==(r['Exact_Rational'],r['Value']) and r['Status'].endswith('_CALCULATED')
                else:ok=ok and not r['Status'].endswith('_CALCULATED') and r['Exact_Rational'] is None
                if o['Value'] is not None or o['Status']!='CONDITION_NOT_SATISFIED':ok=ok and (r['Value'],r['Status'],r['Exact_Rational'])==(o['Value'],o['Status'],o['Exact_Rational'])
                elif r['Value'] is not None:changes[kid]+=1
            check(kid+' live reconciliation',ok);seen.update(local)
        check('All live keys',seen==set(idx));check('Status totals',counts==Counter({'CONDITION_NOT_SATISFIED':94086,'POLICY_BLOCKED':14678,'DIAGNOSTIC_CALCULATED':8233,'CONDITIONAL_CALCULATED':7873,'MISSING_COMPONENT':46,'INVALID_DENOMINATOR':16}));check('Supplementary changes',changes==Counter({'MFG-001':4,'HR-001':55,'HR-002':28,'HR-004':33}));save('observation_reconciliation',dict(Statuses=dict(counts),Changes=dict(changes)))
        stage(7,'Procurement export comparison');diff=Counter();semantic=0
        for i in (4,5):
            rr=data[i]['prc_results'];check('Procurement JSON '+str(i),rr==[r for r in data[i]['measurement_results'] if r['Department']=='prc']);src=back/PINS[i][0]/PINS[i][1]
            with (src/'prc_results.csv').open(encoding='utf-8-sig',newline='') as f:cr=list(csv.DictReader(f))
            check('Procurement CSV '+str(i),cr==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rr])
        x={key(r):r for r in prior['prc_results']};y={key(r):r for r in last['prc_results']};check('Procurement keys',set(x)==set(y) and len(x)==25098)
        for ident,r in x.items():
            changed={k for k in set(r)|set(y[ident]) if r.get(k)!=y[ident].get(k)};diff.update(changed);semantic+=bool(changed-{'Previous_Status'})
        save('procurement_comparison',dict(Rows=len(x),Changed_Fields=dict(diff),Unexpected_Changed_Rows=semantic,Explanation='55D2 resets Previous_Status to 55D1 status; other changes fail the gate'));check('Procurement substantive equality',semantic==0)
        stage(8,'Manufacturing diagnostic arithmetic');cycles=last['supplementary_item_cycle_diagnostic'];check('Cycle groups',len(cycles)==len({(r['ItemID'],r['Month']) for r in cycles})==2575);check('Cycle arithmetic',all(r['Orders']>0 and r['Days']>=0 and exact(str(r['Days']),str(r['Orders']),'mean')==(r['Exact_Rational'],r['Value']) and r['Approved'] is False and r['Score_Eligible'] is False for r in cycles));save('cycle_validation',dict(Groups=len(cycles),Orders=sum(r['Orders'] for r in cycles),Days=sum(r['Days'] for r in cycles),Separate_Diagnostic=True))
        stage(9,'Availability');profiles=[]
        for kid,k in K.items():
            rr=by[kid];v=[r for r in rr if r['Value'] is not None];profiles.append(dict(KPI_ID=kid,Department=k['Department'],Rows=len(rr),Calculated=len(v),Coverage=str(Fraction(len(v),len(rr))),Score_Eligible=False))
        check('15 available definitions',sum(r['Calculated']>0 for r in profiles)==15);save('availability',profiles)
        stage(10,'Period comparability');periods=[]
        for kid,k in K.items():
            g=k['Grain'];periods.append(dict(KPI_ID=kid,Grain=g,Temporal_Fields=[x for x in g if any(t in x.lower() for t in ('year','month','date','period','week'))],Common_Period_Approved=False,Rollup_Approved=False))
        save('period_comparability',periods)
        stage(11,'Directionality');save('directionality',[dict(KPI_ID=k['KPI_ID'],Proposed_Direction=k['Direction'],Approved=False) for k in ks])
        stage(12,'Normalization functions');save('normalization_design',dict(Higher='100*clip((x-L)/(U-L),0,1)',Lower='100*clip((U-x)/(U-L),0,1)',Range='Requires separate approved target band and penalty bounds',Invalid='Reject U<=L; missing remains null',Actual_Scores=False))
        stage(13,'Benchmarking');save('benchmark_design',dict(Method='Within identical item/population, unit and reporting grain; historical reference window preceding evaluation; minimum sample and seasonality review required',Candidate_Statistics=['median','quartiles'],Approved=False,Actual_Benchmarks_Computed=False))
        stage(14,'Target register');save('target_register',[dict(KPI_ID=k['KPI_ID'],Lower=None,Upper=None,Target=None,Approved=False) for k in ks])
        stage(15,'Department weights');save('department_weights',[dict(KPI_ID=k['KPI_ID'],Department=k['Department'],Weight=None,Approved=False) for k in ks])
        stage(16,'Enterprise weights');depts=sorted({k['Department'] for k in ks});check('Eight departments',len(depts)==8);save('enterprise_weights',[dict(Department=d,Weight=None,Approved=False) for d in depts])
        stage(17,'Missing measurements');save('missing_policy',dict(Missing='Null; never zero or imputed',Composite='Withhold if any required score missing; no automatic weight redistribution',Weight_Constraint='Nonnegative; sum exactly one',Approved=False))
        stage(18,'Coverage indicators');coverage=[]
        for d in depts:
            pp=[r for r in profiles if r['Department']==d];coverage.append(dict(Department=d,Definitions=len(pp),Available_Definitions=sum(r['Calculated']>0 for r in pp),Rows=sum(r['Rows'] for r in pp),Calculated=sum(r['Calculated'] for r in pp),Confidence_Score=None,Health_Score=None))
        save('coverage_indicators',coverage)
        stage(19,'Synthetic tests');tt=tests();check('Synthetic normalization tests',all(v for _,v in tt));save('synthetic_tests',[dict(Test=n,Passed=v) for n,v in tt])
        stage(20,'Synthetic sensitivity');ss=[]
        for i in range(11):
            w=Fraction(i,10);v=weighted([20,80],[w,1-w]);check('Synthetic sensitivity '+str(i),v==80-60*w);ss.append(dict(Weight_A=str(w),Weight_B=str(1-w),Synthetic_Score=str(v)))
        save('synthetic_sensitivity',ss)
        stage(21,'Governance');save('governance',dict(Actual_Scoring_Authorized=False,Targets_Approved=False,Weights_Approved=False,Period_Approved=False,Public_Release_Approved=False,Policy_Blockers=last['preserved_restrictions']))
    except Exception as e:error=repr(e);print('ERROR',error)
    finally:
        if c is not None:c.close()
        try:
            stage(21,'Preservation checks');same=bool(before) and before==inventory(args.root);hist=len(pins)==156 and all(sha(p)==v for p,v in pins.items());save('preservation',dict(Database_Inventory_Unchanged=same,Historical_Unchanged=hist));check('Database preservation',same);check('Historical preservation',hist);check('No exit sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')))
        except Exception as e:error=error or repr(e)
    stage(22,'Framework readiness');passed=error is None and all(r['Passed'] for r in controls);save('framework',dict(Design_Passed=passed,Actual_Scoring_Authorized=False,Department_Formula='sum(w_i*S_i)',Enterprise_Formula='sum(W_d*H_d)',Scope='Design only; synthetic tests are not company scores'));save('controls',controls);summary=dict(Script='55E',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),Framework_Design_Passed=passed,Ready_For_Independent_Framework_Validation=passed,Historical_Reports_Authenticated=max(0,len(pins)-6),Observations=len(detail),Production_SHA256=before.get(db),Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=manifest);f=out/'summary.json';f.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(f));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
