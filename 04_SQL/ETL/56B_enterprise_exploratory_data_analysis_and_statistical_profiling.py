"""56B: enterprise exploratory analysis; read-only; no training or scoring."""
import argparse, sqlite3, hashlib, json, csv, datetime, pathlib, sys, re
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_EVEN
from fractions import Fraction
ROOT=pathlib.Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence')
BASE='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
PINS=[('Enterprise_KPI_Architecture_Runs','20261216_042929_601608','F427F0C07EE41786CC4541F0249EF1E43030D2345CC950CCCBE3F1074CAB221E',20,2808,'Architecture_Passed','Ready_For_KPI_Dictionary'),('Enterprise_KPI_Dictionary_Runs','20261216_044000_314534','EE2F3898D7A16AAD695F106B11345845F7BBAA74C7D7A6DE872ED8ABE1B56EC7',9,107,'Dictionary_Passed','Ready_For_Source_Mapping')]
PINS.append(('Enterprise_KPI_Source_Mapping_Runs','20261216_044617_872628','0071C4335271693CC5796AE53D3718214310C7E71177EF76ED1E4D4078F86DCB',20,309,'Source_Mapping_Passed','Ready_For_KPI_Calculation_Design'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p:sha(p) for p in root.rglob('*') if p.is_file() and re.search(r'\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$',p.name,re.I)}

PINS.append(("Enterprise_KPI_Calculation_Runs","20261216_045556_650020","E3DF3B49282BB92561A574015B8574FE660CF19292552EADCBE5A1AFA1728164",35,434,"Calculation_Passed","Ready_For_Independent_Calculation_Review"))
PINS.append(('Enterprise_KPI_Independent_Calculation_Runs','20261216_051204_899058','FF7A1CF1B31BD40063BCFA285A5180FBB8040DA1518B49075E7DB466615215D0',31,304,'Independent_Validation_Passed','Ready_For_Normalization_Design'))
PINS.append(('Enterprise_KPI_Supplementary_Eligibility_Runs','20261216_052548_167002','A70720C863F9AE8336AA3CE2A9C80AE4FD038863421822D4905C140990FD4337',35,494,'Independent_Validation_Passed','Ready_For_Normalization_Design'))
PINS.append(('Enterprise_KPI_Normalization_Runs','20261216_054020_928164','471B982BF058EF41CFE80FC7C2C9AA19D014D846FEE37839296B581C8BC377A8',19,400,'Framework_Design_Passed','Ready_For_Independent_Framework_Validation'))
PINS.append(("Enterprise_KPI_Independent_Framework_Runs","20261216_055213_985087","A993F260210B07F7BD653C0D91122C06272708A65A7A4DAE37022D4CAEEF7F1A",17,554,"Independent_Framework_Validation_Passed","Ready_For_Formal_Technical_Closure"))
PINS.append(('Enterprise_KPI_Formal_Closure_Runs','20261216_060233_672407','9C84EFF1FCA74414A6F9DE11D6AF372147FEC3BB45A4E731447EAD353DEA2C79',22,489,'Technical_Closure_Passed','Ready_For_Stage56'))
from collections import defaultdict
import subprocess, importlib.metadata, math, platform
# Explicit allowlist: no personal identifiers or raw records exported.
# Each feature is a candidate, not evidence of historical availability.
TASKS=[
('fin','Cash receipt patterns','CashReceipt','CashReceiptID','ReceiptDate',['Amount'],[],None,None,'Descriptive only; currency and allocation policy unresolved'),
('sales','Purchasing frequency','SalesOrder','SalesOrderID','OrderDate',['CustomerID'],[],None,None,'Customer cohorts; no monetary pooling; customer key internal only'),
('prc','Supplier delivery delay','vw_prc_delivery_performance','PurchaseOrderID','OrderDate',['SupplierID','ExpectedDeliveryDate'],['CompletionDate','AllLinesCompleted'],'CompletionDate','delay','Completion-only selection bias; due date revision history unknown'),
('mfg','Production cycle duration','WorkOrder','WorkOrderID','ReleasedDate',['ItemID','PlannedQuantity','RoutingID','DueDate'],['CompletedDate','ClosedDate','Status'],'CompletedDate','duration','Completed-only selection bias; release-time feature snapshots unknown'),
('inv','Projected shortage exposure','SupplyPlanRecommendation','SupplyPlanRecommendationID','RecommendationDate',['ItemID','WarehouseID','ProjectedAvailableQuantity','BucketWeekStartDate'],[],None,None,'Projection is not realized shortage; repeated forecast horizons'),
('hr','Recorded attendance patterns','TimeClockEntry','TimeClockEntryID','WorkDate',['RegularHours','OvertimeHours'],[],None,None,'Aggregate only; no employee prediction or individual export'),
('payroll','Gross-to-net discrepancy','vw_payroll_gross_net_reconciliation','PayrollRegisterID',None,['Difference_S100'],[],None,None,'Reconciliation diagnostic only; no employee ranking or fraud labels'),
('service','Recorded billable labour','ServiceTimeEntry','ServiceTimeEntryID','WorkDate',['BillableHours','NonBillableHours'],[],None,None,'Recorded hours only; not utilization or profitability')]

def dateval(v):
    try:return datetime.date.fromisoformat(v) if isinstance(v,str) and len(v)==10 else None
    except ValueError:return None

def profile(c,t):
    dep,question,source,key,dt,features,excluded,end,kind,restriction=t
    cols={r[1] for r in c.execute('PRAGMA table_info('+q(source)+')')}
    fields=list(dict.fromkeys([key]+([dt] if dt else [])+features+excluded))
    if not set(fields)<=cols:raise ValueError(source+' missing fields '+str(set(fields)-cols))
    rows=0; ids=set(); nullkeys=0; duplicate=0; missing=Counter(); types=defaultdict(Counter); months=Counter(); invaliddates=0; first=last=None; labels=Counter(); target_months=Counter(); censored=0; invalidtarget=0; durations=[]; feature_complete=0; label_end_by_month=defaultdict(list); target_records=[]
    for values in c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(source)):
        r=dict(zip(fields,values));rows+=1; ident=r[key]
        if ident is None:nullkeys+=1
        elif ident in ids:duplicate+=1
        else:ids.add(ident)
        for f,v in r.items():
            if v is None or v=='':missing[f]+=1
            types[f][type(v).__name__]+=1
        start=dateval(r.get(dt)) if dt else None
        if dt:
            if start is None:invaliddates+=1
            else:
                month=start.isoformat()[:7];months[month]+=1;first=min(first or start,start);last=max(last or start,start)
        complete=all(r[f] is not None and r[f]!='' for f in features)
        feature_complete+=complete
        if kind:
            finish=dateval(r.get(end)); due=dateval(r.get('ExpectedDeliveryDate')) if kind=='delay' else None
            if r.get(end) is None or r.get(end)=='':censored+=1;continue
            if not start or not finish or finish<start or (kind=='delay' and (not due or due<start or r.get('AllLinesCompleted')!=1)):
                invalidtarget+=1;continue
            y=int(finish>due) if kind=='delay' else (finish-start).days
            if kind=='delay':labels[str(y)]+=1
            else:durations.append(y)
            target_months[month]+=1;target_records.append((start,finish,y,complete))
    # Proposed chronological boundaries based on distinct start months, not outcomes.
    mm=sorted(months); splits=None
    if kind and len(mm)>=10:
        a=datetime.date.fromisoformat(mm[int(len(mm)*.6)]+'-01');b=datetime.date.fromisoformat(mm[int(len(mm)*.8)]+'-01');sc=Counter();classcounts=defaultdict(Counter)
        for st,fn,y,complete in target_records:
            part='train' if st<a else 'validation' if st<b else 'test'
            if (part=='train' and fn>=a) or (part=='validation' and fn>=b):sc['purged_'+part]+=1;continue
            sc[part]+=1
            if complete:sc[part+'_complete_features']+=1
            if kind=='delay':classcounts[part][str(y)]+=1
        splits=dict(Validation_Start=str(a),Test_Start=str(b),Counts=dict(sc),Class_Counts=dict(classcounts),Final_Test_AsOf_Approved=False,Scope='Candidate split; purge labels crossing next partition; no fitted model')
    return dict(Department=dep,Question=question,Source=source,Grain=key,Rows=rows,Distinct_Keys=len(ids),Null_Keys=nullkeys,Duplicate_Keys=duplicate,Fields=fields,Missing={f:missing[f] for f in fields},Storage_Types=dict(types),Temporal_Field=dt,First_Date=str(first) if first else None,Last_Date=str(last) if last else None,Invalid_Or_Missing_Date=invaliddates if dt else None,Monthly_Counts=dict(sorted(months.items())),Candidate_Features=features,Complete_Feature_Rows=feature_complete,Excluded_Outcome_Fields=excluded,Target_Kind=kind,Target_Eligible_Rows=len(target_records),Missing_Completion=censored,Invalid_Target=invalidtarget,Target_Class_Counts=dict(labels),Duration_Summary=dict(Min=min(durations),Max=max(durations),Mean=sum(durations)/len(durations)) if durations else None,Target_Months=dict(sorted(target_months.items())),Candidate_Split=splits,Restriction=restriction,Feature_AsOf_Verified=False,Model_Training_Authorized=False)

