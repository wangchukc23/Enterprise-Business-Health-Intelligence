"""59C: validate saved restricted Power BI evidence, then fingerprint the PBIX.
Standard library only. The PBIX is not opened by a Power BI engine; saved
exports are validated, not cryptographically bound to the PBIX. No production
database changes, no publication, and no business/operational certification.
"""
from __future__ import annotations
import argparse, collections, csv, datetime as dt, decimal, hashlib, json, re, sys
from pathlib import Path
from urllib.parse import unquote

D = decimal.Decimal
TOL = D("1e-12")
STAGE = "59C"
RUN_FOLDER = "20261216_213036_515252"
REQUIRED = {
    "rows":"59B_01_row_count_validation.tsv",
    "metadata":"59B_04_column_metadata_post_correction.tsv",
    "nulls":"59B_08_null_reconciliation.tsv",
    "values":"59B_09_data_value_reconciliation.tsv",
    "candidate":"59B_11_relationship_candidate_validation.tsv",
    "virtual":"59B_13_department_filtering_validation.tsv",
    "relationships":"59B_14_physical_relationship_validation.tsv",
    "physical":"59B_16_physical_filter_propagation_validation.tsv",
    "draft":"59B_18_full_dax_measure_validation.tsv",
    "measures":"59B_19_implemented_measure_inventory.tsv",
    "permanent":"59B_20_permanent_dax_measure_validation.tsv",
    "final":"59B_21_final_semantic_model_integrity.tsv"
}
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest().upper()

def read(p, delimiter=","):
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader=csv.DictReader(f,delimiter=delimiter)
        if not reader.fieldnames: raise ValueError(f"Missing headers: {p}")
        headers=[x[1:-1] if x.startswith("[") and x.endswith("]") else x for x in reader.fieldnames]
        if len(set(headers))!=len(headers):raise ValueError(f"Duplicate headers: {p}")
        reader.fieldnames=headers
        out=[]
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed record: {p}, line {reader.line_num}")
            out.append(row)
        return out

def index(rows, key):
    out={}
    for row in rows:
        k=key(row)
        if k in out:raise ValueError(f"Duplicate evidence key: {k}")
        out[k]=row
    return out

def clean_dax(s):
    return "".join(x if x.startswith(('"',"'")) else re.sub(r"\s+","",x)
                   for x in re.split(r'("[^"]*"|\'[^\']*\')',s))

def dec(s):
    if s is None or s=="":return None
    v=D(s)
    if not v.is_finite():raise ValueError(f"Nonfinite number: {s}")
    return v

def equal(a,b):
    return a==b or (a is not None and b is not None and abs(a-b)<=max(abs(a),abs(b))*TOL)

def boolean(s):
    if s.casefold() not in {"true","false"}:raise ValueError(f"Invalid boolean: {s}")
    return s.casefold()=="true"

def typed(s,t):
    if s is None:return None
    if t=="text":return s
    if t=="date":return dt.date.fromisoformat(s)
    if t=="logical":return boolean(s)
    if t=="whole number":return int(s)
    if t=="decimal number":return dec(s)
    raise ValueError(f"Unrecognized type: {t}")

