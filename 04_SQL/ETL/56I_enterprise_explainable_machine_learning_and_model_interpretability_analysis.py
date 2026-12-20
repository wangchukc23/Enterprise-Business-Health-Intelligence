"""Script 56I | Enterprise explainable machine learning and model interpretability analysis.
Frozen retrospective models only. No retraining, threshold search, model selection,
recalibration, causal interpretation, operational approval, or database writes.
Use the exact Script 56G machine-learning environment.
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
  'Ready_For_Stage56I')]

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


def independent_inference(dep, model, frame):
    """Reconstruct inference directly from authenticated fitted numeric parameters."""
    import numpy as np
    steps=model.named_steps
    X=frame[FEATURES].to_numpy(dtype=float)
    X=np.where(np.isnan(X),steps["impute"].statistics_,X)
    scaler=steps["scale"]
    X=(X-scaler.mean_)/scaler.scale_
    estimator=steps["model"]
    if dep=="prc":
        z=X @ estimator.coef_[0] + estimator.intercept_[0]
        prob=np.exp(-np.logaddexp(0.,-z))
        return (prob>.5).astype(int),prob
    constant=float(np.asarray(estimator.constant_).reshape(-1)[0])
    return np.full(len(X),constant),None


def fixed_predictions(dep, model, frame):
    import numpy as np
    X=frame[FEATURES]
    pred=np.asarray(model.predict(X))
    prob=None
    if dep=="prc":
        if list(model.classes_) != [0,1]:
            raise ValueError("Unexpected class order")
        prob=np.asarray(model.predict_proba(X)[:,1])
        # sklearn binary class prediction selects class 0 on exact probability ties.
        if not np.array_equal(pred,(prob>.5).astype(int)):
            raise ValueError("Frozen classification decision inconsistent with 0.5 threshold")
    manual,manual_prob=independent_inference(dep,model,frame)
    if not np.array_equal(pred,manual):
        raise ValueError("Independent numeric inference disagrees with model predictions")
    if dep=="prc" and not np.allclose(prob,manual_prob,rtol=1e-10,atol=1e-12):
        raise ValueError("Independent logistic inference disagrees with probabilities")
    return pred,prob

REPEATS=20
SEED=56100
GROUPS={"Calendar jointly":FEATURES[:3],"History jointly":FEATURES[3:]}
MIN_GROUP=30


def sigmoid(z):
    import numpy as np
    return np.exp(-np.logaddexp(0.,-np.asarray(z,dtype=float)))


def standardized(model,frame):
    import numpy as np
    x=frame[FEATURES].to_numpy(dtype=float)
    imp=model.named_steps["impute"]
    scaler=model.named_steps["scale"]
    filled=np.where(np.isnan(x),imp.statistics_,x)
    return (filled-scaler.mean_)/scaler.scale_


def coefficient_register(model):
    import numpy as np
    est=model.named_steps["model"]
    scaler=model.named_steps["scale"]
    imp=model.named_steps["impute"]
    b=np.asarray(est.coef_[0],dtype=float)
    def exp_or_none(x):
        return float(math.exp(x)) if -745 < x < 709 else None
    rows=[]
    for j,f in enumerate(FEATURES):
        raw=b[j]/scaler.scale_[j]
        rows.append(dict(Feature=f,StandardizedCoefficient=float(b[j]),
            OddsRatioPerScalerUnit=exp_or_none(float(b[j])),
            RawUnitCoefficient=float(raw),OddsRatioPerRawUnit=exp_or_none(float(raw)),
            TrainingImputationMedian=float(imp.statistics_[j]),TrainingMean=float(scaler.mean_[j]),
            TrainingScale=float(scaler.scale_[j]),TrainingVariance=float(scaler.var_[j]),
            Direction="POSITIVE" if b[j]>0 else "NEGATIVE" if b[j]<0 else "ZERO",
            Interpretation="Fitted conditional association; not a causal effect or inference about population significance."))
    return dict(InterceptStandardized=float(est.intercept_[0]),
                RawImputedIntercept=float(est.intercept_[0]-np.dot(b,scaler.mean_/scaler.scale_)),
                ReferenceProbabilityAtTrainingMean=float(sigmoid(est.intercept_[0])),
                Coefficients=rows,ScaleNote="One scaler unit is training SD for varying features, otherwise scale=1; raw unit odds ratios are mathematical, not necessarily feasible changes.")


def exact_attributions(z,b,intercept,ref):
    """Exact coalition Shapley values in probability space, relative to ONE fixed point.

    Coalition values replace excluded standardized components with ref, not a conditional
    expectation or population distribution. Off-support hybrids are possible. No SHAP
    package, empirical-background SHAP, causal or intervention claim.
    """
    import numpy as np
    z=np.asarray(z,float);b=np.asarray(b,float);ref=np.asarray(ref,float)
    if z.ndim!=2 or b.shape!=(z.shape[1],) or ref.shape!=b.shape or not np.isfinite(z).all():
        raise ValueError("Invalid attribution inputs")
    d=z.shape[1]
    if not 1<=d<=10:
        raise ValueError("Exact coalition enumeration supports 1–10 features")
    ref_logit=float(intercept+ref@b)
    delta=(z-ref)*b
    num=1<<d
    values=np.empty((num,len(z)),float)
    values[0]=sigmoid(ref_logit)
    for mask in range(1,num):
        included=[k for k in range(d) if mask&(1<<k)]
        values[mask]=sigmoid(ref_logit+delta[:,included].sum(axis=1))
    shap=np.zeros_like(delta)
    for i in range(d):
        for mask in range(num):
            if mask&(1<<i):continue
            k=mask.bit_count()
            weight=math.factorial(k)*math.factorial(d-k-1)/math.factorial(d)
            shap[:,i]+=weight*(values[mask|(1<<i)]-values[mask])
    return dict(LogitReference=ref_logit,ProbabilityReference=float(values[0,0]),
                LogitContributions=delta,ProbabilityContributions=shap,Probability=values[-1],
                Logit=ref_logit+delta.sum(axis=1),Coalitions=num)


def aggregate_contributions(dep,part,ref_name,at):
    import numpy as np
    rows=[]
    for j,f in enumerate(FEATURES):
        l=at["LogitContributions"][:,j];p=at["ProbabilityContributions"][:,j]
        rows.append(dict(Department=dep,Partition=part,Reference=ref_name,Feature=f,N=len(l),
              MeanLogit=float(l.mean()),MeanAbsLogit=float(np.abs(l).mean()),
              MeanProbabilityContribution=float(p.mean()),MeanAbsProbabilityContribution=float(np.abs(p).mean()),
              P05ProbabilityContribution=float(np.quantile(p,.05)),P50ProbabilityContribution=float(np.median(p)),
              P95ProbabilityContribution=float(np.quantile(p,.95)),PositiveContributionRate=float((p>0).mean()),
              NegativeContributionRate=float((p<0).mean())))
    order=sorted(rows,key=lambda x:(-x["MeanAbsProbabilityContribution"],x["Feature"]))
    for i,r in enumerate(order,1):r["DescriptiveRank"]=i
    return rows


def perturbation(model,dep,frame,groups,repeats=REPEATS):
    """Frozen validation-only permutation diagnostics; no fitting or reselection."""
    import numpy as np
    from sklearn import metrics as sk
    X=frame[FEATURES].copy()
    y=frame.target.to_numpy()
    basep=model.predict(X)
    if dep=="prc":
        baseprob=model.predict_proba(X)[:,1]
        original=dict(ROC_AUC=float(sk.roc_auc_score(y,baseprob)),
              BalancedAccuracy=float(sk.balanced_accuracy_score(y,basep)),
              Brier=float(sk.brier_score_loss(y,baseprob)))
    else:original=dict(MAE=float(sk.mean_absolute_error(y,basep)))
    out=[];summary=[]
    for name,cols in groups.items():
        rows=[]
        for i in range(repeats):
            # Identical deterministic permutation indices across groups enable comparisons.
            rng=np.random.default_rng(SEED+i)
            idx=rng.permutation(len(X))
            perm=X.copy()
            for col in cols:
                perm[col]=X[col].iloc[idx].to_numpy(copy=True)
            pred=model.predict(perm)
            if dep=="prc":
                prob=model.predict_proba(perm)[:,1]
                values=dict(AUCDecrease=original["ROC_AUC"]-float(sk.roc_auc_score(y,prob)),
                           BalancedAccuracyDecrease=original["BalancedAccuracy"]-float(sk.balanced_accuracy_score(y,pred)),
                           BrierIncrease=float(sk.brier_score_loss(y,prob))-original["Brier"])
                difference=float(np.max(np.abs(prob-baseprob)))
            else:
                values=dict(MAEIncrease=float(sk.mean_absolute_error(y,pred))-original["MAE"])
                difference=float(np.max(np.abs(pred-basep)))
            row=dict(Department=dep,Group=name,Features="|".join(cols),Repeat=i+1,Seed=SEED+i,
                     MaxAbsolutePredictionChange=difference,**values)
            rows.append(row);out.append(row)
        for key in values:
            x=np.array([r[key] for r in rows])
            summary.append(dict(Department=dep,Group=name,Features="|".join(cols),Metric=key,
                Repeats=repeats,Mean=float(x.mean()),SD=float(x.std(ddof=1)) if repeats>1 else 0.,
                P05=float(np.quantile(x,.05)),Median=float(np.median(x)),P95=float(np.quantile(x,.95)),
                Minimum=float(x.min()),Maximum=float(x.max()),
                Note="Conditional on this fixed validation set; repeat spread is not a sampling confidence interval."))
    return original,out,summary


def dependence(frame,dep,part):
    import numpy as np
    import pandas as pd
    rows=[]
    for i,f in enumerate(FEATURES):
        for g in FEATURES[i+1:]:
            a=frame[[f,g]].dropna()
            ok=len(a)>=MIN_GROUP and a[f].nunique()>1 and a[g].nunique()>1
            pearson=float(a[f].corr(a[g])) if ok else None
            spearman=float(a[f].corr(a[g],method="spearman")) if ok else None
            if pearson is not None and not math.isfinite(pearson):pearson=None
            if spearman is not None and not math.isfinite(spearman):spearman=None
            rows.append(dict(Department=dep,Partition=part,FeatureA=f,FeatureB=g,N=len(a),
                 Pearson=pearson,Spearman=spearman,HighDependence=any(abs(v)>=.7 for v in (pearson,spearman) if v is not None)))
    return rows


def empirical_strata(frame,dep,part,pred,prob):
    """Observed strata only; never set or change features to construct causal effects."""
    import numpy as np
    grouping=[("CalendarMonth",str(v),frame.calendar_month.eq(v).to_numpy()) for v in sorted(frame.calendar_month.unique())]
    c=frame.entity_prior_completed
    grouping.extend([("PriorCompleted",lab,mask.to_numpy()) for lab,mask in
                   [("0",c.eq(0)),("1-9",c.between(1,9)),("10-49",c.between(10,49)),("50+",c.ge(50))]])
    h=frame.entity_prior_mean_target
    grouping.append(("PriorMeanTarget","missing",h.isna().to_numpy()))
    edges=[0,.25,.5,.75,1.0000001] if dep=="prc" else [0,7,14,30,float("inf")]
    for i in range(4):
        grouping.append(("PriorMeanTarget",f"[{edges[i]},{edges[i+1]})",((h>=edges[i])&(h<edges[i+1])).to_numpy()))
    rows=[]
    for group,level,mask in grouping:
        n=int(mask.sum())
        row=dict(Department=dep,Partition=part,Group=group,Level=level,N=n,Status="ASSESSED" if n>=MIN_GROUP else "INSUFFICIENT_SUPPORT")
        if n>=MIN_GROUP:
            row.update(MeanObservedTarget=float(frame.target.to_numpy()[mask].mean()),
                       MeanPrediction=float(pred[mask].mean()),
                       MeanProbability=None if prob is None else float(prob[mask].mean()))
        rows.append(row)
    return rows


def temporal_attribution(frame,part,at):
    import numpy as np
    month=frame.prediction_date.str.slice(0,7)
    rows=[]
    for m in sorted(month.unique()):
        q=month.eq(m).to_numpy()
        n=int(q.sum())
        for j,f in enumerate(FEATURES):
            d=at["ProbabilityContributions"][q,j]
            rows.append(dict(Partition=part,Month=m,Feature=f,N=n,
                IncompleteCalendarMonth=m==CUTOFF[:7],Status="ASSESSED" if n>=MIN_GROUP else "INSUFFICIENT_SUPPORT",
                MeanProbabilityContribution=float(d.mean()) if n>=MIN_GROUP else None,
                MeanAbsProbabilityContribution=float(np.abs(d).mean()) if n>=MIN_GROUP else None))
    return rows


def self_test():
    import numpy as np
    import itertools
    z=np.array([[1.,-2.,0.],[0.,0.,0.],[-1.,2.,3.]])
    b=np.array([.5,-.7,0.]);a=-.1;ref=np.zeros(3)
    at=exact_attributions(z,b,a,ref)
    assert np.allclose(at["Logit"],a+z@b)
    assert np.allclose(at["Probability"],sigmoid(a+z@b))
    assert np.allclose(at["ProbabilityReference"]+at["ProbabilityContributions"].sum(axis=1),at["Probability"])
    assert np.allclose(at["ProbabilityContributions"][:,2],0)
    brute=np.zeros_like(z)
    for order in itertools.permutations(range(3)):
        x=np.tile(ref,(len(z),1));prev=sigmoid(a+x@b)
        for i in order:
            x[:,i]=z[:,i];new=sigmoid(a+x@b);brute[:,i]+=new-prev;prev=new
    assert np.allclose(brute/math.factorial(3),at["ProbabilityContributions"],rtol=1e-12,atol=1e-12)
    zero=exact_attributions(z,np.zeros(3),a,ref)
    assert np.allclose(zero["ProbabilityContributions"],0)
    y=np.array([0,0,1,1]);p=np.array([0,1,0,1]);prob=np.array([.1,.8,.4,.9])
    m=classification(y,p,prob);assert crosscheck("prc",y,p,prob,m)
    assert len(PINS)==17 and sum(x[3] for x in PINS)==546 and sum(x[4] for x in PINS)==13151
    assert not safe_name("../summary.json") and safe_name("controls.json")
    print("56I exact coalition, independent permutation-order, null-player, metric and historical-register self-tests PASSED (no fits).")


def make_figures(out,coef,global_rows,local_rows,permutation_rows,sensitivity,temporal,manufacturing,register):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.titleweight":"bold","figure.facecolor":"white"})
    teal="#087E8B";navy="#163B64";red="#C65B35";gray="#8998A7";light="#DBE9F0"
    labels={"calendar_month":"Calendar month","weekday":"Weekday","elapsed_days":"Elapsed days",
        "entity_prior_completed":"Prior completed count","entity_prior_mean_target":"Prior mean target",
        "entity_history_missing":"History missing"}
    figs=[]
    def emit(fig,name,description):
        fig.tight_layout(pad=1.6)
        for ext in ("png","svg"):
            p=out/f"{name}.{ext}";fig.savefig(p,dpi=300,bbox_inches="tight");register(p)
        plt.close(fig);figs.append(dict(Figure=name,PNG=name+".png",SVG=name+".svg",Description=description,DPI=300))
    r=sorted(coef["Coefficients"],key=lambda x:x["StandardizedCoefficient"])
    fig,ax=plt.subplots(figsize=(9,5))
    ax.barh([labels[x["Feature"]] for x in r],[x["StandardizedCoefficient"] for x in r],
            color=[teal if x["StandardizedCoefficient"]>=0 else red for x in r])
    ax.axvline(0,c=gray,lw=1);ax.set(xlabel="Log-odds change per training scaler unit",title="Procurement | Frozen logistic coefficients")
    ax.grid(axis="x",alpha=.15);emit(fig,"prc_coefficients","Signed standardized coefficient estimates, not causal effects")
    fig,ax=plt.subplots(figsize=(9,5.2));x=np.arange(len(FEATURES))
    for i,part in enumerate(("validation","test")):
        lookup={r["Feature"]:r for r in global_rows if r["Partition"]==part and r["Reference"]=="training_mean"}
        vals=[100*lookup[f]["MeanAbsProbabilityContribution"] for f in FEATURES]
        ax.barh(x+(i-.5)*.34,vals,height=.31,color=teal if i==0 else navy,label=part.capitalize())
    ax.set(yticks=x,yticklabels=[labels[f] for f in FEATURES],xlabel="Mean absolute contribution (percentage points)",title="Procurement | Global probability attributions")
    ax.legend();ax.grid(axis="x",alpha=.15);emit(fig,"prc_global_attribution","Single-reference, exact coalition attribution; validation/test descriptive comparison")
    cases=[x for x in local_rows if x["Partition"]=="test"]
    fig,axes=plt.subplots(1,len(cases),figsize=(4.2*len(cases),5.4),sharey=True,sharex=True,squeeze=False)
    for ax,r in zip(axes[0],cases):
        vv=[100*r["ProbabilityContributions"][f] for f in FEATURES]
        ax.barh(np.arange(len(FEATURES)),vv,color=[teal if v>=0 else red for v in vv]);ax.axvline(0,c=gray)
        ax.set(yticks=np.arange(len(FEATURES)),yticklabels=[labels[f] for f in FEATURES],
               xlabel="Contribution (pp)",title=f"{r['Case']} score\nRef {100*r['ReferenceProbability']:.1f}% → {100*r['PredictedProbability']:.1f}%")
        ax.grid(axis="x",alpha=.13)
    fig.suptitle("Procurement | Retrospective local explanations",fontweight="bold")
    emit(fig,"prc_local_attributions","Deterministic low/median/high score examples; no operational ranking")
    rr=[r for r in permutation_rows if r["Department"]=="prc" and r["Metric"]=="AUCDecrease"]
    fig,ax=plt.subplots(figsize=(9.8,6));rr=sorted(rr,key=lambda x:x["Mean"])
    y=np.arange(len(rr));mean=np.array([r["Mean"] for r in rr]);ax.barh(y,mean,color=[navy if r["Group"] in GROUPS else teal for r in rr],alpha=.9)
    ax.hlines(y,[r["P05"] for r in rr],[r["P95"] for r in rr],color=red,lw=2)
    ax.axvline(0,c=gray,lw=1);ax.set(yticks=y,yticklabels=[labels.get(r["Group"],r["Group"]) for r in rr],
           xlabel="ROC-AUC decrease after permutation",title="Procurement | Validation permutation diagnostics")
    ax.grid(axis="x",alpha=.15);emit(fig,"prc_permutation_importance","20 repeat means and 5th–95th percentiles; not inferential confidence intervals")
    fig,ax=plt.subplots(figsize=(9,5));x=np.arange(len(FEATURES))
    rr={r["Feature"]:r for r in sensitivity if r["Partition"]=="test"}
    ax.barh(x-.17,[100*rr[f]["MeanReferenceImportance"] for f in FEATURES],height=.3,color=teal,label="Training mean reference")
    ax.barh(x+.17,[100*rr[f]["MedianReferenceImportance"] for f in FEATURES],height=.3,color=gray,label="Training median reference")
    ax.set(yticks=x,yticklabels=[labels[f] for f in FEATURES],xlabel="Mean absolute contribution (pp)",
           title="Procurement | Test reference sensitivity");ax.legend();ax.grid(axis="x",alpha=.15)
    emit(fig,"prc_reference_sensitivity","Alternative reference changes explanation allocation, not predictions")
    fig,ax=plt.subplots(figsize=(11,5.5))
    for f in FEATURES:
        rr=[r for r in temporal if r["Partition"]=="test" and r["Feature"]==f and r["Status"]=="ASSESSED"]
        ax.plot([r["Month"]+("*" if r["IncompleteCalendarMonth"] else "") for r in rr],
                [100*r["MeanAbsProbabilityContribution"] for r in rr],marker="o",label=labels[f])
    ax.set(ylabel="Mean absolute contribution (pp)",title="Procurement | Explanation stability by prediction month")
    ax.legend(ncol=2,fontsize=9,loc="best");ax.grid(alpha=.15)
    fig.text(.5,.005,"* December is incomplete at the reporting cutoff; completed outcomes only.",ha="center",fontsize=9)
    emit(fig,"prc_temporal_attribution","Observed monthly attribution shifts; no mechanism or causal conclusion")
    fig,ax=plt.subplots(figsize=(8,4.8));x=np.arange(2)
    vals=[manufacturing[p]["ActualMean"] for p in ("validation","test")]
    ax.bar(x-.18,vals,.34,color=navy,label="Actual mean duration")
    ax.bar(x+.18,[manufacturing[p]["ConstantPrediction"] for p in ("validation","test")],.34,color=gray,label="Frozen constant prediction")
    ax.set(xticks=x,xticklabels=["Validation","Test"],ylabel="Cycle duration (days)",title="Manufacturing | Constant-model limitation")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.13),ncol=2,frameon=False);ax.grid(axis="y",alpha=.15);emit(fig,"mfg_constant_model","No feature-dependent prediction; actual mean versus frozen training median")
    return figs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=pathlib.Path,default=ROOT)
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--authorize-retrospective-interpretability",action="store_true",
                    help="Authorize explanation of authenticated frozen models only")
    args=ap.parse_args()
    if args.self_test:
        self_test();return 0
    if not args.authorize_retrospective_interpretability:
        ap.error("Explicit --authorize-retrospective-interpretability is required; no files created.")
    dbdir=args.root.resolve()/"04_SQL"/"Database";back=dbdir/"Backups"
    db=dbdir/"enterprise_business_health.db"
    out=back/"Enterprise_Model_Interpretability_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    controls=[];seen=set();manifest={};pins={};summaries=[];historical_controls=0;report_count=0
    conn=None;before=None;error=None;ready=False;active_phase=0;completed_phases=[]
    explained=[];frames={};models={};replay={};decomp={}
    def stage(n,title):
        nonlocal active_phase
        if active_phase:completed_phases.append(active_phase)
        active_phase=n;print(f"\nPHASE {n}: {title}",flush=True)
    def check(name,condition,detail=None):
        if name in seen:raise RuntimeError("Duplicate control name: "+name)
        seen.add(name);ok=bool(condition)
        row=dict(Control=name,Passed=ok)
        if detail is not None:row["Detail"]=detail
        controls.append(row);print(("PASS " if ok else "FAIL ")+name,flush=True)
        if not ok:raise ValueError(name)
    def write(name,obj):
        p=out/name;p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        manifest[name]=sha(p)
    def register(p):manifest[p.name]=sha(p)
    def export(name,rows):
        import pandas as pd
        f=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
        p=out/name;f.to_csv(p,index=False);register(p)
        check("Export row count "+name,len(pd.read_csv(p))==len(f))
    def authenticate(path,digest):
        key=str(path.relative_to(back))
        check("Safe evidence path "+key,path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(back.resolve()))
        check("SHA256 "+key,sha(path)==digest);pins[path]=digest
    def current(path,label):
        check(label+" hash at use",path in pins and sha(path)==pins[path])
        return path
    try:
        stage(1,"Authentication of 17 historical summaries")
        for folder,run,h,n,ct,flag,gate in PINS:
            p=back/folder/run/"summary.json";authenticate(p,h);s=load(p)
            check(folder+" historical acceptance",s.get(flag) is True and s.get(gate) is True and
                s.get("Controls_Passed")==ct and s.get("Controls_Assessed",ct)==ct and s.get("Controls_Failed")==0 and
                s.get("Production_SHA256")==BASE and s.get("Business_KPIs_Certified")==0 and
                s.get("Public_Release_Approved") is False and s.get("Execution_Error") is None)
            check(folder+" manifest count",len(s["Report_SHA256"])==n);summaries.append(s)
        check("17 historical summaries",len(summaries)==17)
        stage(2,"Authentication of 546 supporting reports")
        historical_sets=[]
        for (folder,run,*_),s in zip(PINS,summaries):
            d=back/folder/run
            for name,h in s["Report_SHA256"].items():
                check(folder+" safe manifest name "+name,safe_name(name) and re.fullmatch("[0-9A-F]{64}",h) is not None)
                authenticate(d/name,h);report_count+=1
            historical_sets.append(load(d/"controls.json"))
        check("563 historical evidence files",len(pins)==563 and report_count==546)
        write("historical_authentication.json",dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()],
                    HistoricalSummaryCount=17,HistoricalReportCount=report_count))
        stage(3,"Historical control register reconciliation")
        roll=[]
        for (folder,run,_,_,ct,*_),rr in zip(PINS,historical_sets):
            check(folder+" prior control set",len(rr)==ct and len({r["Control"] for r in rr})==ct and
                all(r.get("Passed",r.get("Status")=="PASS") is True for r in rr))
            historical_controls+=len(rr);roll.append(dict(Folder=folder,Run=run,Controls=len(rr),Failed=0))
        check("13,151 registered historical controls",historical_controls==13151)
        write("historical_control_register.json",dict(Total=historical_controls,Runs=roll))
        stage(4,"Production fingerprint and read-only safeguard")
        before=sha(db);check("Production baseline",before==BASE)
        check("No entry sidecars",not sidecars(db))
        conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
        conn.execute("PRAGMA query_only=ON");check("Query-only mode",conn.execute("PRAGMA query_only").fetchone()[0]==1)
        conn.execute("BEGIN")
        stage(5,"SQLite integrity and analytical baseline")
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
        stage(6,"Exact Python and machine-learning environment")
        import numpy as np
        import pandas as pd
        import joblib
        from sklearn.pipeline import Pipeline
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.dummy import DummyRegressor
        from sklearn.exceptions import InconsistentVersionWarning
        self_test();check("Mathematical self-tests",True)
        fdir=back/PINS[-3][0]/PINS[-3][1];gdir=back/PINS[-2][0]/PINS[-2][1];hdir=back/PINS[-1][0]/PINS[-1][1]
        expected_env=load(current(gdir/"python_environment.json","56G environment"))
        expected_env["Python"]=expected_env["Python"].split()[0]
        actual_env=environment()
        write("python_environment.json",dict(Expected=expected_env,Observed=actual_env,Executable=sys.executable,
              Platform=platform.platform(),SQLite=sqlite3.sqlite_version,ExactVersionsRequired=True))
        for k,v in expected_env.items():check("Environment "+k,actual_env[k]==v,actual_env[k])
        stage(7,"Frozen model artifact and evaluation governance")
        hs=summaries[-1];gs=summaries[-2]
        check("56H completed evaluation gate",hs["Models_Evaluated"]==2 and hs["Test_Records_Evaluated"]==7495 and
              hs["Phases_Completed"]==24 and hs["Test_Evaluated"] is True and hs["Models_Trained"]==0 and
              hs["Operational_Model_Approved"] is False and hs["Model_Training_Authorized"] is False and
              hs["Deployment_Authorized"] is False and hs["Health_Scoring_Authorized"] is False and
              hs["Historical_Availability_Verified"] is False and hs["Holdout_Previously_Explored"] is True and
              hs["Database_Write_Operations_Performed"]==0)
        check("56G original frozen handover",gs["Models_Trained"]==22 and gs["Deployment_Authorized"] is False and gs["Test_Evaluated"] is False)
        selected=load(current(gdir/"selected_models.json","56G selection"))
        register_h=load(current(hdir/"frozen_model_register.json","56H frozen model register"))
        check("Two original selected models",len(selected)==2 and {r["Department"]:r["Model"] for r in selected}==MODELS)
        check("56H two frozen registrations",len(register_h)==2 and {r["Department"]:r["Model"] for r in register_h}==MODELS)
        model_reg=[]
        for dep in DEPS:
            p=gdir/f"{dep}_selected.joblib";data=p.read_bytes()
            # The actual bytes deserialized must match an independently pinned local report.
            check(dep+" authenticated model bytes",hashlib.sha256(data).hexdigest().upper()==pins[p])
            old=next(r for r in register_h if r["Department"]==dep)
            check(dep+" model register reconciliation",old["SHA256"]==pins[p] and old["FeatureOrder"]==FEATURES and old["SelectionUnchanged"] is True)
            with warnings.catch_warnings():
                warnings.simplefilter("error",InconsistentVersionWarning);model=joblib.load(io.BytesIO(data))
            check(dep+" fitted pipeline",type(model) is Pipeline and list(model.named_steps)==["impute","scale","model"] and
                  list(model.feature_names_in_)==FEATURES and model.n_features_in_==6)
            imp=model.named_steps["impute"];scaler=model.named_steps["scale"];est=model.named_steps["model"]
            check(dep+" fitted preprocessing",type(imp) is SimpleImputer and imp.strategy=="median" and
                  imp.keep_empty_features is True and type(scaler) is StandardScaler and scaler.with_mean and scaler.with_std)
            check(dep+" finite preprocessing parameters",np.isfinite(imp.statistics_).all() and
                  np.isfinite(scaler.mean_).all() and np.isfinite(scaler.scale_).all() and (scaler.scale_>0).all())
            check(dep+" expected estimator", (type(est) is LogisticRegression and est.C==.1 and est.class_weight=="balanced" and
                  est.max_iter==2000 and list(est.classes_)==[0,1] and est.coef_.shape==(1,6) and np.isfinite(est.coef_).all() and np.isfinite(est.intercept_).all())
                  if dep=="prc" else (type(est) is DummyRegressor and est.strategy=="median" and np.isfinite(est.constant_).all()))
            models[dep]=model;model_reg.append(old)
        write("frozen_model_register.json",model_reg)
        stage(8,"Six authenticated dataset partitions and training references")
        recs=[]
        old_parts=load(current(hdir/"dataset_reconciliation.json","56H partition register"))
        for dep in DEPS:
            frames[dep]={};ids=set()
            for i,part in enumerate(PARTS):
                path=current(fdir/f"{dep}_{part}.csv",dep+" "+part+" source")
                f=pd.read_csv(path,dtype={"row_id":str,"prediction_date":str,"outcome_date":str,"partition":str})
                rec=inspect_dataset(f,dep,part,COUNTS[dep][i],check)
                check(dep+" "+part+" partition disjoint",not ids.intersection(f.row_id));ids.update(f.row_id)
                old=next(r for r in old_parts if r["Department"]==dep and r["Partition"]==part)
                check(dep+" "+part+" 56H source reconciliation",old["Rows"]==len(f) and old["SHA256"]==pins[path] and old["First"]==rec["First"] and old["Last"]==rec["Last"])
                rec["SHA256"]=pins[path];recs.append(rec);frames[dep][part]=f
            X=frames[dep]["train"][FEATURES].to_numpy(dtype=float)
            med=np.array([np.nanmedian(X[:,i]) if np.isfinite(X[:,i]).any() else 0. for i in range(6)])
            filled=np.where(np.isnan(X),med,X)
            imp=models[dep].named_steps["impute"];s=models[dep].named_steps["scale"]
            check(dep+" frozen imputation training reconciliation",np.allclose(imp.statistics_,med,rtol=1e-9,atol=1e-9))
            check(dep+" frozen scaler training reconciliation",np.allclose(s.mean_,filled.mean(axis=0),rtol=1e-9,atol=1e-9) and
                  np.allclose(s.var_,filled.var(axis=0),rtol=1e-9,atol=1e-9) and np.asarray(s.n_samples_seen_).min()==len(X))
        write("dataset_reconciliation.json",recs);export("dataset_reconciliation.csv",recs)
        stage(9,"Archived validation and test prediction replay")
        replay_results=[]
        for dep in DEPS:
            replay[dep]={}
            for part,d in [("validation",gdir),("test",hdir)]:
                f=frames[dep][part]
                path=current(d/f"{dep}_{part}_predictions.csv",dep+" "+part+" archived predictions")
                old=pd.read_csv(path,dtype={"row_id":str});p,prob=fixed_predictions(dep,models[dep],f)
                check(dep+" "+part+" ID/target reconciliation",len(f)==len(old) and np.array_equal(f.row_id,old.row_id) and np.array_equal(f.target,old.target))
                if part=="test":check(dep+" test date reconciliation",np.array_equal(f.prediction_date,old.prediction_date))
                check(dep+" "+part+" exact predicted values",np.array_equal(p,old.prediction))
                if dep=="prc":check(dep+" "+part+" probability replay",np.allclose(prob,old.probability,rtol=1e-12,atol=1e-12))
                current_metrics=metric(dep,f.target.to_numpy(),p,prob)
                previous=next(r for r in selected if r["Department"]==dep) if part=="validation" else load(current(hdir/f"{dep}_test_selected.json",dep+" archived selected metrics"))["Metrics"]
                check(dep+" "+part+" archived metric reconciliation",agrees(current_metrics,previous,LEGACY[dep]))
                check(dep+" "+part+" independent metric cross-check",crosscheck(dep,f.target.to_numpy(),p,prob,current_metrics))
                replay[dep][part]=dict(Prediction=p,Probability=prob,Metrics=current_metrics)
                replay_results.append(dict(Department=dep,Partition=part,Rows=len(f),Metrics=current_metrics,PredictionsUnchanged=True))
        check("Explanation population",sum(len(frames[d][part]) for d in DEPS for part in ("validation","test"))==13320)
        write("prediction_reproduction.json",replay_results)
        stage(10,"Leakage, censoring, and interpretability governance")
        leak=load(current(fdir/"leakage_audit.json","56F leakage"))
        history=load(current(fdir/"history_policy.json","56F history"))
        censor=load(current(fdir/"censoring_policy.json","56F censoring"))
        prior=load(current(hdir/"business_findings.json","56H business findings"))
        check("Frozen allowlist and metadata exclusions",leak["FeatureAllowlist"]==FEATURES and set(leak["MetadataExcluded"])==set(META)
              and not set(FEATURES).intersection(META))
        check("Historical availability and outcome selection remain restricted",leak["AsOfVerified"] is False and
              leak["TargetDueDateRevisionUnknown"] is True and history["HistoricalAvailabilityVerified"] is False and
              history["RollingOrigin"] is True and history["StrictEarlierCompletion"] is True and history["SameDayExcluded"] is True and
              censor["CompletedOnly"] is True and censor["SelectionBias"] is True and censor["UnobservedOutcomesNotZero"] is True)
        check("Prior model fitness restrictions",all(r["OperationalApproval"] is False for r in prior["Findings"]))
        write("governance_and_methodology.json",dict(ExperimentalOnly=True,FeatureAllowlist=FEATURES,
               FrozenModels=MODELS,Threshold=.5,TrainingAuthorized=False,TrainingPerformed=False,TuningPerformed=False,
               TestPermutationPerformed=False,TestReselection=False,RecalibrationPerformed=False,HistoricalAvailabilityVerified=False,
               HoldoutPreviouslyExplored=True,CompletedOnly=True,ReportingCutoff=CUTOFF,ProbabilityAttribution="Exact single-reference coalition decomposition; not empirical conditional SHAP",
               ReferencePrimary="Imputed training means, standardized zero vector",ReferenceSensitivity="Imputed training medians",
               Permutation="Validation only; fixed 20 seeds; correlated features may be jointly dependent",
               MinimumSubgroupSize=MIN_GROUP,CausalClaims=False,DeploymentAuthorized=False,PublicReleaseApproved=False))
        stage(11,"Procurement logistic coefficient and odds-ratio interpretation")
        model=models["prc"];coef=coefficient_register(model);b=np.asarray(model.named_steps["model"].coef_[0],float)
        intercept=coef["InterceptStandardized"]
        check("Six finite fitted coefficients",len(coef["Coefficients"])==6 and np.isfinite(b).all() and math.isfinite(intercept))
        check("Reference probability domain",0<=coef["ReferenceProbabilityAtTrainingMean"]<=1)
        write("prc_coefficient_register.json",coef);export("prc_coefficient_register.csv",coef["Coefficients"])
        stage(12,"Independent additive log-odds decomposition")
        refs={"training_mean":np.zeros(6),"training_median":
              (model.named_steps["impute"].statistics_-model.named_steps["scale"].mean_)/model.named_steps["scale"].scale_}
        z_by={};logs=[]
        for part in ("validation","test"):
            f=frames["prc"][part];z=standardized(model,f);z_by[part]=z
            l=intercept+z@b;raw=(z*model.named_steps["scale"].scale_+model.named_steps["scale"].mean_)
            rawcoef=np.array([r["RawUnitCoefficient"] for r in coef["Coefficients"]])
            check("Procurement "+part+" standardized logit reconstruction",np.allclose(l,model.decision_function(f[FEATURES]),rtol=1e-11,atol=1e-11))
            check("Procurement "+part+" raw-unit logit reconstruction",np.allclose(coef["RawImputedIntercept"]+raw@rawcoef,l,rtol=1e-10,atol=1e-10))
            check("Procurement "+part+" sigmoid prediction reconstruction",np.allclose(sigmoid(l),replay["prc"][part]["Probability"],rtol=1e-11,atol=1e-12))
            logs.append(dict(Partition=part,N=len(f),MaximumLogitReconstructionError=float(np.max(np.abs(l-model.decision_function(f[FEATURES])))),
                MaximumProbabilityReconstructionError=float(np.max(np.abs(sigmoid(l)-replay["prc"][part]["Probability"])))))
        write("prc_logit_reconciliation.json",logs)
        stage(13,"Exact probability-space coalition attribution")
        attribution_checks=[]
        for part,z in z_by.items():
            decomp[part]={}
            for name,ref in refs.items():
                at=exact_attributions(z,b,intercept,ref);decomp[part][name]=at
                lp=at["LogitReference"]+at["LogitContributions"].sum(axis=1)
                pp=at["ProbabilityReference"]+at["ProbabilityContributions"].sum(axis=1)
                target=replay["prc"][part]["Probability"];tag=part+" "+name
                check(tag+" 64 exact coalitions",at["Coalitions"]==64)
                check(tag+" logit additivity",np.allclose(lp,intercept+z@b,rtol=1e-11,atol=1e-11))
                check(tag+" probability additivity",np.allclose(pp,target,rtol=1e-11,atol=1e-12))
                check(tag+" direct coalition probability",np.allclose(at["Probability"],target,rtol=1e-11,atol=1e-12))
                # This exact null-player condition is informative even if no coefficient is zero.
                zero=np.flatnonzero(b==0)
                check(tag+" null-player allocation",not len(zero) or np.allclose(at["ProbabilityContributions"][:,zero],0,atol=1e-13))
                attribution_checks.append(dict(Partition=part,Reference=name,N=len(z),Coalitions=64,
                    ReferenceStandardized=ref.tolist(),ReferenceLogit=at["LogitReference"],ReferenceProbability=at["ProbabilityReference"],
                    MaxProbabilityAdditivityError=float(np.max(np.abs(pp-target))),MaxLogitAdditivityError=float(np.max(np.abs(lp-(intercept+z@b))))))
        write("prc_attribution_reconciliation.json",attribution_checks)
        stage(14,"Global feature contribution assessment")
        global_rows=[]
        for part,items in decomp.items():
            for name,at in items.items():global_rows.extend(aggregate_contributions("prc",part,name,at))
        check("Global attribution register 24 feature-partition-reference combinations",len(global_rows)==24)
        write("prc_global_attributions.json",global_rows);export("prc_global_attributions.csv",global_rows)
        # Full pseudonymous attribution register supports subsequent independent audit.
        # The original entity IDs and raw business records are deliberately excluded.
        parts=[]
        for part,items in decomp.items():
            for name,at in items.items():
                df=pd.DataFrame(dict(Partition=part,Reference=name,AnonymousRowID=frames["prc"][part].row_id,
                    ReferenceLogit=at["LogitReference"],ReferenceProbability=at["ProbabilityReference"],
                    PredictedLogit=at["Logit"],PredictedProbability=replay["prc"][part]["Probability"]))
                for j,f in enumerate(FEATURES):
                    df["logit_"+f]=at["LogitContributions"][:,j]
                    df["probability_"+f]=at["ProbabilityContributions"][:,j]
                parts.append(df)
        full=pd.concat(parts,ignore_index=True)
        check("Full attribution register population",len(full)==18614 and not full.duplicated(["Partition","Reference","AnonymousRowID"]).any())
        export("prc_probability_attributions.csv",full)
        exported=pd.read_csv(out/"prc_probability_attributions.csv")
        check("Serialized attribution probability additivity",np.allclose(exported.ReferenceProbability+exported[["probability_"+f for f in FEATURES]].sum(axis=1),
              exported.PredictedProbability,rtol=1e-11,atol=1e-12))
        check("Serialized attribution logit additivity",np.allclose(exported.ReferenceLogit+exported[["logit_"+f for f in FEATURES]].sum(axis=1),
              exported.PredictedLogit,rtol=1e-11,atol=1e-12))
        stage(15,"Deterministic local explanations")
        local=[]
        for part in ("validation","test"):
            f=frames["prc"][part];at=decomp[part]["training_mean"];prob=replay["prc"][part]["Probability"]
            # Descriptive score quantiles with stable ID tie-break; no operational risk assignment.
            order=np.lexsort((f.row_id.to_numpy(),prob))
            for case,i in [("Low",order[0]),("Median",order[(len(order)-1)//2]),("High",order[-1])]:
                lc=dict(zip(FEATURES,map(float,at["LogitContributions"][i])));pc=dict(zip(FEATURES,map(float,at["ProbabilityContributions"][i])))
                record=dict(Partition=part,Case=case,AnonymousRowID=str(f.row_id.iloc[i]),
                    ReferenceProbability=at["ProbabilityReference"],PredictedProbability=float(prob[i]),
                    ReferenceLogit=at["LogitReference"],PredictedLogit=float(at["Logit"][i]),
                    PredictedClass=int(replay["prc"][part]["Prediction"][i]),
                    ObservedTarget=int(f.target.iloc[i]),LogitContributions=lc,ProbabilityContributions=pc,
                    RetrospectiveOnly=True)
                check(part+" "+case+" local reconstruction",math.isclose(record["ReferenceProbability"]+sum(pc.values()),record["PredictedProbability"],rel_tol=1e-11,abs_tol=1e-12))
                local.append(record)
        write("prc_local_explanations.json",local)
        export("prc_local_explanations.csv",[dict(Partition=r["Partition"],Case=r["Case"],AnonymousRowID=r["AnonymousRowID"],
             Feature=f,LogitContribution=r["LogitContributions"][f],ProbabilityContribution=r["ProbabilityContributions"][f],
             ReferenceProbability=r["ReferenceProbability"],PredictedProbability=r["PredictedProbability"],PredictedClass=r["PredictedClass"],ObservedTarget=r["ObservedTarget"])
             for r in local for f in FEATURES])
        explained.append("prc")
        stage(16,"Individual-feature validation permutation diagnostics")
        single={f:[f] for f in FEATURES}
        pbase,single_trials,single_summary=perturbation(models["prc"],"prc",frames["prc"]["validation"],single)
        check("Procurement individual perturbation count",len(single_trials)==6*REPEATS and len(single_summary)==18)
        check("Procurement permutation reference baseline",agrees(pbase,replay["prc"]["validation"]["Metrics"],list(pbase)))
        write("prc_individual_permutations.json",dict(OriginalMetrics=pbase,Trials=single_trials,Summary=single_summary,ValidationOnly=True))
        stage(17,"Grouped validation permutation and dependence-aware safeguards")
        gbase,group_trials,group_summary=perturbation(models["prc"],"prc",frames["prc"]["validation"],GROUPS)
        check("Procurement grouped perturbation count",len(group_trials)==2*REPEATS and len(group_summary)==6)
        check("Grouped permutation uses same original metrics",agrees(gbase,pbase,list(pbase)))
        write("prc_grouped_permutations.json",dict(Groups=GROUPS,OriginalMetrics=gbase,Trials=group_trials,Summary=group_summary,
              Warning="Joint shuffling preserves within-group associations but breaks cross-group relationships. Calendar and history columns may be deterministic or correlated; importance is diagnostic, not causal."))
        stage(18,"Reference sensitivity and attribution stability")
        sensitivity=[]
        for part in ("validation","test"):
            first=decomp[part]["training_mean"];alt=decomp[part]["training_median"]
            check(part+" prediction invariant under reference choice",np.allclose(first["Probability"],alt["Probability"],rtol=1e-11,atol=1e-12))
            a=first["ProbabilityContributions"];c=alt["ProbabilityContributions"]
            for j,f in enumerate(FEATURES):
                sensitivity.append(dict(Partition=part,Feature=f,N=len(a),
                    MeanReferenceImportance=float(np.abs(a[:,j]).mean()),MedianReferenceImportance=float(np.abs(c[:,j]).mean()),
                    MeanAbsoluteAttributionDifference=float(np.abs(a[:,j]-c[:,j]).mean()),
                    SignAgreement=float(np.mean(np.sign(a[:,j])==np.sign(c[:,j]))),
                    RankMean=next(r["DescriptiveRank"] for r in global_rows if r["Partition"]==part and r["Feature"]==f and r["Reference"]=="training_mean"),
                    RankMedian=next(r["DescriptiveRank"] for r in global_rows if r["Partition"]==part and r["Feature"]==f and r["Reference"]=="training_median")))
        check("Reference sensitivity feature coverage",len(sensitivity)==12)
        write("prc_reference_sensitivity.json",sensitivity);export("prc_reference_sensitivity.csv",sensitivity)
        stage(19,"Feature dependence and observed score strata")
        relations=[];strata=[]
        for dep in DEPS:
            for part in PARTS:relations.extend(dependence(frames[dep][part],dep,part))
            for part in ("validation","test"):
                r=replay[dep][part]
                strata.extend(empirical_strata(frames[dep][part],dep,part,r["Prediction"],r["Probability"]))
        check("Pairwise feature dependence coverage",len(relations)==90)
        for dep in DEPS:
            for part in ("validation","test"):
                for g in ("CalendarMonth","PriorCompleted","PriorMeanTarget"):
                    check(dep+" "+part+" "+g+" observed stratum accounting",
                          sum(x["N"] for x in strata if x["Department"]==dep and x["Partition"]==part and x["Group"]==g)==len(frames[dep][part]))
        write("feature_dependence.json",relations);export("feature_dependence.csv",relations)
        write("observed_score_strata.json",strata);export("observed_score_strata.csv",strata)
        stage(20,"Temporal attribution stability")
        temporal=[]
        for part in ("validation","test"):
            rr=temporal_attribution(frames["prc"][part],part,decomp[part]["training_mean"]);temporal.extend(rr)
            for f in FEATURES:
                check(part+" "+f+" monthly attribution population",sum(r["N"] for r in rr if r["Feature"]==f)==len(frames["prc"][part]))
        write("prc_temporal_attribution.json",temporal);export("prc_temporal_attribution.csv",temporal)
        stage(21,"Manufacturing constant-model explanation and invariance")
        constant=float(np.asarray(models["mfg"].named_steps["model"].constant_).reshape(-1)[0])
        train_median=float(frames["mfg"]["train"].target.median())
        check("Manufacturing frozen constant equals training median",constant==train_median==17.)
        manufacturing={}
        zero_rows=[]
        for part in ("validation","test"):
            f=frames["mfg"][part];p=replay["mfg"][part]["Prediction"]
            check("Manufacturing "+part+" exact constant output",np.array_equal(p,np.full(len(f),constant)))
            manufacturing[part]=dict(N=len(f),ConstantPrediction=constant,ActualMean=float(f.target.mean()),
               Metrics=replay["mfg"][part]["Metrics"],FeatureDependent=False,AllFeatureContributionsDays=0.,
               Explanation="All fitted outputs equal the training median. Interventional point-reference Shapley values and additive differences are identically zero because the prediction function is constant.")
            zero_rows.extend(dict(Department="mfg",Partition=part,Feature=feature,AttributionDays=0.,Reason="Constant fitted prediction function") for feature in FEATURES)
        mbase,mtrials,msummary=perturbation(models["mfg"],"mfg",frames["mfg"]["validation"],{**single,**GROUPS})
        check("Manufacturing 160 validation perturbations",len(mtrials)==8*REPEATS and len(msummary)==8)
        check("Manufacturing permutation invariance",all(r["MaxAbsolutePredictionChange"]==0 and abs(r["MAEIncrease"])<=1e-12 for r in mtrials))
        check("Manufacturing validation reference metrics",agrees(mbase,replay["mfg"]["validation"]["Metrics"],["MAE"]))
        write("mfg_constant_model_explanation.json",manufacturing)
        write("mfg_permutation_invariance.json",dict(Trials=mtrials,Summary=msummary,ValidationOnly=True))
        export("mfg_feature_attributions.csv",zero_rows)
        all_trials=single_trials+group_trials+mtrials;all_perm=single_summary+group_summary+msummary
        export("validation_permutation_trials.csv",all_trials);export("validation_permutation_summary.csv",all_perm)
        explained.append("mfg")
        stage(22,"Seven professional PNG and SVG figure pairs")
        figs=make_figures(out,coef,global_rows,local,all_perm,sensitivity,temporal,manufacturing,register)
        check("Seven complete figure pairs",len(figs)==7 and all((out/r["PNG"]).stat().st_size>0 and (out/r["SVG"]).stat().st_size>0 for r in figs))
        write("figure_register.json",figs)
        stage(23,"Business interpretation, limitations and Stage 56J handover")
        prc=replay["prc"]["test"]["Metrics"];mfg=replay["mfg"]["test"]["Metrics"]
        ranks=sorted([r for r in global_rows if r["Partition"]=="test" and r["Reference"]=="training_mean"],key=lambda r:r["DescriptiveRank"])
        findings=[
            dict(Department="Procurement",FrozenModel=MODELS["prc"],TestBalancedAccuracy=prc["BalancedAccuracy"],
                 TestROCAUC=prc["ROC_AUC"],TestRecall=prc["Recall"],TestBrier=prc["Brier"],
                 DescriptiveAttributionRanking=[r["Feature"] for r in ranks],
                 Finding="Exact decomposition explains the fitted score, not reliable determinants of late delivery. Weak discrimination and poor probability calibration remain.",
                 Recommendation="Withhold supplier ranking and operational decisions. In a separate, explicitly authorized prospective study, collect order-time commitments and reliable supplier-history snapshots and validate utility against baselines.",
                 OperationalApproval=False),
            dict(Department="Manufacturing",FrozenModel=MODELS["mfg"],TestMAE=mfg["MAE"],TestR2=mfg["R2"],TestBias=mfg["Bias"],
                 Finding="Constant 17-day predictions have zero feature dependence. No explanatory ranking of manufacturing cycle drivers can be obtained from this fitted model.",
                 Recommendation="Do not use for scheduling or capacity allocations. Collect release-time capacity/routing/quantity history, resolve outcome censoring and evaluate a new model only with separate authorization.",
                 OperationalApproval=False)]
        limitations=[
            "Attributions explain the frozen model's mathematical output, not causal business drivers or deployable individual risk.",
            "The six-feature probability decomposition enumerates 64 coalitions relative to one fixed training reference; not conditional or empirical-background SHAP. Some hybrid reference inputs may be off the observed data manifold.",
            "Standardized and raw-unit odds ratios are fitted conditional associations; no p-values, confidence intervals or causal effect sizes are claimed.",
            "Feature dependence and deterministic date/history relationships limit individual permutations; grouped permutations also break cross-group associations.",
            "20 seeded permutation repeats are validation-set diagnostics; repeat variation is not a population confidence interval.",
            "Previously explored chronological holdout and completed-outcome selection prevent claims of pristine independent external validation.",
            "Historical feature availability and due-date revision history remain unverified. No new evidence of leakage absence is asserted.",
            "Observed strata are descriptive; sparse strata withheld; temporal differences may reflect incomplete follow-up and composition changes.",
            "Manufacturing zero feature attribution follows from the constant model and is not evidence that business features are unimportant.",
            "No fitting, model selection, threshold search, recalibration, causal claims, business KPI certification, health scoring, deployment or public release."]
        write("business_findings.json",dict(Findings=findings,Limitations=limitations,TechnicalExplainabilityIsNotModelFitness=True))
        write("interpretability_handover.json",dict(FrozenModels=MODELS,Features=FEATURES,ModelsExplained=explained,
               ValidationRows={d:len(frames[d]["validation"]) for d in DEPS},TestRows={d:len(frames[d]["test"]) for d in DEPS},
               OutputScope="Retrospective internal technical documentation only",AttributionRegister="prc_probability_attributions.csv",ModelTrainingAuthorized=False,ModelsTrained=0,
               Threshold=.5,HistoricalAvailabilityVerified=False,CausalClaimsAuthorized=False,DeploymentAuthorized=False,
               OperationalModelApproved=False,PublicReleaseApproved=False,Stage56J="Subsequent analytical assessment only; no automatic operational authorization."))
        check("Both frozen models explained without operational approval",explained==list(DEPS) and all(r["OperationalApproval"] is False for r in findings))
        stage(24,"Production preservation and Stage 56J technical readiness")
        preservation=dict(Production_Unchanged=sha(db)==before==BASE,NoExitSidecars=not sidecars(db),
                 Historical_Unchanged=all(sha(p)==h for p,h in pins.items()),DatabaseWriteOperations=0,ModelsTrained=0)
        for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged"):check(k,preservation[k])
        check("All historical and current controls passed",all(r["Passed"] for r in controls))
        write("preservation.json",preservation)
        write("stage56J_readiness.json",dict(Ready_For_Stage56J=True,Interpretability_Assessment_Passed=True,
              ModelsExplained=2,DeploymentAuthorized=False,OperationalModelApproved=False,RetrainingAuthorized=False,
              HealthScoringAuthorized=False,PublicReleaseApproved=False))
        completed_phases.append(active_phase);active_phase=0;ready=True
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}";print("EXECUTION ERROR:",error,flush=True);traceback.print_exc()
    finally:
        if conn is not None:conn.close()
        # A failed or partial run can never become a successful run at exit.
        try:
            final_prod=sha(db) if db.is_file() else None
            preserved=dict(Production_Unchanged=before is not None and before==final_prod==BASE,NoExitSidecars=not sidecars(db),
                 Historical_Unchanged=all(p.is_file() and sha(p)==h for p,h in pins.items()),HistoricalFilesRechecked=len(pins),
                 DatabaseWriteOperations=0,ModelsTrained=0)
            if not all(preserved[k] for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged")):
                ready=False;error=(error+"; " if error else "")+"Final preservation check failed or incomplete"
            if not ready:
                write("preservation.json",preserved)
                write("stage56J_readiness.json",dict(Ready_For_Stage56J=False,Interpretability_Assessment_Passed=False,
                      DeploymentAuthorized=False,OperationalModelApproved=False,PublicReleaseApproved=False))
        except Exception as exc:
            ready=False;error=(error+"; " if error else "")+"Final preservation error: "+repr(exc)
        write("controls.json",controls)
        summary=dict(Script="56I",Version="1.0",Controls_Assessed=len(controls),Controls_Passed=sum(r["Passed"] for r in controls),
          Controls_Failed=sum(not r["Passed"] for r in controls),Interpretability_Assessment_Passed=ready,Ready_For_Stage56J=ready,
          Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=report_count,Historical_Controls_Registered=historical_controls,
          Historical_Summaries_Authenticated=len(summaries),Phases_Completed=len(completed_phases),Departments_Assessed=8 if ready else 0,
          Predictive_Datasets=2 if ready else 0,Models_Explained=len(explained),
          Validation_Records_Reconciled=sum(len(frames[d]["validation"]) for d in explained),
          Test_Records_Explained=sum(len(frames[d]["test"]) for d in explained),
          Procurement_Probability_Attribution_Records=sum(len(frames["prc"][part]) for part in ("validation","test")) if "prc" in explained else 0,
          Production_SHA256=before,Business_KPIs_Certified=0,Health_Scores_Calculated=0,
          Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,Model_Tuning_Performed=False,
          Test_Reselection_Performed=False,Test_Permutation_Performed=False,Holdout_Previously_Explored=True,
          Historical_Availability_Verified=False,Causal_Claims_Authorized=False,Operational_Model_Approved=False,
          Deployment_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,
          Execution_Error=error,Archive=str(out),Report_SHA256=dict(manifest))
        path=out/"summary.json"
        path.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2));print("Summary SHA256:",sha(path),flush=True)
    return 0 if ready else 1


if __name__=="__main__":
    sys.exit(main())