def environment():
    out=[]
    for dist,mod in [('pandas','pandas'),('numpy','numpy'),('scipy','scipy'),('statsmodels','statsmodels'),('scikit-learn','sklearn'),('xgboost','xgboost'),('shap','shap'),('matplotlib','matplotlib'),('joblib','joblib')]:
        try:version=importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:version=None
        status='NOT_INSTALLED';detail=None
        if version:
            try:
                p=subprocess.run([sys.executable,'-I','-c','import '+mod],capture_output=True,text=True,timeout=60);status='IMPORT_OK' if p.returncode==0 else 'IMPORT_FAILED';detail=p.stderr[-1500:] if p.returncode else None
            except subprocess.TimeoutExpired:status='IMPORT_TIMEOUT'
        out.append(dict(Package=dist,Version=version,Status=status,Detail=detail))
    return dict(Python=sys.version,Platform=platform.platform(),SQLite=sqlite3.sqlite_version,Packages=out,Scope='Import smoke test only; no installation or API compatibility certification')

def selftest():
    c=sqlite3.connect(':memory:');c.execute('create table WorkOrder(WorkOrderID,ReleasedDate,ItemID,PlannedQuantity,RoutingID,DueDate,CompletedDate,ClosedDate,Status)');c.executemany('insert into WorkOrder values(?,?,?,?,?,?,?,?,?)',[(1,'2024-01-01',1,2,1,'2024-01-03','2024-01-04',None,'done'),(2,'2024-01-02',1,2,1,None,None,None,'open'),(3,'2024-01-03',1,2,1,None,'2024-01-01',None,'done')]);r=profile(c,TASKS[3]);assert r['Rows']==3 and r['Target_Eligible_Rows']==1 and r['Missing_Completion']==1 and r['Invalid_Target']==1 and r['Duration_Summary']['Mean']==3;assert dateval('2024-02-30') is None;c.close();print('Self-test passed')


