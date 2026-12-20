"""56F: predictive dataset development; read-only; no training or scoring."""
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

PINS.append(('Enterprise_Exploratory_Analysis_Runs','20261216_070202_705867','60622DB9A2BD6081F844FBE8CCDAB7C8AE589AA98D5C7C8C8B155AE653326C31',53,564,'EDA_Passed','Ready_For_Stage56C'))
import calendar

def period_rows(c,t,cutoff):
    dep,question,source,key,dt,features,excluded,end,kind,restriction=t
    if not dt:return []
    fields=list(dict.fromkeys([dt]+features+excluded)); result=[]
    for vals in c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(source)):
        r=dict(zip(fields,vals)); st=dateval(r[dt])
        if not st or st>cutoff:continue
        m={'ActivityCount':1}; fn=dateval(r.get(end)) if end else None
        if dep=='fin':m['ReceiptAmount']=numeric(r['Amount'])
        if dep=='sales':m['Customer']=r['CustomerID']
        if dep=='prc':
            due=dateval(r['ExpectedDeliveryDate']); valid=fn and due and st<=fn<=cutoff and due>=st and r['AllLinesCompleted']==1
            m['LateFlag']=int(fn>due) if valid else None;m['DelayDays']=(fn-due).days if valid else None
        if dep=='mfg':m['CycleDays']=(fn-st).days if fn and st<=fn<=cutoff else None
        if dep=='inv':
            x=numeric(r['ProjectedAvailableQuantity']);m['NegativeProjectionFlag']=int(x<0) if x is not None else None
        if dep in ('hr','service'):
            for f in features:m[f]=numeric(r[f])
        result.append((st,m))
    return result