def unpack(s):
    parts=[]
    for x in s.split("|"):
        if x=="N":parts.append(None)
        elif x.startswith("V"):parts.append(unquote(x[1:], errors="strict"))
        else:raise ValueError("Malformed RowPayload token")
    return parts

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument("--run-directory",type=Path,help="59B source archive directory (unzipped)")
    ap.add_argument("--evidence",type=Path)
    ap.add_argument("--pbix",type=Path)
    ap.add_argument("--preflight",action="store_true")
    ap.add_argument("--authorize-restricted-technical-closure",action="store_true")
    a=ap.parse_args()
    root=a.root.resolve()
    model=root/"06_PowerBI"/"01_Semantic_Model"
    run=(a.run_directory or root/"04_SQL"/"Database"/"Backups"/"Enterprise_PowerBI_Semantic_Implementation_Runs"/RUN_FOLDER).resolve()
    evidence=(a.evidence or model/"Validation_Evidence").resolve()
    pbix=(a.pbix or model/"Enterprise_Business_Health_Intelligence_Recovery_02.pbix").resolve()
    paths={k:evidence/v for k,v in REQUIRED.items()}
    missing=[p for p in [run/"manifest.json",pbix,*paths.values()] if not p.is_file()]
    print("Source:",run,"\nEvidence:",evidence,"\nPBIX:",pbix)
    if missing:
        print("Missing required inputs (no closure generated):")
        for p in missing:print(" -",p)
        return 2
    if a.preflight:
        print(f"Preflight: PASS — {len(paths)} required evidence files, source manifest and PBIX found. Contents not validated.")
        return 0
    if not a.authorize_restricted_technical_closure:
        ap.error("Explicit --authorize-restricted-technical-closure required; no outputs created.")
    controls=[]
    def check(name,ok,detail=""):
        controls.append({"Control":name,"Status":"PASS" if ok else "FAIL","Detail":str(detail)})
    def coverage(name,expected,actual):
        check(name,expected.keys()==actual.keys(),f"expected={len(expected)} actual={len(actual)} missing={len(expected.keys()-actual.keys())} unexpected={len(actual.keys()-expected.keys())}")
    fingerprints=[]
    error=None
    pbhash=None
    try:
        input_paths=[("PBIX",pbix),("59B manifest",run/"manifest.json"),*[(k,p) for k,p in paths.items()]]
        for label,p in input_paths:
            fingerprints.append({"Input":label,"Path":str(p),"Bytes":p.stat().st_size,"SHA256":sha(p)})
        pbhash=fingerprints[0]["SHA256"]
        check("PBIX is nonempty",pbix.stat().st_size>0)
        manifest=json.loads((run/"manifest.json").read_text(encoding="utf-8-sig"))
        check("59B manifest registered files",len(manifest)==214,len(manifest))
        bad=[]
        for relative,h in manifest.items():
            p=(run/relative).resolve()
            if not p.is_relative_to(run) or not p.is_file() or sha(p)!=h.upper():bad.append(relative)
        check("59B archived source fingerprints",not bad,f"verified={len(manifest)-len(bad)}; failures={bad}")
        if bad:raise ValueError("Source archive fingerprint mismatch")
        tables={x["Table"]:x for x in read(run/"table_configuration.csv")}
        cols=collections.defaultdict(list)
        for x in read(run/"column_configuration.csv"):cols[x["Table"]].append(x)
        inv={x["Table"]:x for x in read(run/"source_inventory.csv")}
        keys={x["Table"]:x["CandidateKey"].split(" | ") for x in read(run/"candidate_keys.csv")}
        src={t:read(run/"Sources"/inv[t]["Filename"]) for t in tables}
        check("Source table/column/row scope",(len(tables),sum(map(len,cols.values())),sum(map(len,src.values())))==(67,614,6122))
        check("CSV table dimensions",all(len(src[t])==int(tables[t]["Rows"]) and len(cols[t])==int(tables[t]["Columns"]) and list(src[t][0])==[x["Column"] for x in cols[t]] for t in tables))
        raw={k:read(p,"\t") for k,p in paths.items()}
        # Row counts, metadata, nulls
        e={t:len(rows) for t,rows in src.items()}; ar=index(raw["rows"],lambda x:x["Table"])
        coverage("Row-count coverage",e,ar)
        check("67 actual row-count results",len(e)==67 and e.keys()==ar.keys() and all(int(ar[t]["Expected Rows"])==n==int(ar[t]["Actual Rows"]) and ar[t]["Validation"]=="PASS" for t,n in e.items()))
        em={(t.casefold(),x["Column"].casefold()):x for t,cs in cols.items() for x in cs}
        am=index(raw["metadata"],lambda x:(x["Table"].casefold(),x["Column"].casefold()))
        coverage("Column metadata coverage",em,am)
        types={"text":"Text","whole number":"Integer","decimal number":"Number","logical":"True/False","date":"Date"}
        check("Column metadata: type, source column, data and non-summarization",em.keys()==am.keys() and all(y["Data Type"]==types[em[k]["Type"]] and y["Source Column"].casefold()==k[1] and y["Column Type"]=="Data" and y["Summarization"]=="None" for k,y in am.items()))
        en={(t.casefold(),x["Column"].casefold()):sum(r[x["Column"]]=="" for r in src[t]) for t,cs in cols.items() for x in cs}
        an=index(raw["nulls"],lambda x:(x["Table"].casefold(),x["Column"].casefold()))
        coverage("Null-count coverage",en,an)
        check("614 actual null counts",en.keys()==an.keys() and all(int(an[k]["Expected Blanks"])==n==int(an[k]["Actual Blanks"]) and an[k]["Validation"]=="PASS" for k,n in en.items()))
        check("Source total blank cells",sum(en.values())==4021,sum(en.values()))
        # Full value payloads. Candidate keys match case-insensitively, values exactly except numeric tolerance.
        payloads=collections.defaultdict(list)
        for x in raw["values"]:
            payloads[x["Table"]].append(unpack(x["RowPayload"]))
        check("Data export tables",set(payloads)==set(src))
        vc=collections.Counter()
        for t,cs in cols.items():
            fields=[x["Column"] for x in cs]; tp=[x["Type"] for x in cs]; ki=[fields.index(k) for k in keys[t]]
            ers=[[typed(row[f] if row[f]!="" else None,typ) for f,typ in zip(fields,tp)] for row in src[t]]
            ars=[]
            for row in payloads[t]:
                if len(row)!=len(fields):raise ValueError(f"Payload width mismatch: {t}")
                ars.append([typed(v,typ) for v,typ in zip(row,tp)])
            def rowkey(row):return tuple(row[i].casefold() if tp[i]=="text" else row[i] for i in ki)
            ex=index(ers,rowkey); ac=index(ars,rowkey)
            vc["missing"]+=len(ex.keys()-ac.keys());vc["extra"]+=len(ac.keys()-ex.keys())
            for k in ex.keys()&ac.keys():
                vc["rows"]+=1
                for typ,a,b in zip(tp,ex[k],ac[k]):
                    vc["cells"]+=1
                    if a==b:vc["exact"]+=1
                    elif typ=="decimal number" and equal(a,b):vc["tolerance"]+=1
                    else:vc["mismatch"]+=1
        check("Complete value rows and cells",vc["rows"]==6122 and vc["cells"]==48693 and vc["missing"]==vc["extra"]==0,dict(vc))
        check("Actual cell equivalence (decimal relative tolerance 1e-12)",vc["mismatch"]==0,dict(vc))
        # Structural candidates and virtual department filtering
        rel=read(run/"relationship_configuration.csv")
        cr=index(raw["candidate"],lambda x:int(x["Candidate"]))
        check("Candidate coverage",set(cr)==set(range(1,43)) and len(rel)==42)
        departments={x["Department"] for x in src["Departments"]}
        check("Department dimension key",len(departments)==len(src["Departments"])==8 and "" not in departments)
        virt={}
        nblocked=0; candidate_ok=True
        for i,x in enumerate(rel,1):
            t,field=x["To"][:-1].split("[");counts=collections.Counter(y[field] for y in src[t])
            bad=sorted(counts.keys()-departments)
            if bad:nblocked+=1
            else:
                for d in departments:virt[(str(i),t,d)]=counts[d]
            arow=cr.get(i,{})
            candidate_ok &= (
                arow.get("Parent")==x["From"] and arow.get("Child")==x["To"]
                and all(arow.get(k)=="0" for k in ("Parent Duplicate Rows","Parent Blank Rows","Child Blank Rows"))
                and arow.get("Expected Unmatched Keys")==arow.get("Actual Unmatched Keys")==str(len(bad))
                and arow.get("Expected Unmatched Values")==arow.get("Actual Unmatched Values")==", ".join(bad)
                and arow.get("Evidence Validation")=="PASS"
                and arow.get("Structural Disposition")==("BLOCKED" if bad else "MATCHED CANDIDATE - REVIEW REQUIRED"))
        check("42 candidate structural evidence",candidate_ok and nblocked==1,"41 matched; 1 blocked")
        av=index(raw["virtual"],lambda x:(x["Candidate"],x["Child Table"],x["Department"]))
        coverage("Virtual filtering coverage",virt,av)
        check("328 virtual filters",virt.keys()==av.keys() and all(int(av[k]["Expected Rows"])==n==int(av[k]["Actual Virtual Filter Rows"]) and av[k]["Validation"]=="PASS" for k,n in virt.items()) and len(virt)==328)
        # Physical relationship export; support either full or projected inventory headers.
        def val(row,*names):return next((row[n] for n in names if n in row),"")
        observed=set();physical_ok=True
        for x in raw["relationships"]:
            ft=val(x,"FromTable","From Table");tt=val(x,"ToTable","To Table")
            fc=val(x,"FromColumn","From Column");tc=val(x,"ToColumn","To Column")
            fcard=val(x,"FromCardinality","From Cardinality");tcard=val(x,"ToCardinality","To Cardinality")
            if ft=="Departments":ft,tt=tt,ft;fc,tc=tc,fc;fcard,tcard=tcard,fcard
            observed.add((ft,fc,tt,tc))
            physical_ok &= (fcard=="Many" and tcard=="One" and val(x,"IsActive","Active").casefold()=="true" and val(x,"CrossFilteringBehavior","Cross Filter")=="OneDirection" and x["State"]=="Ready")
        check("Exactly two approved single-direction active relationships",physical_ok and len(raw["relationships"])==2 and observed=={("Monthly","Department","Departments","Department"),("Quarterly","Department","Departments","Department")})
        physical=index(raw["physical"],lambda x:val(x,"Departments[Department]","Department"))
        pc={t:collections.Counter(x["Department"] for x in src[t]) for t in ("Monthly","Quarterly")}
        check("Eight physical department filter results",set(physical)==departments and all(physical[d]["Validation"]=="PASS" and all(int(physical[d][f"Expected {t} Rows"])==pc[t][d]==int(physical[d][f"Actual {t} Rows"]) for t in pc) for d in departments))
        # Draft registry, eligibility, permanent expressions, actual tests.
        reg=read(run/"draft_measure_registry.csv")
        eligibility={x["Name"]:int(x["EligibleRows"]) for x in read(run/"measure_eligibility.csv")}
        approved={x["Name"]:x for x in reg if eligibility[x["Name"]]>0}
        check("Draft/eligible measure scope",len(reg)==34 and len(approved)==32 and sum(eligibility.values())==724)
        def measure_expected(only_approved):
            exp={}
            for m in reg:
                if only_approved and m["Name"] not in approved:continue
                for row in src[m["Table"]]:
                    if (row["Department"],row["Measure"],row["Unit"])==(m["Department"],m["Measure"],m["Unit"]):
                        exp[(m["Name"],"Period: "+row["Period"])]=dec(row["Value"]) if boolean(row["Complete"]) and boolean(row["Eligible"]) else None
                for g in ("multiple periods","conflicting department","conflicting measure"):exp[(m["Name"],"Guard: "+g)]=None
            return exp
        for label,only,n in [("draft",False,918),("permanent",True,864)]:
            ee=measure_expected(only)
            aa=index(raw[label],lambda x:(x["Measure"],x["Test"]))
            coverage(label+" measure test coverage",ee,aa)
            check(label+" actual values and guards",len(ee)==n and ee.keys()==aa.keys() and all(equal(e,dec(aa[k]["Expected"])) and equal(e,dec(aa[k]["Actual"])) and aa[k]["Validation"]=="PASS" for k,e in ee.items()))
        imeas=index(raw["measures"],lambda x:x["Name"])
        coverage("Permanent measure inventory",approved,imeas)
        def format_expected(unit):return "#,0" if unit in ("records","distinct customers per period") else "0.00%" if unit=="proportion" else "0.00"
        check("32 stored expressions, valid state, format and description",approved.keys()==imeas.keys() and all(
            x["Table"]==approved[k]["Table"] and clean_dax(x["Expression"])==clean_dax(approved[k]["DAX_Draft"].split(" = ",1)[1])
            and x["State"]=="Valid" and x["DataType"]=="Number"
            and (x["FormatString"] or x["FormatStringDefinition"])==format_expected(approved[k]["Unit"])
            and x["DisplayFolder"]=="Restricted retrospective measures" and "Not certified" in x["Description"]
            for k,x in imeas.items()))
        final={"Model Tables":67,"Data Columns":614,"Staging Columns":0,"Summarization Violations":0,"Total Relationships":2,"Active Relationships":2,"Total Measures":32,"Monthly Measures":16,"Quarterly Measures":16,"Invalid Measures":0,"Blocked Receipt Measures":0}
        check("Final exported model integrity",len(raw["final"])==1 and all(int(raw["final"][0][k])==v for k,v in final.items()))
        check("All fingerprinted inputs unchanged during validation",all(sha(Path(x["Path"]))==x["SHA256"] for x in fingerprints))
    except Exception as e:
        error=f"{type(e).__name__}: {e}"
        check("Validation completed without exception",False,error)
    status="PASS" if controls and all(x["Status"]=="PASS" for x in controls) and not error else "FAIL"
    out=root/"04_SQL"/"Database"/"Backups"/"Enterprise_PowerBI_Semantic_Model_Closure_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    for name,rows in [("validation_controls.csv",controls),("input_fingerprints.csv",fingerprints)]:
        with (out/name).open("w",encoding="utf-8",newline="") as f:
            if rows:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={"Stage":STAGE,"Status":status,"Controls":len(controls),"Failed":sum(x["Status"]=="FAIL" for x in controls),"EvidenceFilesRequired":len(paths),"PBIX":str(pbix),"PBIX_SHA256":pbhash,"EvidenceBasedTechnicalClosure":status=="PASS","LivePBIXEngineInspectionPerformed":False,"ExportsCryptographicallyBoundToPBIX":False,"Scope":"Restricted retrospective technical reporting only","OperationalApproval":False,"CertifiedKPIs":False,"EnterpriseHealthScoringAuthorized":False,"PublicReleaseApproved":False,"ProductionDatabaseModified":False,"Error":error}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    (out/"README.md").write_text("# Restricted technical closure\n\nIndependent comparison of saved Power BI exports with the 59B archive. The PBIX bytes were fingerprinted, not inspected through the live engine; the exports are not cryptographically bound to that PBIX. No operational deployment, KPI certification, health scoring, or public release is authorized.\n",encoding="utf-8")
    (out/"manifest.json").write_text(json.dumps({p.name:sha(p) for p in out.iterdir() if p.is_file()},indent=2)+"\n",encoding="utf-8")
    print(f"59C: {status}\nControls: {summary['Controls']}\nFailed: {summary['Failed']}\nArchive: {out}\nError: {error}")
    return 0 if status=="PASS" else 1
if __name__=="__main__":sys.exit(main())