PINS.append(("Enterprise_Advanced_Analytics_Feasibility_Runs","20261216_061938_664175","05E4C04212EC553AF0261EF477B2A822E1C444AC178D8CDFE31D53DEA3445DB4",23,492,"Feasibility_Assessment_Passed","Ready_For_Stage56B"))

NUM={'fin':['Amount'],'sales':[],'prc':[],'mfg':['PlannedQuantity'],'inv':['ProjectedAvailableQuantity'],'hr':['RegularHours','OvertimeHours'],'payroll':['Difference_S100'],'service':['BillableHours','NonBillableHours']}
def numeric(v):
    try:
        x=float(v);return x if math.isfinite(x) else None
    except (ValueError,TypeError,OverflowError):return None

def stats(values):
    import numpy as np
    a=np.asarray(values,dtype=float);n=len(a)
    if not n:return {'N':0}
    lo,med,hi=np.quantile(a,[.25,.5,.75]);iq=hi-lo;sd=float(a.std());mean=float(a.mean());skew=float(np.mean(((a-mean)/sd)**3)) if sd else None
    return dict(N=n,Min=float(a.min()),Max=float(a.max()),Mean=mean,Median=float(med),Q1=float(lo),Q3=float(hi),P95=float(np.quantile(a,.95)),Std_Population=sd,Skewness=skew,IQR=float(iq),Lower_Fence=float(lo-1.5*iq),Upper_Fence=float(hi+1.5*iq),IQR_Flags=int(((a<lo-1.5*iq)|(a>hi+1.5*iq)).sum()),Zero=int((a==0).sum()),Negative=int((a<0).sum()))

