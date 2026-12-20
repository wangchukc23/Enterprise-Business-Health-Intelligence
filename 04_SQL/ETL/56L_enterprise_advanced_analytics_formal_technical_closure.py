"""56L | Enterprise advanced analytics formal technical closure.
Creates authenticated, aggregate-only analytical handover snapshots for Python,
Excel and Power BI. No model training, inference, deployment, health scoring,
KPI certification, production writes, or public release. Standard library only.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import pathlib
import platform
import re
import sqlite3
import sys
import traceback
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ROOT = pathlib.Path(r"D:\Academic\Project\Enterprise_Business_Health_Intelligence")
BASE = "E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D"
CUTOFF = "2026-12-13"
DEPARTMENTS = {"fin":"Finance","sales":"Sales and Commercial","prc":"Procurement","mfg":"Manufacturing","inv":"Inventory and Supply Planning","hr":"Human Resources","payroll":"Payroll","service":"Service Management"}
FEATURES = ["calendar_month","weekday","elapsed_days","entity_prior_completed","entity_prior_mean_target","entity_history_missing"]
EXPECTED_PARTS = {("prc","train"):8396,("prc","validation"):3964,("prc","test"):5343,("mfg","train"):7984,("mfg","validation"):1861,("mfg","test"):2152}
EXPECTED_BASE = dict(Tables=85,BusinessTables=82,Views=242,Indexes=82,BusinessRecords=2270230,BusinessColumns=922)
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
 ('Enterprise_Model_Decision_Support_Runs',
  '20261216_191401_425897',
  '96B6480DFE4E9BE85B244BFD6A955E55800FC970C8BD4F768A976B78822086A9',
  56,
  2158,
  'Decision_Support_Assessment_Passed',
  'Ready_For_Stage56K'),
 ('Enterprise_Advanced_Analytics_Independent_Validation_Runs',
  '20261216_193558_549674',
  'C0DE1BBAC784D5093E69E7FEB5FE8CEDDA2A8DF34BF2934A9BF004E3D12AC5BC',
  34,
  7042,
  'Independent_Analytics_Validation_Passed',
  'Ready_For_Stage56L')]

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest().upper()

def load(path):return json.loads(path.read_text(encoding="utf-8-sig"))

def close(a,b):
    if type(a) is bool or type(b) is bool:return type(a) is bool and type(b) is bool and a==b
    if a is None or b is None:return a is None and b is None
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(close(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(close(x,y) for x,y in zip(a,b))
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-8)
    return a==b

def subset(a,b):return all(k in b and close(v,b[k]) for k,v in a.items())

def keyed(rows,fields):
    result={tuple(r[k] for k in fields):r for r in rows}
    if len(result)!=len(rows):raise ValueError("Nonunique grain: "+str(fields))
    return result

def reconcile(check,label,a,b,keys,partial=False):
    aa,bb=keyed(a,keys),keyed(b,keys)
    check(label+" row coverage",aa.keys()==bb.keys(),len(aa))
    for key in aa:
        check(label+" "+" / ".join(map(str,key)),subset(aa[key],bb[key]) if partial else close(aa[key],bb[key]))

def safe_name(name):
    return isinstance(name,str) and bool(name) and name not in (".","..") and pathlib.Path(name).name==name and not any(c in name for c in ("/","\\",":","\0"))

def no_sidecars(db):
    return not any(pathlib.Path(str(db)+s).exists() for s in ("-wal","-shm","-journal"))

def quote(name):return '"'+name.replace('"','""')+'"'

def scalar(v):
    if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
    if isinstance(v,float) and not math.isfinite(v):raise ValueError("Nonfinite numeric value")
    if v is None or isinstance(v,(bool,int,float,str)):return v
    raise ValueError("Unsupported scalar "+repr(type(v)))

def field_columns(rows):
    return list(dict.fromkeys(k for r in rows for k in r))

def field_type(values):
    vals=[v for v in values if v is not None]
    if not vals:return "text"
    if all(type(v) is bool for v in vals):return "logical"
    if all(type(v) is int for v in vals):return "whole number"
    if all(type(v) in (int,float) for v in vals):return "decimal number"
    if all(isinstance(v,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",v) for v in vals):return "date"
    return "text"

def csv_value(v):
    if v is None:return ""
    if type(v) is bool:return "TRUE" if v else "FALSE"
    if isinstance(v,str) and v[:1] in ("=","+","-","@","\t","\r"):
        # Prevent spreadsheet-formula interpretation in CSV; typed Excel cells are literal text.
        return "'"+v
    return str(v)

def write_csv(path,cols,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(cols);w.writerows([[csv_value(r.get(c)) for c in cols] for r in rows])

def valid_csv(path,cols,rows):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.reader(f))==[cols]+[[csv_value(r.get(c)) for c in cols] for r in rows]

def excel_col(n):
    text=""
    while n:
        n,rem=divmod(n-1,26);text=chr(65+rem)+text
    return text

def xml_text(v):
    # XML 1.0 does not support certain control characters.
    if any(ord(c)<32 and c not in "\t\n\r" for c in v):raise ValueError("Illegal XML control character")
    if len(v)>32767:raise ValueError("Excel cell exceeds 32767 characters")
    return escape(v)

def cell(ref,v,style=0):
    st=f' s="{style}"' if style else ""
    if v is None:return f'<c r="{ref}"{st}/>'
    if type(v) is bool:return f'<c r="{ref}"{st} t="b"><v>{int(v)}</v></c>'
    if type(v) in (int,float):return f'<c r="{ref}"{st}><v>{v}</v></c>'
    return f'<c r="{ref}"{st} t="inlineStr"><is><t xml:space="preserve">{xml_text(str(v))}</t></is></c>'

MAIN="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG="http://schemas.openxmlformats.org/package/2006/relationships"
CTYPE="http://schemas.openxmlformats.org/package/2006/content-types"
STYLES=f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="{MAIN}">
<numFmts count="1"><numFmt numFmtId="164" formatCode="0.0000"/></numFmts>
<fonts count="3"><font><sz val="10"/><name val="Calibri"/><color rgb="FF263548"/></font>
<font><b/><sz val="10"/><name val="Calibri"/><color rgb="FFFFFFFF"/></font>
<font><b/><sz val="14"/><name val="Calibri"/><color rgb="FF16324F"/></font></fonts>
<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF16324F"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="9">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1" applyFill="1" applyFont="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"><alignment vertical="center"/></xf>
<xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyAlignment="1" applyFill="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"><alignment vertical="center"/></xf>
<xf numFmtId="164" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"><alignment vertical="center"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="11" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"><alignment vertical="center"/></xf>
<xf numFmtId="11" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"><alignment vertical="center"/></xf>
</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''

def xlsx_sheet(name,cols,rows):
    if len(rows)+5>1048576 or len(cols)+1>16384:raise ValueError("Excel worksheet limit")
    # Title and notes are separated from the actual table; table rows keep their original grain.
    end=excel_col(len(cols)+1);last=len(rows)+5
    widths=[]
    for c in cols:
        sample=[str(r.get(c)) for r in rows if r.get(c) is not None]
        maxlen=max([len(c)]+[len(v) for v in sample])
        widths.append(min(65,max(13,maxlen+2)))
    lines=[f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{MAIN}">',
           f'<dimension ref="A1:{end}{last}"/>',
           '<sheetViews><sheetView showGridLines="0" workbookViewId="0"><pane xSplit="1" ySplit="5" topLeftCell="B6" activePane="bottomRight" state="frozen"/><selection pane="bottomRight" activeCell="B6" sqref="B6"/></sheetView></sheetViews>',
           '<sheetFormatPr defaultRowHeight="14"/>','<cols><col min="1" max="1" width="2" customWidth="1"/>']
    for j,w in enumerate(widths,2):lines.append(f'<col min="{j}" max="{j}" width="{w}" customWidth="1"/>')
    lines+=['</cols><sheetData>',f'<row r="2" ht="22" customHeight="1">{cell("B2",name.replace("_"," ").title(),2)}</row>',
            f'<row r="3" ht="30" customHeight="1">{cell("B3","Internal retrospective snapshot | Not certified or approved for operational use",6)}</row>',
            '<row r="5" ht="29" customHeight="1">'+''.join(cell(excel_col(j)+"5",k,1) for j,k in enumerate(cols,2))+'</row>']
    for ix,r in enumerate(rows,6):
        count=max([1]+[math.ceil(len(str(r.get(c,"")))/max(10,widths[j]-2)) for j,c in enumerate(cols) if isinstance(r.get(c),str)])
        height=min(409,max(14,count*14))
        styles=lambda v: (8 if ix%2==0 else 7) if isinstance(v,float) and 0<abs(v)<0.0001 else (5 if ix%2==0 else 4) if isinstance(v,float) else (3 if ix%2==0 else 0)
        lines.append(f'<row r="{ix}" ht="{height}" customHeight="1">'+''.join(cell(excel_col(j)+str(ix),r.get(c),styles(r.get(c))) for j,c in enumerate(cols,2))+'</row>')
    lines+=['</sheetData>',f'<autoFilter ref="B5:{end}{last}"/>']
    if len(cols)>1:lines.append(f'<mergeCells count="2"><mergeCell ref="B2:{end}2"/><mergeCell ref="B3:{end}3"/></mergeCells>')
    lines+=['<pageMargins left="0.3" right="0.3" top="0.5" bottom="0.5" header="0.25" footer="0.25"/>','</worksheet>']
    return ''.join(lines)

def write_xlsx(path,tables):
    names=list(tables)
    if len({n.lower() for n in names})!=len(names) or any(len(n)>31 or re.search(r"[\\/*?:\[\]]",n) for n in names):raise ValueError("Invalid Excel sheet name")
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",f'<Types xmlns="{CTYPE}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'+''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(names)+1))+'</Types>')
        z.writestr("_rels/.rels",f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",f'<workbook xmlns="{MAIN}" xmlns:r="{REL}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'+''.join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i,n in enumerate(names,1))+'</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{PKG}">'+''.join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(names)+1))+f'<Relationship Id="rId{len(names)+1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml",STYLES)
        for i,(n,t) in enumerate(tables.items(),1):z.writestr(f"xl/worksheets/sheet{i}.xml",xlsx_sheet(n,t["Columns"],t["Rows"]))

def validate_xlsx(path,tables):
    prefix="{"+MAIN+"}"
    with zipfile.ZipFile(path) as z:
        if z.testzip():return False
        book=ET.fromstring(z.read("xl/workbook.xml"))
        if [x.attrib["name"] for x in book.find(prefix+"sheets")]!=list(tables):return False
        for i,t in enumerate(tables.values(),1):
            ws=ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
            rows={int(r.attrib["r"]):r for r in ws.find(prefix+"sheetData")}
            if len(rows)!=len(t["Rows"])+3:return False
            def read(r):
                v=[]
                for c in r.findall(prefix+"c"):
                    typ=c.attrib.get("t")
                    a=c.find(prefix+"v")
                    if typ=="inlineStr":v.append(c.find(prefix+"is").find(prefix+"t").text or "")
                    elif typ=="b":v.append(a.text=="1")
                    elif a is None:v.append(None)
                    else:v.append(float(a.text) if "." in a.text or "e" in a.text.lower() else int(a.text))
                return v
            if read(rows[5])!=t["Columns"]:return False
            for j,r in enumerate(t["Rows"],6):
                if not close(read(rows[j]),[r.get(c) for c in t["Columns"]]):return False
    return True

def partition_dict(obj,subkey):
    return [dict(Partition=p,**{subkey:k},**v) for p,rr in obj.items() for k,v in rr.items()]

def unit(metric):
    if metric in ("N","Positives","Negatives","TN","FP","FN","TP"):return "records"
    if metric in ("MAE","RMSE","MedianAE","Bias","ActualMean","PredictedMean","ActualMedian","PredictedMedian","P90AbsoluteError","P95AbsoluteError"):return "days"
    if metric in ("R2","ROC_AUC","AveragePrecision","Brier","LogLoss"):return "unitless"
    return "proportion" if metric not in ("Confusion",) else "matrix"

def temporal_unit(measure):
    return {"ActivityCount":"records","Customer":"distinct customers per period","DelayDays":"days (mean)","CycleDays":"days (mean)","LateFlag":"proportion","NegativeProjectionFlag":"proportion","ReceiptAmount":"raw amount (currency unverified)","RegularHours":"hours (mean)","OvertimeHours":"hours (mean)","BillableHours":"hours (mean)","NonBillableHours":"hours (mean)"}.get(measure,"source measure")

def self_test():
    import tempfile
    assert len(PINS)==20 and sum(p[3] for p in PINS)==689 and sum(p[4] for p in PINS)==24329
    assert 20+sum(p[3] for p in PINS)==709
    assert not safe_name("../summary.json") and safe_name("summary.json")
    assert close(1,1.0) and not close(True,1) and not close(None,0)
    assert excel_col(1)=="A" and excel_col(27)=="AA"
    with tempfile.TemporaryDirectory() as tmp:
        d=pathlib.Path(tmp);rows=[dict(Name="Example & test",N=1,Value=0.125,Approved=False,Missing=None),dict(Name="=SUM(A1:A2)",N=0,Value=-1.5,Approved=True,Missing=None)]
        cols=field_columns(rows);write_csv(d/"test.csv",cols,rows);assert valid_csv(d/"test.csv",cols,rows)
        tables={"Example":{"Columns":cols,"Rows":rows}};write_xlsx(d/"test.xlsx",tables);assert validate_xlsx(d/"test.xlsx",tables)
    print("56L self-tests passed: pinned counts, CSV preservation, typed Excel workbook and governance; no production files accessed.")


class Register:
    """Typed, aggregate-only tables with explicit lineage and nonadditive grain."""
    def __init__(self,check,paths,hashes):
        self.tables={};self.check=check;self.paths=paths;self.hashes=hashes
    def add(self,name,rows,keys,source,scope,expected=None):
        if name in self.tables or not rows:raise ValueError("Duplicate or empty register "+name)
        check=self.check
        check(name+" grain and population",len(keyed(rows,keys))==len(rows) and (expected is None or len(rows)==expected),len(rows))
        source=list(source) if isinstance(source,list) else [source]
        lineage=[]
        for stage,report in source:
            p=self.paths[stage]/(report+".json")
            check(name+" authenticated lineage "+stage+" "+report,p in self.hashes)
            lineage.append(dict(Stage=stage,Report=report+".json",SHA256=self.hashes[p]))
        cols=field_columns(rows)
        check(name+" privacy-safe aggregate columns",not set(map(str.lower,cols))&{"row_id","anonymousrowid","supplierid","employeeid","customerid","workorderid","purchaseorderid"})
        new=[{k:scalar(r.get(k)) for k in cols} for r in rows]
        self.tables[name]={"Columns":cols,"Rows":new,"Grain":list(keys),"Scope":scope,"Lineage":lineage}
        return new
    def direct(self,name,get,stage,report,keys,scope,expected=None,transform=None):
        raw=get(stage,report)
        rows=transform(raw) if transform else raw
        if not isinstance(rows,list) or any(not isinstance(x,dict) for x in rows):raise ValueError("Table expected "+name)
        return self.add(name,rows,keys,(stage,report),scope,expected)

def make_registers(read,reg,check):
    """Build complete aggregate registers. No record-level models, predictions or identifiers."""
    A,B,C,D,E,F,G,H,I,J,K=[lambda n,k="56"+k:read(k,n) for k in "ABCDEFGHIJK"]
    def direct(name,k,r,keys,scope,n=None,transform=None):return reg.direct(name,read,"56"+k,r,keys,scope,n,transform)
    def pair_rows(data,labels):
        return [dict(**{labels[0]:k,labels[1]:s},**v) for k,x in data.items() for s,v in x.items()]
    # Feasibility, scope and measurement status.
    feas=A("departmental_feasibility");stats=K("feasibility_validation");idx=keyed(stats,["Department"])
    check("Eight feasibility departments",{r["Department"] for r in feas}==set(DEPARTMENTS)=={r["Department"] for r in stats})
    for r in feas:
        p=idx[(r["Department"],)]
        check("Feasibility reconciliation "+r["Department"],p["Rows"]==r["Rows"] and p["DistinctKeys"]==r["Distinct_Keys"] and p["Missing"]==r["Missing"] and r["Feature_AsOf_Verified"] is False and r["Model_Training_Authorized"] is False)
    fidx=keyed(feas,["Department"]);bidx=keyed(B("cutoff_assessment"),["Department"]);tidx=keyed(C("departmental_temporal"),["Department"]);jidx=keyed(J("department_recommendations"),["Department"])
    departments=[]
    for d,n in DEPARTMENTS.items():
        f,b,t,j=fidx[(d,)],bidx[(d,)],tidx[(d,)],jidx[(d,)]
        check(d+" scope population accounting",f["Rows"]==b["Counts"]["Rows"]==sum(v for k,v in b["Counts"].items() if k!="Rows") and t["DatedRows"]+t["UndatedRows"]==b["Counts"].get("ON_OR_BEFORE_CUTOFF",0)+b["Counts"].get("UNDATED",0))
        departments.append(dict(Department=d,DepartmentName=n,AnalyticalSource=f["Source"],Question=f["Question"],SourceRows=f["Rows"],HistoricalDatedRows=t["DatedRows"],UndatedRows=t["UndatedRows"],AfterCutoff=b["Counts"].get("AFTER_CUTOFF",0),FirstRecordedDate=f["First_Date"],LastRecordedDate=f["Last_Date"],MonthlyRows=t["MonthlyRows"],QuarterlyRows=t["QuarterlyRows"],PredictiveCandidate=d in ("prc","mfg"),OperationalApproval=False,Restriction=j["Restriction"],Recommendation=j["Recommendation"]))
    reg.add("Departments",departments,["Department"],[("56A","departmental_feasibility"),("56B","cutoff_assessment"),("56C","departmental_temporal"),("56J","department_recommendations")],"One row per department; source populations differ and must not be treated as unique enterprise records",8)
    direct("Feasibility","A","departmental_feasibility",["Department"],"Recorded source coverage; no approved source as-of claims",8)
    direct("Missingness","B","missingness",["Department","Field"],"One row per source field; count of missing or invalid numeric values",
           transform=lambda x:[dict(Department=r["Department"],Field=k,SourceRows=r["Rows"],Missing=v,InvalidNumeric=r["Invalid_Numeric"].get(k)) for r in x for k,v in r["Missing"].items()])
    yield 7
    # Statistical profiles, authenticated cutoff and target analysis.
    dist=B("distributions");reconcile(check,"EDA independently reproduced",K("statistical_validation")["Distributions"],dist,["Department","Measure"])
    check("Twelve descriptive profiles",len(dist)==12 and {r["Department"] for r in dist}==set(DEPARTMENTS))
    direct("Distributions","B","distributions",["Department","Measure"],"Descriptive source measures; not certified KPIs; units vary",12)
    direct("Outlier_profiles","B","outlier_profiles",["Department","Measure"],"Tukey screening counts only; not defects or fraud",12)
    direct("Feature_correlations","B","feature_correlations",["Department","Pair"],"Exploratory associations; no as-of or causal claim",4)
    direct("EDA_findings","B","business_findings",["Department","Measure"],"Descriptive interpretations; no certified result",12)
    target=B("prediction_target_analysis")
    reg.add("Target_accounting",[dict(Department=d,**x["Accounting"]) for d,x in target.items()],["Department"],("56B","prediction_target_analysis"),"Completed retrospective target populations; do not generalize to unresolved outcomes",2)
    yield 8
    # Temporal values retain complete/eligible status and units, not enterprise totals.
    for report,name,n in [("monthly_trends","Monthly",612),("quarterly_trends","Quarterly",204)]:
        rows=C(report);check(name+" authenticated cardinality",len(rows)==n and not any(r["Department"]=="payroll" for r in rows))
        check(name+" incomplete period safeguard",all(r["Eligible"] is False for r in rows if not r["Complete"]))
        check(name+" currency restriction",all(r["Eligible"] is False for r in rows if r["Measure"]=="ReceiptAmount"))
        direct(name,"C",report,["Department","Measure","Period"],"Filter Complete and Eligible; do not sum averages, rates or distinct counts across periods",n,lambda x:[dict(**r,Unit=temporal_unit(r["Measure"])) for r in x])
    check("Independent temporal aggregation cardinalities",K("temporal_aggregation_validation")["MonthlyRows"]==612 and K("temporal_aggregation_validation")["QuarterlyRows"]==204 and K("temporal_aggregation_validation")["PayrollTemporalWithheld"] is True)
    yield 9
    direct("Period_comparisons","C","period_comparisons",["Department","Frequency","Period","Measure","Lag"],"Changes available only on eligible comparison periods; percentages already in percentage units",1632)
    direct("Rolling_averages","C","rolling_averages",["Department","Period","Measure"],"Rolling three eligible monthly observations; no incomplete period extrapolation",612)
    direct("Trend_estimates","C","trend_estimates",["Department","Measure"],"Exploratory slope per month; no causal or forecast inference",17)
    direct("Seasonality","C","seasonality",["Department","Measure","Month"],"Detrended month-of-year pattern; few years, not forecasting",
           transform=lambda x:[dict(Department=r["Department"],Measure=r["Measure"],**m) for r in x for m in r["Months"]])
    direct("Deterioration","C","deterioration_screening",["Department","Measure"],"Exploratory deterioration screening; threshold not approved",17)
    direct("Temporal_findings","C","business_findings",["Department","Measure"],"Historical trend context; no certified performance change",18)
    yield 10
    risk=D("operational_risk_register");reconcile(check,"Anomaly independent register",K("anomaly_validation")["Register"],risk,["Department","Measure"])
    for r in risk:check("Deduplication bounds "+r["Department"]+" "+r["Measure"],0<=r["UniqueFlagged"]<=r["Population"] and close(r["FlagRate"],r["UniqueFlagged"]/r["Population"]) and r["Certified"] is False)
    direct("Anomaly_risk","D","operational_risk_register",["Department","Measure"],"Deduplicated within measure; never sum flags as unique enterprise incidents",10)
    direct("Robust_baselines","D","robust_baselines",["Department","Measure"],"IQR/MAD and rule-only statuses; no approved anomaly thresholds",10)
    direct("Anomaly_method_counts","D","operational_risk_register",["Department","Measure","Method"],"Method counts overlap and are not additive as incidents",transform=lambda x:[dict(Department=r["Department"],Measure=r["Measure"],Method=k,MethodFlags=v) for r in x for k,v in r["MethodCounts"].items()])
    direct("Temporal_anomalies","D","temporal_exceptions",["Department","Measure","Period"],"Rolling previous-six period screening; not certified",612)
    direct("Anomaly_findings","D","business_findings",["Department","Measure"],"Proposed review only; not an operational risk classification",10)
    yield 11
    cohorts=D("outcome_censoring")
    check("72 censoring cohorts",len(cohorts)==72 and all(r.get("Eligible",0)+r.get("UnavailableOutcome",0)==r["SourceRows"] for r in cohorts))
    reconcile(check,"56E availability continuity",cohorts,E("outcome_availability"),["Department","Period"])
    direct("Outcome_censoring","D","outcome_censoring",["Department","Period"],"Only recorded completed eligible outcomes; missing outcomes not assumed zero",72,lambda x:[dict(Department=r["Department"],Period=r["Period"],SourceRows=r["SourceRows"],Eligible=r.get("Eligible",0),UnavailableOutcome=r.get("UnavailableOutcome",0),AvailabilityRate=r.get("Eligible",0)/r["SourceRows"]) for r in x])
    check("Censoring independent review",K("censoring_validation")["Cohorts"]==72 and K("censoring_validation")["SelectionBiasPersists"] is True)
    yield 12
    corr=E("correlations");reconcile(check,"Independent driver coefficients",K("driver_validation")["Pairs"],corr,["PairID"],True)
    check("No transaction joins or causal claims",E("common_grain")["TransactionJoins"]==0 and all(r["Causal"] is False for r in corr))
    direct("Drivers","E","correlations",["PairID"],"Common monthly grain; association only, no causal relationship",11)
    direct("Driver_lags","E","lagged_correlations",["PairID","Lag"],"Lead-lag association not causal evidence; retain lag direction",77)
    direct("Driver_sensitivity","E","sensitivity",["PairID","Scenario"],"Sensitivity to detrending, differencing, latest periods and outcome availability",66)
    direct("Multicollinearity","E","multicollinearity",["Department","Measure"],"VIF across complete common-grain activity measures",7)
    direct("Driver_recommendations","E","business_driver_register",["PairID"],"Investigative hypotheses only; no operational approval",11,lambda x:[{k:v for k,v in r.items() if k!="Sensitivity"} for r in x])
    yield 13
    p=F("partitions");kp=K("predictive_dataset_validation");pdic=keyed(p,["Department","Partition"]);kdic=keyed(kp,["Department","Partition"])
    check("Six dataset partitions",set(pdic)==set(kdic)==set(EXPECTED_PARTS))
    for k,n in EXPECTED_PARTS.items():
        x,y=pdic[k],kdic[k]
        check("Frozen partition "+"/".join(k),x["Rows"]==y["Rows"]==y["SourceDerivedRows"]==n and y["SourceIDHashReconciled"] is True and y["HistoryReconciled"] is True and y["HistoricalAvailabilityVerified"] is False)
    direct("Dataset_partitions","F","partitions",["Department","Partition"],"Chronological completed cohorts with boundary purging; no new training",6)
    direct("Dataset_censoring","F","outcome_censoring",["Department"],"Target eligibility and partition-boundary purges",
           2,lambda x:[dict(Department=d,Eligible=r["eligible"],AfterCutoff=r["after_cutoff"],MissingOrInvalid=r["missing_or_invalid"],OutsideScope=r["outside_scope"],PurgedTrain=r["purged"]["train"],PurgedValidation=r["purged"]["validation"]) for d,r in x.items()])
    yield 14
    fd=F("feature_dictionary")
    check("All candidate features withheld",len(fd)==12 and {(r["Department"],r["Feature"]) for r in fd}=={(d,f) for d in ("prc","mfg") for f in FEATURES} and all(r["Approved"] is False and r["AsOfVerified"] is False for r in fd))
    check("History and leakage controls preserved",F("history_policy")["HistoricalAvailabilityVerified"] is False and F("history_policy")["StrictEarlierCompletion"] is True and F("leakage_audit")["AsOfVerified"] is False and F("censoring_policy")["SelectionBias"] is True)
    direct("Feature_dictionary","F","feature_dictionary",["Department","Feature"],"Candidate features; historical availability and business eligibility unverified",12)
    direct("Feature_missingness","F","missingness",["Department","Feature"],"Missingness across frozen datasets, including training subset",12)
    direct("Feature_redundancy","F","feature_redundancy",["Department","First","Second"],"Training-only rank correlations; no feature reselection",30)
    direct("Feature_shift","F","distribution_shift",["Department","Feature","Partition"],"Relative mean shift against training reference; not approved monitoring threshold",24)
    yield 15
    m=H("frozen_model_register");mj=J("frozen_model_register")
    check("Frozen model continuity",m==I("frozen_model_register")==mj["Models"]==K("model_provenance_validation")["Models"] and mj["ArtifactsDeserialized"] is False)
    check("Selected models remain unchanged",{r["Department"]:r["Model"] for r in m}=={"prc":"logistic_regularized","mfg":"baseline"} and all(r["SelectionUnchanged"] is True for r in m))
    direct("Frozen_models","H","frozen_model_register",["Department"],"Frozen model artifact hashes only; no executable artifact loaded",2)
    direct("Model_comparison","G","model_comparison",["Department","Model","FeatureSet"],"Historical validation-only model comparison; no reselection",18)
    direct("Feature_ablation","G","feature_ablation",["Department","Model","FeatureSet"],"Historical validation-only comparison; no new fits",4)
    yield 16
    kp=K("predictive_performance_validation");jp=J("prediction_reconciliation")
    jdict=keyed(jp,["Department","Partition"])
    check("Four frozen performance populations",len(kp)==4 and sum(r["Rows"] for r in kp if r["Partition"]=="validation")==5825 and sum(r["Rows"] for r in kp if r["Partition"]=="test")==7495)
    long=[];conf=[]
    for r in kp:
        d,p=r["Department"],r["Partition"];v=jdict[d,p]
        check("Model metrics continuity "+d+" "+p,r["Rows"]==v["Rows"] and subset(r["Selected"],v["SelectedMetrics"]) and subset(r["Baseline"],v["BaselineMetrics"]))
        for policy,metrics in (("Selected",v["SelectedMetrics"]),("Baseline",v["BaselineMetrics"])):
            for metric,val in metrics.items():
                if metric=="Confusion":
                    for name,actual,pred,val_ in [("TN",0,0,val[0][0]),("FP",0,1,val[0][1]),("FN",1,0,val[1][0]),("TP",1,1,val[1][1])]:
                        conf.append(dict(Department=d,Partition=p,Policy=policy,Cell=name,Actual=actual,Predicted=pred,Count=val_,CohortN=r["Rows"]))
                elif val is None or type(val) in (int,float):
                    long.append(dict(Department=d,Partition=p,Policy=policy,Metric=metric,Value=val,Unit=unit(metric),CohortN=r["Rows"],OperationalApproval=False))
    reg.add("Model_metrics",long,["Department","Partition","Policy","Metric"],[("56J","prediction_reconciliation"),("56K","predictive_performance_validation")],"Nonadditive metrics; filter by department, partition, policy and metric; no new inference")
    reg.add("Confusion_matrix",conf,["Department","Partition","Policy","Cell"],("56J","prediction_reconciliation"),"Count matrix; do not sum different policies or partitions",16)
    direct("Generalization","H","generalization_comparison",["Department","Metric"],"Validation vs test and baseline; previously explored holdout",13)
    yield 17
    pr=J("prc_probability_reliability");cal=H("prc_calibration")
    for r in pr:
        if r["Partition"]=="test":check("Test calibration "+r["Policy"],close(r["ECE"],cal[r["Policy"]]["ECE"]))
    direct("Calibration_summary","J","prc_probability_reliability",["Partition","Policy"],"Reliability diagnostics, not approved calibrated probabilities",4,lambda x:[{k:v for k,v in r.items() if k!="Bins"} for r in x])
    direct("Calibration_bins","J","prc_probability_reliability",["Partition","Policy","Bin"],"Probability bins, empty bins retain null values",40,lambda x:[dict(Partition=r["Partition"],Policy=r["Policy"],**b) for r in x for b in r["Bins"]])
    direct("Manufacturing_errors","J","mfg_directional_error",["Partition","Policy"],"Signed errors in days; underprediction and overprediction separately",4,lambda x:partition_dict(x,"Policy"))
    yield 18
    attr=I("prc_global_attributions");recs=K("interpretability_validation")
    check("18,614 attribution records and 64 coalitions",sum(x["Rows"] for x in recs["Reconciled"])==18614 and all(x["Coalitions"]==64 for x in recs["Reconciled"]) and recs["PermutationTrials"]==320 and recs["NoNewPerturbationRuns"] is True)
    direct("Coefficients","I","prc_coefficient_register",["Feature"],"Frozen logistic coefficient algebra; not causal effects",6,lambda x:x["Coefficients"])
    direct("Global_attributions","I","prc_global_attributions",["Department","Partition","Reference","Feature"],"Point-reference contributions explaining fitted scores; not causal determinants",24)
    direct("Attribution_reconciliation","I","prc_attribution_reconciliation",["Partition","Reference"],"Additivity of archived point-reference decompositions",4)
    direct("Reference_sensitivity","I","prc_reference_sensitivity",["Partition","Feature"],"Sensitivity to training mean and median references",12)
    for report,name in [("prc_individual_permutations","PRC_individual_trials"),("prc_grouped_permutations","PRC_grouped_trials"),("mfg_permutation_invariance","MFG_permutation_trials")]:
        direct(name,"I",report,["Department","Group","Repeat"],"Historical validation-set trials; no new perturbation runs",transform=lambda x:x["Trials"])
    check("320 archived trials",sum(len(reg.tables[x]["Rows"]) for x in ("PRC_individual_trials","PRC_grouped_trials","MFG_permutation_trials"))==320)
    direct("MFG_constant_explanation","I","mfg_constant_model_explanation",["Partition"],"Constant training-median explanation; no feature-dependent contribution",2,lambda x:[dict(Partition=k,**v) for k,v in x.items()])
    yield 19
    counts=J("prc_decision_accounting")
    prior_counts=K("procurement_decision_validation")
    check("Independent procurement scenario coverage",prior_counts["CostScenarios"]==56 and prior_counts["BreakEvenRows"]==16 and prior_counts["CapacityRows"]==36 and prior_counts["FinancialBenefitsCertified"]==0)
    for part,policies in prior_counts["Counts"].items():
        for policy,r in policies.items():check("Independent procurement counts "+part+" "+policy,subset(r,counts[part][policy]))
    for part,policies in counts.items():
        for policy,r in policies.items():
            check("Procurement accounting "+part+" "+policy,r["N"]==sum(r[k] for k in ("TN","FP","FN","TP")) and r["Alerts"]==r["FP"]+r["TP"] and r["ActualLate"]==r["FN"]+r["TP"])
    for r in J("prc_cost_sensitivity"):check("Procurement hypothetical "+str(r["Partition"])+"/"+str(r["MissedLateErrorWeight"])+"/"+str(r["ReviewPerAlertWeight"]),r["Hypothetical"] is True and r["Currency"] is None and r["OperationalApproval"] is False)
    direct("Procurement_decisions","J","prc_decision_accounting",["Partition","Policy"],"Completed-cohort alert decisions; no live review policy or actual interventions",6,lambda x:partition_dict(x,"Policy"))
    direct("Procurement_cost","J","prc_cost_sensitivity",["Partition","MissedLateErrorWeight","ReviewPerAlertWeight"],"Hypothetical dimensionless loss points; not dollars or ROI",56)
    direct("Procurement_break_even","J","prc_break_even",["Partition","Comparison","ReviewPerAlertWeight"],"Hypothetical crossover ratios; not an approved threshold",16)
    direct("Procurement_capacity","J","prc_review_capacity",["Partition","Policy","HypotheticalCapacityShare"],"Hypothetical review slots; no actual staffing or ranking",36)
    yield 20
    independent_mfg=K("manufacturing_decision_validation")
    check("Independent manufacturing scenario coverage",independent_mfg["AsymmetryScenarios"]==14 and independent_mfg["ToleranceRows"]==24 and independent_mfg["MonthlyDecisionRows"]==73 and independent_mfg["FinancialBenefitsCertified"]==0)
    for part,r in independent_mfg["Errors"].items():check("Independent manufacturing directional errors "+part,close(r,J("mfg_directional_error")[part]["Selected"]))
    for r in J("mfg_asymmetric_loss"):check("Manufacturing hypothetical "+r["Partition"]+"/"+str(r["UnderpredictionDayWeight"]),r["Hypothetical"] is True and r["Currency"] is None and r["OperationalApproval"] is False and close(r["SelectedMinusBaseline"],0))
    direct("Manufacturing_asymmetry","J","mfg_asymmetric_loss",["Partition","UnderpredictionDayWeight"],"Hypothetical weighted day penalties; not monetary costs",14)
    direct("Manufacturing_tolerance","J","mfg_tolerance_coverage",["Partition","Policy","IllustrativeToleranceDays"],"Illustrative tolerance; not SLA certification",24)
    direct("Decision_months","J","monthly_operational_diagnostics",["Department","Partition","Policy","PredictionMonth"],"Completed outcomes only; sparse and incomplete-period flags retained; no approved decision",73)
    yield 21

PHASES=[
"Authenticate 20 pinned historical execution summaries",
"Authenticate 689 supporting reports and 709 total evidence files",
"Reconcile 24,329 historical technical controls",
"56K closure gate, historical chain and preservation reconciliation",
"Production SQLite baseline, read-only integrity and foreign keys",
"Portable runtime and independent export self-tests",
"Eight departmental feasibility, scope and missingness",
"Exploratory statistical profiles and target accounting",
"Monthly and quarterly trends, reporting cutoff and period eligibility",
"Period comparisons, rolling trends, seasonality and deterioration",
"Anomaly, contextual screening and deduplicated risk registers",
"Outcome censoring and cohort availability",
"Cross-departmental common-grain dependencies and sensitivity",
"Predictive dataset provenance and chronological partitions",
"Feature engineering, leakage, missingness and distribution shift",
"Historical model development and frozen artifact provenance",
"Independent classification and regression performance",
"Probability calibration, signed errors and generalization",
"Explainability and archived perturbation evidence",
"Procurement decision support and hypothetical value",
"Manufacturing decision support and operational limitations",
"Governance, stage register, visualization and evidence inventory",
"Consolidated Python, Excel and Power BI handover",
"Final preservation and Stage 57 formal technical readiness"]

def make_governance(read,reg,check,summaries,paths,pins,back,hist):
    K=lambda n:read("56K",n); J=lambda n:read("56J",n)
    independent=K("independent_validation_register")
    check("Independent ten-stage acceptance",len(independent)==10 and {r["Stage"] for r in independent}=={"56"+k for k in "ABCDEFGHIJ"} and all(r["TechnicalValidated"] is True and r["OperationalApproval"] is False for r in independent))
    closure=[]
    previous=keyed(independent,["Stage"])
    for k in "ABCDEFGHIJK":
        stage="56"+k;s=summaries[stage];folder=paths[stage].parent.name
        p=paths[stage]/"summary.json"
        if k!="K":q=previous[(stage,)];scope=q["ValidatedScope"];lim=q["ContinuingLimitation"]
        else:scope="Independent technical validation of ten preceding analytical stages and preservation";lim="Technical correctness does not establish operational fitness, approval or prospectively validated predictions"
        closure.append(dict(Stage=stage,Archive=paths[stage].name,Folder=folder,ControlsAssessed=s["Controls_Assessed"],ControlsPassed=s["Controls_Passed"],ControlsFailed=s["Controls_Failed"],ReportCount=len(s["Report_SHA256"]),SummarySHA256=pins[p],TechnicalValidated=True,OperationalApproval=False,ValidatedScope=scope,ContinuingLimitation=lim))
    reg.add("Stage_closure",closure,["Stage"],[("56K","independent_validation_register"),("56K","summary")],"Formal technical history only; operational approval withheld",11)
    reg.add("Historical_controls",hist,["Stage"],[("56K","historical_control_register"),("56K","summary")],"Historical control counts; do not interpret as business performance",20)
    gov=K("governance_review");gates=J("operational_readiness_register");risks=J("operational_risk_register");recs=J("department_recommendations")
    check("56K governance reconciliation",gov["OperationalGates"]==gates and gov["OpenRisks"]==risks and gov["Recommendations"]==recs)
    check("22 operational gates, 20 blocked",len(gates)==22 and sum(r["Established"] is False for r in gates)==20 and all(r["OperationalApproval"] is False for r in gates))
    check("Eight open adoption risks",len(risks)==8 and all(r["Status"]=="OPEN" and r["ActualOwnerApproval"] is False for r in risks))
    check("Eight recommendations remain unapproved",len(recs)==8 and {r["Department"] for r in recs}==set(DEPARTMENTS) and all(r["OperationalApproval"] is False for r in recs))
    reg.direct("Operational_gates",read,"56J","operational_readiness_register",["Department","Gate"],"Two documented gates; 20 blocked or unverified; no operational approval",22)
    reg.direct("Adoption_risks",read,"56J","operational_risk_register",["Risk"],"Open governance risks; owners proposed, not approved",8)
    reg.direct("Recommendations",read,"56J","department_recommendations",["Department"],"Proposed department actions only; no certified KPI, financial value or operational deployment",8)
    reg.direct("Analytical_limitations",read,"56K","analytical_limitations",["Department","Issue"],"Open analytical limitations; prerequisites to operational use",9)
    governance=[
        ("Business KPI certification",False,"No business policy approval; not certified"),
        ("Enterprise health scoring",False,"No approved thresholds, weights or health score"),
        ("Model training or tuning",False,"Historical experimental fits only; no new fitting"),
        ("Prediction or inference",False,"No new scores or record-level risk ranking"),
        ("Operational deployment",False,"20 of 22 gates blocked or unverified"),
        ("Financial benefits",False,"Hypothetical dimensionless scenarios only"),
        ("Causal claims",False,"Associations, not causal determinants"),
        ("Historical feature availability",False,"As-of and revision history unverified"),
        ("Untouched holdout",False,"Holdout has already been explored"),
        ("Public release",False,"Separate data-owner and release authorization required"),
        ("Database writes",False,"SQLite read-only and query-only"),
        ("Technical reporting preparation",True,"Internal, retrospective, restricted; verify final summary before using handover")]
    reg.add("Governance",[dict(Control=c,Allowed=v,Reason=r) for c,v,r in governance],["Control"],[("56K","governance_review"),("56K","stage56L_readiness")],"Allowed refers solely to technical handover preparation, not permission for actual disclosure or deployment",12)
    archived=K("figure_authentication")
    fig=[]
    index=keyed(archived,["Stage","Figure"])
    import struct
    expected=set()
    for k in "BCDEFGHIJ":
        stage="56"+k;files=summaries[stage]["Report_SHA256"]
        png={x[:-4] for x in files if x.endswith(".png")}
        svg={x[:-4] for x in files if x.endswith(".svg")}
        check(stage+" PNG/SVG pairs",png==svg and bool(png))
        for stem in sorted(png):
            expected.add((stage,stem));r=index[(stage,stem)]
            p=paths[stage]/(stem+".png");s=paths[stage]/(stem+".svg")
            with p.open("rb") as f:hdr=f.read(24)
            w,h=struct.unpack(">II",hdr[16:24]);root=ET.parse(s).getroot()
            check(stage+" figure "+stem,hdr[:8]==b"\x89PNG\r\n\x1a\n" and hdr[12:16]==b"IHDR" and w==r["Width"] and h==r["Height"] and r["SHA256_PNG"]==pins[p] and r["SHA256_SVG"]==pins[s] and root.tag.endswith("svg"))
            fig.append(dict(**r,PNGPath=p.relative_to(back).as_posix(),SVGPath=s.relative_to(back).as_posix(),Usage="Internal retrospective visualization; preserve source limitations"))
    check("All 72 figure pairs authenticated",set(index)==expected and len(fig)==72)
    reg.add("Figure_inventory",fig,["Stage","Figure"],("56K","figure_authentication"),"Existing PNG and SVG visualization pairs; no new figures or copies",72)
    inventory=[]
    for stage,folder in paths.items():
        for p,h in sorted(pins.items(),key=lambda x:str(x[0])):
            if p.parent==folder:inventory.append(dict(Stage=stage,RelativePath=p.relative_to(back).as_posix(),Name=p.name,SHA256=h,Bytes=p.stat().st_size,Type="Summary" if p.name=="summary.json" else "Supporting report",Restricted=True))
    reg.add("Evidence_inventory",inventory,["RelativePath"],[("56K","historical_authentication"),("56K","summary")],"All evidence references including the accepted 56K files; nonpublic; no raw records exported",709)
    check("All evidence rows reconciled",len(inventory)==len(pins)==709)
    return dict(Stages=len(closure),BlockedGates=20,OpenRisks=8,Figures=len(fig),Evidence=len(inventory))

def write_handover(out,reg,check,manifest,write_json,write_text):
    catalog=[];dictionary=[]
    for name,t in reg.tables.items():
        filename="bi_"+name.lower()+".csv"
        lineage=json.dumps(t["Lineage"],ensure_ascii=False,separators=(",",":"))
        catalog.append(dict(Table=name,Filename=filename,Rows=len(t["Rows"]),Columns=len(t["Columns"]),Grain=" | ".join(t["Grain"]),Scope=t["Scope"],Lineage=lineage,PublicReleaseApproved=False))
        for c in t["Columns"]:
            vals=[r.get(c) for r in t["Rows"]];typ=field_type(vals)
            dictionary.append(dict(Table=name,Column=c,Type=typ,Nullable=any(v is None for v in vals),GrainKey=c in t["Grain"],Aggregation="Do not summarize by default",NullMeaning="Unavailable or not applicable; never replace with zero without source rule",Scope=t["Scope"],CSVTextEscaping="Apostrophe prefix for formula-like strings only; JSON and XLSX preserve literal text"))
    # Executive cover has explicit source and status, not a closure declaration before phase 24.
    rows=[
        dict(Measure="Technical validation stages reviewed",Value=11,Unit="stages",Qualification="56A–56K accepted historical runs"),
        dict(Measure="Historical evidence files",Value=709,Unit="files",Qualification="20 summaries + 689 supporting reports"),
        dict(Measure="Historical controls",Value=24329,Unit="controls",Qualification="Historical passed control register; not business performance"),
        dict(Measure="Departments reviewed",Value=8,Unit="departments",Qualification="Descriptive coverage differs by source"),
        dict(Measure="Predictive datasets",Value=2,Unit="datasets",Qualification="Retrospective completed cohorts only"),
        dict(Measure="Validation records reconciled",Value=5825,Unit="records",Qualification="Previously explored historical partitions"),
        dict(Measure="Test records reconciled",Value=7495,Unit="records",Qualification="Previously explored holdout; no prospective validation"),
        dict(Measure="Procurement test ROC AUC",Value=next(r["Value"] for r in reg.tables["Model_metrics"]["Rows"] if (r["Department"],r["Partition"],r["Policy"],r["Metric"])==("prc","test","Selected","ROC_AUC")),Unit="unitless",Qualification="Weak discrimination; not approved"),
        dict(Measure="Procurement test recall",Value=next(r["Value"] for r in reg.tables["Model_metrics"]["Rows"] if (r["Department"],r["Partition"],r["Policy"],r["Metric"])==("prc","test","Selected","Recall")),Unit="proportion",Qualification="Completed-order retrospective classification"),
        dict(Measure="Manufacturing test MAE",Value=next(r["Value"] for r in reg.tables["Model_metrics"]["Rows"] if (r["Department"],r["Partition"],r["Policy"],r["Metric"])==("mfg","test","Selected","MAE")),Unit="days",Qualification="Constant 17-day baseline; no incremental improvement"),
        dict(Measure="Blocked operational gates",Value=20,Unit="gates",Qualification="Of 22 criteria; no operational model approval"),
        dict(Measure="Figure pairs inventoried",Value=72,Unit="PNG/SVG pairs",Qualification="Authenticated existing figures; no new figures"),
        dict(Measure="Reporting cutoff",Value=CUTOFF,Unit="date",Qualification="Provisional; no owner approval"),
        dict(Measure="Public release",Value=False,Unit="boolean",Qualification="Not approved"),
        dict(Measure="Final closure decision",Value="SEE FINAL SUMMARY",Unit="status",Qualification="Use reports only if final summary and SHA-256 manifest pass")]
    reg.add("Overview",rows,["Measure"],[("56K","summary"),("56K","predictive_performance_validation"),("56K","figure_authentication")],"Internal retrospective overview; no certified business KPIs")
    # Overview is mixed-type; retain Value as text in BI to prevent treating unlike measurements as additive.
    for name,x in (("Overview",reg.tables["Overview"]),):
        cat=dict(Table=name,Filename="bi_"+name.lower()+".csv",Rows=len(x["Rows"]),Columns=len(x["Columns"]),Grain=" | ".join(x["Grain"]),Scope=x["Scope"],Lineage=json.dumps(x["Lineage"],ensure_ascii=False,separators=(",",":")),PublicReleaseApproved=False)
        catalog.insert(0,cat)
        for c in x["Columns"]:dictionary.append(dict(Table=name,Column=c,Type="text" if c=="Value" else field_type([r.get(c) for r in x["Rows"]]),Nullable=False,GrainKey=c in x["Grain"],Aggregation="Do not summarize",NullMeaning="Not applicable",Scope=x["Scope"],CSVTextEscaping="Literal text"))
    ordered={"Overview":reg.tables["Overview"],"Table_catalog":{"Columns":field_columns(catalog),"Rows":catalog},"Data_dictionary":{"Columns":field_columns(dictionary),"Rows":dictionary}}
    ordered.update({n:t for n,t in reg.tables.items() if n!="Overview"})
    for name,t in ordered.items():
        fn="bi_"+name.lower()+".csv";p=out/fn;write_csv(p,t["Columns"],t["Rows"])
        check(name+" CSV exact typed-source encoding and row count",valid_csv(p,t["Columns"],t["Rows"]),len(t["Rows"]));manifest[fn]=sha(p)
    workbook=out/"enterprise_advanced_analytics_handover.xlsx"
    write_xlsx(workbook,ordered);check("Excel workbook full cell and sheet reconciliation",validate_xlsx(workbook,ordered),len(ordered));manifest[workbook.name]=sha(workbook)
    write_json("python_handover.json",dict(Scope="Internal retrospective aggregate-only; check final summary",Cutoff=CUTOFF,Tables=reg.tables,DataDictionary=dictionary,TableCatalog=catalog,OperationalModelApproved=False,PublicReleaseApproved=False))
    write_json("power_bi_handover.json",dict(Scope="Internal retrospective; no PBIX publication or model deployment",Tables=catalog,DataDictionary="bi_data_dictionary.csv",RelationshipPolicy="Disconnected fact tables by default; optional Departments dimension on exact Department field only; no many-to-many or fact-to-fact joins",DefaultAggregation="Do not summarize",BlankPolicy="Retain nulls",ReportingCutoff=CUTOFF,PublicReleaseApproved=False))
    write_text("power_bi_import_instructions.md",'''# Stage 56L | Internal Power BI handover

1. Verify final summary.json reports Technical_Closure_Passed and Ready_For_Stage57 as true, zero failed controls, and no execution error. Preserve the run archive and manifest. Do not import any failed or partial run.
2. In Power BI Desktop, select Get Data > Text/CSV and choose the relevant bi_*.csv files. Import bi_table_catalog.csv and bi_data_dictionary.csv first to identify the grain, lineage, field types and scope. Each CSV is UTF-8 with an Excel-compatible BOM.
3. Use Transform Data. Set types using bi_data_dictionary.csv. Retain null/empty fields; do not convert unavailable observations to zero. Date values use ISO 8601; Period and PredictionMonth are period labels (text). Keep mixed Overview.Value as text. For text fields an added leading apostrophe protects formula-like strings; the JSON and Excel snapshots preserve the literal text.
4. Use bi_departments.csv as a dimension only for facts with a single Department field. Set Department as text, one-to-many single-direction relationships, and leave other facts disconnected until a verified key design is approved. Never join fact tables directly, join a driver to both departments automatically, or sum counts across policies, metrics, feature measures, or scenario variants.
5. For time charts use eligible and complete rows; retain excluded periods visibly as status, not zero observations. ReceiptAmount is raw currency-unverified data and must remain ineligible. Payroll is undated; no temporal series.
6. For model performance filter by Department, Partition, Policy and Metric; display units and N. Fractions can be displayed as percentages only where Unit says proportion. PercentChange in period comparisons is already in percent units. Do not sum model metrics, weighted hypothetical loss, distinct counts, rates, averages, or overlapping anomaly methods.
7. Use the Stage_closure, Governance, Operational_gates, Adoption_risks and Analytical_limitations tables on a visible governance page. Display "Retrospective; not operationally approved". Preserve source SHA-256 lineage from the table catalog. No actual ROI, approved SLA, causal claim, supplier ranking or health score.
8. Figure_inventory lists archived PNG/SVG paths relative to the project's Database/Backups directory. Existing files are not copied; consult their original labels and restrictions. The inventory is not permission to publish.
9. Verify per-table row counts against bi_table_catalog.csv and compare selected metrics to authenticated reports. Save any PBIX under development/restricted storage. No public release, workspace upload, refresh to production, or model deployment is authorized by Stage 56L.

Suggested report pages: Technical Closure; Departmental Coverage; Historical Trends; Anomaly and Driver Screening; Predictive Model Diagnostics; Hypothetical Decision Scenarios; Governance and Limitations.
''')
    write_text("formal_technical_closure_report.md",'''# Enterprise Advanced Analytics | Formal Technical Closure Handover

## Scope and status
The report consolidates the authenticated accepted stages 56A–56K. Technical closure is determined only by the final summary and preservation gate, not by the existence of this report.

- 20 historical execution summaries, 689 supporting reports, 709 total files
- 24,329 historical technical controls; eight departments
- Two predictive datasets; 5,825 validation and 7,495 test records
- Historical reporting cutoff: 2026-12-13 (provisional)
- 72 authenticated PNG/SVG figure pairs

## Business and model implications
Procurement retrospective discrimination is weak, probability reliability is poor and many recorded late orders are missed. Manufacturing predictions equal the training median (17 days) and offer no incremental improvement; underprediction remains material. Decision scenarios are hypothetical consequence weights, not currency or measured benefits. These findings limit operational use even if all technical checks pass.

Review the Departments, Recommendations, Distributions, Monthly, Quarterly, Anomaly_risk, Drivers, Model_metrics, Calibration_summary, Global_attributions, Procurement_cost and Manufacturing_asymmetry tables, and use their original grain, denominator and limitations. No certified enterprise health score, KPI, financial return, or causal relationship is supplied.

## Governance and Stage 57
Twenty of 22 operational readiness gates are blocked or unverified. The handover supports only preparation of restricted reporting and further project design. Stage 57 readiness does not authorize deployment, new model training, predictions, model tuning, KPI certification, enterprise health scoring, production writes or public release. Any operational or public use requires independent prospective evidence and separate formal approvals.
''')
    return dict(Tables=len(reg.tables),WorkbookSheets=len(ordered),CSVFiles=len(ordered),AggregateRecords=sum(len(t["Rows"]) for t in reg.tables.values()),DictionaryFields=len(dictionary),NoRawDatasetExports=True,NoNewScoreExports=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=pathlib.Path,default=ROOT)
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--authorize-technical-closure",action="store_true",help="Explicitly authorize retrospective technical closure only")
    args=ap.parse_args()
    if args.self_test:self_test();return 0
    if not args.authorize_technical_closure:ap.error("Explicit --authorize-technical-closure is required; no files created.")
    dbdir=args.root.resolve()/"04_SQL"/"Database";back=dbdir/"Backups";db=dbdir/"enterprise_business_health.db"
    out=back/"Enterprise_Advanced_Analytics_Formal_Closure_Runs"/dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True,exist_ok=False)
    controls=[];names=set();manifest={};pins={};summaries={};paths={};hist=[];completed=[];active=0;historical_controls=0;report_count=0;before=None;conn=None;ready=False;error=None;stats={};handover={}
    labels=("55A","55B","55C","55D","55D1","55D2","55E","55F","55G")+tuple("56"+k for k in "ABCDEFGHIJK")
    def stage(n):
        nonlocal active
        if active:completed.append(active)
        active=n;print(f"\nPHASE {n}: {PHASES[n-1]}",flush=True)
    def check(name,condition,detail=None):
        if name in names:raise RuntimeError("Duplicate control "+name)
        names.add(name);ok=bool(condition);r=dict(Control=name,Passed=ok)
        if detail is not None:r["Detail"]=detail
        controls.append(r);print(("PASS " if ok else "FAIL ")+name,flush=True)
        if not ok:raise ValueError(name)
    def write_json(name,obj):
        p=out/name;p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8");manifest[name]=sha(p)
    def write_text(name,value):
        p=out/name;p.write_text(value,encoding="utf-8");manifest[name]=sha(p)
    def authenticate(p,digest):
        rel=p.relative_to(back).as_posix()
        check("Safe historical path "+rel,p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(back.resolve()))
        check("SHA256 "+rel,sha(p)==digest)
        pins[p]=digest
    def read(stage,report):
        p=paths[stage]/(report+".json")
        if p not in pins or sha(p)!=pins[p]:raise ValueError("Unauthenticated or changed input "+str(p))
        return load(p)
    try:
        stage(1)
        for label,(folder,run,digest,count,ct,flag,gate) in zip(labels,PINS):
            p=back/folder/run/"summary.json";authenticate(p,digest);s=load(p);paths[label]=p.parent;summaries[label]=s
            check(label+" accepted historical execution",s.get(flag) is True and s.get(gate) is True and s.get("Controls_Passed")==s.get("Controls_Assessed",ct)==ct and s.get("Controls_Failed")==0 and s.get("Production_SHA256")==BASE and s.get("Business_KPIs_Certified")==0 and s.get("Public_Release_Approved") is False and s.get("Execution_Error") is None and len(s["Report_SHA256"])==count)
        check("20 pinned summaries",len(summaries)==20)
        stage(2)
        for label,s in summaries.items():
            for name,h in s["Report_SHA256"].items():
                check(label+" safe manifest entry "+name,safe_name(name) and isinstance(h,str) and re.fullmatch("[0-9A-F]{64}",h) is not None)
                authenticate(paths[label]/name,h);report_count+=1
        check("709 historical files and 689 supporting reports",len(pins)==709 and report_count==689)
        write_json("historical_authentication.json",dict(Files=[dict(Path=str(p),SHA256=h) for p,h in pins.items()],HistoricalSummaryCount=20,HistoricalReportCount=689))
        stage(3)
        for label,pin in zip(labels,PINS):
            folder,run,_,_,ct,*_=pin;r=read(label,"controls")
            check(label+" complete historical control register",len(r)==ct and len({x["Control"] for x in r})==ct and all(x.get("Passed",x.get("Status")=="PASS") is True for x in r))
            historical_controls+=ct;hist.append(dict(Stage=label,Folder=folder,Run=run,Controls=ct,Failed=0))
        check("24,329 historical controls",historical_controls==24329)
        write_json("historical_control_register.json",dict(Total=historical_controls,Runs=hist))
        stage(4)
        K=lambda n:read("56K",n);s=summaries["56K"]
        old=K("historical_authentication");old_controls=K("historical_control_register")
        previous={p.relative_to(back).as_posix().lower():h for p,h in pins.items() if p.parent!=paths["56K"]}
        previous_k={"/".join(pathlib.PureWindowsPath(r["Path"]).parts[-3:]).lower():r["SHA256"] for r in old["Files"]}
        check("56K 674-file chain",old["HistoricalSummaryCount"]==19 and old["HistoricalReportCount"]==655 and len(old["Files"])==len(previous)==len(previous_k)==674 and previous==previous_k)
        check("56K historical control chain",old_controls["Total"]==17287 and old_controls["Runs"]==[{k:v for k,v in r.items() if k!="Stage"} for r in hist[:-1]])
        check("56K accepted run and complete phases",s["Phases_Completed"]==24 and s["Controls_Passed"]==7042 and s["Historical_Evidence_Files"]==674 and s["Historical_Controls_Registered"]==17287 and s["Analytics_Stages_Validated"]==10 and s["Ready_For_Stage56L"] is True and s["Departments_Assessed"]==8)
        pre=K("preservation");gate=K("stage56L_readiness")
        check("56K production and historical preservation",pre["Production_Unchanged"] is True and pre["Historical_Unchanged"] is True and pre["NoExitSidecars"] is True and pre["HistoricalFilesRechecked"]==674 and pre["DatabaseWriteOperations"]==pre["ModelsTrained"]==pre["NewModelPredictionsProduced"]==0)
        check("56K technical-only readiness",gate["Ready_For_Stage56L"] is True and gate["Independent_Analytics_Validation_Passed"] is True and gate["TechnicalClosureOnly"] is True and gate["OperationalModelApproved"] is False and gate["DeploymentAuthorized"] is False and gate["HealthScoringAuthorized"] is False and gate["PublicReleaseApproved"] is False)
        for k in ("Health_Scoring_Authorized","Model_Training_Authorized","Model_Tuning_Performed","Test_Reselection_Performed","Historical_Availability_Verified","Causal_Claims_Authorized","Operational_Model_Approved","Deployment_Authorized","Public_Release_Approved"):
            check("56K retained restriction "+k,s[k] is False)
        for k in ("Business_KPIs_Certified","Health_Scores_Calculated","Models_Trained","New_Model_Predictions_Produced","Financial_Benefits_Certified","Database_Write_Operations_Performed"):
            check("56K zero count "+k,s[k]==0)
        check("56K holdout and gate disclosure",s["Holdout_Previously_Explored"] is True and s["Operational_Gates_Blocked"]==20 and s["Validation_Records_Reconciled"]==5825 and s["Test_Records_Reconciled"]==7495)
        write_json("closure_prerequisites.json",dict(IndependentValidationAccepted=True,LatestSummarySHA256=PINS[-1][2],PreviousEvidence=674,PreviousControls=17287,LatestControls=7042,TechnicalClosureOnly=True,PublicReleaseApproved=False))
        stage(5)
        before=sha(db);check("Production SHA256 unchanged",before==BASE);check("No entry sidecars",no_sidecars(db))
        conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
        conn.execute("PRAGMA query_only=ON");check("Read-only query guard",conn.execute("PRAGMA query_only").fetchone()[0]==1)
        conn.execute("BEGIN")
        check("SQLite integrity",conn.execute("PRAGMA integrity_check").fetchall()==[("ok",)])
        check("Foreign key integrity",not conn.execute("PRAGMA foreign_key_check").fetchall())
        schema=conn.execute("SELECT type,name FROM sqlite_master").fetchall()
        tables=[n for t,n in schema if t=="table" and not n.startswith("sqlite_")];business=[n for n in tables if not n.startswith("audit_")]
        actual=dict(Tables=len(tables),BusinessTables=len(business),Views=sum(t=="view" for t,n in schema),Indexes=sum(t=="index" for t,n in schema),BusinessRecords=sum(conn.execute("SELECT COUNT(*) FROM "+quote(n)).fetchone()[0] for n in business),BusinessColumns=sum(len(conn.execute("PRAGMA table_info("+quote(n)+")").fetchall()) for n in business))
        for k,v in EXPECTED_BASE.items():check("Production "+k,actual[k]==v,actual[k])
        conn.close();conn=None
        write_json("baseline_reconciliation.json",dict(Expected=EXPECTED_BASE,Observed=actual,Integrity="ok",ForeignKeyViolations=0,Production_SHA256=before))
        stage(6)
        check("Python 3.11 or newer",sys.version_info>=(3,11))
        self_test();check("Mathematical and portable export self-test",True)
        write_json("python_environment.json",dict(Python=platform.python_version(),Executable=sys.executable,SQLite=sqlite3.sqlite_version,Platform=platform.platform(),Dependencies="Python standard library only",PriorMLRuntime=K("python_environment"),NoModelDeserialization=True))
        reg=Register(check,paths,pins);generator=make_registers(read,reg,check)
        for n in range(7,22):
            stage(n);check("Consolidated phase "+str(n),next(generator)==n)
        try:next(generator);raise ValueError("Unexpected extra register phase")
        except StopIteration:pass
        stage(22)
        stats=make_governance(read,reg,check,summaries,paths,pins,back,hist)
        write_json("governance_review.json",dict(OperationalGates=reg.tables["Operational_gates"]["Rows"],OpenRisks=reg.tables["Adoption_risks"]["Rows"],Limitations=reg.tables["Analytical_limitations"]["Rows"],ApprovedOperationalUse=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        write_json("technical_closure_register.json",reg.tables["Stage_closure"]["Rows"])
        write_json("figure_register.json",reg.tables["Figure_inventory"]["Rows"])
        stage(23)
        handover=write_handover(out,reg,check,manifest,write_json,write_text)
        write_json("stage57_handover.json",dict(Scope="Restricted internal reporting and next-stage technical preparation only; use only with successful final summary; next-stage exact implementation requires separate approval",HistoricalEvidenceFiles=709,HistoricalControls=24329,TechnicalStages=11,Departments=8,Handover=handover,Operational_Gates_Blocked=20,ModelTrainingAuthorized=False,OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,FinancialBenefitsCertified=0,PublicReleaseApproved=False))
        stage(24)
        check("Production unchanged",sha(db)==before==BASE)
        check("No exit sidecars",no_sidecars(db))
        check("All 709 historical files unchanged",len(pins)==709 and all(p.is_file() and sha(p)==h for p,h in pins.items()))
        check("All generated reports match manifest",all(sha(out/n)==h for n,h in manifest.items()))
        check("All current controls passed",all(x["Passed"] for x in controls))
        write_json("preservation.json",dict(Production_Unchanged=True,NoExitSidecars=True,Historical_Unchanged=True,HistoricalFilesRechecked=709,DatabaseWriteOperations=0,ModelsTrained=0,NewModelPredictionsProduced=0))
        write_json("stage57_readiness.json",dict(Technical_Closure_Passed=True,Ready_For_Stage57=True,TechnicalClosureOnly=True,RestrictedInternalReportingPreparation=True,OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        completed.append(active);active=0;ready=True
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}";print("EXECUTION ERROR:",error,flush=True);traceback.print_exc()
    finally:
        if conn is not None:conn.close()
        final_prod=None
        try:
            final_prod=sha(db) if db.is_file() else None
            pre=dict(Production_Unchanged=before is not None and before==final_prod==BASE,NoExitSidecars=no_sidecars(db),Historical_Unchanged=len(pins)==709 and all(p.is_file() and sha(p)==h for p,h in pins.items()),HistoricalFilesRechecked=len(pins),DatabaseWriteOperations=0,ModelsTrained=0,NewModelPredictionsProduced=0)
            if not all(pre[k] for k in ("Production_Unchanged","NoExitSidecars","Historical_Unchanged")):
                ready=False;error=(error+"; " if error else "")+"Final preservation failed or incomplete"
            if not ready:write_json("preservation.json",pre)
        except Exception as exc:
            ready=False;error=(error+"; " if error else "")+"Final preservation exception: "+repr(exc)
        if not ready:
            write_json("stage57_readiness.json",dict(Technical_Closure_Passed=False,Ready_For_Stage57=False,OperationalModelApproved=False,DeploymentAuthorized=False,HealthScoringAuthorized=False,PublicReleaseApproved=False))
        write_json("controls.json",controls)
        summary=dict(Script="56L",Version="1.0",Controls_Assessed=len(controls),Controls_Passed=sum(r["Passed"] for r in controls),Controls_Failed=sum(not r["Passed"] for r in controls),Technical_Closure_Passed=ready,Ready_For_Stage57=ready,Historical_Evidence_Files=len(pins),Historical_Reports_Authenticated=report_count,Historical_Controls_Registered=historical_controls,Historical_Summaries_Authenticated=len(summaries),Phases_Completed=len(completed),Departments_Assessed=8 if ready else 0,Analytics_Stages_Closed=11 if ready else 0,Predictive_Datasets=2 if ready else 0,Models_Reviewed=2 if ready else 0,Validation_Records_Reconciled=5825 if ready else 0,Test_Records_Reconciled=7495 if ready else 0,Figure_Pairs_Authenticated=stats.get("Figures",0),Handover_Tables=handover.get("Tables",0),Excel_Workbook_Sheets=handover.get("WorkbookSheets",0),Power_BI_CSV_Files=handover.get("CSVFiles",0),Operational_Gates_Blocked=20 if ready else None,Production_SHA256=final_prod,Business_KPIs_Certified=0,Health_Scores_Calculated=0,Health_Scoring_Authorized=False,Model_Training_Authorized=False,Models_Trained=0,New_Model_Predictions_Produced=0,Model_Tuning_Performed=False,Test_Reselection_Performed=False,Historical_Availability_Verified=False,Holdout_Previously_Explored=True,Financial_Benefits_Certified=0,Causal_Claims_Authorized=False,Operational_Model_Approved=False,Deployment_Authorized=False,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256=dict(sorted(manifest.items())))
        p=out/"summary.json";p.write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2,ensure_ascii=False));print("Summary SHA256:",sha(p),flush=True)
    return 0 if ready else 1

if __name__=="__main__":raise SystemExit(main())
