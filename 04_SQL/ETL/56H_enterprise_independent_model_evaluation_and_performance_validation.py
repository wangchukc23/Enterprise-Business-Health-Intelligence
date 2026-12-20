"""Script 56H | Independent enterprise model evaluation and performance validation.
Retrospective, previously explored chronological holdout; no fitting, tuning,
recalibration, replacement, database writes, deployment or public release.
Run with the exact Script 56G Python environment.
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
  'Ready_For_Stage56H')]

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


LEGACY = {"prc": ["Accuracy","BalancedAccuracy","Precision","Recall","MacroF1",
                   "ROC_AUC","AveragePrecision","Brier","Confusion"],
          "mfg": ["MAE","RMSE","MedianAE","R2","Bias"]}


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


def calibration(y, prob):
    import numpy as np
    y,p=np.asarray(y),np.asarray(prob)
    bucket=np.minimum((p*10).astype(int),9)
    rows=[]
    for i in range(10):
        mask=bucket==i
        n=int(mask.sum())
        rows.append(dict(Bin=i,Lower=i/10,Upper=(i+1)/10,N=n,
                         MeanProbability=float(p[mask].mean()) if n else None,
                         ObservedRate=float(y[mask].mean()) if n else None))
    ece=sum(r["N"]*abs(r["MeanProbability"]-r["ObservedRate"]) for r in rows if r["N"])/len(y)
    return dict(Bins=rows,ECE=float(ece),Method="10 fixed equal-width bins; final bin includes 1; descriptive only; no recalibration")


def subgroup_rows(dep, frame, pred, prob, bp, bprob):
    import numpy as np
    labels=frame.prediction_date.str.slice(0,7)
    groups=[("PredictionMonth",str(m),labels.eq(m).to_numpy()) for m in sorted(labels.unique())]
    count=frame.entity_prior_completed
    for lab,mask in [("0",count.eq(0)),("1-9",count.between(1,9)),
                     ("10-49",count.between(10,49)),("50+",count.ge(50))]:
        groups.append(("PriorCompletedHistory",lab,mask.to_numpy()))
    rows=[]
    y=frame.target.to_numpy()
    for group,lab,mask in groups:
        n=int(mask.sum())
        row=dict(Department=dep,Group=group,Level=lab,N=n,
                 IncompleteCalendarMonth=(group=="PredictionMonth" and lab==CUTOFF[:7]),
                 CompletedOutcomeSelection=True,Status="ASSESSED" if n>=30 else "INSUFFICIENT_SUPPORT")
        if n>=30:
            for name,p,pr in [("Selected",pred,prob),("Baseline",bp,bprob)]:
                v=metric(dep,y[mask],p[mask],None if pr is None else pr[mask])
                row[name]=v
        rows.append(row)
    return rows


def self_test():
    import numpy as np
    y=np.array([0,0,1,1]);p=np.array([0,1,0,1]);pr=np.array([.1,.8,.4,.9])
    a=classification(y,p,pr)
    assert a["Confusion"]==[[1,1],[1,1]] and a["BalancedAccuracy"]==.5
    assert math.isclose(a["ROC_AUC"],.75) and crosscheck("prc",y,p,pr,a)
    assert math.isclose(curves(y,np.full(4,.5))["ROC_AUC"],.5)
    assert math.isclose(curves(y,np.full(4,.5))["AveragePrecision"],.5)
    assert classification([1,1],[1,1],[.7,.8])["ROC_AUC"] is None
    b=regression([1,3,5],[2,2,5])
    assert math.isclose(b["MAE"],2/3) and math.isclose(b["Bias"],0)
    assert crosscheck("mfg",np.array([1,3,5]),np.array([2,2,5]),None,b)
    assert regression([3,3],[3,3])["R2"] is None
    assert sum(r["N"] for r in calibration([0,1],[0,1])["Bins"])==2
    assert baseline("mfg",[1,3,5],2)[0].tolist()==[3,3]
    assert baseline("prc",[0,1,1],3)[0].tolist()==[1,1,1]
    from types import SimpleNamespace as NS
    import pandas as pd
    fake=NS(named_steps={"impute":NS(statistics_=np.zeros(6)),
                         "scale":NS(mean_=np.zeros(6),scale_=np.ones(6)),
                         "model":NS(coef_=np.array([[1.,0,0,0,0,0]]),intercept_=np.array([0.]),constant_=np.array([[17.]]))})
    x=pd.DataFrame([[0.,0,0,0,np.nan,0],[1.,0,0,0,0,0]],columns=FEATURES)
    pp,pr=independent_inference("prc",fake,x)
    assert pp.tolist()==[0,1] and np.allclose(pr,[.5,1/(1+math.exp(-1))])
    assert independent_inference("mfg",fake,x)[0].tolist()==[17,17]
    assert not safe_name("../summary.json") and not safe_name("a\\b") and safe_name("controls.json")
    assert len(PINS)==16 and sum(x[3] for x in PINS)==501 and sum(x[4] for x in PINS)==11398
    print("56H independent metric, boundary, calibration and historical-register self-tests PASSED (no fits).")


def make_figures(out, frames, outputs, subgroups, calibration_report, register):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.titleweight":"bold","figure.facecolor":"white"})
    navy, teal, muted, orange="#163B64","#087E8B","#66788A","#C65B35"
    figs=[]
    def emit(fig,name,description):
        fig.tight_layout()
        for ext in ("png","svg"):
            path=out/f"{name}.{ext}"
            fig.savefig(path,dpi=300,bbox_inches="tight")
            register(path)
        plt.close(fig)
        figs.append(dict(Figure=name,PNG=name+".png",SVG=name+".svg",Description=description,DPI=300))
    r=outputs["prc"]; y=frames["prc"]["test"].target.to_numpy()
    cm=np.asarray(r["SelectedMetrics"]["Confusion"])
    fig,ax=plt.subplots(figsize=(6.6,5.4));im=ax.imshow(cm,cmap="Blues")
    for i in range(2):
        for j in range(2):ax.text(j,i,f"{cm[i,j]:,}",ha="center",va="center",fontsize=20,color="white" if cm[i,j]>cm.max()/2 else navy)
    ax.set(xticks=[0,1],yticks=[0,1],xticklabels=["On time","Late"],yticklabels=["On time","Late"],
           xlabel="Predicted outcome",ylabel="Observed outcome",title="Procurement | Test confusion matrix")
    fig.colorbar(im,ax=ax,label="Orders");emit(fig,"prc_test_confusion","Fixed 0.5 decision rule; observed completed orders only")
    fig,axes=plt.subplots(1,2,figsize=(11.5,4.8))
    for label,prob,col in [("Selected",r["Probability"],teal),("Training prior",r["BaselineProbability"],muted)]:
        c=curves(y,prob)
        axes[0].plot(c["FPR"],c["TPR"],color=col,label=f"{label} (AUC {c['ROC_AUC']:.3f})")
        axes[1].step(c["Recall"],c["Precision"],where="pre",color=col,label=f"{label} (AP {c['AveragePrecision']:.3f})")
    axes[0].plot([0,1],[0,1],ls="--",c="#BBBBBB",label="Chance")
    axes[1].axhline(y.mean(),ls="--",c="#BBBBBB",label=f"Prevalence {y.mean():.3f}")
    for ax,title,xl,yl in [(axes[0],"ROC curve","False positive rate","True positive rate"),(axes[1],"Precision–recall curve","Recall","Precision")]:
        ax.set(title=title,xlabel=xl,ylabel=yl,xlim=(0,1),ylim=(0,1.02));ax.grid(alpha=.15);ax.legend(fontsize=9,loc="best")
    fig.suptitle("Procurement | Retrospective chronological test discrimination",fontweight="bold")
    emit(fig,"prc_test_discrimination","ROC AUC and average precision; prevalence reference")
    fig,ax=plt.subplots(figsize=(7,5.4));ax.plot([0,1],[0,1],"--",color=muted,label="Ideal calibration")
    for label,col in [("Selected",teal),("Baseline",orange)]:
        rr=[z for z in calibration_report[label]["Bins"] if z["N"]]
        ax.scatter([z["MeanProbability"] for z in rr],[z["ObservedRate"] for z in rr],
                   s=[35+180*z["N"]/len(y) for z in rr],color=col,label=f"{label} (ECE {calibration_report[label]['ECE']:.3f})")
    ax.set(xlabel="Mean predicted probability",ylabel="Observed late rate",title="Procurement | Reliability of probabilities",xlim=(0,1),ylim=(0,1))
    ax.legend();ax.grid(alpha=.15);emit(fig,"prc_test_calibration","Fixed ten-bin reliability plot; point size reflects sample count")
    r=outputs["mfg"];y=frames["mfg"]["test"].target.to_numpy();pred=r["Prediction"];error=pred-y
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    lim=max(float(y.max()),float(pred.max()),1)
    axes[0].scatter(y,pred,s=13,alpha=.22,color=teal);axes[0].plot([0,lim],[0,lim],"--",color=muted)
    axes[0].set(xlabel="Actual cycle duration (days)",ylabel="Predicted duration (days)",title="Actual versus predicted")
    axes[1].hist(error,bins=35,color=navy,alpha=.85);axes[1].axvline(0,ls="--",color=orange)
    axes[1].set(xlabel="Signed error (prediction − actual days)",ylabel="Work orders",title="Residual distribution")
    fig.suptitle("Manufacturing | Frozen median baseline",fontweight="bold")
    emit(fig,"mfg_test_residuals","Completed work orders; negative error indicates underprediction")
    fig,axes=plt.subplots(2,1,figsize=(10.8,7.5),sharex=False)
    for ax,dep,key,ylab in [(axes[0],"prc","BalancedAccuracy","Balanced accuracy"),(axes[1],"mfg","MAE","MAE (days)")]:
        rows=[z for z in subgroups if z["Department"]==dep and z["Group"]=="PredictionMonth" and z["Status"]=="ASSESSED"]
        xx=np.arange(len(rows))
        for label,col,ls in [("Selected",teal,"-"),("Baseline",muted,"--")]:
            vals=[np.nan if z[label][key] is None else z[label][key] for z in rows]
            ax.plot(xx,vals,marker="o",linestyle=ls,color=col,label=label)
        ax.set(xticks=xx,xticklabels=[z["Level"]+("*" if z["IncompleteCalendarMonth"] else "") for z in rows],
               ylabel=ylab,title=f"{dep.upper()} | Performance by prediction month")
        ax.grid(alpha=.15);ax.legend()
    fig.text(.5,.005,"* December is incomplete at the reporting cutoff; all cohorts are completed-outcome selected.",ha="center",fontsize=9,color=muted)
    emit(fig,"temporal_test_performance","Monthly descriptive metrics with incomplete-month marking")
    fig,axes=plt.subplots(1,2,figsize=(10,4.6))
    for ax,dep,key,label in [(axes[0],"prc","BalancedAccuracy","Balanced accuracy"),(axes[1],"mfg","MAE","MAE (days)")]:
        r=outputs[dep]
        vals=[[r["ValidationSelected"][key],r["SelectedMetrics"][key]],[r["ValidationBaseline"][key],r["BaselineMetrics"][key]]]
        xx=np.arange(2)
        ax.bar(xx-.18,vals[0],width=.36,color=teal,label="Selected");ax.bar(xx+.18,vals[1],width=.36,color=muted,label="Baseline")
        ax.set(xticks=xx,xticklabels=["Validation","Test"],ylabel=label,title=dep.upper())
        ax.grid(axis="y",alpha=.15);ax.legend(loc="upper center",bbox_to_anchor=(.5,-.12),ncol=2,frameon=False)
    fig.suptitle("Frozen model generalization | Validation versus test",fontweight="bold")
    emit(fig,"validation_test_comparison","Comparison on distinct chronological sets; no model reselection")
    return figs

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=pathlib.Path,default=ROOT)
    ap.add_argument("--authorize-retrospective-evaluation",action="store_true",
                    help="Authorize evaluation only, not fitting, threshold selection or deployment")
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not args.authorize_retrospective_evaluation:
        ap.error("Explicit --authorize-retrospective-evaluation is required; no files created.")
    dbdir=args.root.resolve()/"04_SQL"/"Database"
    back=dbdir/"Backups"
    db=dbdir/"enterprise_business_health.db"
    out=back/"Enterprise_Model_Evaluation_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    controls=[];manifest={};pins={};summaries=[];historical_controls=0
    report_count=0;before=None;conn=None;error=None;ready=False
    evaluated=[];frames={};outputs={};subgroups=[];validation={};models={}
    completed_phases=[];active_phase=0;preservation=None
    def stage(n,name):
        nonlocal active_phase
        if active_phase:completed_phases.append(active_phase)
        active_phase=n
        print(f"\nPHASE {n}: {name}",flush=True)
    def check(name,condition,detail=None):
        if any(c["Control"]==name for c in controls):
            raise RuntimeError("Duplicate control name: "+name)
        ok=bool(condition)
        r=dict(Control=name,Passed=ok)
        if detail is not None:r["Detail"]=detail
        controls.append(r)
        print(("PASS " if ok else "FAIL ")+name,flush=True)
        if not ok:raise ValueError(name)
    def write(name,obj):
        path=out/name
        path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        manifest[path.name]=sha(path)
    def register(path):
        manifest[path.name]=sha(path)
    def authenticate_path(path,h):
        # Reject links and path escapes; the files are frozen resources, not writable destinations.
        check("Safe evidence path "+str(path.relative_to(back)),
              path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(back.resolve()))
        check("SHA256 "+str(path.relative_to(back)),sha(path)==h)
        pins[path]=h
    def csv_export(name,data):
        p=out/name;data.to_csv(p,index=False);register(p)
        return p
    try:
        stage(1,"Authentication of 16 historical summaries")
        for folder,run,h,n,ct,flag,gate in PINS:
            p=back/folder/run/"summary.json"
            authenticate_path(p,h);s=load(p)
            check(folder+" acceptance and governance",
                  s.get(flag) is True and s.get(gate) is True and
                  s.get("Controls_Passed")==ct and s.get("Controls_Assessed",ct)==ct and
                  s.get("Controls_Failed")==0 and s.get("Production_SHA256")==BASE and
                  s.get("Business_KPIs_Certified")==0 and s.get("Public_Release_Approved") is False and
                  s.get("Execution_Error") is None)
            check(folder+" manifest length",len(s["Report_SHA256"])==n)
            summaries.append(s)
        check("Historical summary total",len(summaries)==16)

        stage(2,"Authentication of 501 supporting historical reports")
        historical_sets=[]
        for (folder,run,*_),s in zip(PINS,summaries):
            d=back/folder/run
            for name,h in s["Report_SHA256"].items():
                check(folder+" safe manifest name "+name,safe_name(name) and re.fullmatch("[0-9A-F]{64}",h) is not None)
                authenticate_path(d/name,h);report_count+=1
            historical_sets.append(load(d/"controls.json"))
        check("501 reports plus 16 summaries",report_count==501 and len(pins)==517)
        write("historical_authentication.json",dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()],
                                                   HistoricalSummaryCount=16,HistoricalReportCount=report_count))
        stage(3,"Reconciliation of 11,398 historical controls")
        control_sets=[]
        for pin,rr in zip(PINS,historical_sets):
            folder,run,_,_,ct,*_=pin
            check(folder+" historical controls",isinstance(rr,list) and len(rr)==ct and
                  len({r["Control"] for r in rr})==ct and
                  all(r.get("Passed",r.get("Status")=="PASS") is True for r in rr))
            historical_controls+=len(rr)
            control_sets.append(dict(Run=run,Folder=folder,Controls=len(rr),Failed=0))
        check("Historical controls registered",historical_controls==11398)
        write("historical_control_register.json",dict(Total=historical_controls,Runs=control_sets))

        stage(4,"Production fingerprint and read-only connection")
        before=sha(db)
        check("Production SHA256",before==BASE)
        check("No database sidecars at entry",not sidecars(db))
        conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
        conn.execute("PRAGMA query_only=ON")
        check("SQLite query_only",conn.execute("PRAGMA query_only").fetchone()[0]==1)
        conn.execute("BEGIN")

        stage(5,"Independent SQLite integrity and inventory")
        check("SQLite integrity",conn.execute("PRAGMA integrity_check").fetchall()==[("ok",)])
        check("Foreign key integrity",not conn.execute("PRAGMA foreign_key_check").fetchall())
        schema=conn.execute("SELECT type,name FROM sqlite_master").fetchall()
        tables=[n for t,n in schema if t=="table" and not n.startswith("sqlite_")]
        business=[n for n in tables if not n.startswith("audit_")]
        observed=dict(Tables=len(tables),BusinessTables=len(business),Views=sum(t=="view" for t,n in schema),
                      Indexes=sum(t=="index" for t,n in schema),
                      BusinessRecords=sum(conn.execute("SELECT COUNT(*) FROM "+quote(n)).fetchone()[0] for n in business),
                      BusinessColumns=sum(len(conn.execute("PRAGMA table_info("+quote(n)+")").fetchall()) for n in business))
        expected=dict(Tables=85,BusinessTables=82,Views=242,Indexes=82,BusinessRecords=2270230,BusinessColumns=922)
        for k,v in expected.items():check("Baseline "+k,observed[k]==v,observed[k])
        write("baseline_reconciliation.json",dict(Observed=observed,Expected=expected,Integrity="ok",ForeignKeyViolations=0))
        conn.close();conn=None

        stage(6,"Exact machine-learning environment compatibility")
        import numpy as np
        import pandas as pd
        import joblib
        import sklearn
        from sklearn.pipeline import Pipeline
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.dummy import DummyRegressor
        from sklearn.exceptions import InconsistentVersionWarning
        self_test()
        check("Independent mathematical self-tests",True)
        fdir=back/PINS[-2][0]/PINS[-2][1]
        gdir=back/PINS[-1][0]/PINS[-1][1]
        recorded_env=load(gdir/"python_environment.json")
        expected_env=dict(recorded_env);expected_env["Python"]=recorded_env["Python"].split()[0]
        actual_env=environment()
        write("python_environment.json",dict(Recorded=expected_env,Observed=actual_env,
                                             Executable=sys.executable,Platform=platform.platform(),
                                             SQLite=sqlite3.sqlite_version,ExactVersionsRequired=True))
        for k,val in expected_env.items():check("Environment version "+k,actual_env[k]==val,actual_env[k])
        check("Python 3.13.17 runtime",actual_env["Python"]=="3.13.17")

        stage(7,"Authenticated frozen model artifacts and selection")
        gs=summaries[-1]
        selected=load(gdir/"selected_models.json")
        grid=load(gdir/"model_comparison.json")
        handover=load(gdir/"modelling_handover.json")
        check("56G frozen evaluation gate",gs["Models_Trained"]==22 and gs["Test_Evaluated"] is False and
              gs["Deployment_Authorized"] is False and gs["Health_Scoring_Authorized"] is False and
              gs["Database_Write_Operations_Performed"]==0)
        check("56G handover restrictions",handover["Features"]==FEATURES and handover["Selected"]==selected and
              handover["TestEvaluated"] is False and handover["DeploymentAuthorized"] is False and
              handover["HistoricalAvailabilityVerified"] is False and handover["HoldoutPreviouslyExplored"] is True)
        check("56G candidate register",len(grid)==18 and len({(r["Department"],r["Model"]) for r in grid})==18 and
              all(r["FeatureSet"]=="full" for r in grid))
        check("Two selected models",len(selected)==2 and {r["Department"] for r in selected}==set(DEPS))
        selected_by={r["Department"]:r for r in selected}
        grid_baseline={}
        model_register=[]
        for dep in DEPS:
            choices=[r for r in grid if r["Department"]==dep]
            check(dep+" nine validation candidates",len(choices)==9)
            best=min(choices,key=lambda r:-r["BalancedAccuracy"] if dep=="prc" else r["MAE"])
            check(dep+" unchanged validation selection",best==selected_by[dep] and best["Model"]==MODELS[dep])
            grid_baseline[dep]=next(r for r in choices if r["Model"]=="baseline")
            path=gdir/f"{dep}_selected.joblib"
            data=path.read_bytes()
            # Never deserialize an unpinned or mismatched artifact; verify the actual bytes used.
            check(dep+" model artifact bytes",hashlib.sha256(data).hexdigest().upper()==pins[path])
            with warnings.catch_warnings():
                warnings.simplefilter("error",InconsistentVersionWarning)
                model=joblib.load(io.BytesIO(data))
            check(dep+" expected pipeline and feature order",type(model) is Pipeline and
                  list(model.named_steps)==["impute","scale","model"] and
                  list(model.feature_names_in_)==FEATURES and model.n_features_in_==len(FEATURES))
            est=model.named_steps["model"];imp=model.named_steps["impute"];scaler=model.named_steps["scale"]
            check(dep+" preprocessing structure",type(imp) is SimpleImputer and imp.strategy=="median" and
                  imp.keep_empty_features is True and type(scaler) is StandardScaler)
            check(dep+" estimator identity", (type(est) is LogisticRegression and est.C==.1 and
                  est.class_weight=="balanced" and est.max_iter==2000 and list(est.classes_)==[0,1]) if dep=="prc"
                  else (type(est) is DummyRegressor and est.strategy=="median"))
            models[dep]=model
            model_register.append(dict(Department=dep,Model=MODELS[dep],Artifact=path.name,
                                       SHA256=pins[path],FeatureOrder=FEATURES,SelectionUnchanged=True))
        write("frozen_model_register.json",model_register)

        stage(8,"Independent reproduction of archived validation predictions and metrics")
        for dep in DEPS:
            frames[dep]={}
            for i,part in enumerate(("train","validation")):
                p=fdir/f"{dep}_{part}.csv"
                check(dep+" "+part+" input bytes retained",sha(p)==pins[p])
                df=pd.read_csv(p,dtype={"row_id":str,"prediction_date":str,"outcome_date":str,"partition":str})
                inspect_dataset(df,dep,part,COUNTS[dep][i],check);frames[dep][part]=df
            tr,va=frames[dep]["train"],frames[dep]["validation"]
            check(dep+" train/validation ID separation",not set(tr.row_id).intersection(va.row_id))
            # Reconstruct original median-imputation/scale statistics directly from training only.
            X=tr[FEATURES].to_numpy(dtype=float)
            imputer=models[dep].named_steps["impute"]
            scale=models[dep].named_steps["scale"]
            med=np.array([np.nanmedian(X[:,j]) if np.isfinite(X[:,j]).any() else 0. for j in range(X.shape[1])])
            filled=np.where(np.isnan(X),med,X)
            check(dep+" training median imputation statistics",np.allclose(imputer.statistics_,med,rtol=1e-9,atol=1e-9))
            check(dep+" training standardization statistics",np.allclose(scale.mean_,filled.mean(axis=0),rtol=1e-9,atol=1e-9)
                  and np.allclose(scale.var_,filled.var(axis=0),rtol=1e-9,atol=1e-9)
                  and np.asarray(scale.n_samples_seen_).min()==len(tr))
            y=va.target.to_numpy()
            pred,prob=fixed_predictions(dep,models[dep],va)
            oldpath=gdir/f"{dep}_validation_predictions.csv"
            check(dep+" validation prediction hash at read",sha(oldpath)==pins[oldpath])
            old=pd.read_csv(oldpath,dtype={"row_id":str})
            check(dep+" archived validation row alignment",len(old)==len(va) and
                  np.array_equal(old.row_id.to_numpy(),va.row_id.to_numpy()) and np.array_equal(old.target.to_numpy(),y))
            check(dep+" exact validation predictions and independent numeric inference",np.array_equal(old.prediction.to_numpy(),pred))
            if dep=="prc":check(dep+" validation probabilities",np.allclose(old.probability,prob,rtol=1e-12,atol=1e-12))
            selected_m=metric(dep,y,pred,prob)
            check(dep+" independent validation metric agreement",agrees(selected_m,selected_by[dep],LEGACY[dep]))
            check(dep+" validation standard-library cross-check",crosscheck(dep,y,pred,prob,selected_m))
            bp,bprob,params=baseline(dep,tr.target.to_numpy(),len(va))
            baseline_m=metric(dep,y,bp,bprob)
            check(dep+" training-only baseline validation reproduction",agrees(baseline_m,grid_baseline[dep],LEGACY[dep]))
            validation[dep]=dict(Selected=selected_m,Baseline=baseline_m,BaselineParameters=params)
        write("validation_reproduction.json",validation)

        stage(9,"Chronological test dataset reconciliation")
        recs=[]
        old_dataset=load(gdir/"dataset_reconciliation.json")
        old_parts=load(fdir/"partitions.json")
        check("Six registered dataset partitions",len(old_dataset)==6 and len(old_parts)==6)
        for dep in DEPS:
            path=fdir/f"{dep}_test.csv"
            check(dep+" test input hash",sha(path)==pins[path])
            test=pd.read_csv(path,dtype={"row_id":str,"prediction_date":str,"outcome_date":str,"partition":str})
            inspect_dataset(test,dep,"test",COUNTS[dep][2],check)
            ids=[set(frames[dep][p].row_id) for p in ("train","validation")]
            check(dep+" test IDs disjoint from earlier partitions",not set(test.row_id).intersection(ids[0]|ids[1]))
            frames[dep]["test"]=test
            for i,part in enumerate(PARTS):
                frame=frames[dep][part];p=fdir/f"{dep}_{part}.csv"
                old=next(z for z in old_dataset if z["Department"]==dep and z["Partition"]==part)
                op=next(z for z in old_parts if z["Department"]==dep and z["Partition"]==part)
                check(dep+" "+part+" prior register match",old["Rows"]==len(frame)==op["Rows"]==COUNTS[dep][i]
                      and old["SHA256"]==pins[p] and op["First"]==frame.prediction_date.min() and op["Last"]==frame.prediction_date.max())
                recs.append(dict(Department=dep,Partition=part,Rows=len(frame),SHA256=pins[p],
                                 First=frame.prediction_date.min(),Last=frame.prediction_date.max(),
                                 LatestOutcome=frame.outcome_date.max()))
        check("Test evaluation population",sum(len(frames[d]["test"]) for d in DEPS)==7495)
        write("dataset_reconciliation.json",recs)
        csv_export("dataset_reconciliation.csv",pd.DataFrame(recs))

        stage(10,"Feature allowlist, historical availability and censoring safeguards")
        leak=load(fdir/"leakage_audit.json");his=load(fdir/"history_policy.json")
        censor=load(fdir/"censoring_policy.json");account=load(fdir/"outcome_censoring.json")
        dictionary=load(fdir/"feature_dictionary.json")
        check("Frozen feature allowlist",leak["FeatureAllowlist"]==FEATURES and set(leak["MetadataExcluded"])==set(META))
        check("No target or outcome metadata in feature matrix",not set(FEATURES).intersection(META))
        check("Feature dictionary scope",len(dictionary)==12 and
              all(r["Role"]=="candidate" and r["AsOfVerified"] is False and r["Approved"] is False for r in dictionary)
              and all({r["Feature"] for r in dictionary if r["Department"]==d}==set(FEATURES) for d in DEPS))
        check("Availability restrictions retained",leak["AsOfVerified"] is False and leak["TargetDueDateRevisionUnknown"] is True and
              his["HistoricalAvailabilityVerified"] is False and his["StrictEarlierCompletion"] is True and
              his["SameDayExcluded"] is True and his["RollingOrigin"] is True and his["PriorOutcomeRevisionsUnknown"] is True)
        check("Censoring restrictions retained",censor["CompletedOnly"] is True and
              censor["SelectionBias"] is True and censor["UnobservedOutcomesNotZero"] is True and
              censor["SurvivalModelRequiredForUnconditionalDuration"] is True)
        for d in DEPS:
            check(d+" outcome accounting including purged records",
                  account[d]["eligible"]-sum(account[d]["purged"].values())==sum(COUNTS[d]))
        write("leakage_and_censoring.json",dict(FeatureAllowlist=FEATURES,MetadataExcluded=META,PriorLeakageAudit=leak,
              HistoryPolicy=his,CensoringPolicy=censor,OutcomeAccounting=account,HistoricalAvailabilityVerified=False,
              HoldoutPreviouslyExplored=True,IndependentEntityHistorySourceReconstruction=False,
              Limit="Snapshot entity IDs are not exported. Feature structure/date checks cannot establish as-of correctness; rolling histories may use earlier completed test-period outcomes."))
        write("methodology.json",dict(Selection="Frozen 56G validation-selected model; no test reselection",
              Evaluation="Retrospective completed-outcome chronological evaluation",Cutoff=CUTOFF,Threshold=.5,
              Baseline="Training-only positive prior / majority decision and median duration",
              Metrics="Independent arithmetic and tie-grouped ROC/AP with sklearn reconciliation; independent numeric inference from fitted parameters",
              Subgroups="Fixed history count bins and prediction months; suppress groups N<30; undefined rates null",
              Calibration="10 fixed probability bins, descriptive only",Training=False,Tuning=False,
              Refitting=False,Recalibration=False,Deployment=False,HoldoutPreviouslyExplored=True))

        stage(11,"Procurement training-prior baseline on test")
        tr,te=frames["prc"]["train"],frames["prc"]["test"]
        y=te.target.to_numpy();bp,bprob,params=baseline("prc",tr.target.to_numpy(),len(te))
        bm=classification(y,bp,bprob)
        check("Procurement baseline independent cross-check",crosscheck("prc",y,bp,bprob,bm))
        write("prc_test_baseline.json",dict(Model="training_prior_baseline",Parameters=params,Metrics=bm))
        outputs["prc"]=dict(BaselinePrediction=bp,BaselineProbability=bprob,BaselineMetrics=bm,
                            ValidationBaseline=validation["prc"]["Baseline"],ValidationSelected=validation["prc"]["Selected"])
        stage(12,"Procurement frozen logistic classification")
        p,prob=fixed_predictions("prc",models["prc"],te)
        sm=classification(y,p,prob)
        check("Procurement selected model independent numeric inference and metric cross-check",crosscheck("prc",y,p,prob,sm))
        outputs["prc"].update(Prediction=p,Probability=prob,SelectedMetrics=sm)
        evaluated.append("prc")
        write("prc_test_selected.json",dict(Model=MODELS["prc"],Threshold=.5,Metrics=sm))
        stage(13,"Procurement error and confusion assessment")
        tn,fp=sm["Confusion"][0];fn,tp=sm["Confusion"][1]
        check("Procurement confusion accounting",tn+fp+fn+tp==len(te))
        check("Procurement confusion outcome reconciliation",tp+fn==int(y.sum()) and tn+fp==int((y==0).sum()))
        write("prc_confusion_and_errors.json",dict(TN=tn,FP=fp,FN=fn,TP=tp,
              FalseNegativeRate=sm["FalseNegativeRate"],FalsePositiveRate=sm["FalsePositiveRate"],
              NPV=sm["NPV"],Note="A missed late delivery is a retrospective classification error, not a quantified monetary loss."))
        prc_predictions=pd.DataFrame(dict(row_id=te.row_id,prediction_date=te.prediction_date,target=y,
           prediction=p,probability=prob,baseline_prediction=bp,baseline_probability=bprob))
        pp=csv_export("prc_test_predictions.csv",prc_predictions)
        check("Procurement prediction export rows",len(pd.read_csv(pp))==COUNTS["prc"][2])
        stage(14,"ROC and precision-recall analysis")
        curve_output={}
        for label,pr in [("Selected",prob),("Baseline",bprob)]:
            c=curves(y,pr)
            check("Procurement "+label+" ROC geometry",c["FPR"][0]==0 and c["TPR"][0]==0 and
                  c["FPR"][-1]==1 and c["TPR"][-1]==1 and (np.diff(c["FPR"])>=0).all() and (np.diff(c["TPR"])>=0).all())
            curve_output[label]={k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in c.items()}
        write("prc_roc_pr_curves.json",curve_output)
        stage(15,"Probability calibration and Brier assessment")
        cal={"Selected":calibration(y,prob),"Baseline":calibration(y,bprob)}
        for label,rr in cal.items():check("Calibration population "+label,sum(z["N"] for z in rr["Bins"])==len(y))
        write("prc_calibration.json",cal)
        csv_export("prc_calibration.csv",pd.DataFrame([dict(Model=k,**r) for k,v in cal.items() for r in v["Bins"]]))
        stage(16,"Procurement temporal and history subgroup assessment")
        prc_groups=subgroup_rows("prc",te,p,prob,bp,bprob);subgroups.extend(prc_groups)
        for g in ("PredictionMonth","PriorCompletedHistory"):
            check("Procurement "+g+" subgroup accounting",sum(z["N"] for z in prc_groups if z["Group"]==g)==len(te))
        write("prc_subgroups.json",prc_groups)

        stage(17,"Manufacturing training-median baseline")
        tr,te=frames["mfg"]["train"],frames["mfg"]["test"];y=te.target.to_numpy()
        bp,bprob,params=baseline("mfg",tr.target.to_numpy(),len(te))
        bm=regression(y,bp)
        check("Manufacturing baseline independent cross-check",crosscheck("mfg",y,bp,None,bm))
        write("mfg_test_baseline.json",dict(Model="training_median_baseline",Parameters=params,Metrics=bm))
        outputs["mfg"]=dict(BaselinePrediction=bp,BaselineProbability=None,BaselineMetrics=bm,
                            ValidationBaseline=validation["mfg"]["Baseline"],ValidationSelected=validation["mfg"]["Selected"])
        stage(18,"Manufacturing frozen selected regression model")
        p,_=fixed_predictions("mfg",models["mfg"],te)
        sm=regression(y,p)
        check("Manufacturing frozen baseline prediction equality",np.array_equal(p,bp))
        check("Manufacturing selected model independent numeric inference and metric cross-check",crosscheck("mfg",y,p,None,sm))
        outputs["mfg"].update(Prediction=p,Probability=None,SelectedMetrics=sm)
        evaluated.append("mfg")
        write("mfg_test_selected.json",dict(Model=MODELS["mfg"],Metrics=sm))
        stage(19,"Manufacturing residual, bias and tolerance analysis")
        residual=p-y
        q=np.quantile(residual,[0,.05,.25,.5,.75,.95,1])
        check("Manufacturing residual identity",math.isclose(float(residual.mean()),sm["Bias"],abs_tol=1e-10))
        write("mfg_residual_diagnostics.json",dict(SignedErrorDefinition="prediction minus actual, days",
              Quantiles=dict(zip(["Min","P05","P25","Median","P75","P95","Max"],map(float,q))),
              UnderpredictionCount=int((residual<0).sum()),OverpredictionCount=int((residual>0).sum()),
              ExactPredictionCount=int((residual==0).sum()),Metrics=sm))
        mp=csv_export("mfg_test_predictions.csv",pd.DataFrame(dict(row_id=te.row_id,prediction_date=te.prediction_date,
                      target=y,prediction=p,baseline_prediction=bp,signed_error=residual,absolute_error=np.abs(residual))))
        check("Manufacturing prediction export rows",len(pd.read_csv(mp))==COUNTS["mfg"][2])
        stage(20,"Manufacturing temporal and history subgroup assessment")
        mfg_groups=subgroup_rows("mfg",te,p,None,bp,None);subgroups.extend(mfg_groups)
        for g in ("PredictionMonth","PriorCompletedHistory"):
            check("Manufacturing "+g+" subgroup accounting",sum(z["N"] for z in mfg_groups if z["Group"]==g)==len(te))
        write("mfg_subgroups.json",mfg_groups)
        flattened=[]
        for row in subgroups:
            base={k:v for k,v in row.items() if k not in ("Selected","Baseline")}
            if row["Status"]=="ASSESSED":
                for label in ("Selected","Baseline"):
                    flattened.append(dict(**base,Model=label,**{k:v for k,v in row[label].items() if k not in ("Confusion","N")}))
            else:flattened.append(base)
        csv_export("subgroup_performance.csv",pd.DataFrame(flattened))

        stage(21,"Validation-to-test generalization and baseline comparison")
        comparisons=[]
        for dep in DEPS:
            r=outputs[dep]
            for k in LEGACY[dep]:
                if k=="Confusion":continue
                v,b,t,tb=r["ValidationSelected"][k],r["ValidationBaseline"][k],r["SelectedMetrics"][k],r["BaselineMetrics"][k]
                comparisons.append(dict(Department=dep,Metric=k,ValidationSelected=v,ValidationBaseline=b,
                    TestSelected=t,TestBaseline=tb,TestMinusValidation=t-v if t is not None and v is not None else None,
                    TestSelectedMinusBaseline=t-tb if t is not None and tb is not None else None))
        write("generalization_comparison.json",comparisons)
        csv_export("generalization_comparison.csv",pd.DataFrame(comparisons))
        check("Frozen models evaluated once on chronological test",evaluated==list(DEPS))
        check("Manufacturing selected model equals baseline on all test metrics",
              agrees(outputs["mfg"]["SelectedMetrics"],outputs["mfg"]["BaselineMetrics"],LEGACY["mfg"]))

        stage(22,"Professional PNG/SVG figures")
        figs=make_figures(out,frames,outputs,subgroups,cal,register)
        check("Six paired PNG/SVG figures",len(figs)==6 and all((out/z["PNG"]).stat().st_size>0 and
              (out/z["SVG"]).stat().st_size>0 for z in figs))
        write("figure_register.json",figs)

        stage(23,"Consolidated business findings, limitations and handover")
        prc=outputs["prc"]["SelectedMetrics"];prcb=outputs["prc"]["BaselineMetrics"]
        mfg=outputs["mfg"]["SelectedMetrics"]
        findings=[
            dict(Department="Procurement",Model=MODELS["prc"],Finding="Retrospective discrimination and calibration only",
                 BalancedAccuracy=prc["BalancedAccuracy"],BaselineBalancedAccuracy=prcb["BalancedAccuracy"],
                 BalancedAccuracyGain=prc["BalancedAccuracy"]-prcb["BalancedAccuracy"],
                 ROC_AUC=prc["ROC_AUC"],AveragePrecision=prc["AveragePrecision"],ClassPrevalence=prc["Prevalence"],
                 Recall=prc["Recall"],FalseNegativeRate=prc["FalseNegativeRate"],Brier=prc["Brier"],
                 BaselineBrier=prcb["Brier"],Recommendation="Withhold operational supplier risk ranking; investigate reliable order-time commitments, supplier-history snapshots and cost-sensitive validation in a new study.",
                 OperationalApproval=False),
            dict(Department="Manufacturing",Model=MODELS["mfg"],Finding="The frozen selected estimator is the training median baseline; no incremental predictive capability against that baseline.",
                 MAE=mfg["MAE"],RMSE=mfg["RMSE"],R2=mfg["R2"],Bias=mfg["Bias"],
                 Recommendation="Withhold production scheduling use; establish release-time routing, quantity and capacity history; assess censoring with an appropriate survival framework if predicting all work orders.",
                 OperationalApproval=False)]
        limitations=[
            "Completed-only outcome selection and reporting-cutoff censoring; not estimates for all initiated orders.",
            "Previously descriptively explored holdout, not a pristine untouched external test.",
            "Historical feature availability, entity-link history and due-date revision history are not established.",
            "Rolling history can use earlier completed outcomes during the test calendar period; strict source replay has not been independently established.",
            "Single enterprise snapshot; no external validation, causal inference or financial utility analysis.",
            "Subgroups are descriptive, not causal or fairness certification; sparse groups are withheld; December is incomplete.",
            "No retraining, hyperparameter changes, threshold optimization, recalibration, or model replacement performed.",
            "No deployment, certified KPIs, health scores or public release approval."]
        write("business_findings.json",dict(Findings=findings,Limitations=limitations,
              TechnicalEvaluationIsNotPredictiveFitnessCertification=True,
              OperationalModel_Approved=False))
        csv_export("test_metrics.csv",pd.DataFrame([dict(Department=d,Model=l,**{k:v for k,v in outputs[d][r].items() if k!="Confusion"})
              for d in DEPS for l,r in [(MODELS[d],"SelectedMetrics"),("training_only_reference","BaselineMetrics")]]))
        write("evaluation_handover.json",dict(SelectedModels=MODELS,FeatureOrder=FEATURES,TestRows={d:len(frames[d]["test"]) for d in DEPS},
              TestEvaluated=True,PreviouslyExplored=True,ModelsTrained=0,RetrainingAuthorized=False,
              Threshold=.5,PredictionArtifacts=["prc_test_predictions.csv","mfg_test_predictions.csv"],
              InternalOnly=True,DeploymentAuthorized=False,PublicReleaseApproved=False,
              Stage56I="Retrospective interpretability and model limitations assessment only; separate authorization required for future model development or operational use."))
        check("No operational authorization in findings",all(z["OperationalApproval"] is False for z in findings))

        stage(24,"Preservation and Stage 56I technical readiness")
        preservation=dict(Production_Unchanged=sha(db)==before==BASE,NoExitSidecars=not sidecars(db),
                          Historical_Unchanged=all(sha(p)==h for p,h in pins.items()),
                          DatabaseWriteOperations=0,ModelsTrained=0)
        for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged"):check(k,preservation[k])
        check("All preceding controls passed",all(r["Passed"] for r in controls))
        write("preservation.json",preservation)
        write("stage56I_readiness.json",dict(Ready_For_Stage56I=True,Independent_Evaluation_Passed=True,
              TestEvaluated=True,Operational_Model_Approved=False,DeploymentAuthorized=False,
              RetrainingAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        completed_phases.append(active_phase);active_phase=0
        ready=True
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}"
        print("EXECUTION ERROR:",error,flush=True)
        traceback.print_exc()
    finally:
        if conn is not None:conn.close()
        # Repeat preservation even on partial failure. Do not turn a failed run into a success.
        try:
            final_prod=sha(db) if db.is_file() else None
            history_unchanged=all(p.is_file() and sha(p)==h for p,h in pins.items())
            final_checks=dict(Production_Unchanged=before is not None and final_prod==before==BASE,
                              NoExitSidecars=not sidecars(db),Historical_Unchanged=history_unchanged,
                              HistoricalFilesRechecked=len(pins),DatabaseWriteOperations=0,ModelsTrained=0)
            if not all(final_checks[k] for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged")):
                ready=False;error=(error+"; " if error else "")+"Final preservation check failed or incomplete"
            if not ready:
                write("preservation.json",final_checks)
                write("stage56I_readiness.json",dict(Ready_For_Stage56I=False,Independent_Evaluation_Passed=False,
                                                      DeploymentAuthorized=False,PublicReleaseApproved=False))
        except Exception as exc:
            ready=False;error=(error+"; " if error else "")+"Final preservation error: "+repr(exc)
        write("controls.json",controls)
        summary=dict(Script="56H",Version="1.0",Controls_Assessed=len(controls),
          Controls_Passed=sum(r["Passed"] for r in controls),Controls_Failed=sum(not r["Passed"] for r in controls),
          Independent_Evaluation_Passed=ready,Ready_For_Stage56I=ready,
          Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=report_count,
          Historical_Controls_Registered=historical_controls,Historical_Summaries_Authenticated=len(summaries),
          Phases_Completed=len(completed_phases),Departments_Assessed=8 if ready else 0,
          Predictive_Datasets=2 if ready else 0,Models_Evaluated=len(evaluated),
          Test_Records_Evaluated=sum(len(frames[d]["test"]) for d in evaluated),
          Production_SHA256=before,Business_KPIs_Certified=0,Health_Scores_Calculated=0,
          Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,
          Test_Evaluated=len(evaluated)==2,Holdout_Previously_Explored=True,
          Historical_Availability_Verified=False,Deployment_Authorized=False,
          Operational_Model_Approved=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,
          Execution_Error=error,Archive=str(out),Report_SHA256=dict(manifest))
        # Summary is its own separately reported hash, not a recursive manifest entry.
        path=out/"summary.json"
        path.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2));print("Summary SHA256:",sha(path),flush=True)
    return 0 if ready else 1


if __name__=="__main__":
    sys.exit(main())
