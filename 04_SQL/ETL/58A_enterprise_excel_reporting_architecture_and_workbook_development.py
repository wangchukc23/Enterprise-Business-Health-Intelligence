"""Build restricted Excel reporting foundation from authenticated 56L–57C evidence."""
import argparse,csv,json,hashlib,sys,math
from pathlib import Path
from datetime import datetime,timezone,date
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.table import Table,TableStyleInfo
from openpyxl.utils import get_column_letter as L

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return r.fieldnames,list(r)
def build(root,base,closure,ready,design,validation,db=None,archive_only=False):
    checks=[];snap={};out=None
    def require(n,v):
        checks.append({'Control':n,'Passed':bool(v)})
        if not v:raise ValueError(n)
    def verify(p,h):
        require('Hash '+str(p),p.is_file() and sha(p)==h.upper());snap[p]=h.upper()
    def manifest(folder,script,flag,count):
        p=folder/'manifest.json';snap[p]=sha(p);m=read(p)
        require(script+' manifest inventory',set(m)=={x.name for x in folder.iterdir() if x.is_file() and x.name!='manifest.json'})
        for n,h in m.items():
            q=(folder/n).resolve();q.relative_to(folder.resolve());verify(q,h)
        s=read(folder/'summary.json');_,r=rows(folder/'validation_controls.csv')
        require(script+' closure',s['Script']==script and s[flag] is True and s['Controls_Assessed']==s['Controls_Passed']==len(r)==count and s['Controls_Failed']==0 and s['Execution_Error'] is None and all(x['Passed']=='True' for x in r))
        require(script+' restrictions',read(folder/'handover.json')['OperationalApproval'] is False and read(folder/'handover.json')['PublicReleaseApproved'] is False)
    manifest(ready,'57A','Restricted_Reporting_Readiness_Passed',3374)
    manifest(design,'57B','Design_Generated',1747)
    manifest(validation,'57C','RestrictedStaticValidationPassed',2064)
    s=read(validation/'summary.json');require('57C governance',all(s[k] is False for k in ['DAXEngineValidated','HealthScoringAuthorized','RelationshipActivationAuthorized']))
    require('Excel handover',read(validation/'handover.json')=={'RestrictedExcelPreparationReady':True,'PowerBIDeploymentReady':False,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})
    p=closure/'summary.json';snap[p]=sha(p);s=read(p);require('56L closure',s['Technical_Closure_Passed'] is True and s['Controls_Failed']==0 and s['Public_Release_Approved'] is False)
    for n,h in s['Report_SHA256'].items():
        q=(closure/n).resolve();q.relative_to(closure.resolve());verify(q,h)
    if not archive_only:
        _,inv=rows(closure/'bi_evidence_inventory.csv');require('Historical inventory',len(inv)==len({x['RelativePath'] for x in inv})==709)
        for x in inv:
            q=(base/x['RelativePath']).resolve();q.relative_to(base.resolve());verify(q,x['SHA256'])
        if db is None:
            matches=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==s['Production_SHA256'].upper()];require('Unique production database',len(matches)==1);db=matches[0]
        verify(db,s['Production_SHA256']);require('No database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    _,cat=rows(closure/'bi_table_catalog.csv');_,dd=rows(closure/'bi_data_dictionary.csv');require('Inventory',len(cat)==67 and len(dd)==614 and sum(int(x['Rows']) for x in cat)==6122)
    types={(x['Table'],x['Column']):x['Type'] for x in dd};data={}
    def convert(v,t):
        if v=='':return None
        if t=='whole number':return int(v)
        if t=='decimal number':
            f=float(v)
            if not math.isfinite(f):raise ValueError('Nonfinite value')
            return f
        if t=='logical':
            if v not in ('TRUE','FALSE'):raise ValueError('Invalid logical value '+v)
            return v=='TRUE'
        if t=='date':return date.fromisoformat(v)
        return v
    for x in cat:
        n=x['Table'];p=(closure/x['Filename']).resolve();require(n+' authenticated',p in snap);h,r=rows(p);require(n+' schema',len(r)==int(x['Rows']) and len(h)==int(x['Columns']) and set(h)=={k[1] for k in types if k[0]==n});data[n]=(h,[[convert(z[k],types[n,k]) for k in h] for z in r])
    w=Workbook();w.remove(w.active);expected={};index=[]
    def sheet(n,title,subtitle):
        ws=w.create_sheet(n);ws.sheet_view.showGridLines=False;ws.sheet_properties.tabColor='17365D';ws.merge_cells('B2:H2');ws['B2']=title;ws['B2'].font=Font(size=18,bold=True,color='FFFFFF');ws['B2'].fill=PatternFill('solid',fgColor='17365D');ws.row_dimensions[2].height=32;ws.merge_cells('B3:H3');ws['B3']=subtitle;ws['B3'].font=Font(size=10,color='475569');ws['B3'].alignment=Alignment(wrap_text=True);ws.row_dimensions[3].height=32;ws.column_dimensions['A'].width=3;ws.freeze_panes='C6';return ws
    def tab(ws,h,r):
        expected[ws.title]=(h,r)
        for i,line in enumerate([h]+r,5):
            for j,v in enumerate(line,2):
                c=ws.cell(i,j,v)
                if isinstance(v,str):c.data_type='s'
                if isinstance(v,date):c.number_format='yyyy-mm-dd'
                elif isinstance(v,float):c.number_format='#,##0.0000;[Red](#,##0.0000);0.0000'
                c.alignment=Alignment(vertical='top',wrap_text=isinstance(v,str) and len(v)>45)
        for j,k in enumerate(h,2):ws.column_dimensions[L(j)].width=min(65,max(14,len(k)+3,max((len(str(z[j-2])) for z in r if z[j-2] is not None),default=0)+2))
        for i,line in enumerate(r,6):
            if any(isinstance(v,str) and len(v)>65 for v in line):ws.row_dimensions[i].height=45
        if r:
            t=Table(displayName='T'+str(len(expected)),ref=f'B5:{L(len(h)+1)}{5+len(r)}');t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True);ws.add_table(t)
    note='Restricted retrospective reporting | Not operationally certified'
    cover=sheet('Cover','Enterprise Business Health Intelligence',note);nav=sheet('Navigation','Reporting directory',note)
    overview=sheet('Executive Overview','Reporting coverage',note);tab(overview,['Coverage metric','Value'],[['Departments',8],['Reporting tables',67],['Reporting records (mixed grains)',6122],['Data dictionary fields',614]])
    h,r=data['Departments'];dep=[dict(zip(h,z)) for z in r]
    for d in dep:
        n=d['DepartmentName'][:31];ws=sheet(n,d['DepartmentName'],note);tab(ws,['Attribute','Value'],[[k,v] for k,v in d.items()]);index.append((n,'Departmental source coverage'))
    for name,source in [('Advanced Analytics','Model_comparison'),('Recommendations','Recommendations'),('Governance','Governance')]:
        ws=sheet(name,name,note);tab(ws,*data[source]);index.append((name,'Restricted analytical evidence'))
    ws=sheet('Data Dictionary','Data dictionary',note);tab(ws,list(dd[0]),[list(x.values()) for x in dd]);index.append(('Data Dictionary','Source types, grain and null meaning'))
    _,measures=rows(validation/'measure_validation.csv');ws=sheet('Measure Eligibility','Draft measure eligibility',note);tab(ws,['Measure','Source rows','Eligible rows','Excluded rows','Status'],[[x['Name'],int(x['SourceRows']),int(x['EligibleRows']),int(x['ExcludedRows']),'Unavailable — No Eligible Data' if int(x['EligibleRows'])==0 else 'Restricted draft; not engine tested'] for x in measures]);index.append(('Measure Eligibility','Eligibility only; no certified KPI'))
    for x in cat:
        n=x['Table'];name=('D_'+n)[:31];require('Unique worksheet '+name,name not in w.sheetnames);ws=sheet(name,n,x['Scope']);tab(ws,*data[n]);index.append((name,x['Grain']))
    tab(cover,['Item','Description'],[['Company','Charles River Home Furnishings'],['Purpose','Restricted reporting foundation'],['Stage','58A — Workbook architecture'],['Release','Not authorized'],['Data','Preserved source grains; no automatic totals']]);tab(nav,['Worksheet','Purpose'],[['Executive Overview','Reporting coverage']]+[list(x) for x in index]);
    for i in range(6,nav.max_row+1):
        c=nav.cell(i,2);c.hyperlink='#\''+c.value.replace("'","''")+"'!B2";c.font=Font(color='0563C1',underline='single')
    out=base/'Enterprise_Excel_Architecture_Runs'/datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False);p=out/'enterprise_reporting_foundation.xlsx';w.save(p);w.close()
    v=load_workbook(p,data_only=False)
    for n,(h,r) in expected.items():
        ws=v[n];actual=list(ws.iter_rows(min_row=5,max_row=5+len(r),min_col=2,max_col=1+len(h),values_only=True));
        def eq(a,b):
            if isinstance(b,date) and isinstance(a,datetime):return a.date()==b
            if isinstance(b,float):return isinstance(a,(int,float)) and math.isclose(a,b,rel_tol=1e-14,abs_tol=1e-14)
            return a==b
        require(n+' workbook roundtrip',len(actual)==len(r)+1 and all(eq(a,b) for aa,bb in zip(actual,[h]+r) for a,b in zip(aa,bb)));require(n+' no formulas',all(c.data_type!='f' for row in ws.iter_rows() for c in row))
    v.close()
    for p,h in snap.items():require('Unchanged '+str(p),sha(p)==h)
    if not archive_only:require('No new database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    with (out/'validation_controls.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['Control','Passed']);writer.writeheader();writer.writerows(checks)
    for n,obj in [('summary.json',{'Script':'58A','WorkbookArchitecturePassed':not archive_only,'ArchiveOnlyTest':archive_only,'Controls_Assessed':len(checks),'Controls_Failed':0,'ReportingTables':67,'ReportingRecords':6122,'OperationalApproval':False,'PublicReleaseApproved':False}),('handover.json',{'RestrictedDepartmentalReportingReady':not archive_only,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})]: (out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir()},indent=2),encoding='utf-8');print('58A:', 'ARCHIVE TEST PASS' if archive_only else 'PASS','\nControls:',len(checks),'\nFailed: 0\nArchive:',out);return out

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);ap.add_argument('--production-db',type=Path);ap.add_argument('--authorize-restricted-excel-development',action='store_true');a=ap.parse_args()
    if not a.authorize_restricted_excel_development:ap.error('Explicit --authorize-restricted-excel-development required; no files created.')
    base=a.root/'04_SQL/Database/Backups'
    try:build(a.root,base,base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118',base/'Enterprise_Reporting_Readiness_Runs/20261217_013429_603689',base/'Enterprise_Reporting_Semantic_Design_Runs/20261217_014511_382335',base/'Enterprise_Reporting_Semantic_Validation_Runs/20261217_015059_932700',a.production_db)
    except Exception as e:print('58A: FAIL\nError:',type(e).__name__,str(e));return 1
    return 0
if __name__=='__main__':sys.exit(main())
