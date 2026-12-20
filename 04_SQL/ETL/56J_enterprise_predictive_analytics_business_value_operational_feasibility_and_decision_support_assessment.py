"""Script 56J | Enterprise predictive analytics business value, operational feasibility
and decision-support assessment. Retrospective scenario diagnostics from authenticated
frozen prediction exports; NO new model inference, fitting, threshold tuning, financial
benefit claims, operational approval or database writes.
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
  'Ready_For_Stage56J')]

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


def div(a, b):
    return float(a / b) if b else None


def curves(y, probability):
    """Independent tie-grouped ROC and PR computation; no sklearn metrics."""
    import numpy as np
    y = np.asarray(y, dtype=int)
    p = np.asarray(probability, dtype=float)
    order = np.argsort(-p, kind="stable")
    ys, ps = y[order], p[order]
    end = np.r_[np.flatnonzero(ps[1:] != ps[:-1]), len(ps) - 1]
    tp = np.cumsum(ys)[end]
    fp = end + 1 - tp
    pos, neg = int(y.sum()), int(len(y) - y.sum())
    tpr = np.r_[0., tp / pos] if pos else None
    fpr = np.r_[0., fp / neg] if neg else None
    precision = np.r_[1., tp / (tp + fp)]
    recall = tpr
    auc = None
    if pos and neg:
        auc = float(np.sum(np.diff(fpr) * (tpr[:-1] + tpr[1:]) / 2))
    ap = float(np.sum(np.diff(recall) * precision[1:])) if pos else None
    return dict(FPR=fpr, TPR=tpr, Precision=precision, Recall=recall,
                ROC_AUC=auc, AveragePrecision=ap)


def classification(y, pred, prob):
    import numpy as np
    y, pred, prob = np.asarray(y), np.asarray(pred), np.asarray(prob, float)
    if not (len(y) and len(y) == len(pred) == len(prob)):
        raise ValueError("Classification arrays empty or mismatched")
    if not (np.isin(y, [0, 1]).all() and np.isin(pred, [0, 1]).all()
            and np.isfinite(prob).all() and ((prob >= 0) & (prob <= 1)).all()):
        raise ValueError("Invalid classification inputs")
    tn = int(((y == 0) & (pred == 0)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    tp = int(((y == 1) & (pred == 1)).sum())
    tpr, tnr = div(tp, tp + fn), div(tn, tn + fp)
    # Match 56G zero_division=0 for precision and F1; undefined subgroup rates null.
    f1_pos = div(2 * tp, 2 * tp + fp + fn) or 0.
    f1_neg = div(2 * tn, 2 * tn + fp + fn) or 0.
    c = curves(y, prob)
    eps = 1e-15
    pclip = np.clip(prob, eps, 1 - eps)
    return dict(N=len(y), Positives=tp+fn, Negatives=tn+fp,
                Prevalence=float(np.mean(y)), PredictedPositiveRate=float(np.mean(pred)),
                Accuracy=(tp+tn)/len(y),
                BalancedAccuracy=(tpr+tnr)/2 if tpr is not None and tnr is not None else None,
                Precision=div(tp,tp+fp) or 0., Recall=tpr, Specificity=tnr,
                F1=f1_pos, MacroF1=(f1_pos+f1_neg)/2,
                ROC_AUC=c["ROC_AUC"], AveragePrecision=c["AveragePrecision"],
                Brier=float(np.mean((prob-y)**2)),
                LogLoss=float(-np.mean(y*np.log(pclip)+(1-y)*np.log1p(-pclip))),
                MeanProbability=float(prob.mean()), Confusion=[[tn,fp],[fn,tp]],
                FalsePositiveRate=div(fp,tn+fp), FalseNegativeRate=div(fn,tp+fn),
                NPV=div(tn,tn+fn))


def regression(y, pred):
    import numpy as np
    y, pred = np.asarray(y,float), np.asarray(pred,float)
    if not (len(y) and len(y)==len(pred) and np.isfinite(y).all() and np.isfinite(pred).all()):
        raise ValueError("Invalid regression inputs")
    err = pred-y
    ae = np.abs(err)
    sst = float(np.sum((y-y.mean())**2))
    return dict(N=len(y), MAE=float(ae.mean()), RMSE=float(np.sqrt(np.mean(err**2))),
                MedianAE=float(np.median(ae)), R2=1-float(np.sum(err**2))/sst if sst else None,
                Bias=float(err.mean()), ActualMean=float(y.mean()), PredictedMean=float(pred.mean()),
                ActualMedian=float(np.median(y)), PredictedMedian=float(np.median(pred)),
                P90AbsoluteError=float(np.quantile(ae,.90)), P95AbsoluteError=float(np.quantile(ae,.95)),
                UnderpredictionRate=float(np.mean(err<0)), OverpredictionRate=float(np.mean(err>0)),
                Within7Days=float(np.mean(ae<=7)), Within14Days=float(np.mean(ae<=14)))


def metric(dep, y, p, prob=None):
    return classification(y,p,prob) if dep=="prc" else regression(y,p)


def agrees(a, b, keys, atol=1e-9):
    for k in keys:
        x, y = a[k], b[k]
        if x is None or y is None or isinstance(x, (list, dict)):
            if x != y:
                return False
        elif not math.isclose(float(x), float(y), rel_tol=1e-9, abs_tol=atol):
            return False
    return True


def baseline(dep, train_y, n):
    import numpy as np
    if dep=="prc":
        prior=float(np.mean(train_y))
        return np.full(n,int(prior>.5)), np.full(n,prior), {"TrainingPositivePrior":prior}
    median=float(np.median(train_y))
    return np.full(n,median), None, {"TrainingMedianDays":median}


def crosscheck(dep, y, p, prob, m):
    """Compare independently implemented metrics with standard library results."""
    import numpy as np
    from sklearn import metrics as sk
    if dep=="prc":
        ref=dict(Accuracy=sk.accuracy_score(y,p), BalancedAccuracy=sk.balanced_accuracy_score(y,p),
                 Precision=sk.precision_score(y,p,zero_division=0), Recall=sk.recall_score(y,p,zero_division=0),
                 MacroF1=sk.f1_score(y,p,average="macro",zero_division=0),
                 ROC_AUC=sk.roc_auc_score(y,prob), AveragePrecision=sk.average_precision_score(y,prob),
                 Brier=sk.brier_score_loss(y,prob), Confusion=sk.confusion_matrix(y,p,labels=[0,1]).tolist())
    else:
        ref=dict(MAE=sk.mean_absolute_error(y,p), RMSE=float(np.sqrt(sk.mean_squared_error(y,p))),
                 MedianAE=sk.median_absolute_error(y,p), R2=sk.r2_score(y,p),
                 Bias=float(np.mean(np.asarray(p)-np.asarray(y))))
    return agrees(m,ref,LEGACY[dep])


def inspect_dataset(frame, dep, part, n, check):
    import numpy as np
    import pandas as pd
    tag=dep+" "+part+" "
    check(tag+"exact ordered schema",list(frame.columns)==META+FEATURES)
    check(tag+"row count",len(frame)==n)
    check(tag+"anonymous unique IDs",frame.row_id.is_unique and frame.row_id.str.fullmatch(r"[0-9a-f]{64}").all())
    check(tag+"partition label",frame.partition.eq(part).all())
    a=pd.to_datetime(frame.prediction_date,format="%Y-%m-%d",errors="raise")
    b=pd.to_datetime(frame.outcome_date,format="%Y-%m-%d",errors="raise")
    lo={"train":"2024-01-01","validation":"2025-10-01","test":"2026-05-01"}[part]
    hi={"train":"2025-10-01","validation":"2026-05-01","test":"2026-12-14"}[part]
    check(tag+"chronology and outcome purge",((a>=lo)&(b<hi)&(a<=b)).all())
    check(tag+"calendar recomputation",(frame.calendar_month.eq(a.dt.month)&
           frame.weekday.eq(a.dt.weekday)&frame.elapsed_days.eq((a-pd.Timestamp("2024-01-01")).dt.days)).all())
    count=frame.entity_prior_completed
    h=frame.entity_prior_mean_target
    check(tag+"history domain",(count.ge(0)&count.mod(1).eq(0)&
          frame.entity_history_missing.eq(count.eq(0).astype(int))&h.isna().eq(count.eq(0))).all())
    check(tag+"finite features",np.isfinite(frame[FEATURES].to_numpy(dtype=float)[~frame[FEATURES].isna().to_numpy()]).all())
    check(tag+"history target range",h.dropna().ge(0).all() and (dep!="prc" or h.dropna().le(1).all()))
    check(tag+"target domain",np.isfinite(frame.target).all() and
          (frame.target.isin([0,1]).all() if dep=="prc" else frame.target.eq((b-a).dt.days).all()))
    if dep=="prc":
        check(tag+"both classes",frame.target.nunique()==2)
    return dict(Department=dep,Partition=part,Rows=n,First=str(a.min().date()),
                Last=str(a.max().date()),OutcomeLast=str(b.max().date()))

RATIOS=(.25,.5,1.,2.,5.,10.,20.)
REVIEW_COSTS=(0.,.25,.5,1.)
CAPACITIES=(.05,.10,.20,.30,.50,1.)
TOLERANCES=(0,3,7,14,30,60)
POLICIES=("FrozenSelected","TrainingPrior","NoAlertReference")
EIGHT=("fin","sales","prc","mfg","inv","hr","payroll","service")
MIN_GROUP=30


def confusion_counts(y,p):
    import numpy as np
    y,p=np.asarray(y),np.asarray(p)
    if not len(y) or len(y)!=len(p) or not np.isin(y,[0,1]).all() or not np.isin(p,[0,1]).all():
        raise ValueError("Invalid binary decision arrays")
    tn=int(((y==0)&(p==0)).sum());fp=int(((y==0)&(p==1)).sum())
    fn=int(((y==1)&(p==0)).sum());tp=int(((y==1)&(p==1)).sum())
    return dict(N=len(y),TN=tn,FP=fp,FN=fn,TP=tp,Alerts=fp+tp,NoAlerts=tn+fn,
                ActualLate=tp+fn,ActualOnTime=tn+fp,AlertRate=(tp+fp)/len(y),
                RetrospectiveLateCapture=div(tp,tp+fn),MissRate=div(fn,tp+fn),
                FalseAlertShare=div(fp,fp+tp),AlertPrecision=div(tp,tp+fp))


def loss(count,miss_ratio,review_cost):
    # Unit cost of a false alert consequence is 1. Review workload cost is separate.
    # This is a hypothetical classification-error burden, NOT realized intervention cost.
    if miss_ratio<0 or review_cost<0:raise ValueError("Negative scenario weights")
    return count["FP"]+miss_ratio*count["FN"]+review_cost*count["Alerts"]


def comparison_sign(v,eps=1e-10):
    return "LOWER" if v < -eps else "HIGHER" if v > eps else "EQUAL"


def procurement_scenarios(part,y,policies):
    import numpy as np
    y=np.asarray(y);counts={name:confusion_counts(y,p) for name,p in policies.items()}
    out=[]
    for r in RATIOS:
        for c in REVIEW_COSTS:
            values={}
            for name,p in policies.items():
                p=np.asarray(p)
                v=loss(counts[name],r,c)
                direct=float(np.sum(((y==0)&(p==1)).astype(float)+r*((y==1)&(p==0))+c*(p==1)))
                if not math.isclose(v,direct,abs_tol=1e-10):raise AssertionError("Cost accounting discrepancy")
                values[name]=v
            s,b,n=(values[label] for label in POLICIES)
            out.append(dict(Partition=part,N=len(y),FalseAlertConsequenceUnit=1.,MissedLateErrorWeight=r,
               ReviewPerAlertWeight=c,FrozenSelectedLoss=s,TrainingPriorLoss=b,NoAlertReferenceLoss=n,
               FrozenLossPer100=100*s/len(y),TrainingPriorLossPer100=100*b/len(y),NoAlertLossPer100=100*n/len(y),
               SelectedMinusTrainingPrior=s-b,SelectedMinusNoAlert=s-n,
               SelectedVersusTrainingPrior=comparison_sign(s-b),SelectedVersusNoAlert=comparison_sign(s-n),
               Currency=None,Hypothetical=True,OperationalApproval=False))
    return counts,out


def break_even(part,counts,scenarios):
    """Solve selected minus comparison = deltaFP + r*deltaFN + c*deltaAlerts."""
    out=[];s=counts["FrozenSelected"]
    for ref in ("TrainingPrior","NoAlertReference"):
        b=counts[ref];df=s["FP"]-b["FP"];dn=s["FN"]-b["FN"];da=s["Alerts"]-b["Alerts"]
        for c in REVIEW_COSTS:
            rstar=-(df+c*da)/dn if dn else None
            if dn>0:rule="Selected lower hypothetical loss for r below crossover"
            elif dn<0:rule="Selected lower hypothetical loss for r above crossover"
            else:rule="No crossover; compare constant delta at fixed review weight"
            if rstar is not None and rstar<0:
                rule+="; crossover outside nonnegative miss-weight domain"
            out.append(dict(Partition=part,Comparison=ref,ReviewPerAlertWeight=c,DeltaFP=df,DeltaFN=dn,
               DeltaAlerts=da,CrossoverMissWeight=rstar,Rule=rule,NonnegativeDomain=True,
               Hypothetical=True,OperationalApproval=False))
            for z in scenarios:
                if z["Partition"]!=part or z["ReviewPerAlertWeight"]!=c:continue
                k="SelectedMinusTrainingPrior" if ref=="TrainingPrior" else "SelectedMinusNoAlert"
                v=df+z["MissedLateErrorWeight"]*dn+c*da
                if not math.isclose(v,z[k],abs_tol=1e-10):raise AssertionError("Break-even identity mismatch")
    return out


def capacity_scenarios(part,counts):
    """Capacity is an illustrative count limit; no record ranking or threshold selection."""
    rows=[]
    for name,r in counts.items():
        n=r["N"]
        for cap in CAPACITIES:
            slots=math.floor(n*cap+1e-10)
            deficit=max(r["Alerts"]-slots,0)
            rows.append(dict(Partition=part,Policy=name,N=n,HypotheticalCapacityShare=cap,
                 HypotheticalReviewSlots=slots,RequiredAlerts=r["Alerts"],ExcessAlerts=deficit,
                 CapacitySufficient=deficit==0,OperationalApproval=False,
                 Note="Counts only; no subset selection, ranking, intervention, or approved staffing level"))
    return rows


def manufacturing_diagnostics(y,p):
    import numpy as np
    y,p=np.asarray(y,float),np.asarray(p,float)
    if not len(y) or len(y)!=len(p) or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid duration arrays")
    err=p-y;under=np.maximum(-err,0);over=np.maximum(err,0)
    return dict(N=len(y),ActualMean=float(y.mean()),PredictedMean=float(p.mean()),UnderCount=int((err<0).sum()),
        OverCount=int((err>0).sum()),ExactCount=int((err==0).sum()),TotalUnderDays=float(under.sum()),
        TotalOverDays=float(over.sum()),MeanUnderDaysAll=float(under.mean()),MeanOverDaysAll=float(over.mean()),
        MeanUnderDaysConditional=float(under[err<0].mean()) if (err<0).any() else None,
        MeanOverDaysConditional=float(over[err>0].mean()) if (err>0).any() else None,
        MAE=float(np.abs(err).mean()),Bias=float(err.mean()))


def manufacturing_scenarios(part,y,p,b):
    import numpy as np
    y,p,b=np.asarray(y,float),np.asarray(p,float),np.asarray(b,float)
    selected=manufacturing_diagnostics(y,p);baseline=manufacturing_diagnostics(y,b)
    rows=[]
    for r in RATIOS:
        u=selected["TotalUnderDays"]*r+selected["TotalOverDays"]
        v=baseline["TotalUnderDays"]*r+baseline["TotalOverDays"]
        direct=float(np.where(p<y,r*(y-p),p-y).sum())
        if not math.isclose(u,direct,abs_tol=1e-10):raise AssertionError("Duration penalty mismatch")
        rows.append(dict(Partition=part,N=len(y),UnderpredictionDayWeight=r,OverpredictionDayWeight=1.,
              SelectedPenalty=u,BaselinePenalty=v,SelectedMeanPenalty=u/len(y),BaselineMeanPenalty=v/len(y),
              SelectedMinusBaseline=u-v,Hypothetical=True,Currency=None,OperationalApproval=False))
    return selected,baseline,rows


def tolerance_rows(part,y,p,b):
    import numpy as np
    rows=[]
    for label,x in (("FrozenSelected",p),("TrainingMedian",b)):
        err=np.asarray(x,float)-np.asarray(y,float)
        for tol in TOLERANCES:
            within=int((np.abs(err)<=tol).sum());under=int((err < -tol).sum());over=int((err > tol).sum())
            if within+under+over!=len(err):raise AssertionError("Tolerance reconciliation")
            rows.append(dict(Partition=part,Policy=label,N=len(err),IllustrativeToleranceDays=tol,
                  WithinTolerance=within,OutsideUnder=under,OutsideOver=over,WithinRate=within/len(err),
                  OperationalApproval=False))
    return rows


def monthly_summary(dep,part,frame,policy_predictions):
    import numpy as np
    rows=[];months=frame.prediction_date.str[:7]
    y=frame.target.to_numpy()
    for month in sorted(months.unique()):
        mask=months.eq(month).to_numpy();n=int(mask.sum())
        for name,p in policy_predictions.items():
            row=dict(Department=dep,Partition=part,PredictionMonth=month,Policy=name,N=n,
                   Status="ASSESSED" if n>=MIN_GROUP else "INSUFFICIENT_SUPPORT",
                   IncompleteCalendarMonth=month==CUTOFF[:7],CompletedOutcomeSelection=True)
            if n>=MIN_GROUP:
                row.update(confusion_counts(y[mask],np.asarray(p)[mask]) if dep=="prc"
                           else manufacturing_diagnostics(y[mask],np.asarray(p)[mask]))
            rows.append(row)
    return rows


def readiness_register(prc_test,prc_base,mfg_test,mfg_base):
    """Non-compensatory prospective approval checklist; never certifies deployment."""
    rows=[]
    def add(d,g,established,evidence,action,required=True):
        rows.append(dict(Department=d,Gate=g,Established=bool(established),RequiredForOperationalUse=required,
                         Status="DOCUMENTED" if established else "BLOCKED_OR_UNVERIFIED",Evidence=evidence,
                         RequiredAction=action,OperationalApproval=False))
    for d in DEPS:
        add(d,"Frozen evidence and retrospective method",True,"Authenticated 56G–56I reports; prediction exports reconciled.",
            "Preserve provenance and reproducible records.")
        add(d,"Prediction-time source availability",False,"Historical availability unverified.",
            "Capture immutable order/release-time features, revision history and timestamps; independently replay.")
        add(d,"Representative eligible population",False,"Completed-only selection and reporting-cutoff censoring.",
            "Prespecify population, follow-up and censoring treatment; assess incomplete outcomes.")
        add(d,"Untouched prospective/external validation",False,"Previously explored chronological holdout; one enterprise snapshot.",
            "Define and lock a new prospective evaluation before any new model selection.")
        add(d,"Owner-approved operational performance criteria",False,"No signed recall, precision, error or service tolerance targets.",
            "Obtain business owner-approved criteria before prospective evaluation.")
        add(d,"Measured intervention utility and costs",False,"Only normalized hypothetical loss weights; no observed causal benefit or approved costs.",
            "Estimate and approve response costs, risk impacts and intervention effectiveness separately.")
        add(d,"Workflow capacity, human review and escalation",False,"No evidenced staffing limits, escalation protocol or accountable owner approval.",
            "Document capacity, review timing, human overrides, escalation and feedback.")
        add(d,"Monitoring and change control",False,"No operational drift thresholds or monitored deployment.",
            "Design and approve monitoring, adverse outcome review, incident response and rollback.")
        add(d,"Formal deployment and release approval",False,"56H/56I prohibit operational use and public release.",
            "Obtain separate approval only after all required prospective and governance gates pass.")
    add("prc","Probability calibration relative to reference",prc_test["Brier"]<prc_base["Brier"],
        f"Test Brier selected {prc_test['Brier']:.6f}; training-prior {prc_base['Brier']:.6f}.",
        "Require calibrated out-of-sample probabilities and independent validation; no recalibration here.")
    add("prc","Incremental decision usefulness established",False,
        f"Balanced accuracy {prc_test['BalancedAccuracy']:.6f}, recall {prc_test['Recall']:.6f}; costs and utility unverified.",
        "Prespecify decision utility and cost criteria; compare prospectively with approved non-ML practice.")
    add("mfg","Incremental predictive value relative to training median",mfg_test["MAE"]<mfg_base["MAE"]-1e-12,
        f"Test MAE selected {mfg_test['MAE']:.6f}; median {mfg_base['MAE']:.6f}.",
        "Show improvement over simple reference on prospective representative data.")
    add("mfg","Feature-dependent scheduling prediction",False,"Frozen output is a constant 17 days; no individualized feature dependence.",
        "Collect release-time capacity/routing/quantity data and design a distinct authorized study.")
    return rows


def self_test():
    import numpy as np
    y=np.array([0,0,1,1]);p=np.array([0,1,0,1]);prior=np.ones(4,int);none=np.zeros(4,int)
    cc,grid=procurement_scenarios("synthetic",y,dict(zip(POLICIES,(p,prior,none))))
    assert cc["FrozenSelected"]["FP"]==cc["FrozenSelected"]["FN"]==1
    assert len(grid)==28 and loss(cc["FrozenSelected"],2,.5)==4
    be=break_even("synthetic",cc,grid);assert len(be)==8
    assert next(z for z in be if z["Comparison"]=="TrainingPrior" and z["ReviewPerAlertWeight"]==0)["CrossoverMissWeight"]==1
    cap=capacity_scenarios("synthetic",cc);assert len(cap)==18
    assert next(z for z in cap if z["Policy"]=="FrozenSelected" and z["HypotheticalCapacityShare"]==.5)["CapacitySufficient"]
    y=np.array([5.,10.,20.]);pred=np.array([10.,10.,10.])
    s,b,grid=manufacturing_scenarios("synthetic",y,pred,pred)
    assert s["TotalUnderDays"]==10 and s["TotalOverDays"]==5 and len(grid)==7
    assert all(x["SelectedMinusBaseline"]==0 for x in grid)
    assert next(x for x in grid if x["UnderpredictionDayWeight"]==2)["SelectedPenalty"]==25
    tol=tolerance_rows("synthetic",y,pred,pred);assert len(tol)==12
    assert all(x["WithinTolerance"]+x["OutsideUnder"]+x["OutsideOver"]==3 for x in tol)
    assert len(PINS)==18 and sum(x[3] for x in PINS)==599 and sum(x[4] for x in PINS)==15129
    assert not safe_name("../summary.json") and safe_name("controls.json")
    print("56J decision-loss, break-even, capacity, asymmetric-duration, tolerance and historical-register self-tests PASSED (no model fits).")


def make_figures(out,proc,scenarios,caps,mfg,asym,tols,months,register):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.titleweight":"bold","figure.facecolor":"white"})
    navy="#163B64";teal="#087E8B";red="#C65B35";gray="#8998A7"
    labels=dict(FrozenSelected="Frozen classifier",TrainingPrior="Training prior",NoAlertReference="No-alert reference")
    figs=[]
    def emit(fig,name,description):
        fig.tight_layout(pad=1.5)
        for ext in ("png","svg"):
            p=out/f"{name}.{ext}";fig.savefig(p,dpi=300,bbox_inches="tight");register(p)
        plt.close(fig);figs.append(dict(Figure=name,PNG=name+".png",SVG=name+".svg",Description=description,DPI=300))
    r=proc["test"];fig,ax=plt.subplots(figsize=(9,5))
    x=np.arange(3);bottom=np.zeros(3)
    for key,col in [("TP",teal),("FP",gray),("FN",red),("TN",navy)]:
        v=np.array([r[p][key] for p in POLICIES]);ax.bar(x,v,bottom=bottom,color=col,label=key);bottom+=v
    ax.set(xticks=x,xticklabels=[labels[p] for p in POLICIES],ylabel="Completed orders",title="Procurement | Retrospective decision outcomes")
    ax.legend(ncol=4,loc="upper center",bbox_to_anchor=(.5,-.12),frameon=False);ax.grid(axis="y",alpha=.12)
    emit(fig,"prc_policy_outcomes","Fixed classifier versus training-prior and no-alert arithmetic references")
    fig,axes=plt.subplots(1,2,figsize=(12,4.9))
    look={(r["MissedLateErrorWeight"],r["ReviewPerAlertWeight"]):r for r in scenarios if r["Partition"]=="test"}
    for ax,key,title in [(axes[0],"SelectedMinusTrainingPrior","Versus training-prior reference"),(axes[1],"SelectedMinusNoAlert","Versus no-alert reference")]:
        v=np.array([[100*look[(rr,c)][key]/look[(rr,c)]["N"] for rr in RATIOS] for c in REVIEW_COSTS]);bound=max(float(np.abs(v).max()),1e-9)
        im=ax.imshow(v,aspect="auto",cmap="RdBu_r",norm=TwoSlopeNorm(vmin=-bound,vcenter=0,vmax=bound))
        for i in range(len(REVIEW_COSTS)):
            for k in range(len(RATIOS)):
                ax.text(k,i,f"{v[i,k]:.1f}",ha="center",va="center",fontsize=8,color="white" if abs(v[i,k])>.65*bound else "#142F45")
        ax.set(xticks=range(len(RATIOS)),xticklabels=[str(x) for x in RATIOS],yticks=range(len(REVIEW_COSTS)),
               yticklabels=[str(c) for c in REVIEW_COSTS],xlabel="Hypothetical missed-late error weight",
               ylabel="Hypothetical review weight",title=title)
        fig.colorbar(im,ax=ax,label="Selected minus reference per 100")
    fig.suptitle("Procurement | Normalized hypothetical loss differences (not currency)",fontweight="bold")
    emit(fig,"prc_cost_sensitivity","Negative delta means lower assumed error/review burden, not realized savings")
    fig,ax=plt.subplots(figsize=(9,4.8))
    for policy,col in zip(POLICIES,[teal,navy,gray]):
        rr=[x for x in caps if x["Partition"]=="test" and x["Policy"]==policy]
        ax.plot([100*x["HypotheticalCapacityShare"] for x in rr],[x["ExcessAlerts"] for x in rr],marker="o",label=labels[policy],color=col)
    ax.set(xlabel="Hypothetical review capacity (% of cohort)",ylabel="Alerts exceeding assumed capacity",
           title="Procurement | Review workload feasibility");ax.legend();ax.grid(alpha=.15)
    emit(fig,"prc_review_capacity","No threshold adjustment or top-k selection; counts only")
    fig,axes=plt.subplots(1,2,figsize=(11,4.6))
    xx=np.arange(2)
    for ax,metric,title in [(axes[0],"MeanUnderDaysAll","Underprediction days per order"),(axes[1],"MeanOverDaysAll","Overprediction days per order")]:
        ax.bar(xx,[mfg[p]["Selected"][metric] for p in ("validation","test")],color=[gray,navy],width=.6)
        ax.set(xticks=xx,xticklabels=["Validation","Test"],ylabel="Days",title=title);ax.grid(axis="y",alpha=.15)
    fig.suptitle("Manufacturing | Directional prediction error burden",fontweight="bold")
    emit(fig,"mfg_directional_error","Mean error days across all completed work orders; not schedule losses")
    fig,ax=plt.subplots(figsize=(9,5))
    for part,col in [("validation",gray),("test",teal)]:
        rr=[x for x in asym if x["Partition"]==part]
        ax.plot([x["UnderpredictionDayWeight"] for x in rr],[x["SelectedMeanPenalty"] for x in rr],marker="o",color=col,label=part.capitalize())
    ax.set(xscale="log",xticks=RATIOS,xticklabels=[str(x) for x in RATIOS],xlabel="Hypothetical underprediction-day weight",
           ylabel="Normalized weighted day penalty per order",title="Manufacturing | Asymmetric error-loss sensitivity")
    ax.legend();ax.grid(alpha=.15);emit(fig,"mfg_asymmetric_loss","Selected model and training median coincide exactly; no monetary loss or saving")
    fig,ax=plt.subplots(figsize=(9,4.8))
    for part,col in [("validation",gray),("test",teal)]:
        rr=[x for x in tols if x["Partition"]==part and x["Policy"]=="FrozenSelected"]
        ax.plot([x["IllustrativeToleranceDays"] for x in rr],[100*x["WithinRate"] for x in rr],marker="o",color=col,label=part.capitalize())
    ax.set(xlabel="Illustrative tolerance (days)",ylabel="Completed orders within tolerance (%)",ylim=(0,100),
           title="Manufacturing | Prediction-error tolerance coverage")
    ax.legend();ax.grid(alpha=.15);emit(fig,"mfg_tolerance_coverage","Illustrative error bands only; no approved scheduling tolerance")
    fig,axes=plt.subplots(2,1,figsize=(10.5,7.2))
    for ax,dep,key,label in [(axes[0],"prc","MissRate","Missed late deliveries (%)"),(axes[1],"mfg","MAE","MAE (days)")]:
        rr=[r for r in months if r["Partition"]=="test" and r["Department"]==dep and r["Policy"]=="FrozenSelected"]
        val=[np.nan if x.get(key) is None else x[key]*(100 if dep=="prc" else 1) for x in rr]
        ax.plot([x["PredictionMonth"]+("*" if x["IncompleteCalendarMonth"] else "") for x in rr],val,marker="o",color=teal)
        ax.set(ylabel=label,title=f"{dep.upper()} | Frozen prediction error by month");ax.grid(alpha=.15)
    fig.text(.5,.005,"* December is incomplete at reporting cutoff. All cohorts condition on observed completion.",ha="center",fontsize=9)
    emit(fig,"temporal_operational_error","Completed-cohort retrospective outcomes, not prospective service performance")
    return figs

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=pathlib.Path,default=ROOT)
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--authorize-retrospective-decision-support",action="store_true",
                    help="Authorize retrospective scenario diagnostics only; not operational use")
    args=ap.parse_args()
    if args.self_test:
        self_test();return 0
    if not args.authorize_retrospective_decision_support:
        ap.error("Explicit --authorize-retrospective-decision-support is required; no files created.")
    dbdir=args.root.resolve()/"04_SQL"/"Database";back=dbdir/"Backups"
    db=dbdir/"enterprise_business_health.db"
    out=back/"Enterprise_Model_Decision_Support_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    controls=[];seen=set();manifest={};pins={};summaries=[];historical_controls=0;report_count=0
    conn=None;before=None;error=None;ready=False;active_phase=0;completed_phases=[]
    frames={};predictions={};proc={};scenarios=[];be=[];caps=[];mfg={};asym=[];tols=[];months=[]
    def stage(n,title):
        nonlocal active_phase
        if active_phase:completed_phases.append(active_phase)
        active_phase=n;print(f"\nPHASE {n}: {title}",flush=True)
    def check(name,condition,detail=None):
        if name in seen:raise RuntimeError("Duplicate control: "+name)
        seen.add(name);ok=bool(condition);row=dict(Control=name,Passed=ok)
        if detail is not None:row["Detail"]=detail
        controls.append(row);print(("PASS " if ok else "FAIL ")+name,flush=True)
        if not ok:raise ValueError(name)
    def write(name,obj):
        p=out/name;p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        manifest[name]=sha(p)
    def register(p):manifest[p.name]=sha(p)
    def export(name,rows):
        f=pd.DataFrame(rows);p=out/name;f.to_csv(p,index=False);register(p)
        check("Export row count "+name,len(pd.read_csv(p))==len(f))
    def authenticate(path,digest):
        key=str(path.relative_to(back))
        check("Safe evidence path "+key,path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(back.resolve()))
        check("SHA256 "+key,sha(path)==digest);pins[path]=digest
    def current(path,label):
        check(label+" hash at use",path in pins and sha(path)==pins[path]);return path
    try:
        stage(1,"Authenticate 18 pinned historical summaries")
        for folder,run,h,n,ct,flag,gate in PINS:
            p=back/folder/run/"summary.json";authenticate(p,h);s=load(p)
            check(folder+" historical acceptance",s.get(flag) is True and s.get(gate) is True and
                s.get("Controls_Passed")==ct and s.get("Controls_Assessed",ct)==ct and s.get("Controls_Failed")==0 and
                s.get("Production_SHA256")==BASE and s.get("Business_KPIs_Certified")==0 and
                s.get("Public_Release_Approved") is False and s.get("Execution_Error") is None)
            check(folder+" manifest count",len(s["Report_SHA256"])==n);summaries.append(s)
        check("18 historical summaries",len(summaries)==18)
        stage(2,"Authenticate 599 historical supporting reports")
        historical_sets=[]
        for (folder,run,*_),s in zip(PINS,summaries):
            d=back/folder/run
            for name,h in s["Report_SHA256"].items():
                check(folder+" safe manifest name "+name,safe_name(name) and re.fullmatch("[0-9A-F]{64}",h) is not None)
                authenticate(d/name,h);report_count+=1
            historical_sets.append(load(d/"controls.json"))
        check("617 historical evidence files",len(pins)==617 and report_count==599)
        write("historical_authentication.json",dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()],
                    HistoricalSummaryCount=18,HistoricalReportCount=report_count))
        stage(3,"Reconcile 15,129 historical controls")
        roll=[]
        for (folder,run,_,_,ct,*_),rr in zip(PINS,historical_sets):
            check(folder+" prior control set",len(rr)==ct and len({r["Control"] for r in rr})==ct and
                all(r.get("Passed",r.get("Status")=="PASS") is True for r in rr))
            historical_controls+=len(rr);roll.append(dict(Folder=folder,Run=run,Controls=len(rr),Failed=0))
        check("15129 registered historical controls",historical_controls==15129)
        write("historical_control_register.json",dict(Total=historical_controls,Runs=roll))
        stage(4,"Production fingerprint and read-only safeguards")
        before=sha(db);check("Production baseline",before==BASE);check("No entry sidecars",not sidecars(db))
        conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
        conn.execute("PRAGMA query_only=ON");check("Query-only mode",conn.execute("PRAGMA query_only").fetchone()[0]==1)
        conn.execute("BEGIN")
        stage(5,"SQLite integrity and enterprise baseline")
        check("Database integrity",conn.execute("PRAGMA integrity_check").fetchall()==[("ok",)])
        check("Foreign key integrity",not conn.execute("PRAGMA foreign_key_check").fetchall())
        schema=conn.execute("SELECT type,name FROM sqlite_master").fetchall()
        tables=[n for t,n in schema if t=="table" and not n.startswith("sqlite_")]
        business=[n for n in tables if not n.startswith("audit_")]
        observed=dict(Tables=len(tables),BusinessTables=len(business),Views=sum(t=="view" for t,n in schema),
             Indexes=sum(t=="index" for t,n in schema),
             BusinessRecords=sum(conn.execute("SELECT COUNT(*) FROM "+quote(n)).fetchone()[0] for n in business),
             BusinessColumns=sum(len(conn.execute("PRAGMA table_info("+quote(n)+")").fetchall()) for n in business))
        expected=dict(Tables=85,BusinessTables=82,Views=242,Indexes=82,BusinessRecords=2270230,BusinessColumns=922)
        for k,v in expected.items():check("Database "+k,observed[k]==v,observed[k])
        conn.close();conn=None
        write("baseline_reconciliation.json",dict(Observed=observed,Expected=expected,Integrity="ok",ForeignKeyViolations=0))
        stage(6,"Exact analytical environment and mathematical self-tests")
        import numpy as np
        import pandas as pd
        self_test();check("Mathematical self-tests",True)
        fdir,gdir,hdir,idir=[back/x[0]/x[1] for x in PINS[-4:]]
        expected_env=load(current(gdir/"python_environment.json","56G environment"))
        expected_env["Python"]=expected_env["Python"].split()[0];actual_env=environment()
        write("python_environment.json",dict(Expected=expected_env,Observed=actual_env,Executable=sys.executable,
              Platform=platform.platform(),SQLite=sqlite3.sqlite_version,ExactVersionsRequired=True))
        for k,v in expected_env.items():check("Environment "+k,actual_env[k]==v,actual_env[k])
        stage(7,"Frozen model provenance and interpretation restrictions")
        fs,gs,hs,ins=summaries[-4:]
        check("56G frozen development",gs["Models_Trained"]==22 and gs["Deployment_Authorized"] is False and gs["Test_Evaluated"] is False)
        check("56H frozen evaluation",hs["Models_Evaluated"]==2 and hs["Test_Records_Evaluated"]==7495 and hs["Test_Evaluated"] is True)
        check("56I interpretation",ins["Models_Explained"]==2 and ins["Validation_Records_Reconciled"]==5825 and ins["Test_Records_Explained"]==7495 and ins["Causal_Claims_Authorized"] is False)
        for label,s in [("56H",hs),("56I",ins)]:
            check(label+" continued restrictions",s["Phases_Completed"]==24 and s["Models_Trained"]==0 and all(s[k] is False for k in ("Operational_Model_Approved","Deployment_Authorized","Model_Training_Authorized","Health_Scoring_Authorized","Historical_Availability_Verified")) and s["Holdout_Previously_Explored"] is True and s["Database_Write_Operations_Performed"]==0)
        check("56I no retuning or reselection",all(ins[k] is False for k in ("Model_Tuning_Performed","Test_Reselection_Performed","Test_Permutation_Performed")))
        selected=load(current(gdir/"selected_models.json","56G selected models"))
        reg_h=load(current(hdir/"frozen_model_register.json","56H frozen models"))
        reg_i=load(current(idir/"frozen_model_register.json","56I frozen models"))
        check("Frozen model registers agree",reg_h==reg_i and len(reg_h)==2 and {r["Department"]:r["Model"] for r in reg_h}==MODELS)
        check("Original model selections",len(selected)==2 and {r["Department"]:r["Model"] for r in selected}==MODELS)
        for r in reg_h:
            d=r["Department"];p=current(gdir/f"{d}_selected.joblib",d+" frozen artifact")
            check(d+" hash and feature order",r["Artifact"]==p.name and r["SHA256"]==pins[p] and r["FeatureOrder"]==FEATURES and r["SelectionUnchanged"] is True)
        write("frozen_model_register.json",dict(Models=reg_h,ArtifactsDeserialized=False,NewInferencePerformed=False))
        stage(8,"Authenticate and reconcile all six chronological partitions")
        recs=[];old_parts=load(current(hdir/"dataset_reconciliation.json","56H partition register"))
        for dep in DEPS:
            frames[dep]={};ids=set()
            for i,part in enumerate(PARTS):
                path=current(fdir/f"{dep}_{part}.csv",dep+" "+part+" source")
                f=pd.read_csv(path,dtype={"row_id":str,"prediction_date":str,"outcome_date":str,"partition":str})
                rec=inspect_dataset(f,dep,part,COUNTS[dep][i],check)
                check(dep+" "+part+" disjoint IDs",not ids.intersection(f.row_id));ids.update(f.row_id)
                old=next(r for r in old_parts if r["Department"]==dep and r["Partition"]==part)
                check(dep+" "+part+" historical reconciliation",old["Rows"]==len(f) and old["SHA256"]==pins[path] and old["First"]==rec["First"] and old["Last"]==rec["Last"])
                rec["SHA256"]=pins[path];recs.append(rec);frames[dep][part]=f
        write("dataset_reconciliation.json",recs);export("dataset_reconciliation.csv",recs)
        stage(9,"Independent archived prediction and metric reconciliation")
        results=[];comparison=load(current(gdir/"model_comparison.json","56G baseline metrics"))
        replay=load(current(idir/"prediction_reproduction.json","56I reproduction metrics"))
        for dep in DEPS:
            predictions[dep]={}
            for part,d in [("validation",gdir),("test",hdir)]:
                f=frames[dep][part];y=f.target.to_numpy()
                pfile=current(d/f"{dep}_{part}_predictions.csv",dep+" "+part+" predictions")
                old=pd.read_csv(pfile,dtype={"row_id":str})
                tag=dep+" "+part+" "
                check(tag+"row IDs and outcomes",len(f)==len(old) and np.array_equal(f.row_id,old.row_id) and np.array_equal(y,old.target))
                p=old.prediction.to_numpy();prob=old.probability.to_numpy() if dep=="prc" else None
                bp,bprob,bparams=baseline(dep,frames[dep]["train"].target.to_numpy(),len(f))
                if dep=="prc":check(tag+"frozen threshold",np.array_equal(p,(prob>.5).astype(int)))
                else:check(tag+"constant 17-day baseline",np.array_equal(p,bp) and (p==17).all())
                if part=="test":
                    check(tag+"prediction dates",np.array_equal(f.prediction_date,old.prediction_date))
                    check(tag+"baseline replay",np.array_equal(bp,old.baseline_prediction))
                    if dep=="prc":check(tag+"baseline probabilities",np.allclose(bprob,old.baseline_probability,rtol=1e-12,atol=1e-12))
                sm=metric(dep,y,p,prob);bm=metric(dep,y,bp,bprob)
                if part=="validation":
                    sm0=next(r for r in selected if r["Department"]==dep)
                    bm0=next(r for r in comparison if r["Department"]==dep and r["Model"]=="baseline" and r["FeatureSet"]=="full")
                else:
                    sm0=load(current(hdir/f"{dep}_test_selected.json",dep+" 56H selected metrics"))["Metrics"]
                    bm0=load(current(hdir/f"{dep}_test_baseline.json",dep+" 56H baseline metrics"))["Metrics"]
                ri=next(r for r in replay if r["Department"]==dep and r["Partition"]==part)
                check(tag+"selected metrics reproduce 56G/H",agrees(sm,sm0,LEGACY[dep]))
                check(tag+"baseline metrics reproduce 56G/H",agrees(bm,bm0,LEGACY[dep]))
                check(tag+"56I metrics",ri["Rows"]==len(f) and ri["PredictionsUnchanged"] is True and agrees(sm,ri["Metrics"],LEGACY[dep]))
                check(tag+"independent selected metric cross-check",crosscheck(dep,y,p,prob,sm))
                check(tag+"independent baseline metric cross-check",crosscheck(dep,y,bp,bprob,bm))
                predictions[dep][part]=dict(Prediction=p,Probability=prob,BaselinePrediction=bp,BaselineProbability=bprob,SelectedMetrics=sm,BaselineMetrics=bm)
                results.append(dict(Department=dep,Partition=part,Rows=len(f),SelectedMetrics=sm,BaselineMetrics=bm,ReferenceParameters=bparams,PredictionExport_SHA256=pins[pfile]))
        check("Validation population 5825",sum(len(frames[d]["validation"]) for d in DEPS)==5825)
        check("Test population 7495",sum(len(frames[d]["test"]) for d in DEPS)==7495)
        write("prediction_reconciliation.json",results)
        stage(10,"Leakage, cutoff, censoring and governance preservation")
        la=load(current(fdir/"leakage_audit.json","56F leakage audit"))
        cp=load(current(fdir/"censoring_policy.json","56F censoring policy"))
        hp=load(current(fdir/"history_policy.json","56F history policy"))
        check("Historical availability remains unverified",la["AsOfVerified"] is False and la["TargetDueDateRevisionUnknown"] is True and la["FeatureAllowlist"]==FEATURES)
        check("Censoring restrictions",cp["CompletedOnly"] is True and cp["SelectionBias"] is True and cp["UnobservedOutcomesNotZero"] is True)
        governance=dict(Scope="Internal retrospective decision-support feasibility; no prospective policy recommended",
            CompletedOnly=True,Cutoff=CUTOFF,HistoricalAvailabilityVerified=False,HoldoutPreviouslyExplored=True,
            OutcomeRevisionHistoryUnknown=True,HistoryPolicy=hp,CensoringPolicy=cp,LeakageAudit=la,
            NoNewInference=True,NoArtifactDeserialization=True,NoTraining=True,NoRecalibration=True,
            NoThresholdOptimization=True,NoTestReselection=True,NoIndividualRiskRankings=True,
            FinancialBenefitsCertified=0,CausalClaimsAuthorized=False,OperationalModelApproved=False,
            DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False)
        write("governance_and_methodology.json",governance)
        stage(11,"Procurement decision accounting and workload")
        policies_by_part={}
        for part in ("validation","test"):
            y=frames["prc"][part].target.to_numpy();r=predictions["prc"][part]
            policies_by_part[part]=dict(zip(POLICIES,(r["Prediction"],r["BaselinePrediction"],np.zeros(len(y),int))))
            proc[part]={k:confusion_counts(y,p) for k,p in policies_by_part[part].items()}
            for k,v in proc[part].items():
                check(part+" "+k+" count accounting",v["TN"]+v["FP"]+v["FN"]+v["TP"]==len(y) and v["ActualLate"]==int(y.sum()) and v["Alerts"]+v["NoAlerts"]==len(y))
            for k,metric_key in [("FrozenSelected","SelectedMetrics"),("TrainingPrior","BaselineMetrics")]:
                v=proc[part][k]
                check(part+" "+k+" confusion reconciliation",[[v["TN"],v["FP"]],[v["FN"],v["TP"]]]==r[metric_key]["Confusion"])
        check("Test expected frozen decisions",[[proc["test"]["FrozenSelected"][k] for k in ("TN","FP")],[proc["test"]["FrozenSelected"][k] for k in ("FN","TP")]]==[[649,186],[3258,1250]])
        write("prc_decision_accounting.json",proc)
        export("prc_decision_accounting.csv",[dict(Partition=p,Policy=k,**v) for p,ps in proc.items() for k,v in ps.items()])
        stage(12,"Hypothetical procurement error and review burden")
        for part in ("validation","test"):
            counts,rows=procurement_scenarios(part,frames["prc"][part].target.to_numpy(),policies_by_part[part])
            check(part+" cost population and independent arithmetic",counts==proc[part] and len(rows)==28)
            scenarios.extend(rows)
        check("56 hypothetical procurement scenarios",len(scenarios)==56 and all(r["Currency"] is None and r["Hypothetical"] for r in scenarios))
        write("prc_cost_sensitivity.json",scenarios);export("prc_cost_sensitivity.csv",scenarios)
        stage(13,"Analytical hypothetical loss break-even boundaries")
        for part in ("validation","test"):be.extend(break_even(part,proc[part],scenarios))
        check("16 break-even calculations",len(be)==16)
        for row in be:
            r=row["CrossoverMissWeight"]
            if r is not None:check("Break-even identity "+row["Partition"]+" "+row["Comparison"]+" "+str(row["ReviewPerAlertWeight"]),abs(row["DeltaFP"]+r*row["DeltaFN"]+row["ReviewPerAlertWeight"]*row["DeltaAlerts"])<1e-8)
        write("prc_break_even.json",be);export("prc_break_even.csv",be)
        stage(14,"Illustrative constrained review workload")
        for part in ("validation","test"):caps.extend(capacity_scenarios(part,proc[part]))
        check("36 capacity scenarios",len(caps)==36 and all(r["ExcessAlerts"]==max(0,r["RequiredAlerts"]-r["HypotheticalReviewSlots"]) for r in caps))
        write("prc_review_capacity.json",caps);export("prc_review_capacity.csv",caps)
        stage(15,"Probability reliability and temporal generalization")
        oldcal=load(current(hdir/"prc_calibration.json","56H calibration"))
        cal=[];general=[]
        for part in ("validation","test"):
            y=frames["prc"][part].target.to_numpy();r=predictions["prc"][part]
            for label,prob,met in [("Selected",r["Probability"],r["SelectedMetrics"]),("Baseline",r["BaselineProbability"],r["BaselineMetrics"])]:
                idx=np.minimum((10*prob).astype(int),9);bins=[]
                for i in range(10):
                    m=idx==i;n=int(m.sum())
                    bins.append(dict(Bin=i,N=n,MeanProbability=float(prob[m].mean()) if n else None,ObservedRate=float(y[m].mean()) if n else None))
                ece=sum(b["N"]*abs(b["MeanProbability"]-b["ObservedRate"]) for b in bins if b["N"])/len(y)
                check(part+" "+label+" calibration count",sum(b["N"] for b in bins)==len(y))
                if part=="test":check(label+" 56H ECE",math.isclose(ece,oldcal[label]["ECE"],abs_tol=1e-12))
                cal.append(dict(Partition=part,Policy=label,ECE=ece,Brier=met["Brier"],MeanProbability=met["MeanProbability"],ObservedRate=met["Prevalence"],Bins=bins,OperationalApproval=False))
        for dep in DEPS:
            for label in ("SelectedMetrics","BaselineMetrics"):
                a=predictions[dep]["validation"][label];b=predictions[dep]["test"][label]
                for k in LEGACY[dep]:
                    if k!="Confusion":general.append(dict(Department=dep,Policy=label,Metric=k,Validation=a[k],Test=b[k],TestMinusValidation=b[k]-a[k]))
        write("prc_probability_reliability.json",cal);export("prc_probability_reliability.csv",[{k:v for k,v in r.items() if k!="Bins"} for r in cal])
        write("generalization_comparison.json",general);export("generalization_comparison.csv",general)
        stage(16,"Manufacturing directional error and illustrative tolerances")
        for part in ("validation","test"):
            y=frames["mfg"][part].target.to_numpy();r=predictions["mfg"][part]
            s=manufacturing_diagnostics(y,r["Prediction"]);b=manufacturing_diagnostics(y,r["BaselinePrediction"])
            mfg[part]=dict(Selected=s,Baseline=b)
            check(part+" directional error accounting",s==b and s["UnderCount"]+s["OverCount"]+s["ExactCount"]==len(y) and math.isclose(s["MAE"],s["MeanUnderDaysAll"]+s["MeanOverDaysAll"],abs_tol=1e-10) and math.isclose(s["Bias"],s["MeanOverDaysAll"]-s["MeanUnderDaysAll"],abs_tol=1e-10))
            rr=tolerance_rows(part,y,r["Prediction"],r["BaselinePrediction"]);tols.extend(rr)
            for label in ("FrozenSelected","TrainingMedian"):
                vv=[x["WithinTolerance"] for x in rr if x["Policy"]==label]
                check(part+" "+label+" monotone tolerance coverage",vv==sorted(vv))
        check("24 manufacturing tolerance rows",len(tols)==24)
        write("mfg_directional_error.json",mfg);export("mfg_directional_error.csv",[dict(Partition=p,Policy=k,**v) for p,ps in mfg.items() for k,v in ps.items()])
        write("mfg_tolerance_coverage.json",tols);export("mfg_tolerance_coverage.csv",tols)
        stage(17,"Asymmetric manufacturing duration error burden")
        for part in ("validation","test"):
            y=frames["mfg"][part].target.to_numpy();r=predictions["mfg"][part]
            s,b,rows=manufacturing_scenarios(part,y,r["Prediction"],r["BaselinePrediction"])
            check(part+" independent duration burden",s==mfg[part]["Selected"] and b==mfg[part]["Baseline"] and len(rows)==7 and all(x["SelectedMinusBaseline"]==0 for x in rows))
            asym.extend(rows)
        check("14 hypothetical manufacturing scenarios",len(asym)==14)
        write("mfg_asymmetric_loss.json",asym);export("mfg_asymmetric_loss.csv",asym)
        stage(18,"Monthly operational diagnostics with completed-cohort safeguards")
        for dep in DEPS:
            for part in ("validation","test"):
                f=frames[dep][part];r=predictions[dep][part]
                pp=policies_by_part[part] if dep=="prc" else {"FrozenSelected":r["Prediction"],"TrainingMedian":r["BaselinePrediction"]}
                rr=monthly_summary(dep,part,f,pp);months.extend(rr)
                for policy in pp:check(dep+" "+part+" "+policy+" monthly population",sum(x["N"] for x in rr if x["Policy"]==policy)==len(f))
        check("Sparse and incomplete monthly cohort safeguards",all((x["Status"]=="ASSESSED")== (x["N"]>=MIN_GROUP) and x["IncompleteCalendarMonth"]==(x["PredictionMonth"]==CUTOFF[:7]) for x in months))
        write("monthly_operational_diagnostics.json",months);export("monthly_operational_diagnostics.csv",months)
        stage(19,"Non-compensatory operational readiness")
        p=predictions["prc"]["test"];m=predictions["mfg"]["test"]
        gates=readiness_register(p["SelectedMetrics"],p["BaselineMetrics"],m["SelectedMetrics"],m["BaselineMetrics"])
        check("22 operational readiness controls documented",len(gates)==22 and len({(r["Department"],r["Gate"]) for r in gates})==22)
        for dep in DEPS:
            check(dep+" operational gate blocked",any(not r["Established"] and r["RequiredForOperationalUse"] for r in gates if r["Department"]==dep) and all(not r["OperationalApproval"] for r in gates if r["Department"]==dep))
        write("operational_readiness_register.json",gates);export("operational_readiness_register.csv",gates)
        stage(20,"Eight departmental decision-support recommendations")
        advice=[
            ("fin","Finance","Review authenticated historical cash and ledger patterns; reconcile to approved definitions.","No liquidity forecast or certified financial benefit."),
            ("sales","Sales and Commercial","Review historical demand and customer/order patterns with descriptive cohort reporting.","No individual prediction or revenue uplift claim."),
            ("prc","Procurement","Preserve descriptive delivery reporting; capture order-time commitments and revisions, then prospectively compare approved alert workflows.","No supplier risk ranking or automatic intervention."),
            ("mfg","Manufacturing","Investigate release-time routing, quantity, capacity, and censored work orders; benchmark against simple duration references.","No scheduling, capacity allocation or individualized prediction."),
            ("inv","Inventory","Reconcile stock movements and availability; distinguish projected from observed shortages.","No validated shortage forecast or automated replenishment."),
            ("hr","Human Resources","Use aggregate workforce and attendance diagnostics with access and privacy controls.","No individual employee predictions or performance ranking."),
            ("payroll","Payroll","Continue aggregate payroll reconciliation and exception review by authorized personnel.","No individual fraud or wage decision model."),
            ("service","Service Management","Review historical service workload and recorded billable hours with approved definitions.","No service profit forecast or employee ranking.")]
        feas=back/PINS[9][0]/PINS[9][1]
        recommendations=[]
        for d,title,action,restriction in advice:
            # Link each recommendation to its own authenticated feasibility report.
            source=current(feas/f"{d}_feasibility.json",d+" department feasibility")
            source_profile=load(source)
            check(d+" feasibility profile present",isinstance(source_profile,dict) and bool(source_profile))
            recommendations.append(dict(Department=d,DepartmentName=title,Recommendation=action,Restriction=restriction,
              EvidenceArchive=str(feas),EvidenceSummary_SHA256=pins[feas/"summary.json"],
              EvidenceReport=source.name,EvidenceReport_SHA256=pins[source],
              PredictiveModelAssessed=d in DEPS,OperationalApproval=False,ProposedActionOnly=True))
        check("Eight department coverage",{r["Department"] for r in recommendations}==set(EIGHT) and sum(r["PredictiveModelAssessed"] for r in recommendations)==2)
        write("department_recommendations.json",recommendations);export("department_recommendations.csv",recommendations)
        stage(21,"Risk register and proposed staged adoption requirements")
        risks=[
          ("As-of leakage or revisions","Data owner","Immutable prediction-time values and source replay"),
          ("Completed-only selection","Analytics lead","Prospective cohort definition and censoring protocol"),
          ("Weak procurement discrimination and calibration","Procurement owner","Prespecified metric and utility targets; new prospective validation"),
          ("Constant manufacturing model and underprediction","Manufacturing owner","Release-time feature audit and prospective baseline improvement"),
          ("Unmeasured financial utility","Finance owner","Approved unit costs and measured intervention outcomes"),
          ("Unknown staffing and workflow capacity","Operations owner","Document capacity, review timing and escalation"),
          ("Privacy and inappropriate individual ranking","Data governance owner","Access, purpose limitation and review controls"),
          ("Model drift and release governance","Technical and business owners","Monitoring, audit trails, change control, rollback and separate approval")]
        riskrows=[dict(Risk=r,ProposedResponsibleRole=o,RequiredEvidence=e,Status="OPEN",ActualOwnerApproval=False) for r,o,e in risks]
        check("Eight distinct open risks",len({r["Risk"] for r in riskrows})==8 and all(r["Status"]=="OPEN" for r in riskrows))
        write("operational_risk_register.json",riskrows);export("operational_risk_register.csv",riskrows)
        write("prospective_adoption_plan.json",dict(Approved=False,Stages=[
            "Resolve source availability and censoring; independently verify data.",
            "Obtain approval for a new prospective protocol, metrics, cost weights, workflow and comparison practice before fitting.",
            "Under separate authorization only, develop and freeze any new models using proper chronological separation.",
            "Validate on a new prospective cohort without holdout tuning; assess uncertainty and representativeness.",
            "If all gates pass, separately approve a monitored limited trial with human oversight, actual utility measurement and rollback.",
            "Repeat independent governance review before any wider operational or public release."],NoTrialAuthorized=True))
        stage(22,"Professional high-resolution PNG and SVG visualizations")
        figs=make_figures(out,proc,scenarios,caps,mfg,asym,tols,months,register)
        check("Seven complete PNG and SVG pairs",len(figs)==7 and all((out/f[k]).stat().st_size>0 for f in figs for k in ("PNG","SVG")))
        write("figure_register.json",figs)
        stage(23,"Consolidated business findings and analytical handover")
        pt=proc["test"]["FrozenSelected"];pb=proc["test"]["TrainingPrior"];mt=mfg["test"]["Selected"]
        findings=dict(Procurement=dict(CompletedTestOrders=pt["N"],LateOrders=pt["ActualLate"],Alerts=pt["Alerts"],MissedLateOrders=pt["FN"],LateCapture=pt["RetrospectiveLateCapture"],ReferenceAlerts=pb["Alerts"],ReferenceMissedLateOrders=pb["FN"],
          ROC_AUC=p["SelectedMetrics"]["ROC_AUC"],SelectedBrier=p["SelectedMetrics"]["Brier"],BaselineBrier=p["BaselineMetrics"]["Brier"],
          Assessment="Weak discrimination and poor calibration; review reduction trades off missed late outcomes. No approved intervention or business value."),
          Manufacturing=dict(CompletedTestOrders=mt["N"],ConstantPredictionDays=mt["PredictedMean"],MAE=mt["MAE"],Bias=mt["Bias"],R2=m["SelectedMetrics"]["R2"],
          TotalUnderpredictionDays=mt["TotalUnderDays"],TotalOverpredictionDays=mt["TotalOverDays"],
          Assessment="Exactly equivalent to training median; no incremental predictive performance across any specified asymmetry weight."),
          Limitations=["Normalized hypothetical weights only; not monetary amounts, savings, ROI, or intervention effectiveness.",
            "No-alert and training-prior references are arithmetic comparators, not approved current practices.",
            "Observed completed-only cohorts and cutoff censoring do not represent all initiated orders.",
            "Previously explored holdout; no external or prospective validation and no independent verification of historical availability.",
            "No optimized threshold, selected scenario, ranking, new predictions, or operational deployment.",
            "Review slots are cohort-level illustrations, not staffing estimates or simulated queue performance."],
          TechnicalAssessmentIsNotOperationalApproval=True,FinancialBenefitsCertified=0,OperationalModelApproved=False)
        write("business_findings.json",findings)
        write("decision_support_handover.json",dict(Stage="56J",NextStage="56K (technical review only)",Models=MODELS,
          Rows={"Validation":5825,"Test":7495},CSVExports=sorted(k for k in manifest if k.endswith(".csv")),
          ImportGuidance="Import aggregate CSVs into Excel or Power BI as retrospective diagnostic tables only; preserve units, denominator, partition and governance flags. Do not join in a way that multiplies cohort totals.",
          NoCurrency=True,NoChosenOperatingPoint=True,ModelTrainingAuthorized=False,NewInferencePerformed=False,
          OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        check("Business findings preserve restrictions",findings["FinancialBenefitsCertified"]==0 and findings["OperationalModelApproved"] is False)
        stage(24,"Production and historical preservation; Stage 56K technical readiness")
        preservation=dict(Production_Unchanged=sha(db)==before==BASE,NoExitSidecars=not sidecars(db),
             Historical_Unchanged=all(sha(p)==h for p,h in pins.items()),HistoricalFilesRechecked=len(pins),
             DatabaseWriteOperations=0,ModelsTrained=0,NewInferencePerformed=False)
        for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged"):check(k,preservation[k])
        check("All current controls passed",all(r["Passed"] for r in controls))
        write("preservation.json",preservation)
        write("stage56K_readiness.json",dict(Ready_For_Stage56K=True,Decision_Support_Assessment_Passed=True,
             ModelsAssessed=2,OperationalModelApproved=False,DeploymentAuthorized=False,FinancialBenefitsCertified=0,
             HealthScoringAuthorized=False,ModelTrainingAuthorized=False,PublicReleaseApproved=False))
        completed_phases.append(active_phase);active_phase=0;ready=True
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}";print("EXECUTION ERROR:",error,flush=True);traceback.print_exc()
    finally:
        if conn is not None:conn.close()
        final_prod=None
        try:
            final_prod=sha(db) if db.is_file() else None
            preserved=dict(Production_Unchanged=before is not None and before==final_prod==BASE,NoExitSidecars=not sidecars(db),
               Historical_Unchanged=len(pins)==617 and all(p.is_file() and sha(p)==h for p,h in pins.items()),
               HistoricalFilesRechecked=len(pins),DatabaseWriteOperations=0,ModelsTrained=0,NewInferencePerformed=False)
            if not all(preserved[k] for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged")):
                ready=False;error=(error+"; " if error else "")+"Final preservation check failed or incomplete"
            if not ready:
                write("preservation.json",preserved)
                write("stage56K_readiness.json",dict(Ready_For_Stage56K=False,Decision_Support_Assessment_Passed=False,
                     OperationalModelApproved=False,DeploymentAuthorized=False,PublicReleaseApproved=False))
        except Exception as exc:
            ready=False;error=(error+"; " if error else "")+"Final preservation error: "+repr(exc)
            write("stage56K_readiness.json",dict(Ready_For_Stage56K=False,Decision_Support_Assessment_Passed=False,
                  OperationalModelApproved=False,DeploymentAuthorized=False,PublicReleaseApproved=False))
        write("controls.json",controls)
        summary=dict(Script="56J",Version="1.0",Controls_Assessed=len(controls),Controls_Passed=sum(r["Passed"] for r in controls),
            Controls_Failed=sum(not r["Passed"] for r in controls),Decision_Support_Assessment_Passed=ready,Ready_For_Stage56K=ready,
            Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=report_count,Historical_Controls_Registered=historical_controls,
            Historical_Summaries_Authenticated=len(summaries),Phases_Completed=len(completed_phases),
            Departments_Assessed=8 if ready else 0,Predictive_Datasets=2 if ready else 0,Models_Assessed=2 if ready else 0,
            Validation_Records_Reconciled=5825 if ready else 0,Test_Records_Reconciled=7495 if ready else 0,
            Hypothetical_Procurement_Cost_Scenarios=len(scenarios),Hypothetical_Manufacturing_Cost_Scenarios=len(asym),
            Production_SHA256=final_prod,Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,
            Model_Training_Authorized=False,Models_Trained=0,New_Model_Inference_Performed=False,Model_Tuning_Performed=False,
            Test_Reselection_Performed=False,Holdout_Previously_Explored=True,Historical_Availability_Verified=False,
            Financial_Benefits_Certified=0,Causal_Claims_Authorized=False,Operational_Model_Approved=False,
            Deployment_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,
            Execution_Error=error,Archive=str(out),Report_SHA256=dict(sorted(manifest.items())))
        sp=out/"summary.json";sp.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2,ensure_ascii=False));print("Summary SHA256:",sha(sp),flush=True)
    return 0 if ready else 1

if __name__=="__main__":
    raise SystemExit(main())
