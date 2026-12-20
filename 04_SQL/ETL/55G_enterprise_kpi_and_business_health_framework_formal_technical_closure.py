"""55G: formal technical closure; read-only; no actual scoring."""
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
    with localcontext() as ctx:
        ctx.prec=80
        x=Decimal(n); y=Decimal(d) if d is not None else Decimal(1)
        if y<=0:raise ValueError('nonpositive denominator')
        a,b={'ratio':(x*100,y),'direct':(x,Decimal(1)),'scaled':(x,Decimal(100)),'absolute':(abs(x),Decimal(100)),'mean':(x,y)}[kind]
        z=Fraction(a)/Fraction(b)
        return str(z),format((a/b).quantize(Decimal('0.000000000001'),rounding=ROUND_HALF_EVEN),'f')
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
PINS.append(('Enterprise_KPI_Normalization_Runs','20261216_054020_928164','471B982BF058EF41CFE80FC7C2C9AA19D014D846FEE37839296B581C8BC377A8',19,400,'Framework_Design_Passed','Ready_For_Independent_Framework_Validation'))
def dec(x):
    if isinstance(x,bool) or x is None:raise ValueError('invalid number')
    try:v=Decimal(str(x))
    except (InvalidOperation,ValueError):raise ValueError('invalid number')
    if not v.is_finite():raise ValueError('nonfinite')
    return v

def norm(x,mode,*bounds):
    x=dec(x); b=list(map(dec,bounds))
    if mode in ('higher','lower'):
        l,u=b
        if l>=u:raise ValueError('bounds')
        if x<=l:return Decimal(0 if mode=='higher' else 100)
        if x>=u:return Decimal(100 if mode=='higher' else 0)
        return (x-l if mode=='higher' else u-x)*100/(u-l)
    if mode=='zero':
        t,=b
        if t<=0:raise ValueError('tolerance')
        return Decimal(0) if abs(x)>=t else 100-abs(x)*100/t
    if mode=='range':
        l,a,b1,u=b
        if not l<a<=b1<u:raise ValueError('range')
        if a<=x<=b1:return Decimal(100)
        return norm(x,'higher',l,a) if x<a else norm(x,'lower',b1,u)
    raise ValueError('direction')

def composite(scores,weights):
    w=list(map(dec,weights))
    if not w or len(scores)!=len(w) or min(w)<0 or sum(w)!=1:raise ValueError('weights')
    s=[None if x is None else dec(x) for x in scores]
    if any(x is not None and not 0<=x<=100 for x in s):raise ValueError('score')
    if any(x is None for x in s):return None
    return sum(x*y for x,y in zip(s,w))

def rejects(fn,*args):
    try:fn(*args)
    except (ValueError,InvalidOperation):return True
    return False

def tests(p):
    out=[]
    if p in (11,12):
        mode='higher' if p==11 else 'lower'
        for x in range(-20,121,5):
            expected=max(0,min(100,x if p==11 else 100-x));out.append((mode+str(x),norm(x,mode,0,100)==expected))
        out.append((mode+' shifted',norm(15,mode,10,30)==(25 if p==11 else 75)))
    elif p==13:
        for x,v in [(-20,0),(-5,50),(0,100),(5,50),(10,0),(20,0)]:out.append(('zero '+str(x),norm(x,'zero',10)==v))
    elif p==14:
        for x,v in [(-1,0),(0,0),(10,50),(20,100),(30,100),(40,100),(50,50),(60,0),(61,0)]:out.append(('range '+str(x),norm(x,'range',0,20,40,60)==v))
    elif p==15:
        for i,args in enumerate([(0,'higher',1,1),(0,'lower',2,1),(0,'zero',0),(0,'zero',-1),(0,'range',0,0,2,3),(0,'range',0,2,1,3),(0,'range',0,1,3,3),(0,'unknown'),('NaN','higher',0,1),('Infinity','lower',0,1),(None,'higher',0,1),(True,'higher',0,1),(0,'higher',0,'Infinity')]):out.append(('invalid normalization '+str(i),rejects(norm,*args)))
    elif p==20:
        out=[('missing composite',composite([None,80],['0.5','0.5']) is None),('missing zero weight',composite([None,80],[0,1]) is None)]
        for i,(s,w) in enumerate([([20,80],[-1,2]),([20,80],['0.4','0.4']),([20],[1,0]),([],[]),([101],[1]),([-1],[1]),(['NaN'],[1]),([20],['Infinity']),([20],[True])]):out.append(('invalid composite '+str(i),rejects(composite,s,w)))
    return out

