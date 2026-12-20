"""56A: advanced analytics feasibility; read-only; no training or scoring."""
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

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    dbdir=args.root/'04_SQL'/'Database';back=dbdir/'Backups';db=dbdir/'enterprise_business_health.db';out=back/'Enterprise_Advanced_Analytics_Feasibility_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    controls=[];manifest={};pins={};summaries=[];data=[];profiles=[];c=None;error=None;before=None;ready=False
    def stage(n,t):print(f'\nPHASE {n}: {t}',flush=True)
    def check(n,ok):
        controls.append(dict(Control=n,Passed=bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,flush=True)
        if not ok:raise ValueError(n)
    def save(n,x):
        p=out/(n+'.json');p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');manifest[p.name]=sha(p)
    try:
        stage(1,'Historical summaries')
        for folder,run,pin,n,ct,flag,gate in PINS:
            p=back/folder/run/'summary.json';check(folder+' summary hash',sha(p)==pin);pins[p]=pin;s=load(p);check(folder+' acceptance',s[flag] is True and s[gate] is True and s['Controls_Passed']==ct and s['Controls_Failed']==0 and s['Production_SHA256']==BASE and s['Business_KPIs_Certified']==0 and s['Public_Release_Approved'] is False and s['Execution_Error'] is None);check(folder+' manifest count',len(s['Report_SHA256'])==n);summaries.append(s)
        stage(2,'Historical reports')
        for (folder,run,*_),s in zip(PINS,summaries):
            d={}
            for name,h in s['Report_SHA256'].items():
                check(folder+' safe '+name,PathSafe(name));p=back/folder/run/name;check(folder+' hash '+name,sha(p)==h);pins[p]=h
                if name in ('controls.json','enterprise_kpi_master_register.json','governance.json','stage56_readiness.json','python_analytics_handover.json','business_policy_blockers.json','availability.json','coverage_indicators.json','cycle_validation.json'):d[name[:-5]]=load(p)
            data.append(d)
        check('217 evidence files',len(pins)==217);save('historical_authentication',dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()]))
        stage(3,'Historical controls');check('5899 historical controls',sum(len(d['controls']) for d in data)==5899)
        for i,d in enumerate(data):check('Historical control set '+str(i),len(d['controls'])==PINS[i][4] and len({r['Control'] for r in d['controls']})==PINS[i][4] and all(r.get('Passed',r.get('Status')=='PASS') is True for r in d['controls']))
        stage(4,'Production fingerprint');before=sha(db);check('Production baseline',before==BASE);check('No entry sidecars',not sidecars(db));c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);c.execute('PRAGMA query_only=ON');c.execute('BEGIN')
        stage(5,'Integrity and inventory');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall());schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();tables=[n for t,n in schema if t=='table' and not n.startswith('sqlite_')];business=[n for n in tables if not n.startswith('audit_')];views=[n for t,n in schema if t=='view'];check('Schema counts',len(tables)==85 and len(business)==82 and len(views)==242 and sum(t=='index' for t,n in schema)==82);check('Business records',sum(c.execute('SELECT COUNT(*) FROM '+q(n)).fetchone()[0] for n in business)==2270230);check('Business columns',sum(len(c.execute('PRAGMA table_info('+q(n)+')').fetchall()) for n in business)==922)
        stage(6,'Python environment');env=environment();save('python_environment',env);check('Standard library operational',sqlite3.sqlite_version_info>=(3,8,0));
        stage(7,'Source catalog');catalog=[dict(Source=n,Type=t,Columns=[dict(Name=r[1],Declared_Type=r[2]) for r in c.execute('PRAGMA table_info('+q(n)+')')]) for t,n in schema if n in business or n in views];check('Catalog inventory',len(catalog)==324);save('source_catalog',catalog)
        closure=data[-1];master=closure['enterprise_kpi_master_register'];av=closure['availability'];check('Master register',len(master)==37 and len({r['Definition']['KPI_ID'] for r in master})==37 and all(r['Definition']['Approved'] is False and r['Definition']['Score_Eligible'] is False for r in master));check('Availability baseline',sum(r['Rows'] for r in av)==124932 and sum(r['Calculated'] for r in av)==16106 and sum(r['Calculated']>0 for r in av)==15);check('Master availability agreement',{r['Definition']['KPI_ID']:r['Availability'] for r in master}=={r['KPI_ID']:r for r in av})
        stage(8,'Business questions');save('business_questions',[dict(Department=t[0],Question=t[1],Source=t[2],Restriction=t[-1]) for t in TASKS]);check('Eight departmental questions',len({t[0] for t in TASKS})==8)
        for i,t in enumerate(TASKS,9):
            stage(i,t[0]+' feasibility');r=profile(c,t);profiles.append(r);check(t[0]+' source populated',r['Rows']>0);check(t[0]+' key integrity',r['Null_Keys']==r['Duplicate_Keys']==0);save(t[0]+'_feasibility',r)
        stage(17,'Temporal coverage');save('temporal_coverage',[{k:r[k] for k in ('Department','Temporal_Field','First_Date','Last_Date','Invalid_Or_Missing_Date','Monthly_Counts')} for r in profiles]);check('Temporal count accounting',all(r['Temporal_Field'] is None or sum(r['Monthly_Counts'].values())+r['Invalid_Or_Missing_Date']==r['Rows'] for r in profiles))
        stage(18,'Prediction targets');targets=[r for r in profiles if r['Target_Kind']];check('Target population accounting',all(r['Target_Eligible_Rows']+r['Missing_Completion']+r['Invalid_Target']==r['Rows'] for r in targets));save('prediction_targets',[{k:r[k] for k in ('Department','Target_Kind','Target_Eligible_Rows','Missing_Completion','Invalid_Target','Target_Class_Counts','Duration_Summary','Candidate_Split','Restriction')} for r in targets])
        stage(19,'Feature and leakage assessment');leak=[dict(Department=r['Department'],Candidate_Features=r['Candidate_Features'],Excluded_Outcome_Fields=r['Excluded_Outcome_Fields'],Complete_Feature_Rows=r['Complete_Feature_Rows'],AsOf_Verified=False,Controls=['Verify historical feature availability','Exclude outcome and post-event fields','Fit preprocessing on training only','Purge labels crossing split boundaries','Check repeated entity dependence','Do not use test outcomes for tuning']) for r in profiles];check('Outcome fields excluded',all(not set(r['Candidate_Features'])&set(r['Excluded_Outcome_Fields']) for r in profiles));save('feature_leakage_register',leak)
        stage(20,'Missingness privacy governance');check('Closure governance',closure['governance']['Actual_Scoring_Authorized'] is False and closure['governance']['Public_Release_Approved'] is False and closure['python_analytics_handover']['Model_Training_Authorized'] is False);save('governance',dict(Actual_Scoring_Authorized=False,Model_Training_Authorized=False,Public_Release_Approved=False,Privacy='Aggregate reports only; no individual identifiers exported; suppress small groups before external reporting',Missingness='Do not impute blocked measures; investigate missingness by task; fit any approved imputation on training only',Historical_Blockers=closure['business_policy_blockers']))
        stage(21,'Methodology');methods={'fin':'Distribution and monthly counts; currency scope review','sales':'Purchase frequency and recency; segmentation stability before clustering','prc':'Descriptive delay rates; logistic regression baseline then tree classifier if approved','mfg':'Item-stratified duration distribution; median baseline then regularized regression or tree model if approved','inv':'Item/warehouse/horizon exposure; no realized shortage forecast without actual outcome','hr':'Aggregate attendance distribution; no employee prediction','payroll':'Absolute discrepancy distribution and rule-based flags; no fraud inference','service':'Monthly recorded hours and variability; no utilization claim'};save('methodology',[dict(Department=d,Method=m,Approved=False) for d,m in methods.items()]);check('Method coverage',set(methods)=={r['Department'] for r in profiles})
        stage(22,'Evaluation design');save('evaluation_strategy',dict(Procurement=dict(Metrics=['PR-AUC','ROC-AUC','Brier score','precision','recall'],Baseline='Training prevalence',Validation='Chronological with label purge; require both classes in each split'),Manufacturing=dict(Metrics=['MAE','RMSE','median absolute error'],Baseline='Training median; item median with fallback',Validation='Chronological with label purge; report item support and unseen items'),Descriptive=dict(Metrics=['Population counts','Missingness','Quantiles','Temporal coverage'],Uncertainty='Assess dependence and sampling assumptions before inference'),Training_Authorized=False));check('No model training',all(r['Model_Training_Authorized'] is False for r in profiles))
        stage(23,'Prioritization');prior=[]
        for r in profiles:
            split=r['Candidate_Split'];counts=split['Counts'] if split else {};candidate=bool(split and all(counts.get(p,0)>=30 for p in ('train','validation','test')) and (r['Target_Kind']!='delay' or all(len(split['Class_Counts'].get(p,{}))==2 for p in ('train','validation','test'))));prior.append(dict(Department=r['Department'],Rows=r['Rows'],Priority='PREDICTION_DESIGN_CANDIDATE' if candidate else 'DESCRIPTIVE_REVIEW',Reason='Provisional minimum 30 labels per partition and both classes for classification; not statistical power or approval' if candidate else 'Descriptive task or insufficient preliminary split support',Model_Training_Authorized=False,Next='56B aggregate EDA and task-specific source validation'))
        save('analytical_prioritization',prior);save('departmental_feasibility',profiles)
        stage(24,'Preservation and readiness');c.close();c=None;check('Production unchanged',sha(db)==before);check('No exit sidecars',not sidecars(db));check('Historical files unchanged',all(sha(p)==h for p,h in pins.items()));save('preservation',dict(Production_Unchanged=True,Historical_Unchanged=True,Historical_Files=len(pins),Scope='Production and registered evidence only'));ready=True;save('stage56B_readiness',dict(Ready_For_Stage56B=True,Scope='Exploratory profiling only',Model_Training_Authorized=False,Health_Scoring_Authorized=False,Package_Import_Issues=[r['Package'] for r in env['Packages'] if r['Status']!='IMPORT_OK']))
    except Exception as e:
        error=repr(e);ready=False;print('EXECUTION ERROR:',error)
    finally:
        if c is not None:c.close()
        if before is not None:
            try:
                if sha(db)!=before or sidecars(db):error=(error or '')+' Production preservation failure';ready=False
            except Exception as e:error=(error or '')+repr(e);ready=False
        save('controls',controls);summary=dict(Script='56A',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Passed'] for r in controls),Controls_Failed=sum(not r['Passed'] for r in controls),Feasibility_Assessment_Passed=ready,Ready_For_Stage56B=ready,Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=max(0,len(pins)-len(summaries)),Historical_Controls_Registered=5899,Departments_Assessed=len(profiles),Production_SHA256=before,Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=manifest);save('summary',summary);print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if ready else 1

def PathSafe(n):return pathlib.Path(n).name==n and '/' not in n and '\\' not in n and n not in ('.','..')
def sidecars(db):return any(pathlib.Path(str(db)+s).exists() for s in ('-wal','-shm','-journal'))
if __name__=='__main__':sys.exit(main())