def assess(c,t,cutoff):
    dep,question,source,key,dt,features,excluded,end,kind,restriction=t
    fields=list(dict.fromkeys([key]+([dt] if dt else [])+features+excluded));counts=Counter();missing=Counter();invalid=Counter();series=defaultdict(list);months=Counter();customers=Counter();pairs=defaultdict(list);targets=[];groups=defaultdict(list);alltarget=Counter()
    for vals in c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(source)):
        r=dict(zip(fields,vals));counts['Rows']+=1;st=dateval(r.get(dt)) if dt else None
        scope='UNDATED' if not dt else 'INVALID_DATE' if st is None else 'AFTER_CUTOFF' if st>cutoff else 'ON_OR_BEFORE_CUTOFF';counts[scope]+=1
        for f,v in r.items():
            if v is None or v=='':missing[f]+=1
        nums={f:numeric(r[f]) for f in NUM[dep]}
        for f,v in nums.items():
            if v is None and r[f] not in (None,''):invalid[f]+=1
        if kind:
            fn=dateval(r.get(end));due=dateval(r.get('ExpectedDeliveryDate')) if kind=='delay' else None
            valid=bool(st and fn and fn>=st and (kind!='delay' or (due and due>=st and r.get('AllLinesCompleted')==1)))
            if valid:alltarget['Eligible']+=1
            elif r.get(end) in (None,''):alltarget['Missing_completion']+=1
            else:alltarget['Invalid']+=1
            if scope=='ON_OR_BEFORE_CUTOFF':
                if not valid:alltarget['Historical_missing_or_invalid']+=1
                elif fn>cutoff:alltarget['Historical_outcome_after_cutoff']+=1
                else:
                    y=int(fn>due) if kind=='delay' else (fn-st).days;targets.append((st,fn,y));alltarget['Historical_eligible']+=1
                    series['DelayDays' if kind=='delay' else 'CycleDays'].append((fn-due).days if kind=='delay' else y)
                    if kind=='delay':pairs['ExpectedLeadDays_vs_Late'].append(((due-st).days,y))
                    else:
                        d=dateval(r.get('DueDate'))
                        if d and d>=st:pairs['PlannedLeadDays_vs_CycleDays'].append(((d-st).days,y))
                        if nums['PlannedQuantity'] is not None:groups[r['ItemID']].append((nums['PlannedQuantity'],y))
        if scope not in ('ON_OR_BEFORE_CUTOFF','UNDATED'):continue
        if st:months[st.isoformat()[:7]]+=1
        if dep=='sales' and r['CustomerID'] not in (None,''):customers[r['CustomerID']]+=1
        for f,v in nums.items():
            if v is not None and dep not in ('inv','mfg'):series[f].append(v)
        if dep=='inv' and nums['ProjectedAvailableQuantity'] is not None:series['NegativeProjectionFlag'].append(int(nums['ProjectedAvailableQuantity']<0))
        if dep=='payroll' and nums['Difference_S100'] is not None:series['AbsoluteDifference_S100'].append(abs(nums['Difference_S100']))
        if dep in ('hr','service') and all(v is not None for v in nums.values()):pairs['_vs_'.join(nums)].append(tuple(nums.values()))
    if dep=='sales':series['OrdersPerObservedCustomer']=list(customers.values())
    if kind=='delay':series['LateFlag']=[y for _,_,y in targets]
    return dict(Department=dep,Source=source,Grain=key,Counts=dict(counts),Missing={f:missing[f] for f in fields},Invalid_Numeric={f:invalid[f] for f in NUM[dep]},Monthly_Counts=dict(sorted(months.items())),Restriction=restriction,Target_Accounting=dict(alltarget)),series,pairs,targets