PINS.append(("Enterprise_KPI_Independent_Framework_Runs","20261216_055213_985087","A993F260210B07F7BD653C0D91122C06272708A65A7A4DAE37022D4CAEEF7F1A",17,554,"Independent_Framework_Validation_Passed","Ready_For_Formal_Technical_Closure"))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:
        assert all(v for p in (11,12,13,14,15,20) for _,v in tests(p));print('Self-test passed');return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_KPI_Formal_Closure_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];manifest={};pins={};before={};error=None;c=None;data=[];detail=[]
    def stage(n,title):print(f'\nPHASE {n}: {title}')
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');manifest[p.name]=sha(p)
    try:
        stage(1,'Authenticate eight execution summaries');summaries=[]
        for folder,run,pin,n,ct,flag,ready in PINS:
            src=back/folder/run;p=src/'summary.json';check(folder+' summary',sha(p)==pin);pins[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[ready] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False);check(folder+' manifest',len(s['Report_SHA256'])==n);summaries.append(s)
        stage(2,'Authenticate 186 supporting reports')
        for (folder,run,*_),s in zip(PINS,summaries):
            src=back/folder/run;d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe '+name,pathlib.Path(name).name==name and '/' not in name and '\\' not in name);p=src/name;check(folder+' hash '+name,sha(p)==h);pins[p]=h
                if name.endswith('.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('194 historical files',len(pins)==194)
        stage(3,'Historical controls');check('5410 controls',sum(len(d['controls']) for d in data)==5410)
        for i,d in enumerate(data):check('Historical controls '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        a,b,h,original,prior,last,design,independent=data
        stage(4,'Production baseline');before=inventory(args.root);check('Production fingerprint',before.get(db)==BASE);check('No sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN');stage(5,'Integrity and schema');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();tables=[n for t,n in schema if t=='table' and not n.startswith('sqlite_')];business=[n for n in tables if not n.startswith('audit_')];check('Schema',len(tables)==85 and sum(t=='view' for t,n in schema)==242 and sum(t=='index' for t,n in schema)==82);check('Business inventory',len(business)==82 and sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230 and sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(6,'Dictionary');ks=b['kpi_dictionary'];K={k['KPI_ID']:k for k in ks};check('Dictionary agreement',len(K)==len(ks)==37 and ks==last['kpi_dictionary']==original['kpi_dictionary']);check('Dictionary governance',all(k['Approved'] is False and k['Score_Eligible'] is False and k['Target'] is None and k['Weight'] is None for k in ks))
        stage(7,'Live components and arithmetic');detail=last['measurement_results'];idx={key(r):r for r in detail};oldidx={key(r):r for r in prior['measurement_results']};check('Unique observations',len(idx)==len(detail)==124932 and set(idx)==set(oldidx));seen=set();counts=Counter();changes=Counter();by=defaultdict(list)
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
        stage(8,'Coverage and confidence');depts=sorted({k['Department'] for k in ks});profiles=[dict(KPI_ID=kid,Department=K[kid]['Department'],Rows=len(rr),Calculated=sum(r['Value'] is not None for r in rr),Coverage=str(Fraction(sum(r['Value'] is not None for r in rr),len(rr))),Score_Eligible=False) for kid,rr in by.items()];check('Availability', {r['KPI_ID']:r for r in profiles}=={r['KPI_ID']:r for r in design['availability']} and sum(r['Calculated'] for r in profiles)==16106 and sum(r['Calculated']>0 for r in profiles)==15);coverage=[]
        for d in depts:
            pp=[r for r in profiles if r['Department']==d];coverage.append(dict(Department=d,Definitions=len(pp),Available_Definitions=sum(r['Calculated']>0 for r in pp),Rows=sum(r['Rows'] for r in pp),Calculated=sum(r['Calculated'] for r in pp),Confidence_Score=None,Health_Score=None))
        check('Department coverage',coverage==design['coverage_indicators']);save('coverage_indicators',coverage);save('availability',profiles)
        check('Independent availability agreement', {r['KPI_ID']:r for r in profiles}=={r['KPI_ID']:r for r in independent['availability']} and coverage==independent['coverage_indicators'])
        stage(9,'Eligibility and Procurement export comparison');diff=Counter();semantic=0
        for i in (4,5):
            rr=data[i]['prc_results'];check('Procurement JSON '+str(i),rr==[r for r in data[i]['measurement_results'] if r['Department']=='prc']);src=back/PINS[i][0]/PINS[i][1]
            with (src/'prc_results.csv').open(encoding='utf-8-sig',newline='') as f:cr=list(csv.DictReader(f))
            check('Procurement CSV '+str(i),cr==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rr])
        x={key(r):r for r in prior['prc_results']};y={key(r):r for r in last['prc_results']};check('Procurement keys',set(x)==set(y) and len(x)==25098)
        for ident,r in x.items():
            changed={k for k in set(r)|set(y[ident]) if r.get(k)!=y[ident].get(k)};diff.update(changed);semantic+=bool(changed-{'Previous_Status'})
        save('procurement_comparison',dict(Rows=len(x),Changed_Fields=dict(diff),Unexpected_Changed_Rows=semantic,Explanation='55D2 resets Previous_Status to 55D1 status; other changes fail the gate'));check('Procurement substantive equality',semantic==0 and diff==Counter({'Previous_Status':206}) and all(y[k]['Previous_Status']==r['Status'] for k,r in x.items()) and design['procurement_comparison']['Changed_Fields']==dict(diff))
        stage(10,'Independent base-table cycle reconstruction')
        cycles=last['supplementary_item_cycle_diagnostic']; groups=defaultdict(lambda:[0,0]); ids=set()
        for w,i,a_date,b_date in c.execute('SELECT WorkOrderID,ItemID,ReleasedDate,CompletedDate FROM WorkOrder'):
            check_duplicate=w in ids; ids.add(w)
            if check_duplicate:raise ValueError('Duplicate work order')
            try: a_day=datetime.date.fromisoformat(a_date); b_day=datetime.date.fromisoformat(b_date)
            except (ValueError,TypeError):continue
            if b_day>=a_day:
                g=groups[i,b_date[:7]];g[0]+=1;g[1]+=(b_day-a_day).days
        check('Cycle group identity',len(cycles)==len(groups)==2575 and len({(r['ItemID'],r['Month']) for r in cycles})==2575)
        check('Cycle source and arithmetic',all(groups[r['ItemID'],r['Month']]==[r['Orders'],r['Days']] and exact(str(r['Days']),str(r['Orders']),'mean')==(r['Exact_Rational'],r['Value']) and r['Approved'] is False and r['Score_Eligible'] is False for r in cycles))
        check('Cycle totals',sum(x[0] for x in groups.values())==13082 and sum(x[1] for x in groups.values())==367167);save('cycle_validation',dict(Groups=len(groups),Orders=13082,Days=367167,Separate_Diagnostic=True))
        check('Prior independent reconciliation',independent['observation_reconciliation']==dict(Statuses=dict(counts),Changes=dict(changes)))
        check('Policy blocked preserved',all(r['Status']=='POLICY_BLOCKED' for r in detail if r['KPI_ID'] in POLICY))
        check('Prior Procurement report agreement',independent['procurement_comparison']['Changed_Fields']==dict(diff) and independent['procurement_comparison']['Unexpected_Changed_Rows']==0)
        check('Prior cycle report agreement',independent['cycle_validation']==dict(Groups=2575,Orders=13082,Days=367167,Separate_Diagnostic=True))
        stage(11,'Normalization framework')
        nt=[dict(Phase=p,Test=n,Passed=v) for p in range(11,16) for n,v in tests(p)]
        check('88 normalization tests reproduced',len(nt)==88 and all(r['Passed'] for r in nt) and nt==independent['normalization_tests'])
        check('11 composite tests reproduced',len(tests(20))==11 and all(v for _,v in tests(20)))
        check('Directionality preserved',independent['directionality']==design['directionality']==[dict(KPI_ID=k['KPI_ID'],Proposed_Direction=k['Direction'],Approved=False) for k in ks])
        save('normalization_framework',dict(Higher='100*clip((x-L)/(U-L),0,1)',Lower='100*clip((U-x)/(U-L),0,1)',Target_Zero='100*max(0,1-abs(x)/T), T>0',Target_Range='0 outside [L,U]; linear rise L to A; 100 on [A,B]; linear fall B to U; L<A<=B<U',Bounds='L<U',Tests=nt,Composite_Tests=[dict(Test=n,Passed=v) for n,v in tests(20)],Approved=False,Actual_Scores=None))
        stage(12,'Benchmarking and comparability')
        check('Benchmark design preserved',independent['benchmark_review']['Design']==design['benchmark_design'] and independent['benchmark_review']['Approved'] is False and design['benchmark_design']['Actual_Benchmarks_Computed'] is False)
        check('Period restrictions preserved',independent['period_comparability']==design['period_comparability'] and len(design['period_comparability'])==37 and all(r['Common_Period_Approved'] is False and r['Rollup_Approved'] is False and r['Grain']==K[r['KPI_ID']]['Grain'] for r in design['period_comparability']))
        save('benchmarking_framework',dict(Benchmark=independent['benchmark_review'],Period=independent['period_comparability']))
        stage(13,'Targets and thresholds');targets=independent['target_register'];check('Targets unassigned',targets==design['target_register'] and len(targets)==37 and {r['KPI_ID'] for r in targets}==set(K) and all(r['Lower'] is None and r['Upper'] is None and r['Target'] is None and r['Approved'] is False for r in targets));save('target_register',targets)
        stage(14,'Department weights');weights=independent['weight_registers'];dw=weights['Department'];check('Department weights unassigned',dw==design['department_weights'] and len(dw)==37 and {r['KPI_ID'] for r in dw}==set(K) and all(r['Weight'] is None and r['Approved'] is False and r['Department']==K[r['KPI_ID']]['Department'] for r in dw));check('Department synthetic composite',composite([20,80],['0.25','0.75'])==65)
        stage(15,'Enterprise weights');ew=weights['Enterprise'];check('Enterprise weights unassigned',ew==design['enterprise_weights'] and len(ew)==8 and {r['Department'] for r in ew}==set(depts) and all(r['Weight'] is None and r['Approved'] is False for r in ew));check('Enterprise synthetic composite',composite(list(range(10,90,10)),['0.125']*8)==45);save('weight_registers',weights)
        stage(16,'Missing measurement policy');check('Missing policy preserved',independent['missing_policy']==design['missing_policy'] and design['missing_policy']['Approved'] is False and 'no automatic weight redistribution' in design['missing_policy']['Composite']);save('missing_policy',design['missing_policy'])
        stage(17,'Sensitivity');ss=independent['synthetic_sensitivity'];check('Sensitivity reproduced',len(ss)==11 and all(Fraction(r['Weight'])==Fraction(i,10) and Fraction(r['Synthetic_Score'])==80-60*Fraction(i,10) for i,r in enumerate(ss)));save('synthetic_sensitivity',ss)
        stage(18,'Master register and policy blockers');av={r['KPI_ID']:r for r in profiles};elig={r['KPI_ID']:r for r in h['measurement_eligibility']};check('Eligibility identifiers',len(elig)==37 and set(elig)==set(K));master=[]
        for k in ks:
            kid=k['KPI_ID'];master.append(dict(Definition=k,Availability=av[kid],Source_Eligibility=elig[kid],Status_Counts=dict(Counter(r['Status'] for r in by[kid])),Approved=False,Score_Eligible=False))
        save('enterprise_kpi_master_register',master);save('business_policy_blockers',dict(Historical=last['preserved_restrictions'],Measurement_Restrictions=REASONS,Policy_Blocked_Definitions=sorted(POLICY),Global=['Units and currency','Reporting cutoff and population','Semantic lineage and rollup','Targets and weights','Public release'],Approved=False))
        p=out/'enterprise_measurement_availability.csv'
        with p.open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(profiles[0]));w.writeheader();w.writerows(profiles)
        manifest[p.name]=sha(p)
        stage(19,'Python analytics handover');save('python_analytics_handover',dict(Production_SHA256=BASE,Measurement_Source=str(back/PINS[5][0]/PINS[5][1]/'measurement_results.json'),Cycle_Source=str(back/PINS[5][0]/PINS[5][1]/'supplementary_item_cycle_diagnostic.json'),Tasks=['Profile native-grain data and missingness','Explore item-specific manufacturing cycle trends','Assess forecast and anomaly feasibility','Use chronological splits and leakage checks','Compare simple baselines before ML','Report uncertainty and limitations'],Restrictions=['No pooling incompatible units or grains','No imputation of policy-blocked measurements','No actual health score','No causal claims from descriptive patterns'],Model_Training_Authorized=False,Readiness='Exploratory design only'))
        stage(20,'Excel reporting handover');save('excel_reporting_handover',dict(Sheets=['Readme','KPI register','Department coverage','Eligibility exceptions','Manufacturing diagnostic','Governance'],Sources=['enterprise_kpi_master_register.json','enterprise_measurement_availability.csv','coverage_indicators.json','business_policy_blockers.json'],Rules=['Preserve identifiers as text','Blank unavailable values, never zero','Use native grain and explicit units','No automatic totals of ratios or mixed units','Label synthetic scenarios'],Workbook_Created=False))
        stage(21,'Power BI handover');save('powerbi_handover',dict(Proposed_Model=['KPI dimension keyed by KPI_ID','Department dimension','Native-grain observation facts with KPI_ID and grain key','Separate item-month cycle fact'],Relationships='One-to-many dimension-to-fact; validate keys; no fact-to-fact joins',Measures=['Observation count','Calculated observation count','Definition availability','Coverage percentage'],Pages=['Enterprise coverage','Department diagnostics','Manufacturing cycle analysis','Eligibility and governance'],Rules=['Disable implicit aggregation of values','Do not aggregate heterogeneous measurement values','No health score or ranking','Use restricted local data only'],Dashboard_Created=False))
        stage(22,'Governance');check('Historical scoring restrictions',all(design['governance'][f] is False for f in ('Actual_Scoring_Authorized','Targets_Approved','Weights_Approved','Period_Approved','Public_Release_Approved')) and design['governance']['Policy_Blockers']==last['preserved_restrictions'] and independent['framework']['Independent_Validation_Passed'] is True and independent['framework']['Actual_Scoring_Authorized'] is False);check('No approved master entries',all(r['Approved'] is False and r['Score_Eligible'] is False for r in master));save('governance',dict(Actual_Scoring_Authorized=False,Public_Release_Approved=False,Targets_Approved=False,Weights_Approved=False,Scope='Technical closure only'))
    except Exception as e:error=repr(e);print('ERROR',error)
    finally:
        if c is not None:c.close()
        try:
            stage(22,'Preservation');same=bool(before) and before==inventory(args.root);hist=len(pins)==194 and all(sha(p)==v for p,v in pins.items());save('preservation',dict(Database_Inventory_Unchanged=same,Historical_Unchanged=hist));check('Database preservation',same);check('Historical preservation',hist);check('No exit sidecars',not any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal')))
        except Exception as e:error=error or repr(e)
    stage(23,'Formal technical closure');passed=error is None and all(r['Passed'] for r in controls);save('enterprise_technical_closure',dict(Technical_Closure_Passed=passed,Historical_Controls=5410,Historical_Files=len(pins),Actual_Scoring_Authorized=False,Public_Release_Approved=False))
    stage(24,'Stage 56 readiness');save('stage56_readiness',dict(Ready_For_Stage56=passed,Scope='Exploratory analytics and model feasibility only',Actual_Scoring_Authorized=False,Model_Training_Authorized=False,Required=['Validate task-specific population and units','Establish time cutoff and leakage controls','Review privacy and publication restrictions']))
    save('controls',controls);summary=dict(Script='55G',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),Technical_Closure_Passed=passed,Ready_For_Stage56=passed,Historical_Reports_Authenticated=sum(p.name!='summary.json' for p in pins),Historical_Evidence_Files=len(pins),Observations=len(detail),Production_SHA256=before.get(db),Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=manifest);f=out/'summary.json';f.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(f));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