def aggregate(rows,cutoff,quarter=False):
    buckets=defaultdict(list)
    for d,r in rows:buckets[(d.year,(d.month-1)//3+1 if quarter else d.month)].append(r)
    if not buckets:return []
    first=min(d for d,r in rows); result=[]; periods=4 if quarter else 12
    for y in range(first.year,cutoff.year+1):
        for k in range(1,periods+1):
            month=(k-1)*3+1 if quarter else k; start=datetime.date(y,month,1); em=month+2 if quarter else month; end=datetime.date(y,em,calendar.monthrange(y,em)[1])
            if end<first or start>cutoff:continue
            rr=buckets.get((y,k),[]); complete=start>=first and end<=cutoff and bool(rr)
            measures={'ActivityCount':(len(rr),len(rr))} if rr else {'ActivityCount':(None,0)}
            for f in sorted({f for _,r in rows[:1] for f in r}-{'ActivityCount'}):
                v=[r.get(f) for r in rr if r.get(f) is not None and r.get(f)!='']; measures[f]=(len(set(v)) if f=='Customer' and v else sum(v)/len(v) if v else None,len(v))
            for f,(value,n) in measures.items():result.append(dict(Period=f'{y}-Q{k}' if quarter else f'{y}-{k:02}',Index=y*periods+k,Measure=f,Value=value,N=n,SourceRows=len(rr),Complete=complete,Eligible=complete and value is not None,PeriodEnd=str(end)))
    return result

def comparisons(rows,lag):
    lookup={(r['Measure'],r['Index']):r for r in rows}; out=[]
    for r in rows:
        p=lookup.get((r['Measure'],r['Index']-lag)); ok=r['Eligible'] and p and p['Eligible']; a=r['Value'];b=p['Value'] if p else None
        out.append(dict(Period=r['Period'],Measure=r['Measure'],Lag=lag,Change=a-b if ok else None,PercentChange=100*(a-b)/abs(b) if ok and b!=0 and r['Measure'] not in ('LateFlag','NegativeProjectionFlag') else None,PercentagePointChange=100*(a-b) if ok and r['Measure'] in ('LateFlag','NegativeProjectionFlag') else None))
    return out

def rolling(rows):
    lookup={(r['Measure'],r['Index']):r for r in rows};out=[]
    for r in rows:
        w=[lookup.get((r['Measure'],r['Index']-i)) for i in range(3)]; ok=all(x and x['Eligible'] for x in w)
        out.append(dict(Period=r['Period'],Measure=r['Measure'],Rolling3=sum(x['Value'] for x in w)/3 if ok else None))
    return out

def temporal_selftest():
    d=datetime.date; rr=aggregate([(d(2024,1,1),{'ActivityCount':1}),(d(2024,2,1),{'ActivityCount':1}),(d(2024,3,1),{'ActivityCount':1})],d(2024,3,15)); assert rr[-1]['Complete'] is False;assert comparisons(rr,1)[-1]['Change'] is None;assert rolling(rr)[-1]['Rolling3'] is None
    print('Temporal self-test passed')

PINS.append(("Enterprise_Temporal_Analysis_Runs","20261216_071143_282993","FD06B8D2362C9A13AC63DA60D8E0639AA45698DE11F4F1357A81A84A31AFDEAC",63,673,"Temporal_Analysis_Passed","Ready_For_Stage56D"))

def robust(values):
    import numpy as np
    a=np.asarray(values,dtype=float); n=len(a)
    if n<20 or len(set(a))<3:return dict(N=n,Status='INSUFFICIENT_OR_LOW_VARIATION',IQR=None,MAD=None)
    q1,med,q3=map(float,np.quantile(a,[.25,.5,.75]));iq=q3-q1;mad=float(np.median(abs(a-med)))
    return dict(N=n,Status='ASSESSED',Median=med,IQR=iq,MAD=mad,Lower=q1-1.5*iq,Upper=q3+1.5*iq,P99=float(np.quantile(a,.99)))
def flags(x,b):
    if b['Status']!='ASSESSED':return []
    f=[]
    if b['IQR']>0 and (x<b['Lower'] or x>b['Upper']):f.append('IQR')
    if b['MAD']>0 and abs(.67448975*(x-b['Median'])/b['MAD'])>3.5:f.append('MODIFIED_Z')
    if x>b['P99']:f.append('UPPER_P99')
    return f

def observations(c,t,cutoff):
    d,_,src,key,dt,features,excluded,end,kind,_=t; fields=list(dict.fromkeys([key]+([dt] if dt else [])+features+excluded)); result=[]; cohort=defaultdict(Counter); customers=Counter()
    for vals in c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(src)):
        r=dict(zip(fields,vals)); st=dateval(r.get(dt)) if dt else None
        if dt and (not st or st>cutoff):continue
        ident=str(r[key]); month=str(st)[:7] if st else 'UNDATED'; group=None
        def add(f,x,rule=None,g=None,continuous=True):result.append(dict(Department=d,Measure=f,Key=ident,Period=month,Value=x,Rule=rule,Group=g,Continuous=continuous))
        if d=='sales':
            if r['CustomerID'] not in (None,''):customers[str(r['CustomerID'])]+=1
        elif d in ('prc','mfg'):
            fn=dateval(r.get(end)); due=dateval(r.get('ExpectedDeliveryDate')); valid=bool(fn and st<=fn<=cutoff and (d!='prc' or (due and due>=st and r['AllLinesCompleted']==1)));cohort[month]['SourceRows']+=1;cohort[month]['Eligible' if valid else 'UnavailableOutcome']+=1
            if valid:
                x=(fn-due).days if d=='prc' else (fn-st).days;g=r['SupplierID' if d=='prc' else 'ItemID'];add('DelayDays' if d=='prc' else 'CycleDays',x,'RECORDED_LATE' if d=='prc' and x>0 else None,str(g) if g not in (None,'') else None)
        elif d=='inv':
            x=numeric(r['ProjectedAvailableQuantity']);add('NegativeProjectionFlag',None if x is None else int(x<0),'NEGATIVE_PROJECTION' if x is not None and x<0 else None,continuous=False)
        else:
            for f in NUM[d]:
                x=numeric(r[f]);rule='NONZERO_RECONCILIATION' if d=='payroll' and x is not None and x!=0 else 'NEGATIVE_RECORDED_HOURS' if d in ('hr','service') and x is not None and x<0 else None;add(f,x,rule,continuous=d!='payroll')
    if d=='sales':
        for ident,x in customers.items():result.append(dict(Department=d,Measure='OrdersPerObservedCustomer',Key=ident,Period='HISTORICAL',Value=x,Rule=None,Group=None,Continuous=True))
    return result,[dict(Department=d,Period=k,**v) for k,v in sorted(cohort.items())]

def anomaly_selftest():
    b=robust(list(range(100)));assert 'IQR' in flags(1000,b) and 'MODIFIED_Z' in flags(1000,b);assert not flags(0,robust([0]*100));assert robust([0,1]*50)['Status']!='ASSESSED';assert 'MODIFIED_Z' not in flags(100,robust([0]*90+list(range(10))));print('Anomaly self-test passed')

PINS.append(("Enterprise_Anomaly_Analysis_Runs","20261216_072010_460454","F901B8D7D240CAB4C4A6732146578B596DCD194D0DF800CED1B087AC09519C4C",46,788,"Anomaly_Analysis_Passed","Ready_For_Stage56E"))

PAIRS=[('sales','ActivityCount','prc','ActivityCount'),('prc','DelayDays','mfg','CycleDays'),('prc','LateFlag','mfg','CycleDays'),('mfg','ActivityCount','inv','ActivityCount'),('mfg','ActivityCount','hr','OvertimeHours'),('mfg','CycleDays','hr','OvertimeHours'),('sales','ActivityCount','fin','ActivityCount'),('hr','OvertimeHours','service','BillableHours'),('inv','ActivityCount','prc','ActivityCount'),('sales','ActivityCount','mfg','ActivityCount'),('hr','ActivityCount','service','ActivityCount')]
def corr(x,y):
    import numpy as np
    import pandas as pd
    if len(x)<12 or np.ptp(x)==0 or np.ptp(y)==0:return dict(N=len(x),Pearson=None,Spearman=None)
    return dict(N=len(x),Pearson=float(np.corrcoef(x,y)[0,1]),Spearman=float(np.corrcoef(pd.Series(x).rank(),pd.Series(y).rank())[0,1]))
def aligned(pair,lookup,lag=0,availability=None,threshold=0):
    a,b,c,d=pair; result=[]
    for i in sorted(lookup.get((a,b),{})):
        x=lookup[(a,b)][i];y=lookup.get((c,d),{}).get(i+lag)
        if not y or not x['Eligible'] or not y['Eligible']:continue
        if availability is not None and any(availability.get((dep,r['Period']),0)<threshold for dep,f,r in [(a,b,x),(c,d,y)] if f in ('DelayDays','LateFlag','CycleDays')):continue
        result.append((i,float(x['Value']),float(y['Value'])))
    return result
def analyze(rows,mode='level'):
    import numpy as np
    if mode=='difference':rows=[(b[0],b[1]-a[1],b[2]-a[2]) for a,b in zip(rows,rows[1:]) if b[0]==a[0]+1]
    if not rows:return corr([],[])
    t,x,y=map(np.array,zip(*rows))
    if mode=='detrended' and len(rows)>=12:
        x=x-np.polyval(np.polyfit(t,x,1),t);y=y-np.polyval(np.polyfit(t,y,1),t)
        if np.std(x)<1e-10 or np.std(y)<1e-10:return dict(N=len(rows),Pearson=None,Spearman=None)
    return corr(x,y)
def driver_selftest():
    assert abs(corr(list(range(20)),list(range(20)))['Pearson']-1)<1e-10
    assert corr([1]*20,list(range(20)))['Pearson'] is None
    assert analyze([(i,i,i) for i in range(20)],'difference')['Pearson'] is None
    assert analyze([(i,i,i) for i in range(20)],'detrended')['Pearson'] is None
    print('Driver self-test passed')

PINS.append(('Enterprise_Business_Driver_Analysis_Runs','20261216_073410_707730','8CADA3A57B54A1D92D92EEE13885D902BF3A658C22C3790951992C268ECD5B45',53,878,'Driver_Analysis_Passed','Ready_For_Stage56F'))
VALID=datetime.date(2025,10,1)
TEST=datetime.date(2026,5,1)
FEATURES=['calendar_month','weekday','elapsed_days','entity_prior_completed','entity_prior_mean_target','entity_history_missing']
def build_rows(c,t,cutoff):
    dep,_,source,key,dt,features,excluded,end,kind,_=t
    entity=features[0]; fields=list(dict.fromkeys([key,dt,entity,end]+(['ExpectedDeliveryDate','AllLinesCompleted'] if kind=='delay' else [])))
    rows=[]; counts=Counter(); seen=set()
    for vals in c.execute('SELECT '+','.join(map(q,fields))+' FROM '+q(source)):
        r=dict(zip(fields,vals)); k=r[key]
        if k is None or k in seen:raise ValueError('Invalid source grain '+dep)
        seen.add(k); st=dateval(r[dt]); fn=dateval(r[end]); due=dateval(r.get('ExpectedDeliveryDate'))
        if st is None or st>cutoff:counts['outside_scope']+=1;continue
        valid=bool(fn and fn>=st and (kind!='delay' or (due and due>=st and r.get('AllLinesCompleted')==1)))
        if not valid:counts['missing_or_invalid']+=1;continue
        if fn>cutoff:counts['after_cutoff']+=1;continue
        y=int(fn>due) if kind=='delay' else (fn-st).days
        rows.append(dict(key=k,entity=r[entity],start=st,end=fn,target=y));counts['eligible']+=1
    return rows,dict(counts)
def engineer(rows,cutoff):
    # Same-day completions excluded. Historical outcomes may still be retrospectively revised.
    events=sorted(rows,key=lambda r:r['end']); ordered=sorted(rows,key=lambda r:(r['start'],str(r['key']))); totals=defaultdict(lambda:[0,0]); j=0; result=[]; purged=Counter()
    for r in ordered:
        st=r['start']
        while j<len(events) and events[j]['end']<st:
            e=events[j];j+=1
            if e['entity'] not in (None,''):a=totals[e['entity']];a[0]+=1;a[1]+=e['target']
        part='train' if st<VALID else 'validation' if st<TEST else 'test'
        boundary=VALID if part=='train' else TEST if part=='validation' else cutoff+datetime.timedelta(days=1)
        if r['end']>=boundary:purged[part]+=1;continue
        n,total=totals[r['entity']] if r['entity'] not in (None,'') else (0,0)
        result.append(dict(row_id=hashlib.sha256(('56F|'+str(r['key'])).encode()).hexdigest(),prediction_date=st.isoformat(),outcome_date=r['end'].isoformat(),partition=part,target=r['target'],calendar_month=st.month,weekday=st.weekday(),elapsed_days=(st-datetime.date(2024,1,1)).days,entity_prior_completed=n,entity_prior_mean_target=total/n if n else None,entity_history_missing=int(n==0)))
    return result,dict(purged)
def dataset_selftest():
    d=datetime.date; rows=[dict(key=1,entity='a',start=d(2025,1,1),end=d(2025,1,3),target=1),dict(key=2,entity='a',start=d(2025,1,3),end=d(2025,1,4),target=0),dict(key=3,entity='a',start=d(2025,1,5),end=d(2025,1,6),target=1),dict(key=4,entity='a',start=d(2025,9,30),end=d(2025,10,1),target=1)]
    rr,p=engineer(rows,d(2026,12,13));assert len(rr)==3 and p=={'train':1} and rr[1]['entity_prior_completed']==0 and rr[2]['entity_prior_mean_target']==.5
    print('Predictive dataset self-test passed')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');ap.add_argument('--cutoff',type=datetime.date.fromisoformat,default=datetime.date(2026,12,13));args=ap.parse_args()
    if args.self_test:selftest();eda_selftest();temporal_selftest();anomaly_selftest();driver_selftest();dataset_selftest();return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_Predictive_Dataset_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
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
                if name in ('controls.json','enterprise_kpi_master_register.json','governance.json','stage56_readiness.json','python_analytics_handover.json','business_policy_blockers.json','availability.json','coverage_indicators.json','cycle_validation.json','departmental_feasibility.json','feature_leakage_register.json','cutoff_assessment.json','distributions.json','prediction_target_analysis.json','fin_eda.json','sales_eda.json','prc_eda.json','mfg_eda.json','inv_eda.json','hr_eda.json','payroll_eda.json','service_eda.json','monthly_trends.json','quarterly_trends.json','operational_risk_register.json','outcome_censoring.json','robust_baselines.json','method_overlap.json','correlations.json','figure_data.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('460 evidence files',len(pins)==460);save('historical_authentication',dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()]))
        stage(3,'Historical controls');check('9294 historical controls',sum(len(d['controls']) for d in data)==9294)
        for i,d in enumerate(data):check('Historical control set '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        stage(4,'Production fingerprint');before=sha(db);check('Production baseline',before==BASE);check('No entry sidecars',not sidecars(db));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN')
        stage(5,'Integrity and inventory');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();tables=[n for t,n in schema if t=='table' and not n.startswith('sqlite_')];business=[n for n in tables if not n.startswith('audit_')];views=[n for t,n in schema if t=='view'];check('Schema counts',len(tables)==85 and len(business)==82 and len(views)==242 and sum(t=='index' for t,n in schema)==82);check('Business records',sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230);check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(6,'Analytical package functionality');import pandas as pd;import numpy as np;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        eda_selftest();save('python_environment',dict(Python=sys.version,Pandas=pd.__version__,NumPy=np.__version__,Matplotlib=matplotlib.__version__));check('Analytical smoke tests',True)
        stage(7,'Reproduce EDA baselines'); prior=data[-4]; old=data[-5]; cutoff=args.cutoff;check('Registered cutoff',str(cutoff)=='2026-12-13'); reports={}; distributions=[]
        for t in TASKS:
            d=t[0];r,ss,pp,tt=assess(c,t,cutoff);check(d+' EDA profile exact',r==prior[d+'_eda']);reports[d]=r
            distributions.extend(dict(Department=d,Measure=f,**stats(v)) for f,v in ss.items())
        def close(a,b):
            if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(close(a[k],b[k]) for k in a)
            if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(close(x,y) for x,y in zip(a,b))
            if isinstance(a,(int,float)) and isinstance(b,(int,float)):return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-9)
            return a==b
        check('EDA distributions reproduced',close(distributions,prior['distributions']));save('baseline_reconciliation',dict(Departments=8,Distributions=len(distributions),Scope='Selected EDA profiles and distributions reproduced'))
        monthly=[];quarterly=[];cohorts=[]
        for t in TASKS:
            _,cc=observations(c,t,cutoff);cohorts+=cc
            for quarter,arr in [(False,monthly),(True,quarterly)]:
                for r in aggregate(period_rows(c,t,cutoff),cutoff,quarter):
                    r['Department']=t[0]
                    if r['Measure']=='ReceiptAmount':r['Eligible']=False
                    arr.append(r)
        check('Monthly baseline',close(monthly,data[-3]['monthly_trends']));check('Quarterly baseline',close(quarterly,data[-3]['quarterly_trends']));check('Outcome baseline',close(cohorts,data[-2]['outcome_censoring']))
        lookup=defaultdict(dict)
        for r in monthly:lookup[(r['Department'],r['Measure'])][r['Index']]=r
        for j,p in enumerate(PAIRS):
            oldr=data[-1]['correlations'][j];check('Driver baseline '+str(j),all(close(v,oldr[k]) for k,v in analyze(aligned(p,lookup)).items()))
        stage(8,'Dataset methodology');dataset_selftest();save('methodology',dict(Cutoff=str(cutoff),ValidationStart=str(VALID),TestStart=str(TEST),History='Strictly earlier completion dates; retrospective snapshot, not verified as-of',HoldoutPreviouslyExplored=True,TrainingAuthorized=False))
        datasets={}; accounting={}; raw={}; dictionary=[]
        for dep,phase in [('prc',9),('mfg',12)]:
            stage(phase,'Source extraction '+dep);t=next(t for t in TASKS if t[0]==dep);rr,counts=build_rows(c,t,cutoff);raw[dep]=rr;accounting[dep]=counts
            stage(phase+1,'Target reconstruction '+dep);check(dep+' eligible target count',len(rr)==(18305 if dep=='prc' else 12997));check(dep+' target domain',all(r['target'] in (0,1) if dep=='prc' else r['target']>=0 for r in rr));save(dep+'_target_accounting',counts)
            stage(phase+2,'Feature engineering '+dep);ds,purge=engineer(rr,cutoff);datasets[dep]=ds;accounting[dep]['purged']=purge;check(dep+' partition reconciliation',len(ds)+sum(purge.values())==len(rr));check(dep+' unique exported keys',len({r['row_id'] for r in ds})==len(ds))
        stage(15,'Historical entity features');save('history_policy',dict(StrictEarlierCompletion=True,SameDayExcluded=True,RollingOrigin=True,HistoricalAvailabilityVerified=False,EntityIDsExported=False,PriorOutcomeRevisionsUnknown=True))
        stage(16,'Cross-departmental eligibility');save('cross_departmental_features',dict(Eligible=[],Reason='Monthly associations are not verified prediction-time entity dependencies',PayrollRestricted=True))
        stage(17,'Leakage audit');forbidden=['outcome_date','target','row_id','partition','prediction_date'];check('Metadata excluded from feature allowlist',not set(forbidden)&set(FEATURES));save('leakage_audit',dict(FeatureAllowlist=FEATURES,MetadataExcluded=forbidden,ExcludedSnapshotFields=['ExpectedDeliveryDate','DueDate','PlannedQuantity','RoutingID','Status','ClosedDate','AllLinesCompleted'],AsOfVerified=False,TargetDueDateRevisionUnknown=True,TrainingAuthorized=False))
        stage(18,'Missing and categorical features');missing=[]
        for dep,ds in datasets.items():
            for f in FEATURES:
                missing.append(dict(Department=dep,Feature=f,Missing=sum(r[f] is None for r in ds),TrainingMissing=sum(r[f] is None for r in ds if r['partition']=='train')))
                dictionary.append(dict(Department=dep,Feature=f,Role='candidate',Definition={'calendar_month':'Month of recorded start','weekday':'Monday=0','elapsed_days':'Days since 2024-01-01','entity_prior_completed':'Earlier eligible completed outcomes for snapshot entity','entity_prior_mean_target':'Mean earlier eligible target for snapshot entity; null without history','entity_history_missing':'1 if no prior eligible history'}[f],AsOfVerified=False,Approved=False))
        save('missingness',missing);save('feature_dictionary',dictionary)
        stage(19,'Chronological partitioning');partitions_report=[]
        for dep,ds in datasets.items():
            for part in ('train','validation','test'):
                rr=[r for r in ds if r['partition']==part];check(dep+' '+part+' nonempty',bool(rr));check(dep+' '+part+' chronological',all(r['prediction_date']<=r['outcome_date'] and (r['outcome_date']<str(VALID) if part=='train' else r['prediction_date']>=str(VALID) and r['outcome_date']<str(TEST) if part=='validation' else r['prediction_date']>=str(TEST) and r['outcome_date']<=str(cutoff)) for r in rr));partitions_report.append(dict(Department=dep,Partition=part,Rows=len(rr),First=min(r['prediction_date'] for r in rr),Last=max(r['prediction_date'] for r in rr)))
        save('partitions',partitions_report)
        stage(20,'Censoring and purging');save('outcome_censoring',accounting);check('Procurement partition baseline', [sum(r['partition']==p for r in datasets['prc']) for p in ('train','validation','test')]==[8396,3964,5343]);check('Manufacturing partition baseline',[sum(r['partition']==p for r in datasets['mfg']) for p in ('train','validation','test')]==[7984,1861,2152]);save('censoring_policy',dict(CompletedOnly=True,SelectionBias=True,SurvivalModelRequiredForUnconditionalDuration=True,UnobservedOutcomesNotZero=True))
        stage(21,'Redundancy and distribution shift');shift=[];redundancy=[]
        for dep,ds in datasets.items():
            frame=pd.DataFrame(ds);train=frame[frame.partition=='train'];matrix=train[FEATURES].corr(method='spearman')
            for i,f in enumerate(FEATURES):
                for g in FEATURES[i+1:]:
                    v=matrix.loc[f,g];redundancy.append(dict(Department=dep,First=f,Second=g,Spearman=float(v) if pd.notna(v) else None))
                a=train[f].dropna().astype(float);sd=float(a.std(ddof=0)) if len(a) else 0
                for part in ('validation','test'):
                    b=frame.loc[frame.partition==part,f].dropna().astype(float);shift.append(dict(Department=dep,Feature=f,Partition=part,TrainN=len(a),ComparisonN=len(b),TrainMean=float(a.mean()) if len(a) else None,ComparisonMean=float(b.mean()) if len(b) else None,StandardizedMeanShift=float((b.mean()-a.mean())/sd) if sd>0 and len(b) else None))
        save('feature_redundancy',redundancy);save('distribution_shift',shift)
        stage(22,'Visualizations');figures=[]
        for dep,ds in datasets.items():
            frame=pd.DataFrame(ds);train=frame[frame.partition=='train'];fig,ax=plt.subplots(figsize=(10,5));ax.hist(train.target,bins=[-.5,.5,1.5] if dep=='prc' else 40);ax.set(title=dep.upper()+' | Training target distribution',xlabel='Late indicator' if dep=='prc' else 'Cycle days',ylabel='Observations');ax.grid(axis='y',alpha=.2);fig.tight_layout()
            for ext in ('png','svg'):
                path=out/(dep+'_training_target.'+ext);fig.savefig(path,dpi=300);manifest[path.name]=sha(path);figures.append(path.name)
            plt.close(fig)
        save('figure_register',figures);check('Figure pairs',len(figures)==4)
        stage(23,'Dataset exports and handover');
        for dep,ds in datasets.items():
            for part in ('train','validation','test'):
                frame=pd.DataFrame([r for r in ds if r['partition']==part]);path=out/(dep+'_'+part+'.csv');frame.to_csv(path,index=False);manifest[path.name]=sha(path);check(dep+' '+part+' export rows',len(pd.read_csv(path))==len(frame))
        for name,rows in [('feature_dictionary',dictionary),('distribution_shift',shift),('partitions',partitions_report)]:
            path=out/(name+'.csv');pd.DataFrame(rows).to_csv(path,index=False);manifest[path.name]=sha(path)
        save('modelling_handover',dict(FeatureAllowlist=FEATURES,TrainingAuthorized=False,HoldoutPreviouslyExplored=True,Preprocessing='Fit imputation and encoding on training only in 56G; no fitting performed here',Blockers=['Historical feature availability unverified','Procurement expected date revision history unknown','Completed-only selection bias','No untouched holdout'],PublicReleaseApproved=False))
        stage(24,'Preservation and readiness');c.close();c=None;check('Production unchanged',sha(db)==before);check('No exit sidecars',not sidecars(db));check('Historical files unchanged',all(sha(p)==h for p,h in pins.items()));save('preservation',dict(Production_Unchanged=True,Historical_Unchanged=True));save('stage56G_readiness',dict(Ready_For_Stage56G=True,Scope='Review and modelling design only',Model_Training_Authorized=False));ready=True
    except Exception as e:
        error=repr(e);ready=False;print('EXECUTION ERROR:',error)
    finally:
        if c is not None:c.close()
        if before is not None:
            try:
                if sha(db)!=before or sidecars(db):error=(error or '')+' Production preservation failure';ready=False
            except Exception as e:error=(error or '')+repr(e);ready=False
        save('controls',controls);summary=dict(Script='56F',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),Dataset_Development_Passed=ready,Ready_For_Stage56G=ready,Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=max(0,len(pins)-len(summaries)),Historical_Controls_Registered=sum(len(d['controls']) for d in data),Departments_Assessed=8 if ready else 0, Predictive_Datasets=2 if ready else 0,Production_SHA256=before,Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=dict(manifest));save('summary',summary);print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if ready else 1

def PathSafe(n):return pathlib.Path(n).name==n and '/' not in n and '\\' not in n and n not in ('.','..')
def sidecars(db):return any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal'))
if __name__=='__main__':sys.exit(main())