def correlations(pairs):
    import pandas as pd
    out=[]
    for name,rows in pairs.items():
        df=pd.DataFrame(rows,columns=['x','y']);n=len(df)
        rec={'Pair':name,'N':n,'Pearson':None,'Spearman':None,'Causal':False,'Feature_AsOf_Verified':False}
        if n>=30 and df.x.nunique()>1 and df.y.nunique()>1:
            rec.update(Pearson=float(df.x.corr(df.y)),Spearman=float(df.x.rank().corr(df.y.rank())))
        out.append(rec)
    return out

def partitions(targets,prior):
    a=dateval(prior['Validation_Start']);b=dateval(prior['Test_Start']);groups=defaultdict(list);purged=Counter()
    for st,fn,y in targets:
        part='train' if st<a else 'validation' if st<b else 'test'
        if (part=='train' and fn>=a) or (part=='validation' and fn>=b):purged[part]+=1
        else:groups[part].append(y)
    return dict(Validation_Start=str(a),Test_Start=str(b),Counts={k:len(groups[k]) for k in ('train','validation','test')},Purged=dict(purged),Training_Target_Profile=stats(groups['train']),Validation_And_Test_Target_Values_Withheld=True,Training_Authorized=False)

def eda_selftest():
    assert stats([1,2,3])['Median']==2 and stats([1,1,1])['Skewness'] is None
    assert numeric('nan') is None and numeric('2.5')==2.5
    assert abs(correlations({'a':[(i,i*2) for i in range(30)]})[0]['Pearson']-1)<1e-10
    print('EDA self-test passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');ap.add_argument('--cutoff',type=datetime.date.fromisoformat,default=datetime.date(2026,12,13));args=ap.parse_args()
    if args.self_test:selftest();eda_selftest();return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_Exploratory_Analysis_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];manifest={};pins={};summaries=[];data=[];profiles=[];c=None;error=None;before=None;ready=False
    def stage(n,t):print(f'\nPHASE {n}: {t}',flush=True)
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,flush=True)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8');manifest[p.name]=sha(p)
    try:
        stage(1,'Historical summaries')
        for folder,run,pin,n,ct,flag,gate in PINS:
            p=back/folder/run/'summary.json';check(folder+' summary hash',sha(p)==pin);pins[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[gate] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False and s['Execution_Error'] is None);check(folder+' manifest count',len(s['Report_SHA256'])==n);summaries.append(s)
        stage(2,'Historical reports')
        for (folder,run,*_),s in zip(PINS,summaries):
            d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe '+name,PathSafe(name));p=back/folder/run/name;check(folder+' hash '+name,sha(p)==h);pins[p]=h
                if name in ('controls.json','enterprise_kpi_master_register.json','governance.json','stage56_readiness.json','python_analytics_handover.json','business_policy_blockers.json','availability.json','coverage_indicators.json','cycle_validation.json','departmental_feasibility.json','feature_leakage_register.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('241 evidence files',len(pins)==241);save('historical_authentication',dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()]))
        stage(3,'Historical controls');check('6391 historical controls',sum(len(d['controls']) for d in data)==6391)
        for i,d in enumerate(data):check('Historical control set '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        stage(4,'Production fingerprint');before=sha(db);check('Production baseline',before==BASE);check('No entry sidecars',not sidecars(db));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN')
        stage(5,'Integrity and inventory');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();tables=[n for t,n in schema if t=='table' and not n.startswith('sqlite_')];business=[n for n in tables if not n.startswith('audit_')];views=[n for t,n in schema if t=='view'];check('Schema counts',len(tables)==85 and len(business)==82 and len(views)==242 and sum(t=='index' for t,n in schema)==82);check('Business records',sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230);check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(6,'Analytical package functionality');import pandas as pd;import numpy as np;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        eda_selftest();save('python_environment',dict(Python=sys.version,Pandas=pd.__version__,NumPy=np.__version__,Matplotlib=matplotlib.__version__));check('Analytical smoke tests',True)
        stage(7,'Reconcile source populations');prior={r['Department']:r for r in data[-1]['departmental_feasibility']};check('Eight prior departments',len(prior)==8)
        for t in TASKS:
            r=profile(c,t);check(t[0]+' exact feasibility reproduction',r==prior[t[0]])
        stage(8,'Methodology and cutoff');save('methodology',dict(Cutoff=str(args.cutoff),Cutoff_Approved=False,Scope='Recorded dates on or before provisional cutoff; not proof of realization; payroll undated separate',Quantiles='Linear interpolation',Std='Population',Outliers='Tukey 1.5 IQR; flags not errors',Correlation='Pairwise complete Pearson and rank Pearson; descriptive only; no inference',Privacy='Aggregate only; no identifiers; internal only',Target_Review='Historical target distribution is descriptive; no model selection using test outcomes'))
        allseries={};allpairs={};alltargets={};reports={}
        for i,t in enumerate(TASKS,9):
            stage(i,t[0]+' exploratory analysis');d=t[0];r,ss,pp,tt=assess(c,t,args.cutoff);reports[d]=r;allseries[d]=ss;allpairs[d]=pp;alltargets[d]=tt;profiles.append(r);check(d+' population accounting',r['Counts']['Rows']==prior[d]['Rows']==sum(v for k,v in r['Counts'].items() if k!='Rows'));check(d+' missingness agreement',r['Missing']==prior[d]['Missing']);save(d+'_eda',r)
        stage(17,'Missingness and validity');save('missingness',[dict(Department=d,Rows=r['Counts']['Rows'],Missing=r['Missing'],Invalid_Numeric=r['Invalid_Numeric']) for d,r in reports.items()]);save('cutoff_assessment',[dict(Department=d,Counts=r['Counts'],Monthly_Counts=r['Monthly_Counts']) for d,r in reports.items()]);check('Eight cutoff profiles',len(reports)==8)
        stage(18,'Distributions');distributions=[dict(Department=d,Measure=f,**stats(v)) for d,ss in allseries.items() for f,v in ss.items()];save('distributions',distributions);check('Nonempty distributions',bool(distributions) and all(r['N']>0 for r in distributions))
        stage(19,'Outliers');save('outlier_profiles',[{k:r[k] for k in ('Department','Measure','N','Lower_Fence','Upper_Fence','IQR_Flags','Min','Max')} for r in distributions]);check('Outlier counts bounded',all(0<=r['IQR_Flags']<=r['N'] for r in distributions))
        stage(20,'Targets and partitions');targetreport={}
        for d in ('prc','mfg'):
            a=reports[d]['Target_Accounting'];check(d+' full target reconciliation',a.get('Eligible',0)==prior[d]['Target_Eligible_Rows'] and a.get('Missing_completion',0)==prior[d]['Missing_Completion'] and a.get('Invalid',0)==prior[d]['Invalid_Target']);check(d+' historical target accounting',sum(a.get(k,0) for k in ('Historical_eligible','Historical_missing_or_invalid','Historical_outcome_after_cutoff'))==reports[d]['Counts'].get('ON_OR_BEFORE_CUTOFF',0));p=partitions(alltargets[d],prior[d]['Candidate_Split']);check(d+' partition accounting',sum(p['Counts'].values())+sum(p['Purged'].values())==len(alltargets[d]));targetreport[d]=dict(Accounting=a,Partition=p,Historical_Target_Profile=stats([y for _,_,y in alltargets[d]]),Feature_AsOf_Verified=False)
        save('prediction_target_analysis',targetreport)
        stage(21,'Associations');save('feature_correlations',[dict(Department=d,**r) for d,pp in allpairs.items() for r in correlations(pp)]);check('No outcome features authorized',all(not set(r['Candidate_Features'])&set(r['Excluded_Outcome_Fields']) for r in prior.values()));save('feature_leakage_register',data[-1]['feature_leakage_register'])
        stage(22,'Visualizations');figures=[];plotdata=[]
        for d,ss in allseries.items():
            for f,v in ss.items():
                if not v:continue
                fig,ax=plt.subplots(figsize=(9,5));bins=[-.5,.5,1.5] if f.endswith('Flag') else min(50,max(5,int(math.sqrt(len(v)))));counts,edges=np.histogram(v,bins=bins);ax.stairs(counts,edges,fill=True,alpha=.8);ax.set(title=d.upper()+' | '+f,xlabel=f,ylabel='Observation count');ax.grid(axis='y',alpha=.2);fig.text(.01,.01,'Internal descriptive analysis | '+('Undated population' if d=='payroll' else 'Provisional cutoff '+str(args.cutoff)),fontsize=8);fig.tight_layout(rect=(0,.04,1,1));stem=d+'_'+f;plotdata.append(dict(Figure=stem,Counts=counts.tolist(),Edges=edges.tolist()));check(stem+' histogram accounting',int(counts.sum())==len(v))
                for ext in ('png','svg'):
                    p=out/(stem+'.'+ext);fig.savefig(p,dpi=300);manifest[p.name]=sha(p);figures.append(p.name)
                plt.close(fig)
        v=allseries['mfg']['CycleDays'];fig,ax=plt.subplots(figsize=(9,4));ax.boxplot(v,vert=False);ax.set(title='Manufacturing | Recorded cycle duration',xlabel='Calendar days');fig.tight_layout();stem='mfg_cycle_boxplot';plotdata.append(dict(Figure=stem,Statistics=stats(v)))
        for ext in ('png','svg'):
            p=out/(stem+'.'+ext);fig.savefig(p,dpi=300);manifest[p.name]=sha(p);figures.append(p.name)
        plt.close(fig)
        save('figure_data',plotdata);save('figure_register',figures);check('Figure pairs',len(figures)==2*len(plotdata) and len(plotdata)>=8)
        stage(23,'Business findings');findings=[]
        for r in distributions:
            findings.append(dict(Department=r['Department'],Measure=r['Measure'],Evidence=f"n={r['N']}; median={r['Median']:.6g}; P95={r['P95']:.6g}; IQR flags={r['IQR_Flags']}",Interpretation={'fin':'Review receipt amount dispersion; currency comparability unresolved','sales':'Investigate purchasing frequency concentration among observed customers','prc':'Investigate recorded late completion and expected-date revisions','mfg':'Investigate extreme cycle durations by item and order context','inv':'Review negative projection frequency; not realized shortages','hr':'Review aggregate hours patterns; no individual assessment','payroll':'Investigate nonzero reconciliation differences without fraud inference','service':'Review recorded labour mix; not utilization'}[r['Department']],Restriction=reports[r['Department']]['Restriction'],Certified=False))
        save('business_findings',findings);pd.DataFrame(distributions).to_csv(out/'statistical_profiles.csv',index=False);manifest['statistical_profiles.csv']=sha(out/'statistical_profiles.csv');pd.DataFrame(findings).to_csv(out/'business_findings.csv',index=False);manifest['business_findings.csv']=sha(out/'business_findings.csv');save('governance',dict(Historical=data[-1]['governance'],Model_Training_Authorized=False,Health_Scoring_Authorized=False,Public_Release_Approved=False));check('All departments represented',len({r['Department'] for r in findings})==8)
        stage(24,'Preservation and readiness');c.close();c=None;check('Production unchanged',sha(db)==before);check('No exit sidecars',not sidecars(db));check('Historical files unchanged',all(sha(p)==h for p,h in pins.items()));save('preservation',dict(Production_Unchanged=True,Historical_Unchanged=True,Historical_Files=len(pins)));save('stage56C_readiness',dict(Ready_For_Stage56C=True,Scope='Descriptive temporal analysis only; cutoff and semantics provisional',Model_Training_Authorized=False));ready=True
    except Exception as e:
        error=repr(e);ready=False;print('EXECUTION ERROR:',error)
    finally:
        if c is not None:c.close()
        if before is not None:
            try:
                if sha(db)!=before or sidecars(db):error=(error or '')+' Production preservation failure';ready=False
            except Exception as e:error=(error or '')+repr(e);ready=False
        save('controls',controls);summary=dict(Script='56B',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),EDA_Passed=ready,Ready_For_Stage56C=ready,Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=max(0,len(pins)-len(summaries)),Historical_Controls_Registered=sum(len(d['controls']) for d in data),Departments_Assessed=len(profiles),Production_SHA256=before,Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=dict(manifest));save('summary',summary);print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if ready else 1

def PathSafe(n):return pathlib.Path(n).name==n and '/' not in n and '\\' not in n and n not in ('.','..')
def sidecars(db):return any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal'))
if __name__=='__main__':sys.exit(main())
