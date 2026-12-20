"""56K | Independent advanced analytics technical validation and governance review.
Read-only source reconciliation, archived prediction and explanation verification.
No model artifact deserialization, fitting, new predictions, tuning, operational approval,
health scoring, KPI certification, or external release.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import io
import json
import math
import pathlib
import platform
import re
import sqlite3
import sys
import traceback
import warnings

ROOT = pathlib.Path(r"D:\Academic\Project\Enterprise_Business_Health_Intelligence")
BASE = "E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D"
FEATURES = ["calendar_month", "weekday", "elapsed_days", "entity_prior_completed",
            "entity_prior_mean_target", "entity_history_missing"]
META = ["row_id", "prediction_date", "outcome_date", "partition", "target"]
DEPS = ("prc", "mfg")
PARTS = ("train", "validation", "test")
COUNTS = {"prc": (8396, 3964, 5343), "mfg": (7984, 1861, 2152)}
CUTOFF = "2026-12-13"
MODELS = {"prc": "logistic_regularized", "mfg": "baseline"}
PINS = [('Enterprise_KPI_Architecture_Runs',
  '20261216_042929_601608',
  'F427F0C07EE41786CC4541F0249EF1E43030D2345CC950CCCBE3F1074CAB221E',
  20,
  2808,
  'Architecture_Passed',
  'Ready_For_KPI_Dictionary'),
 ('Enterprise_KPI_Dictionary_Runs',
  '20261216_044000_314534',
  'EE2F3898D7A16AAD695F106B11345845F7BBAA74C7D7A6DE872ED8ABE1B56EC7',
  9,
  107,
  'Dictionary_Passed',
  'Ready_For_Source_Mapping'),
 ('Enterprise_KPI_Source_Mapping_Runs',
  '20261216_044617_872628',
  '0071C4335271693CC5796AE53D3718214310C7E71177EF76ED1E4D4078F86DCB',
  20,
  309,
  'Source_Mapping_Passed',
  'Ready_For_KPI_Calculation_Design'),
 ('Enterprise_KPI_Calculation_Runs',
  '20261216_045556_650020',
  'E3DF3B49282BB92561A574015B8574FE660CF19292552EADCBE5A1AFA1728164',
  35,
  434,
  'Calculation_Passed',
  'Ready_For_Independent_Calculation_Review'),
 ('Enterprise_KPI_Independent_Calculation_Runs',
  '20261216_051204_899058',
  'FF7A1CF1B31BD40063BCFA285A5180FBB8040DA1518B49075E7DB466615215D0',
  31,
  304,
  'Independent_Validation_Passed',
  'Ready_For_Normalization_Design'),
 ('Enterprise_KPI_Supplementary_Eligibility_Runs',
  '20261216_052548_167002',
  'A70720C863F9AE8336AA3CE2A9C80AE4FD038863421822D4905C140990FD4337',
  35,
  494,
  'Independent_Validation_Passed',
  'Ready_For_Normalization_Design'),
 ('Enterprise_KPI_Normalization_Runs',
  '20261216_054020_928164',
  '471B982BF058EF41CFE80FC7C2C9AA19D014D846FEE37839296B581C8BC377A8',
  19,
  400,
  'Framework_Design_Passed',
  'Ready_For_Independent_Framework_Validation'),
 ('Enterprise_KPI_Independent_Framework_Runs',
  '20261216_055213_985087',
  'A993F260210B07F7BD653C0D91122C06272708A65A7A4DAE37022D4CAEEF7F1A',
  17,
  554,
  'Independent_Framework_Validation_Passed',
  'Ready_For_Formal_Technical_Closure'),
 ('Enterprise_KPI_Formal_Closure_Runs',
  '20261216_060233_672407',
  '9C84EFF1FCA74414A6F9DE11D6AF372147FEC3BB45A4E731447EAD353DEA2C79',
  22,
  489,
  'Technical_Closure_Passed',
  'Ready_For_Stage56'),
 ('Enterprise_Advanced_Analytics_Feasibility_Runs',
  '20261216_061938_664175',
  '05E4C04212EC553AF0261EF477B2A822E1C444AC178D8CDFE31D53DEA3445DB4',
  23,
  492,
  'Feasibility_Assessment_Passed',
  'Ready_For_Stage56B'),
 ('Enterprise_Exploratory_Analysis_Runs',
  '20261216_070202_705867',
  '60622DB9A2BD6081F844FBE8CCDAB7C8AE589AA98D5C7C8C8B155AE653326C31',
  53,
  564,
  'EDA_Passed',
  'Ready_For_Stage56C'),
 ('Enterprise_Temporal_Analysis_Runs',
  '20261216_071143_282993',
  'FD06B8D2362C9A13AC63DA60D8E0639AA45698DE11F4F1357A81A84A31AFDEAC',
  63,
  673,
  'Temporal_Analysis_Passed',
  'Ready_For_Stage56D'),
 ('Enterprise_Anomaly_Analysis_Runs',
  '20261216_072010_460454',
  'F901B8D7D240CAB4C4A6732146578B596DCD194D0DF800CED1B087AC09519C4C',
  46,
  788,
  'Anomaly_Analysis_Passed',
  'Ready_For_Stage56E'),
 ('Enterprise_Business_Driver_Analysis_Runs',
  '20261216_073410_707730',
  '8CADA3A57B54A1D92D92EEE13885D902BF3A658C22C3790951992C268ECD5B45',
  53,
  878,
  'Driver_Analysis_Passed',
  'Ready_For_Stage56F'),
 ('Enterprise_Predictive_Dataset_Runs',
  '20261216_080032_782923',
  '903EC96447371DDB1036EBBAB9AAB50408D5D684F04FBC3FB6A8319649F1C9BC',
  34,
  1015,
  'Dataset_Development_Passed',
  'Ready_For_Stage56G'),
 ('Enterprise_Model_Development_Runs',
  '20261216_181755_822294',
  'EBD91BE2E483108B4F1EC699350D8932DBE9E90E1FB25E0BCFF727798354EAA6',
  21,
  1089,
  'Model_Development_Passed',
  'Ready_For_Stage56H'),
 ('Enterprise_Model_Evaluation_Runs',
  '20261216_183500_030749',
  'C01A9B0D28C9A932ADB5463E6D9440563A1B8DA0ECACC2C52D58214A91245C7D',
  45,
  1753,
  'Independent_Evaluation_Passed',
  'Ready_For_Stage56I'),
 ('Enterprise_Model_Interpretability_Runs',
  '20261216_185529_409120',
  '2BF906B72A177EB10D639C5E4C09E4DA4E2C7299BE7A26E791BC677673858E9F',
  53,
  1978,
  'Interpretability_Assessment_Passed',
  'Ready_For_Stage56J'),
 ('Enterprise_Model_Decision_Support_Runs','20261216_191401_425897',
  '96B6480DFE4E9BE85B244BFD6A955E55800FC970C8BD4F768A976B78822086A9',56,2158,
  'Decision_Support_Assessment_Passed','Ready_For_Stage56K')]

LEGACY = {"prc": ["Accuracy","BalancedAccuracy","Precision","Recall","MacroF1",
                   "ROC_AUC","AveragePrecision","Brier","Confusion"],
          "mfg": ["MAE","RMSE","MedianAE","R2","Bias"]}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest().upper()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def safe_name(name):
    return (isinstance(name, str) and bool(name) and
            pathlib.Path(name).name == name and
            not any(x in name for x in ("/", "\\", ":", "\x00")) and
            name not in (".", ".."))


def sidecars(db):
    return [str(db) + s for s in ("-wal", "-shm", "-journal")
            if pathlib.Path(str(db) + s).exists()]


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def environment():
    import numpy, pandas, sklearn, scipy, joblib, matplotlib
    return dict(Python=platform.python_version(), ScikitLearn=sklearn.__version__,
                SciPy=scipy.__version__, Joblib=joblib.__version__,
                Pandas=pandas.__version__, NumPy=numpy.__version__,
                Matplotlib=matplotlib.__version__)



from collections import Counter, defaultdict
from bisect import bisect_left
import calendar
import statistics
import numpy as np
import pandas as pd

DEPARTMENTS=("fin","sales","prc","mfg","inv","hr","payroll","service")
NUM={"fin":["Amount"],"sales":[],"prc":[],"mfg":["PlannedQuantity"],"inv":["ProjectedAvailableQuantity"],"hr":["RegularHours","OvertimeHours"],"payroll":["Difference_S100"],"service":["BillableHours","NonBillableHours"]}
SOURCES={
 "fin":("CashReceipt","CashReceiptID","ReceiptDate"),
 "sales":("SalesOrder","SalesOrderID","OrderDate"),
 "prc":("vw_prc_delivery_performance","PurchaseOrderID","OrderDate"),
 "mfg":("WorkOrder","WorkOrderID","ReleasedDate"),
 "inv":("SupplyPlanRecommendation","SupplyPlanRecommendationID","RecommendationDate"),
 "hr":("TimeClockEntry","TimeClockEntryID","WorkDate"),
 "payroll":("vw_payroll_gross_net_reconciliation","PayrollRegisterID",None),
 "service":("ServiceTimeEntry","ServiceTimeEntryID","WorkDate")}
RATIOS=(.25,.5,1.,2.,5.,10.,20.)
REVIEW=(0.,.25,.5,1.)
CAP=(.05,.1,.2,.3,.5,1.)
TOL=(0,3,7,14,30,60)

def close(a,b,atol=1e-8):
    if a is None or b is None:return a is None and b is None
    if isinstance(a,(bool,np.bool_)) or isinstance(b,(bool,np.bool_)):return bool(a)==bool(b) and isinstance(a,(bool,np.bool_)) and isinstance(b,(bool,np.bool_))
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(close(a[k],b[k],atol) for k in a)
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):return len(a)==len(b) and all(close(x,y,atol) for x,y in zip(a,b))
    if isinstance(a,(int,float,np.integer,np.floating)) and isinstance(b,(int,float,np.integer,np.floating)):return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=atol)
    return a==b

def subset(actual,expected,keys):return all(k in actual and k in expected and close(actual[k],expected[k]) for k in keys)

def keyed(rows,fields):
    result={tuple(r[f] for f in fields):r for r in rows}
    if len(result)!=len(rows):raise ValueError("Duplicate report grain "+str(fields))
    return result

def matches(check,label,actual,expected,fields,key_fields):
    a=keyed(actual,key_fields);b=keyed(expected,key_fields)
    check(label+" grain",a.keys()==b.keys(),len(a))
    for key in sorted(a,key=str):
        check(label+" "+"/".join(map(str,key)),subset(a[key],b[key],fields))

def day(s):
    if not isinstance(s,str) or len(s)!=10:return None
    try:return dt.date.fromisoformat(s)
    except ValueError:return None

def num(x):
    try:
        y=float(x)
        return y if math.isfinite(y) else None
    except (ValueError,TypeError,OverflowError):return None

def summary_stats(v):
    a=np.array(v,dtype=float);n=len(a)
    if not n:return {"N":0}
    # statistics quantiles are not used: pandas linear interpolation matches the documented convention.
    s=pd.Series(a);q1,median,q3=(float(s.quantile(q,interpolation="linear")) for q in (.25,.5,.75))
    iqr=q3-q1;mean=math.fsum(a)/n;std=math.sqrt(math.fsum((x-mean)**2 for x in a)/n)
    low=q1-1.5*iqr;high=q3+1.5*iqr
    return dict(N=n,Min=float(s.min()),Max=float(s.max()),Mean=mean,Median=median,Q1=q1,Q3=q3,P95=float(s.quantile(.95)),Std_Population=std,
                Skewness=math.fsum(((x-mean)/std)**3 for x in a)/n if std else None,IQR=iqr,Lower_Fence=low,Upper_Fence=high,IQR_Flags=int(((a<low)|(a>high)).sum()),Zero=int((a==0).sum()),Negative=int((a<0).sum()))

def corrstat(x,y,minimum=12):
    from scipy.stats import pearsonr,spearmanr
    x=np.asarray(x,float);y=np.asarray(y,float);n=len(x)
    if n<minimum or np.ptp(x)==0 or np.ptp(y)==0:return dict(N=n,Pearson=None,Spearman=None)
    return dict(N=n,Pearson=float(pearsonr(x,y).statistic),Spearman=float(spearmanr(x,y).statistic))

def source_extract(conn,feas,check):
    """Independent read-only SQL extraction; no identifiers persisted."""
    raw={};profiles=[]
    for d in DEPARTMENTS:
        spec=feas[d];src,key,datecol=SOURCES[d];fields=spec["Fields"]
        check(d+" certified source identity",spec["Source"]==src and spec["Grain"]==key and spec["Temporal_Field"]==datecol and key in fields)
        # Identifiers are escaped; only the independently fixed source names are queried.
        df=pd.read_sql_query("SELECT "+",".join(quote(f) for f in fields)+" FROM "+quote(src),conn)
        check(d+" source population",len(df)==spec["Rows"])
        check(d+" source key cardinality",df[key].nunique(dropna=True)==spec["Distinct_Keys"] and int(df[key].isna().sum())==spec["Null_Keys"] and len(df)-df[key].nunique()==spec["Duplicate_Keys"])
        missing={f:int((df[f].isna()|df[f].eq("")).sum()) for f in fields}
        check(d+" source missingness",missing==spec["Missing"])
        raw[d]=df
        profiles.append(dict(Department=d,Source=src,Rows=len(df),DistinctKeys=int(df[key].nunique()),Missing=missing))
    return raw,profiles

def source_measures(raw,check):
    """Derive analysis populations once from base observations using cutoff and exact label rules."""
    scalar={};obs={};dated={};profile={};targets={};featurepairs={};cohorts=[]
    cutoff=day(CUTOFF)
    for d,df in raw.items():
        src,key,dc=SOURCES[d];sc=defaultdict(list);obs[d]=defaultdict(list);dated[d]=[];targets[d]=[];ac=Counter();count=Counter();months=Counter();cust=Counter()
        for r in df.to_dict("records"):
            st=day(r.get(dc)) if dc else None
            status="UNDATED" if dc is None else "INVALID_DATE" if st is None else "AFTER_CUTOFF" if st>cutoff else "ON_OR_BEFORE_CUTOFF"
            count[status]+=1
            eligible_scope=status in ("UNDATED","ON_OR_BEFORE_CUTOFF")
            nums={f:num(r[f]) for f in NUM[d]}
            if d in ("prc","mfg"):
                fn=day(r.get("CompletionDate" if d=="prc" else "CompletedDate"))
                due=day(r.get("ExpectedDeliveryDate" if d=="prc" else "DueDate"))
                valid=st is not None and fn is not None and fn>=st and (d=="mfg" or (due is not None and due>=st and r["AllLinesCompleted"]==1))
                ac["Eligible" if valid else "Missing_completion" if r.get("CompletionDate" if d=="prc" else "CompletedDate") in (None,"") or pd.isna(r.get("CompletionDate" if d=="prc" else "CompletedDate")) else "Invalid"]+=1
                if eligible_scope:
                    ac["Historical_missing_or_invalid" if not valid else "Historical_outcome_after_cutoff" if fn>cutoff else "Historical_eligible"]+=1
                outcome=bool(eligible_scope and valid and fn<=cutoff)
            if not eligible_scope:continue
            if st:months[st.strftime("%Y-%m")]+=1
            ident=str(r[key]);m={"ActivityCount":1};month=st.strftime("%Y-%m") if st else "UNDATED"
            def add(f,v,peer=None,rule=None,continuous=True):
                obs[d][f].append((ident,v,peer,rule,continuous))
                if v is not None:sc[f].append(v)
            if d=="fin":
                v=nums["Amount"];add("Amount",v);m["ReceiptAmount"]=v
            elif d=="sales":
                k=r["CustomerID"];m["Customer"]=k
                if k not in (None,"") and not pd.isna(k):cust[str(k)]+=1
            elif d in ("prc","mfg"):
                measure="DelayDays" if d=="prc" else "CycleDays";m[measure]=None
                if d=="prc":m["LateFlag"]=None
                if outcome:
                    val=(fn-due).days if d=="prc" else (fn-st).days;y=int(val>0) if d=="prc" else val
                    ent=r["SupplierID" if d=="prc" else "ItemID"]
                    g=str(ent) if ent not in (None,"") and not pd.isna(ent) else None
                    add(measure,val,g,"RECORDED_LATE" if d=="prc" and val>0 else None);m[measure]=val
                    targets[d].append((st,fn,y,g,ident))
                    if d=="prc":
                        sc["LateFlag"].append(y);m["LateFlag"]=y
                        featurepairs.setdefault((d,"ExpectedLeadDays_vs_Late"),[]).append(((due-st).days,y))
                    elif due is not None and due>=st:featurepairs.setdefault((d,"PlannedLeadDays_vs_CycleDays"),[]).append(((due-st).days,y))
            elif d=="inv":
                v=nums["ProjectedAvailableQuantity"];v=None if v is None else int(v<0)
                add("NegativeProjectionFlag",v,rule="NEGATIVE_PROJECTION" if v==1 else None,continuous=False);m["NegativeProjectionFlag"]=v
            else:
                for f,v in nums.items():
                    rule="NONZERO_RECONCILIATION" if d=="payroll" and v is not None and v!=0 else "NEGATIVE_RECORDED_HOURS" if d in ("hr","service") and v is not None and v<0 else None
                    add(f,v,rule=rule,continuous=d!="payroll")
                    if d!="payroll":m[f]=v
                    elif v is not None:sc["AbsoluteDifference_S100"].append(abs(v))
                if d in ("hr","service") and all(v is not None for v in nums.values()):featurepairs.setdefault((d,"_vs_".join(nums)),[]).append(tuple(nums.values()))
            if st:dated[d].append((st,m))
        if d=="sales":
            for ident,v in cust.items():
                obs[d]["OrdersPerObservedCustomer"].append((ident,v,None,None,True));sc["OrdersPerObservedCustomer"].append(v)
        scalar[d]=dict(sc);count["Rows"]=len(df)
        invalid={f:int(sum(num(v) is None and not pd.isna(v) and v!="" for v in df[f])) for f in NUM[d]}
        missing={f:int((df[f].isna()|df[f].eq("")).sum()) for f in df.columns}
        profile[d]=dict(Department=d,Counts=dict(count),Missing=missing,Invalid_Numeric=invalid,Monthly_Counts=dict(sorted(months.items())),Target_Accounting=dict(ac))
        if d in ("prc","mfg"):
            eligible=Counter(x[0].strftime("%Y-%m") for x in targets[d])
            for period,n in sorted(months.items()):
                r=dict(Department=d,Period=period,SourceRows=n)
                if eligible[period]:r["Eligible"]=eligible[period]
                if n-eligible[period]:r["UnavailableOutcome"]=n-eligible[period]
                cohorts.append(r)
    return scalar,obs,dated,profile,targets,featurepairs,cohorts

def period_aggregate(d,records,quarter=False):
    if not records:return []
    cutoff=day(CUTOFF);first=min(x[0] for x in records);groups=defaultdict(list);freq=4 if quarter else 12
    for date,measures in records:groups[(date.year,(date.month-1)//3+1 if quarter else date.month)].append(measures)
    fields=sorted(records[0][1])
    result=[]
    for year in range(first.year,cutoff.year+1):
        for period in range(1,freq+1):
            month=(period-1)*3+1 if quarter else period;last=month+2 if quarter else month
            start=dt.date(year,month,1);end=dt.date(year,last,calendar.monthrange(year,last)[1])
            if end<first or start>cutoff:continue
            group=groups[(year,period)];complete=bool(group and first<=start and end<=cutoff)
            for f in fields:
                values=[r.get(f) for r in group if r.get(f) is not None and r.get(f)!="" and not pd.isna(r.get(f))]
                value=(len(values) if f=="ActivityCount" else len(set(values)) if f=="Customer" else math.fsum(values)/len(values)) if values else None
                result.append(dict(Department=d,Period=f"{year}-Q{period}" if quarter else f"{year}-{period:02}",Index=year*freq+period,Measure=f,Value=value,N=len(values),SourceRows=len(group),Complete=complete,Eligible=bool(complete and value is not None and f!="ReceiptAmount"),PeriodEnd=str(end)))
    return result

def temporal_review(monthly,quarterly,C,check):
    group=defaultdict(dict)
    for freq,rows in [("Monthly",monthly),("Quarterly",quarterly)]:
        for r in rows:
            k=(freq,r["Department"],r["Measure"]);group[k][r["Index"]]=r
    comparisons=[];roll=[];trend=[];season=[];det=[]
    for (freq,d,f),items in group.items():
        for i,r in sorted(items.items()):
            for lag in (1,12 if freq=="Monthly" else 4):
                prev=items.get(i-lag);ok=bool(r["Eligible"] and prev and prev["Eligible"])
                change=r["Value"]-prev["Value"] if ok else None
                rate=f in ("LateFlag","NegativeProjectionFlag")
                pc=100*change/abs(prev["Value"]) if ok and not rate and prev["Value"]!=0 else None
                comparisons.append(dict(Department=d,Frequency=freq,Measure=f,Period=r["Period"],Lag=lag,Change=change,PercentChange=pc,PercentagePointChange=100*change if ok and rate else None))
            if freq=="Monthly":
                window=[items.get(i-j) for j in range(3)]
                v=math.fsum(x["Value"] for x in window)/3 if all(x and x["Eligible"] for x in window) else None
                roll.append(dict(Department=d,Measure=f,Period=r["Period"],Rolling3=v))
        if freq!="Monthly":continue
        rows=[r for _,r in sorted(items.items()) if r["Eligible"]];x=np.array([r["Index"] for r in rows],float);y=np.array([r["Value"] for r in rows],float)
        slope=float(np.dot(x-x.mean(),y-y.mean())/np.dot(x-x.mean(),x-x.mean())) if len(rows)>=3 else None
        trend.append(dict(Department=d,Measure=f,N=len(rows),SlopePerMonth=slope,Certified=False))
        if slope is not None:
            residual=y-y.mean()-slope*(x-x.mean());bucket=defaultdict(list)
            for r,z in zip(rows,residual):bucket[int(r["Period"][-2:])].append(float(z))
            season.append(dict(Department=d,Measure=f,Months=[dict(Month=k,N=len(a),MeanDetrended=statistics.mean(a) if len(a)>=2 else None) for k,a in sorted(bucket.items())],StableSeasonalityEstablished=False))
        direction="higher_adverse" if f in ("LateFlag","DelayDays","CycleDays","NegativeProjectionFlag") else "context_only"
        change=statistics.mean(y[-3:])-statistics.mean(y[-6:-3]) if len(rows)>=6 and rows[-1]["Index"]-rows[-6]["Index"]==5 else None
        det.append(dict(Department=d,Measure=f,Direction=direction,Recent3VsPrior3=change,Flag=bool(change is not None and change>0 and direction=="higher_adverse"),ThresholdApproved=False))
    for label,a,key in [("period_comparisons",comparisons,["Department","Frequency","Measure","Period","Lag"]),("rolling_averages",roll,["Department","Measure","Period"]),("trend_estimates",trend,["Department","Measure"]),("seasonality",season,["Department","Measure"]),("deterioration_screening",det,["Department","Measure"])]:
        matches(check,label,a,C(label),list(a[0]),key)
    return dict(Comparisons=len(comparisons),Rolling=len(roll),Trends=len(trend),Seasonality=len(season),Deterioration=len(det))

def robust(values,rule_only=False):
    a=np.array(values,float);n=len(a)
    if rule_only:return dict(N=n,Status="RULE_ONLY",IQR=None,MAD=None)
    if n<20 or len(set(a))<3:return dict(N=n,Status="INSUFFICIENT_OR_LOW_VARIATION",IQR=None,MAD=None)
    q1,mid,q3=map(float,np.percentile(a,[25,50,75]));iq=q3-q1;mad=float(np.median(np.abs(a-mid)))
    return dict(N=n,Status="ASSESSED",Median=mid,IQR=iq,MAD=mad,Lower=q1-1.5*iq,Upper=q3+1.5*iq,P99=float(np.percentile(a,99)))

def flagset(v,b,peer=False):
    if v is None:return {"MISSING_OR_INVALID_NUMERIC"} if not peer else set()
    if b["Status"]!="ASSESSED":return set()
    flags=set()
    if b["IQR"]>0 and not b["Lower"]<=v<=b["Upper"]:flags.add("IQR")
    if b["MAD"]>0 and abs(v-b["Median"])>.0 and abs(.67448975*(v-b["Median"])/b["MAD"])>3.5:flags.add("MODIFIED_Z")
    if v>b["P99"]:flags.add("UPPER_P99")
    return {"PEER_"+f for f in flags} if peer else flags

def anomaly_review(obs,monthly,D,check):
    temporal=[];groups=defaultdict(dict)
    for r in monthly:groups[(r["Department"],r["Measure"])][r["Index"]]=r
    for (d,f),items in groups.items():
        for i,r in sorted(items.items()):
            prev=[items.get(i-j) for j in range(1,7)];fs=[];status="WITHHELD"
            if r["Eligible"] and all(x and x["Eligible"] for x in prev):
                a=np.array([x["Value"] for x in prev],float);lo,md,hi=np.percentile(a,[25,50,75]);iq=hi-lo;mad=np.median(abs(a-md));v=r["Value"];status="ASSESSED"
                if iq>0 and not lo-1.5*iq<=v<=hi+1.5*iq:fs.append("TEMPORAL_IQR")
                if mad>0 and abs(.67448975*(v-md)/mad)>3.5:fs.append("TEMPORAL_MODIFIED_Z")
            temporal.append(dict(Department=d,Measure=f,Period=r["Period"],Status=status,Methods=fs,Certified=False))
    matches(check,"Temporal anomaly",temporal,D("temporal_exceptions"),list(temporal[0]),["Department","Measure","Period"])
    baselines=[];peers=[];risk=[];overlap=[]
    for d,measures in obs.items():
        for f,rows in measures.items():
            vals=[r[1] for r in rows if r[1] is not None];b=robust(vals,not rows[0][4]);baselines.append(dict(Department=d,Measure=f,**b))
            peer=defaultdict(list)
            check(d+" "+f+" anomaly source keys unique",len({r[0] for r in rows})==len(rows))
            for ident,v,g,rule,cont in rows:
                if g is not None and v is not None:peer[g].append(v)
            pbase={g:robust(a) for g,a in peer.items()}
            for g,a in peer.items():
                pb=pbase[g];peers.append(dict(Department=d,Measure=f,**pb,Flagged=sum(bool(flagset(v,pb,True)) for v in a)))
            outcomes=[]
            for ident,v,g,rule,cont in rows:
                fs=flagset(v,b)
                if rule:fs.add(rule)
                if g in pbase:fs|=flagset(v,pbase[g],True)
                outcomes.append(fs)
            counts=dict(Counter(f for fs in outcomes for f in fs));flagged=sum(bool(fs) for fs in outcomes);multi=sum(len(fs)>1 for fs in outcomes)
            risk.append(dict(Department=d,Measure=f,Population=len(rows),UniqueFlagged=flagged,FlagRate=flagged/len(rows),MethodCounts=counts,TemporalFlags=sum(bool(r["Methods"]) for r in temporal if r["Department"]==d and r["Measure"]==f),Certified=False))
            overlap.append(dict(Department=d,Measure=f,Methods=counts,MultipleMethods=multi))
    for label,rows in [("robust_baselines",baselines),("operational_risk_register",risk),("method_overlap",overlap)]:
        a=keyed(rows,["Department","Measure"]);b=keyed(D(label),["Department","Measure"])
        check(label+" population",a.keys()==b.keys())
        for k,r in a.items():check(label+" "+"/".join(k),close(r,b[k]))
    # Peers have deliberately no identifiers: compare multiset of profiles by tolerance.
    old=D("peer_profiles");check("Peer profile population",len(old)==len(peers)==186)
    pending=list(old)
    for i,r in enumerate(peers):
        idx=next((j for j,x in enumerate(pending) if close(r,x)),None)
        check("Anonymous peer profile "+str(i+1),idx is not None);pending.pop(idx)
    return risk,dict(TemporalRows=len(temporal),PeerProfiles=len(peers),Measures=len(risk),DeduplicatedMeasureLevelFlags=sum(r["UniqueFlagged"] for r in risk))

def driver_review(monthly,cohorts,E,check):
    lookup=defaultdict(dict)
    for r in monthly:lookup[(r["Department"],r["Measure"])][r["Index"]]=r
    avail={(r["Department"],r["Period"]):r.get("Eligible",0)/r["SourceRows"] for r in cohorts}
    old=E("correlations");lag_old=keyed(E("lagged_correlations"),["PairID","Lag"]);sens_old=keyed(E("sensitivity"),["PairID","Scenario"])
    check("Driver coverage and lag/sensitivity populations",len(old)==11 and len(lag_old)==77 and len(sens_old)==66 and E("common_grain")["TransactionJoins"]==0)
    def align(a,b,lag=0,threshold=None):
        rows=[]
        for i in sorted(lookup[a].keys() & {i-lag for i in lookup[b]}):
            x,y=lookup[a][i],lookup[b][i+lag]
            if not x["Eligible"] or not y["Eligible"]:continue
            if threshold is not None and ((a[1] in ("DelayDays","LateFlag","CycleDays") and avail.get((a[0],x["Period"]),0)<threshold) or (b[1] in ("DelayDays","LateFlag","CycleDays") and avail.get((b[0],y["Period"]),0)<threshold)):continue
            rows.append((i,float(x["Value"]),float(y["Value"])))
        return rows
    def calc(rows,mode="level"):
        if mode=="difference":rows=[(b[0],b[1]-a[1],b[2]-a[2]) for a,b in zip(rows,rows[1:]) if b[0]-a[0]==1]
        if not rows:return corrstat([],[])
        a=np.array(rows,float);x,y=a[:,1],a[:,2]
        if mode=="detrended" and len(rows)>=12:
            t=a[:,0];x=x-np.polyval(np.polyfit(t,x,1),t);y=y-np.polyval(np.polyfit(t,y,1),t)
            if x.std()<1e-10 or y.std()<1e-10:return dict(N=len(rows),Pearson=None,Spearman=None)
        return corrstat(x,y)
    findings=[]
    for r in old:
        pid=r["PairID"];a=(r["FirstDepartment"],r["FirstMeasure"]);b=(r["SecondDepartment"],r["SecondMeasure"])
        rows=align(a,b);result=calc(rows);check(pid+" independent Pearson and Spearman",subset(result,r,result.keys()) and r["Causal"] is False)
        for lag in range(-3,4):
            res=calc(align(a,b,lag));check(pid+" lag "+str(lag),subset(res,lag_old[(pid,lag)],res.keys()))
        scenarios={"difference":calc(rows,"difference"),"detrended":calc(rows,"detrended"),"exclude_latest_3":calc(rows[:-3])}
        for t in (.8,.9,.95):scenarios["availability_"+str(t)]=calc(align(a,b,threshold=t))
        for name,res in scenarios.items():check(pid+" sensitivity "+name,subset(res,sens_old[(pid,name)],res.keys()))
        findings.append(dict(PairID=pid,**result,Causal=False))
    keys=[(d,"ActivityCount") for d in DEPARTMENTS if d!="payroll"]
    common=sorted(set.intersection(*[{i for i,r in lookup[k].items() if r["Eligible"]} for k in keys]))
    X=np.array([[lookup[k][i]["Value"] for k in keys] for i in common],float)
    old_vif=keyed(E("multicollinearity"),["Department","Measure"])
    for j,k in enumerate(keys):
        y=X[:,j];others=np.delete(X,j,axis=1);design=np.column_stack([np.ones(len(y)),others]);res=y-design@np.linalg.lstsq(design,y,rcond=None)[0]
        ratio=float(np.dot(res,res)/np.dot(y-y.mean(),y-y.mean()));vif=1/ratio if ratio>1e-12 else None
        check(k[0]+" independent VIF",close(vif,old_vif[k]["VIF"]) and len(y)==old_vif[k]["N"])
    return findings

def metrics(dep,y,v,prob=None):
    from sklearn import metrics as sk
    y=np.asarray(y);v=np.asarray(v)
    if dep=="prc":
        cm=sk.confusion_matrix(y,v,labels=[0,1]).tolist();score=np.asarray(prob)
        return dict(Accuracy=sk.accuracy_score(y,v),BalancedAccuracy=sk.balanced_accuracy_score(y,v),Precision=sk.precision_score(y,v,zero_division=0),Recall=sk.recall_score(y,v),MacroF1=sk.f1_score(y,v,average="macro",zero_division=0),ROC_AUC=sk.roc_auc_score(y,score),AveragePrecision=sk.average_precision_score(y,score),Brier=float(np.mean((score-y)**2)),Confusion=cm)
    return dict(MAE=float(np.mean(abs(v-y))),RMSE=float(np.sqrt(np.mean((v-y)**2))),MedianAE=float(np.median(abs(v-y))),R2=float(sk.r2_score(y,v)),Bias=float(np.mean(v-y)))

def prediction_review(frames,G,H,I,J,read_csv,check):
    results={};rep=[];selected=G("selected_models");comparison=G("model_comparison")
    old_i=keyed(I("prediction_reproduction"),["Department","Partition"]);old_j=keyed(J("prediction_reconciliation"),["Department","Partition"])
    check("Development selection unchanged",{r["Department"]:r["Model"] for r in selected}==MODELS)
    for dep in DEPS:
        train=frames[dep,"train"].target.to_numpy()
        for part,reader in [("validation","G"),("test","H")]:
            f=frames[dep,part];p,path=read_csv(reader,dep+"_"+part+"_predictions.csv");tag=dep+" "+part
            y=f.target.to_numpy();v=p.prediction.to_numpy();prob=p.probability.to_numpy() if dep=="prc" else None
            check(tag+" frozen prediction identity",list(f.row_id)==list(p.row_id) and np.array_equal(y,p.target))
            if dep=="prc":
                prior=float(np.mean(train));bp=np.full(len(y),int(prior>.5));bprob=np.full(len(y),prior)
                check(tag+" original threshold",np.array_equal(v,(prob>.5).astype(int)))
            else:
                bp=np.full(len(y),np.median(train));bprob=None
                check(tag+" original constant reference",np.array_equal(bp,v) and (v==17).all())
            if part=="test":
                check(tag+" baseline and dates",np.array_equal(bp,p.baseline_prediction) and list(p.prediction_date)==list(f.prediction_date) and (dep=="mfg" or np.allclose(bprob,p.baseline_probability,atol=1e-12,rtol=1e-12)))
            a=metrics(dep,y,v,prob);b=metrics(dep,y,bp,bprob)
            a0=next(r for r in selected if r["Department"]==dep) if part=="validation" else H(dep+"_test_selected")["Metrics"]
            b0=next(r for r in comparison if r["Department"]==dep and r["Model"]=="baseline" and r["FeatureSet"]=="full") if part=="validation" else H(dep+"_test_baseline")["Metrics"]
            ri=old_i[dep,part];rj=old_j[dep,part]
            check(tag+" selection and performance mathematical reconciliation",subset(a,a0,LEGACY[dep]) and subset(b,b0,LEGACY[dep]))
            check(tag+" 56I and 56J metric provenance",ri["Rows"]==rj["Rows"]==len(y) and ri["PredictionsUnchanged"] is True and subset(a,ri["Metrics"],LEGACY[dep]) and subset(a,rj["SelectedMetrics"],LEGACY[dep]) and subset(b,rj["BaselineMetrics"],LEGACY[dep]) and rj["PredictionExport_SHA256"]==sha(path))
            results[dep,part]=dict(y=y,v=v,prob=prob,bp=bp,bprob=bprob)
            rep.append(dict(Department=dep,Partition=part,Rows=len(y),Selected=a,Baseline=b))
    return results,rep

def dataset_review(targets,F,read_csv,check):
    frames={};reports=[];old=keyed(F("partitions"),["Department","Partition"]);censor=F("outcome_censoring")
    for dep in DEPS:
        rows=targets[dep];hist=defaultdict(list)
        for st,fn,y,g,ident in rows:
            if g is not None:hist[g].append((fn,y))
        h={}
        for g,a in hist.items():
            a.sort();h[g]=([x[0] for x in a],np.r_[0,np.cumsum([x[1] for x in a])])
        expected=defaultdict(Counter);purge=Counter()
        def sig(row_id,st,fn,y,count,avg):
            return (row_id,str(st),str(fn),int(y),int(count),None if avg is None else round(float(avg),9))
        for st,fn,y,g,ident in rows:
            part="train" if st<day("2025-10-01") else "validation" if st<day("2026-05-01") else "test"
            boundary=day("2025-10-01") if part=="train" else day("2026-05-01") if part=="validation" else day("2026-12-14")
            if fn>=boundary:purge[part]+=1;continue
            if g in h:
                dates,prefix=h[g];n=bisect_left(dates,st);avg=prefix[n]/n if n else None
            else:n=0;avg=None
            anonymous=hashlib.sha256(("56F|"+ident).encode()).hexdigest()
            expected[part][sig(anonymous,st,fn,y,n,avg)]+=1
        check(dep+" source eligible/purged population",len(rows)==censor[dep]["eligible"] and all(purge[p]==censor[dep]["purged"][p] for p in ("train","validation")))
        allids=set()
        for i,part in enumerate(PARTS):
            df,path=read_csv("F",dep+"_"+part+".csv");tag=dep+" "+part
            check(tag+" exact schema and population",list(df.columns)==META+FEATURES and len(df)==COUNTS[dep][i]==old[dep,part]["Rows"])
            check(tag+" anonymous disjoint IDs",df.row_id.is_unique and df.row_id.str.fullmatch("[0-9a-f]{64}").all() and not allids.intersection(df.row_id));allids.update(df.row_id)
            a=pd.to_datetime(df.prediction_date,format="%Y-%m-%d",errors="raise");b=pd.to_datetime(df.outcome_date,format="%Y-%m-%d",errors="raise")
            lo={"train":"2024-01-01","validation":"2025-10-01","test":"2026-05-01"}[part];hi={"train":"2025-10-01","validation":"2026-05-01","test":"2026-12-14"}[part]
            check(tag+" chronological partition and label purging",df.partition.eq(part).all() and ((a>=lo)&(a<=b)&(b<hi)).all())
            check(tag+" calendar feature recalculation",(df.calendar_month.eq(a.dt.month)&df.weekday.eq(a.dt.weekday)&df.elapsed_days.eq((a-pd.Timestamp("2024-01-01")).dt.days)).all())
            check(tag+" history domain and missingness",(df.entity_prior_completed.ge(0)&df.entity_prior_completed.mod(1).eq(0)&df.entity_history_missing.eq(df.entity_prior_completed.eq(0).astype(int))&df.entity_prior_mean_target.isna().eq(df.entity_prior_completed.eq(0))).all())
            actual=Counter(sig(r.row_id,r.prediction_date,r.outcome_date,r.target,r.entity_prior_completed,None if pd.isna(r.entity_prior_mean_target) else r.entity_prior_mean_target) for r in df.itertuples())
            check(tag+" source-derived target and strict-earlier-history multiset",actual==expected[part],len(actual))
            check(tag+" archived date span",str(a.min().date())==old[dep,part]["First"] and str(a.max().date())==old[dep,part]["Last"])
            frames[dep,part]=df;reports.append(dict(Department=dep,Partition=part,Rows=len(df),SourceDerivedRows=sum(expected[part].values()),SourceIDHashReconciled=True,HistoryReconciled=True,HistoricalAvailabilityVerified=False))
        for name in FEATURES:
            r=next(x for x in F("missingness") if x["Department"]==dep and x["Feature"]==name)
            check(dep+" "+name+" missingness",r["Missing"]==sum(int(frames[dep,p][name].isna().sum()) for p in PARTS) and r["TrainingMissing"]==int(frames[dep,"train"][name].isna().sum()))
    return frames,reports

def explanation_review(frames,pred,I,read_csv,check):
    from scipy.special import expit
    import itertools
    c=I("prc_coefficient_register");rows=c["Coefficients"];check("Six coefficient rows", [r["Feature"] for r in rows]==FEATURES)
    b=np.array([r["StandardizedCoefficient"] for r in rows]);mean=np.array([r["TrainingMean"] for r in rows]);scale=np.array([r["TrainingScale"] for r in rows]);med=np.array([r["TrainingImputationMedian"] for r in rows]);inter=c["InterceptStandardized"]
    train=frames["prc","train"][FEATURES].to_numpy(float);check("Independent archived imputer medians",np.allclose(med,np.nanmedian(train,axis=0),rtol=1e-9,atol=1e-9))
    x=np.where(np.isnan(train),med,train);check("Independent archived training scaler",np.allclose(mean,x.mean(axis=0),rtol=1e-9,atol=1e-9) and np.allclose(scale,x.std(axis=0),rtol=1e-9,atol=1e-9))
    check("Raw imputed intercept conversion",close(c["RawImputedIntercept"],inter-np.dot(b,mean/scale)))
    for j,r in enumerate(rows):
        check("Coefficient and odds ratio "+r["Feature"],close(r["RawUnitCoefficient"],b[j]/scale[j]) and close(r["OddsRatioPerRawUnit"],math.exp(b[j]/scale[j])) and close(r["OddsRatioPerScalerUnit"],math.exp(b[j])))
    file,_=read_csv("I","prc_probability_attributions.csv")
    check("18,614 archived attribution rows",len(file)==18614 and not file.duplicated(["Partition","Reference","AnonymousRowID"]).any())
    old=keyed(I("prc_global_attributions"),["Partition","Reference","Feature"]);refs=keyed(I("prc_attribution_reconciliation"),["Partition","Reference"])
    validated=[]
    for part in ("validation","test"):
        f=frames["prc",part];X=f[FEATURES].to_numpy(float);X=np.where(np.isnan(X),med,X);Z=(X-mean)/scale
        for ref,base in [("training_mean",np.zeros(6)),("training_median",(np.median(x,axis=0)-mean)/scale)]:
            tag=part+" "+ref;rr=file[(file.Partition==part)&(file.Reference==ref)].set_index("AnonymousRowID").reindex(f.row_id)
            check(tag+" archived row reconciliation",len(rr)==len(f) and rr.PredictedProbability.notna().all() and refs[part,ref]["Coalitions"]==64)
            ref_logit=inter+float(base@b);ref_prob=float(expit(ref_logit));delta=(Z-base)*b
            logit=ref_logit+delta.sum(axis=1)
            # Mathematical reconciliation of already archived scores and point-reference explanations;
            # no deployed model is loaded or used to score additional records.
            check(tag+" archived logit and probability identities",np.allclose(rr.ReferenceLogit,ref_logit,atol=1e-11) and np.allclose(rr.ReferenceProbability,ref_prob,atol=1e-11) and np.allclose(rr.PredictedLogit,logit,atol=1e-10,rtol=1e-10) and np.allclose(rr.PredictedProbability,pred["prc",part]["prob"],atol=1e-11,rtol=1e-11))
            # Independently average marginal changes over every subset of the other features.
            ph=np.zeros_like(delta)
            for k in range(6):
                others=[j for j in range(6) if j!=k]
                for size in range(6):
                    weight=1/(6*math.comb(5,size))
                    for subset_ in itertools.combinations(others,size):
                        base_z=ref_logit+(delta[:,subset_].sum(axis=1) if size else 0)
                        ph[:,k]+=weight*(expit(base_z+delta[:,k])-expit(base_z))
            stored=rr[["probability_"+f for f in FEATURES]].to_numpy(float);stored_l=rr[["logit_"+f for f in FEATURES]].to_numpy(float)
            check(tag+" independent 64 coalition attribution reconciliation",np.allclose(ph,stored,atol=2e-12,rtol=1e-10) and np.allclose(delta,stored_l,atol=2e-12,rtol=1e-10))
            check(tag+" explanation additivity",np.allclose(ref_prob+ph.sum(axis=1),rr.PredictedProbability,atol=2e-12,rtol=1e-10))
            for k,name in enumerate(FEATURES):
                r=old[part,ref,name];v=ph[:,k]
                check(tag+" global mean absolute attribution "+name,close(r["MeanAbsProbabilityContribution"],np.abs(v).mean()) and close(r["MeanProbabilityContribution"],v.mean()) and r["N"]==len(v))
            validated.append(dict(Partition=part,Reference=ref,Rows=len(f),Coalitions=64,MaxAttributionDifference=float(np.max(np.abs(ph-stored)))))
    # Aggregate frozen permutation trials, not new model runs.
    trials,_=read_csv("I","validation_permutation_trials.csv");sums,_=read_csv("I","validation_permutation_summary.csv")
    check("320 validation-only permutation trials",len(trials)==320 and len(trials.groupby(["Department","Group"]))==16 and trials.groupby(["Department","Group"]).size().eq(20).all())
    for r in sums.itertuples():
        v=trials[(trials.Department==r.Department)&(trials.Group==r.Group)][r.Metric].dropna().to_numpy(float)
        check("Permutation summary "+r.Department+" "+r.Group+" "+r.Metric,len(v)==r.Repeats and close(float(np.mean(v)),r.Mean) and close(float(np.std(v,ddof=1)),r.SD) and close(float(np.quantile(v,.05)),r.P05) and close(float(np.median(v)),r.Median) and close(float(np.quantile(v,.95)),r.P95) and close(float(np.min(v)),r.Minimum) and close(float(np.max(v)),r.Maximum))
    cm=I("mfg_constant_model_explanation")
    for part in ("validation","test"):
        check(part+" manufacturing constant attribution",cm[part]["ConstantPrediction"]==17 and cm[part]["FeatureDependent"] is False and cm[part]["AllFeatureContributionsDays"]==0 and (pred["mfg",part]["v"]==17).all())
    return validated

def procurement_review(pred,J,check):
    from sklearn.metrics import confusion_matrix
    old=J("prc_decision_accounting");grid=keyed(J("prc_cost_sensitivity"),["Partition","MissedLateErrorWeight","ReviewPerAlertWeight"])
    cross=keyed(J("prc_break_even"),["Partition","Comparison","ReviewPerAlertWeight"]);capacity=keyed(J("prc_review_capacity"),["Partition","Policy","HypotheticalCapacityShare"])
    check("Complete procurement scenario populations",len(grid)==56 and len(cross)==16 and len(capacity)==36)
    results={}
    for part in ("validation","test"):
        r=pred["prc",part];y=r["y"];n=len(y);policies={"FrozenSelected":r["v"],"TrainingPrior":r["bp"],"NoAlertReference":np.zeros(n,int)}
        counts={}
        for k,v in policies.items():
            tn,fp,fn,tp=map(int,confusion_matrix(y,v,labels=[0,1]).ravel());counts[k]={"TN":tn,"FP":fp,"FN":fn,"TP":tp,"Alerts":fp+tp}
            check(part+" "+k+" decision reconciliation",subset(counts[k],old[part][k],counts[k].keys()) and old[part][k]["N"]==n)
            for cap in CAP:
                a=capacity[part,k,cap];slots=math.floor(n*cap+1e-10);alerts=fp+tp
                check(part+" "+k+" capacity "+str(cap),a["HypotheticalReviewSlots"]==slots and a["RequiredAlerts"]==alerts and a["ExcessAlerts"]==max(alerts-slots,0) and a["CapacitySufficient"]==(alerts<=slots) and a["OperationalApproval"] is False)
        for w in RATIOS:
            for c in REVIEW:
                q=grid[part,w,c];vals={}
                for k,v in policies.items():vals[k]=float(np.sum(np.where((v==1)&(y==0),1,0)+np.where((v==0)&(y==1),w,0)+c*v))
                check(part+" cost "+str(w)+"/"+str(c),close(q["FrozenSelectedLoss"],vals["FrozenSelected"]) and close(q["TrainingPriorLoss"],vals["TrainingPrior"]) and close(q["NoAlertReferenceLoss"],vals["NoAlertReference"]) and close(q["SelectedMinusTrainingPrior"],vals["FrozenSelected"]-vals["TrainingPrior"]) and close(q["SelectedMinusNoAlert"],vals["FrozenSelected"]-vals["NoAlertReference"]) and q["Currency"] is None and q["Hypothetical"] is True and q["OperationalApproval"] is False)
        for k in ("TrainingPrior","NoAlertReference"):
            a=counts["FrozenSelected"];b=counts[k];df=a["FP"]-b["FP"];dn=a["FN"]-b["FN"];da=a["Alerts"]-b["Alerts"]
            for c in REVIEW:
                q=cross[part,k,c];v=-(df+c*da)/dn if dn else None
                check(part+" "+k+" break-even "+str(c),[q["DeltaFP"],q["DeltaFN"],q["DeltaAlerts"]]==[df,dn,da] and close(q["CrossoverMissWeight"],v))
        results[part]=counts
    return results

def manufacturing_review(pred,J,check):
    grid=keyed(J("mfg_asymmetric_loss"),["Partition","UnderpredictionDayWeight"]);tols=keyed(J("mfg_tolerance_coverage"),["Partition","Policy","IllustrativeToleranceDays"]);old=J("mfg_directional_error")
    check("Complete manufacturing scenario populations",len(grid)==14 and len(tols)==24)
    results={}
    for part in ("validation","test"):
        r=pred["mfg",part];y=r["y"]
        for k,v in [("Selected",r["v"]),("Baseline",r["bp"])]:
            err=v-y;under=np.maximum(-err,0);over=np.maximum(err,0)
            a=dict(N=len(y),UnderCount=int((err<0).sum()),OverCount=int((err>0).sum()),ExactCount=int((err==0).sum()),TotalUnderDays=float(under.sum()),TotalOverDays=float(over.sum()),MAE=float(abs(err).mean()),Bias=float(err.mean()))
            check(part+" "+k+" directional errors",subset(a,old[part][k],a.keys()))
            for t in TOL:
                q=tols[part,"FrozenSelected" if k=="Selected" else "TrainingMedian",t]
                check(part+" "+k+" tolerance "+str(t),[q["WithinTolerance"],q["OutsideUnder"],q["OutsideOver"]]==[int((abs(err)<=t).sum()),int((err<-t).sum()),int((err>t).sum())] and close(q["WithinRate"],float((abs(err)<=t).mean())))
        for w in RATIOS:
            q=grid[part,w];err=r["v"]-y;base=r["bp"]-y
            a=float(np.sum(np.where(err<0,-err*w,err)));b=float(np.sum(np.where(base<0,-base*w,base)))
            check(part+" manufacturing asymmetry "+str(w),close(a,q["SelectedPenalty"]) and close(b,q["BaselinePenalty"]) and close(q["SelectedMinusBaseline"],a-b) and q["Currency"] is None and q["Hypothetical"] is True and q["OperationalApproval"] is False)
        results[part]=old[part]["Selected"]
    return results

def monthly_decision_review(frames,pred,J,check):
    old=keyed(J("monthly_operational_diagnostics"),["Department","Partition","Policy","PredictionMonth"]);expected=set()
    from sklearn.metrics import confusion_matrix
    for dep in DEPS:
        for part in ("validation","test"):
            f=frames[dep,part];r=pred[dep,part];months=f.prediction_date.str[:7]
            policies={"FrozenSelected":r["v"],"TrainingPrior" if dep=="prc" else "TrainingMedian":r["bp"]}
            if dep=="prc":policies["NoAlertReference"]=np.zeros(len(f),int)
            for k,v in policies.items():
                for m in sorted(months.unique()):
                    mask=months.eq(m).to_numpy();n=int(mask.sum());key=(dep,part,k,m);expected.add(key);q=old[key]
                    check("Monthly decision "+"/".join(key),q["N"]==n and q["CompletedOutcomeSelection"] is True and q["IncompleteCalendarMonth"]==(m==CUTOFF[:7]) and (q["Status"]=="ASSESSED")==(n>=30))
                    if n>=30:
                        y=r["y"][mask];p=v[mask]
                        if dep=="prc":check("Monthly confusion "+"/".join(key),list(confusion_matrix(y,p,labels=[0,1]).ravel())==[q[k] for k in ("TN","FP","FN","TP")])
                        else:check("Monthly duration "+"/".join(key),close(np.abs(p-y).mean(),q["MAE"]) and close((p-y).mean(),q["Bias"]))
    check("All monthly decision rows covered",expected==set(old))

def self_test():
    assert len(PINS)==19 and sum(x[3] for x in PINS)==655 and sum(x[4] for x in PINS)==17287
    assert len(PINS)+sum(x[3] for x in PINS)==674
    s=summary_stats([0,1,2,3,4]);assert s["N"]==5 and s["Mean"]==2 and s["IQR"]==2
    assert close(corrstat(list(range(30)),list(range(30)))["Pearson"],1)
    assert corrstat([1]*30,list(range(30)))["Pearson"] is None
    assert flagset(98,robust(list(range(100))))==set()
    assert "MODIFIED_Z" in flagset(1000,robust(list(range(100))))
    assert "MODIFIED_Z" not in flagset(100,robust([0]*90+list(range(10))))
    assert not safe_name("../test.json")
    rows=period_aggregate("fin",[(day("2024-01-06"),{"ActivityCount":1,"ReceiptAmount":5.})])
    assert not rows[0]["Complete"] and all(not r["Eligible"] for r in rows if r["Measure"]=="ReceiptAmount")
    print("56K mathematical and governance self-tests passed (no model fitting or scoring).")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=pathlib.Path,default=ROOT)
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--authorize-retrospective-validation",action="store_true",help="Authorize independent retrospective technical review only")
    args=ap.parse_args()
    if args.self_test:self_test();return 0
    if not args.authorize_retrospective_validation:ap.error("Explicit --authorize-retrospective-validation is required; no files created.")
    dbdir=args.root.resolve()/"04_SQL"/"Database";back=dbdir/"Backups";db=dbdir/"enterprise_business_health.db"
    out=back/"Enterprise_Advanced_Analytics_Independent_Validation_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    controls=[];names=set();manifest={};pins={};summaries=[];historical_controls=0;report_count=0;completed=[];active=0;ready=False;error=None;before=None;conn=None;verified={}
    def stage(n,title):
        nonlocal active
        if active:completed.append(active)
        active=n;print(f"\nPHASE {n}: {title}",flush=True)
    def check(name,condition,detail=None):
        if name in names:raise RuntimeError("Duplicate control "+name)
        names.add(name);passed=bool(condition);row=dict(Control=name,Passed=passed)
        if detail is not None:row["Detail"]=detail
        controls.append(row);print(("PASS " if passed else "FAIL ")+name,flush=True)
        if not passed:raise ValueError(name)
    def write(name,obj):
        p=out/name;p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8");manifest[name]=sha(p)
    def export(name,rows):
        p=out/name;pd.DataFrame(rows).to_csv(p,index=False);manifest[name]=sha(p);check("Export row count "+name,len(pd.read_csv(p))==len(rows))
    def auth(p,h):
        k=str(p.relative_to(back));check("Safe evidence path "+k,p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(back.resolve()))
        check("SHA256 "+k,sha(p)==h);pins[p]=h
    def use(path):
        if path not in pins or sha(path)!=pins[path]:raise ValueError("Unauthenticated or changed input: "+str(path))
        return path
    def mark(label,data):
        verified[label]=data;write(label+".json",data)
    try:
        stage(1,"Authenticate 19 historical summaries")
        for folder,run,h,n,ct,flag,gate in PINS:
            p=back/folder/run/"summary.json";auth(p,h);s=load(p)
            check(folder+" prior acceptance",s.get(flag) is True and s.get(gate) is True and s.get("Controls_Passed")==ct and s.get("Controls_Assessed",ct)==ct and s.get("Controls_Failed")==0 and s.get("Production_SHA256")==BASE and s.get("Business_KPIs_Certified")==0 and s.get("Public_Release_Approved") is False and s.get("Execution_Error") is None)
            check(folder+" manifest count",len(s["Report_SHA256"])==n);summaries.append(s)
        check("19 historical summary records",len(summaries)==19)
        stage(2,"Authenticate 655 supporting reports and evidence continuity")
        for (folder,run,*_),s in zip(PINS,summaries):
            for name,h in s["Report_SHA256"].items():
                check(folder+" safe manifest "+name,safe_name(name) and re.fullmatch("[0-9A-F]{64}",h) is not None)
                auth(back/folder/run/name,h);report_count+=1
        check("674 historical evidence files",len(pins)==674 and report_count==655)
        dirs={k:back/p[0]/p[1] for k,p in zip("ABCDEFGHIJ",PINS[9:])}
        def rd(k,n):return load(use(dirs[k]/(n+".json")))
        def make_reader(k):return lambda n:rd(k,n)
        A,B,C,D,E,F,G,H,I,J=[make_reader(k) for k in "ABCDEFGHIJ"]
        def read_csv(k,n):
            p=use(dirs[k]/n);return pd.read_csv(p,dtype={"row_id":str,"prediction_date":str,"outcome_date":str,"AnonymousRowID":str}),p
        # Historical register in 56J must correspond to all predecessors, not itself.
        legacy=J("historical_authentication")["Files"];byname={str(pathlib.PureWindowsPath(x["Path"])).lower():x["SHA256"] for x in legacy}
        def suffix(p):return "\\".join(p.relative_to(back).parts).lower()
        expected={suffix(p):h for p,h in pins.items() if p.parent!=dirs["J"]}
        check("56J preceding 617-file manifest continuity",len(byname)==617 and len(expected)==617 and { "\\".join(pathlib.PureWindowsPath(k).parts[-3:]).lower():v for k,v in byname.items()}==expected)
        write("historical_authentication.json",dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()],HistoricalSummaryCount=19,HistoricalReportCount=report_count))
        stage(3,"Reconcile 17,287 historical technical controls")
        hist=[]
        for folder,run,_,_,ct,*_ in PINS:
            r=load(use(back/folder/run/"controls.json"))
            check(folder+" complete historical register",len(r)==ct and len({x["Control"] for x in r})==ct and all(x.get("Passed",x.get("Status")=="PASS") is True for x in r))
            historical_controls+=ct;hist.append(dict(Folder=folder,Run=run,Controls=ct,Failed=0))
        check("17287 historical controls",historical_controls==17287)
        check("56J historical control register continuity",J("historical_control_register")["Total"]==15129 and J("historical_control_register")["Runs"]==hist[:-1])
        write("historical_control_register.json",dict(Total=historical_controls,Runs=hist))
        stage(4,"Production fingerprint and immutable read-only safeguards")
        before=sha(db);check("Production SHA256",before==BASE);check("No entry sidecars",not sidecars(db))
        conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
        conn.execute("PRAGMA query_only=ON");check("Query-only mode",conn.execute("PRAGMA query_only").fetchone()[0]==1);conn.execute("BEGIN")
        stage(5,"SQLite integrity, foreign keys and schema baseline")
        check("SQLite integrity",conn.execute("PRAGMA integrity_check").fetchall()==[("ok",)])
        check("Foreign key integrity",not conn.execute("PRAGMA foreign_key_check").fetchall())
        schema=conn.execute("SELECT type,name FROM sqlite_master").fetchall();tables=[n for t,n in schema if t=="table" and not n.startswith("sqlite_")];business=[n for n in tables if not n.startswith("audit_")]
        actual=dict(Tables=len(tables),BusinessTables=len(business),Views=sum(t=="view" for t,n in schema),Indexes=sum(t=="index" for t,n in schema),BusinessRecords=sum(conn.execute("SELECT COUNT(*) FROM "+quote(n)).fetchone()[0] for n in business),BusinessColumns=sum(len(conn.execute("PRAGMA table_info("+quote(n)+")").fetchall()) for n in business))
        expected_baseline=dict(Tables=85,BusinessTables=82,Views=242,Indexes=82,BusinessRecords=2270230,BusinessColumns=922)
        for k,v in expected_baseline.items():check("Production "+k,actual[k]==v,actual[k])
        write("baseline_reconciliation.json",dict(Observed=actual,Expected=expected_baseline,Integrity="ok",ForeignKeyViolations=0))
        stage(6,"Analytical environment and independent self-tests")
        e=G("python_environment");e["Python"]=e["Python"].split()[0];observed=environment()
        for k,v in e.items():check("Environment "+k,observed[k]==v,observed[k])
        self_test();check("Independent self-tests",True)
        write("python_environment.json",dict(Expected=e,Observed=observed,Executable=sys.executable,ExactVersionsRequired=True))
        stage(7,"56A independent eight-department source feasibility")
        feas={d:A(d+"_feasibility") for d in DEPARTMENTS}
        check("Eight feasibility profiles",len(A("departmental_feasibility"))==8 and {x["Department"]:x for x in A("departmental_feasibility")}==feas)
        raw,profiles=source_extract(conn,feas,check);conn.close();conn=None
        for d,r in feas.items():
            check(d+" candidate-only governance",r["Feature_AsOf_Verified"] is False and r["Model_Training_Authorized"] is False)
            dc=SOURCES[d][2]
            if dc:
                dates=[day(v) for v in raw[d][dc]];valid=[x for x in dates if x]
                check(d+" baseline temporal scope",str(min(valid))==r["First_Date"] and str(max(valid))==r["Last_Date"] and len(dates)-len(valid)==r["Invalid_Or_Missing_Date"] and dict(Counter(x.strftime("%Y-%m") for x in valid))==r["Monthly_Counts"])
        mark("feasibility_validation",profiles)
        stage(8,"56B source-derived distributions, missingness and target accounting")
        scalar,obs,dated,profile,targets,featurepairs,cohorts=source_measures(raw,check)
        del raw
        dist=[]
        for d in DEPARTMENTS:
            old=B(d+"_eda");r=profile[d]
            for k in ("Counts","Missing","Invalid_Numeric","Monthly_Counts","Target_Accounting"):check(d+" independent "+k,r[k]==old[k])
            for f,v in scalar[d].items():dist.append(dict(Department=d,Measure=f,**summary_stats(v)))
        matches(check,"Statistical profile",dist,B("distributions"),list(dist[0]),["Department","Measure"])
        for r in B("feature_correlations"):
            d,p=r["Department"],r["Pair"];x,y=zip(*featurepairs[(d,p)]);a=corrstat(x,y,30);check(d+" "+p+" correlation",subset(a,r,a.keys()) and r["Causal"] is False and r["Feature_AsOf_Verified"] is False)
        for d in DEPS:
            a=B("prediction_target_analysis")[d]["Accounting"];check(d+" cutoff target population",len(targets[d])==a["Historical_eligible"] and profile[d]["Target_Accounting"]==a)
        mark("statistical_validation",dict(Departments=8,Distributions=dist,FeatureCorrelations=4))
        export("statistical_validation.csv",dist)
        stage(9,"56C independent monthly and quarterly aggregation")
        monthly=[];quarterly=[]
        for d in DEPARTMENTS:
            monthly.extend(period_aggregate(d,dated[d]));quarterly.extend(period_aggregate(d,dated[d],True))
        for label,rr in [("monthly_trends",monthly),("quarterly_trends",quarterly)]:
            matches(check,label,rr,C(label),list(rr[0]),["Department","Measure","Period"])
        check("Monthly/quarterly coverage and undated payroll",len(monthly)==612 and len(quarterly)==204 and not any(r["Department"]=="payroll" for r in monthly+quarterly))
        check("Cutoff incomplete month and quarter",all(not r["Eligible"] for r in monthly if r["Period"]=="2026-12") and all(not r["Eligible"] for r in quarterly if r["Period"]=="2026-Q4"))
        mark("temporal_aggregation_validation",dict(MonthlyRows=len(monthly),QuarterlyRows=len(quarterly),Cutoff=CUTOFF,PayrollTemporalWithheld=True))
        stage(10,"56C period comparisons, rolling averages, trend and exploratory seasonality")
        mark("temporal_comparative_validation",temporal_review(monthly,quarterly,C,check))
        stage(11,"56D IQR, MAD, contextual and deduplicated anomaly validation")
        risk,ar=anomaly_review(obs,monthly,D,check);mark("anomaly_validation",dict(Summary=ar,Register=risk));export("anomaly_validation.csv",risk)
        stage(12,"56D outcome censoring and temporal anomaly controls")
        oldc=keyed(D("outcome_censoring"),["Department","Period"])
        newc=keyed(cohorts,["Department","Period"]);check("Outcome cohort row grain",oldc.keys()==newc.keys() and len(oldc)==72)
        for key,r in newc.items():check("Outcome censoring "+"/".join(key),close(r,oldc[key]) and r.get("Eligible",0)+r.get("UnavailableOutcome",0)==r["SourceRows"])
        check("Censoring report 56E continuity",keyed(E("outcome_availability"),["Department","Period"])==oldc)
        mark("censoring_validation",dict(Cohorts=len(cohorts),TemporalAnomalyRows=ar["TemporalRows"],Cutoff=CUTOFF,CompletedOnly=True,SelectionBiasPersists=True))
        stage(13,"56E common grain, correlations, lags, sensitivities and VIF")
        rel=driver_review(monthly,cohorts,E,check);mark("driver_validation",dict(Pairs=rel,LaggedComparisons=77,SensitivityComparisons=66,VIF=7,TransactionJoins=0,Causal=False))
        export("driver_validation.csv",rel)
        stage(14,"56F target accounting, purging and source history reconciliation")
        frames,recs=dataset_review(targets,F,read_csv,check);mark("predictive_dataset_validation",recs);export("predictive_dataset_validation.csv",recs)
        stage(15,"56F prediction-time eligibility and feature diagnostics")
        la=F("leakage_audit");hp=F("history_policy");cp=F("censoring_policy")
        check("Feature allowlist and excluded outcomes",la["FeatureAllowlist"]==FEATURES and set(la["MetadataExcluded"])==set(META) and la["AsOfVerified"] is False)
        check("Strict earlier completion and no same-day inclusion",hp["StrictEarlierCompletion"] is True and hp["SameDayExcluded"] is True and hp["HistoricalAvailabilityVerified"] is False and hp["PriorOutcomeRevisionsUnknown"] is True and hp["EntityIDsExported"] is False)
        check("Completed cohort censoring",cp["CompletedOnly"] is True and cp["SelectionBias"] is True and cp["UnobservedOutcomesNotZero"] is True)
        fd=F("feature_dictionary");check("Twelve unapproved candidate features",len(fd)==12 and {(r["Department"],r["Feature"]) for r in fd}=={(d,f) for d in DEPS for f in FEATURES} and all(r["Approved"] is False and r["AsOfVerified"] is False for r in fd))
        for r in F("feature_redundancy"):
            df=frames[r["Department"],"train"][[r["First"],r["Second"]]].dropna()
            a=corrstat(df.iloc[:,0],df.iloc[:,1],2)
            check("Feature redundancy "+r["Department"]+" "+r["First"]+" "+r["Second"],close(a["Spearman"],r["Spearman"]))
        for r in F("distribution_shift"):
            a=frames[r["Department"],"train"][r["Feature"]].dropna().to_numpy(float);b=frames[r["Department"],r["Partition"]][r["Feature"]].dropna().to_numpy(float)
            shift=float((b.mean()-a.mean())/a.std()) if len(a) and len(b) and a.std()>0 else None
            check("Feature shift "+r["Department"]+" "+r["Partition"]+" "+r["Feature"],len(a)==r["TrainN"] and len(b)==r["ComparisonN"] and close(a.mean(),r["TrainMean"]) and close(b.mean(),r["ComparisonMean"]) and close(shift,r["StandardizedMeanShift"]))
        mark("leakage_and_feature_governance",dict(FeatureDictionary=fd,HistoryPolicy=hp,CensoringPolicy=cp,HistoricalAvailabilityVerified=False,MetadataExcluded=True,NoNewFeatureSelection=True))
        stage(16,"56G frozen development evidence and model governance")
        reg_h=H("frozen_model_register");reg_i=I("frozen_model_register");reg_j=J("frozen_model_register")
        check("Frozen model register consistency",reg_h==reg_i==reg_j["Models"] and {r["Department"]:r["Model"] for r in reg_h}==MODELS and reg_j["ArtifactsDeserialized"] is False)
        for r in reg_h:
            p=use(dirs["G"]/r["Artifact"]);check(r["Department"]+" frozen artifact and feature order",sha(p)==r["SHA256"] and r["FeatureOrder"]==FEATURES and r["SelectionUnchanged"] is True)
        gs=summaries[15];check("Historical 22 experimental fits only; no test selection",gs["Models_Trained"]==22 and gs["Test_Evaluated"] is False and gs["Deployment_Authorized"] is False)
        check("Original model comparison grid size",len(G("model_comparison"))==18)
        mark("model_provenance_validation",dict(Models=reg_h,OriginalExperimentalFits=22,NewFits=0,ArtifactDeserialization=False))
        stage(17,"56G/56H/56I/56J independent predictive metric validation")
        pred,rep=prediction_review(frames,G,H,I,J,read_csv,check);mark("predictive_performance_validation",rep)
        check("Prediction record reconciliation",sum(r["Rows"] for r in rep if r["Partition"]=="validation")==5825 and sum(r["Rows"] for r in rep if r["Partition"]=="test")==7495)
        stage(18,"56H procurement calibration and manufacturing error diagnostics")
        calibration=H("prc_calibration");cal=[]
        for label,prob in [("Selected",pred["prc","test"]["prob"]),("Baseline",pred["prc","test"]["bprob"])]:
            y=pred["prc","test"]["y"];idx=np.minimum((prob*10).astype(int),9);ece=0.
            for r in calibration[label]["Bins"]:
                mask=idx==r["Bin"];n=int(mask.sum());mp=float(prob[mask].mean()) if n else None;obs_rate=float(y[mask].mean()) if n else None
                check(label+" calibration bin "+str(r["Bin"]),n==r["N"] and close(mp,r["MeanProbability"]) and close(obs_rate,r["ObservedRate"]))
                if n:ece+=n*abs(mp-obs_rate)/len(y)
            check(label+" ECE",close(ece,calibration[label]["ECE"]))
            cal.append(dict(Model=label,ECE=ece,Brier=float(np.mean((prob-y)**2))))
        r=pred["mfg","test"];err=r["v"]-r["y"];mr=H("mfg_test_selected")["Metrics"]
        check("Manufacturing signed errors and tolerance metrics",close(err.mean(),mr["Bias"]) and close(abs(err).mean(),mr["MAE"]) and close(np.sqrt(np.mean(err**2)),mr["RMSE"]) and close(np.mean(abs(err)<=7),mr["Within7Days"]) and close(np.mean(abs(err)<=14),mr["Within14Days"]))
        mark("calibration_and_residual_validation",dict(Procurement=cal,Manufacturing=dict(MAE=float(abs(err).mean()),Bias=float(err.mean()),Within7Days=float(np.mean(abs(err)<=7)),Within14Days=float(np.mean(abs(err)<=14)))))
        stage(19,"56I independent coefficient, attribution and perturbation-report validation")
        att=explanation_review(frames,pred,I,read_csv,check);mark("interpretability_validation",dict(Reconciled=att,PermutationTrials=320,ValidationOnly=True,NoNewPerturbationRuns=True,NoCausalClaims=True))
        stage(20,"56J procurement decision accounting and hypothetical scenario validation")
        pc=procurement_review(pred,J,check);mark("procurement_decision_validation",dict(Counts=pc,CostScenarios=56,BreakEvenRows=16,CapacityRows=36,FinancialBenefitsCertified=0))
        stage(21,"56J manufacturing asymmetric error, tolerance and monthly diagnostics")
        mg=manufacturing_review(pred,J,check);monthly_decision_review(frames,pred,J,check)
        mark("manufacturing_decision_validation",dict(Errors=mg,AsymmetryScenarios=14,ToleranceRows=24,MonthlyDecisionRows=73,FinancialBenefitsCertified=0))
        stage(22,"Cross-stage report completeness, figure pairs and governance review")
        figure_rows=[]
        from xml.etree import ElementTree
        from PIL import Image
        for k in "BCDEFGHIJ":
            summary=summaries[9+"ABCDEFGHIJ".index(k)]
            images={name for name in summary["Report_SHA256"] if name.endswith((".png",".svg"))}
            pngs={name[:-4] for name in images if name.endswith(".png")};svgs={name[:-4] for name in images if name.endswith(".svg")}
            check("56"+k+" figure pairs",pngs==svgs and len(pngs)>0,len(pngs))
            for stem in sorted(pngs):
                pp=use(dirs[k]/(stem+".png"));ss=use(dirs[k]/(stem+".svg"))
                with Image.open(pp) as img:
                    size=img.size;img.verify()
                check("56"+k+" figure "+stem,size[0]>0 and size[1]>0 and ElementTree.parse(ss).getroot().tag.endswith("svg"))
                figure_rows.append(dict(Stage="56"+k,Figure=stem,Width=size[0],Height=size[1],SHA256_PNG=pins[pp],SHA256_SVG=pins[ss]))
        mark("figure_authentication",figure_rows);export("figure_authentication.csv",figure_rows)
        j=summaries[-1]
        for label,s in zip(("56H","56I","56J"),summaries[-3:]):
            check(label+" continuing governance",s["Models_Trained"]==0 and s["Operational_Model_Approved"] is False and s["Deployment_Authorized"] is False and s["Model_Training_Authorized"] is False and s["Health_Scoring_Authorized"] is False and s["Historical_Availability_Verified"] is False and s["Holdout_Previously_Explored"] is True and s["Database_Write_Operations_Performed"]==0)
        check("No certified financial value or model tuning",j["Financial_Benefits_Certified"]==0 and j["New_Model_Inference_Performed"] is False and j["Model_Tuning_Performed"] is False and j["Test_Reselection_Performed"] is False and j["Causal_Claims_Authorized"] is False)
        gates=J("operational_readiness_register");check("22 decision gates, 20 blocked",len(gates)==22 and sum(r["Established"] is False for r in gates)==20 and all(r["OperationalApproval"] is False for r in gates))
        recs_j=J("department_recommendations");check("Eight governed departmental recommendations",{r["Department"] for r in recs_j}==set(DEPARTMENTS) and all(r["OperationalApproval"] is False for r in recs_j))
        risks=J("operational_risk_register");check("Eight open adoption risks",len(risks)==8 and all(r["Status"]=="OPEN" and r["ActualOwnerApproval"] is False for r in risks))
        mark("governance_review",dict(OperationalGates=gates,OpenRisks=risks,Recommendations=recs_j,ReportedHistoricalPreservation=J("preservation"),OperationalModelApproved=False,ModelTrainingAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False,FinancialBenefitsCertified=0))
        stage(23,"Consolidated independent validation and 56L handover")
        review=[
            ("56A","Source population, keys, dates, missingness and feasibility","Source reconciliation; feature availability unverified"),
            ("56B","Distributions, missingness, target accounting and feature correlations","Exploratory; currency policy and cutoff not approved"),
            ("56C","Monthly/quarterly aggregation, changes, rolling, trend, seasonality","Calendar coverage not source certification; payroll undated"),
            ("56D","Population, robust and peer methods, temporal screening and deduplication","Flags are screening, not fraud, error or risk certification"),
            ("56E","Common grain, Pearson/Spearman, lags, sensitivities and VIF","Association only, no causal dependencies"),
            ("56F","Target, history and split multiset; feature leakage and shift","Snapshot history only; no historical availability proof"),
            ("56G","Frozen hashes, selection, development scope","Existing experimental fits, no new fitting"),
            ("56H","Frozen score performance, calibration, manufacturing errors","Weak classifier; constant manufacturing baseline; no prospective validation"),
            ("56I","Coefficient conversion, archived point-reference attribution, trial summary aggregation","No model reload or new permutation trials; associations only"),
            ("56J","Hypothetical loss, break-even, capacity, tolerance, monthly workflow and governance","No currency, ROI, actual benefits, adopted policy or staffing certification")]
        register=[dict(Stage=s,ValidatedScope=scope,ContinuingLimitation=lim,TechnicalValidated=True,OperationalApproval=False) for s,scope,lim in review]
        write("independent_validation_register.json",register);export("independent_validation_register.csv",register)
        limitations=[dict(Department="enterprise",Issue=i,Status="OPEN",RequiredForOperationalUse=True) for i in [
            "No independently verified historical prediction-time availability or due-date revisions",
            "Completed-outcome selection and cutoff censoring",
            "Previously explored chronological holdout and no prospective external validation",
            "Unapproved KPI thresholds, business policies, health scoring and reporting cutoff",
            "Weak procurement discrimination and poor probability reliability",
            "Constant manufacturing median without incremental performance",
            "No measured monetary costs, benefits or intervention effectiveness",
            "No approved operating threshold, staffing capacity, or operational workflow",
            "No formal authorization for deployment or public release"]]
        write("analytical_limitations.json",limitations);export("analytical_limitations.csv",limitations)
        write("stage56L_handover.json",dict(ValidatedStages=[r["Stage"] for r in register],EvidenceFiles=len(pins),HistoricalControls=historical_controls,
              Scope="Formal technical closure only; technical correctness is not model fitness or enterprise health certification",
              ModelTrainingAuthorized=False,OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,FinancialBenefitsCertified=0,PublicReleaseApproved=False))
        check("Ten-stage technical review coverage",len(register)==10 and all(r["TechnicalValidated"] and not r["OperationalApproval"] for r in register))
        stage(24,"Final production preservation and Stage 56L technical readiness")
        preserve=dict(Production_Unchanged=sha(db)==before==BASE,NoExitSidecars=not sidecars(db),Historical_Unchanged=len(pins)==674 and all(sha(p)==h for p,h in pins.items()),HistoricalFilesRechecked=len(pins),DatabaseWriteOperations=0,ModelsTrained=0,NewModelPredictionsProduced=0)
        for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged"):check(k,preserve[k])
        check("All review controls passed",all(r["Passed"] for r in controls))
        write("preservation.json",preserve);write("stage56L_readiness.json",dict(Ready_For_Stage56L=True,Independent_Analytics_Validation_Passed=True,TechnicalClosureOnly=True,OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        completed.append(active);active=0;ready=True
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}";print("EXECUTION ERROR:",error,flush=True);traceback.print_exc()
    finally:
        if conn is not None:conn.close()
        final_prod=None
        try:
            final_prod=sha(db) if db.is_file() else None
            p=dict(Production_Unchanged=before is not None and before==final_prod==BASE,NoExitSidecars=not sidecars(db),Historical_Unchanged=len(pins)==674 and all(q.is_file() and sha(q)==h for q,h in pins.items()),HistoricalFilesRechecked=len(pins),DatabaseWriteOperations=0,ModelsTrained=0,NewModelPredictionsProduced=0)
            if not all(p[k] for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged")):
                ready=False;error=(error+"; " if error else "")+"Final preservation failed or incomplete"
            if not ready:write("preservation.json",p)
        except Exception as exc:
            ready=False;error=(error+"; " if error else "")+"Final preservation exception: "+repr(exc)
        if not ready:write("stage56L_readiness.json",dict(Ready_For_Stage56L=False,Independent_Analytics_Validation_Passed=False,OperationalModelApproved=False,DeploymentAuthorized=False,PublicReleaseApproved=False))
        write("controls.json",controls)
        summary=dict(Script="56K",Version="1.0",Controls_Assessed=len(controls),Controls_Passed=sum(r["Passed"] for r in controls),Controls_Failed=sum(not r["Passed"] for r in controls),Independent_Analytics_Validation_Passed=ready,Ready_For_Stage56L=ready,
            Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=report_count,Historical_Controls_Registered=historical_controls,Historical_Summaries_Authenticated=len(summaries),Phases_Completed=len(completed),Departments_Assessed=8 if ready else 0,
            Analytics_Stages_Validated=10 if ready else 0,Predictive_Datasets=2 if ready else 0,Models_Reviewed=2 if ready else 0,Validation_Records_Reconciled=5825 if ready else 0,Test_Records_Reconciled=7495 if ready else 0,Production_SHA256=final_prod,Operational_Gates_Blocked=20 if ready else None,
            Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,New_Model_Predictions_Produced=0,Model_Tuning_Performed=False,Test_Reselection_Performed=False,Historical_Availability_Verified=False,Holdout_Previously_Explored=True,Financial_Benefits_Certified=0,Causal_Claims_Authorized=False,Operational_Model_Approved=False,Deployment_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=dict(sorted(manifest.items())))
        sp=out/"summary.json";sp.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2,ensure_ascii=False));print("Summary SHA256:",sha(sp),flush=True)
    return 0 if ready else 1

if __name__=="__main__":raise SystemExit(main())
