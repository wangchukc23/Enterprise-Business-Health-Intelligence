"""Build restricted executive reporting from authenticated 58B evidence."""
import argparse,csv,json,hashlib,sys
from pathlib import Path
from datetime import datetime
from collections import Counter
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.chart import BarChart,DoughnutChart,Reference
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def rows(ws):
    h=[c.value for c in ws[5]][1:];return [dict(zip(h,r[1:])) for r in ws.iter_rows(min_row=6,values_only=True)]
def build(root,source,db=None,archive_only=False):
    checks=[];snap={}
    def check(n,v):
        checks.append({'Control':n,'Passed':bool(v)})
        if not v:raise ValueError(n)
    def verify(p,h):
        check('SHA256 '+str(p),p.is_file() and sha(p)==h.upper());snap[p]=h.upper()
    m=read(source/'manifest.json');snap[source/'manifest.json']=sha(source/'manifest.json')
    check('58B manifest inventory',set(m)=={'enterprise_departmental_reporting.xlsx','validation_controls.csv','measure_reporting_audit.csv','summary.json','handover.json'})
    for n,h in m.items():verify(source/n,h)
    s=read(source/'summary.json');h=read(source/'handover.json')
    check('58B passed',s['Controls_Assessed']==s['Controls_Passed']==9228 and s['Controls_Failed']==0 and s['ArchiveOnlyTest'] is False)
    check('Restricted handover',h['RestrictedExecutiveDevelopmentReady'] is True and h['OperationalApproval'] is False and h['PublicReleaseApproved'] is False)
    c=csvrows(source/'validation_controls.csv');check('58B controls',len(c)==9228 and all(x['Passed']=='True' for x in c))
    base=root/'04_SQL/Database/Backups'
    if not archive_only:
        closure=base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118';cs=read(closure/'summary.json');snap[closure/'summary.json']=sha(closure/'summary.json')
        for n,h in cs['Report_SHA256'].items():verify(closure/n,h)
        inv=csvrows(closure/'bi_evidence_inventory.csv');check('Historical inventory',len(inv)==709)
        for x in inv:
            p=(base/x['RelativePath']).resolve();p.relative_to(base.resolve());verify(p,x['SHA256'])
        if db is None:
            matches=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==cs['Production_SHA256'].upper()];check('Unique production DB',len(matches)==1);db=matches[0]
        verify(db,cs['Production_SHA256']);check('No database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    w=load_workbook(source/'enterprise_departmental_reporting.xlsx');names=w.sheetnames[:];original={n:list(w[n].values) for n in names};support=[n for n in names if n.startswith('D_')]
    check('83 sheets and 67 supporting tables',len(names)==83 and len(support)==67);check('6122 supporting rows',sum(w[n].max_row-5 for n in support)==6122)
    chartcounts={n:len(w[n]._charts) for n in names};check('32 existing charts',sum(chartcounts.values())==32)
    check('58 existing formulas',sum(c.data_type=='f' for ws in w for row in ws for c in row)==58)
    depts=rows(w['D_Departments']);audit=csvrows(source/'measure_reporting_audit.csv');check('Eight departments and 34 measures',len(depts)==8 and len(audit)==34)
    eligible=sum(int(x['Eligible']) for x in audit);excluded=sum(int(x['Excluded']) for x in audit);check('Eligibility totals',eligible==724 and excluded==92)
    ws=w['Executive Overview'];navy='17365D';teal='087F8C';formulas={}
    def put(r,c,v):
        cell=ws.cell(r,c,v)
        if isinstance(v,str) and v.startswith('='):cell.data_type='s'
        cell.alignment=Alignment(vertical='center',wrap_text=True);return cell
    def formula(r,c,v,fmt='#,##0'):
        cell=ws.cell(r,c,v);cell.number_format=fmt;formulas[cell.coordinate]=v;return cell
    def band(r,t):
        ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=8);cell=put(r,2,t);cell.fill=PatternFill('solid',fgColor=navy);cell.font=Font(bold=True,color='FFFFFF',size=12);ws.row_dimensions[r].height=25
    def headers(r,labels):
        for j,t in enumerate(labels,2):
            cell=put(r,j,t);cell.fill=PatternFill('solid',fgColor=teal);cell.font=Font(bold=True,color='FFFFFF')
        ws.row_dimensions[r].height=32
    for col,width in zip('BCDEFGH',[34,18,18,18,18,18,26]):ws.column_dimensions[col].width=width
    ws.sheet_view.showGridLines=False
    band(12,'EXECUTIVE INTELLIGENCE | reporting coverage, not business health')
    headers(14,['Department','Draft measures','Visualized','Eligible observations','Excluded observations','Eligibility rate','Department report'])
    for i,d in enumerate(depts,15):
        a=[x for x in audit if x['Department']==d['Department']];put(i,2,d['DepartmentName']);put(i,3,len(a));put(i,4,sum(x['Chart']=='True' for x in a));put(i,5,sum(int(x['Eligible']) for x in a));put(i,6,sum(int(x['Excluded']) for x in a));formula(i,7,f'=IF(E{i}+F{i}=0,"Unavailable",E{i}/(E{i}+F{i}))','0.0%');cell=put(i,8,'Open department');cell.hyperlink="#'"+d['DepartmentName'].replace("'","''")+"'!A1";cell.font=Font(color='0563C1',underline='single');ws.row_dimensions[i].height=30
    put(23,2,'Total measure observations');
    for j in range(3,7):
        col=get_column_letter(j);formula(23,j,f'=SUM({col}15:{col}22)')
    formula(23,7,'=IF(E23+F23=0,"Unavailable",E23/(E23+F23))','0.0%')
    band(25,'ANALYTICAL COVERAGE | counts, not performance rankings')
    chart=BarChart();chart.type='bar';chart.title='Visualized measures by department';chart.add_data(Reference(ws,min_col=4,min_row=14,max_row=22),titles_from_data=True);chart.set_categories(Reference(ws,min_col=2,min_row=15,max_row=22));chart.legend=None;chart.width=22;chart.height=10;ws.add_chart(chart,'B27')
    put(27,11,'Eligibility');put(27,12,'Observations');put(28,11,'Eligible');formula(28,12,'=E23');put(29,11,'Excluded');formula(29,12,'=F23');pie=DoughnutChart();pie.title='Measure observation eligibility';pie.add_data(Reference(ws,min_col=12,min_row=27,max_row=29),titles_from_data=True);pie.set_categories(Reference(ws,min_col=11,min_row=28,max_row=29));pie.width=14;pie.height=10;ws.add_chart(pie,'J31')
    band(49,'MANAGEMENT ATTENTION | proposed actions, not approved decisions')
    headers(50,['Department','Proposed action','', '', 'Restriction','','Proposed owner'])
    actions=[]
    for i,d in enumerate(depts,51):
        put(i,2,d['DepartmentName']);ws.merge_cells(start_row=i,start_column=3,end_row=i,end_column=5);put(i,3,d['Recommendation']);ws.merge_cells(start_row=i,start_column=6,end_row=i,end_column=7);put(i,6,d['Restriction']);put(i,8,'Department lead (proposed)');ws.row_dimensions[i].height=100;actions.append({'Department':d['DepartmentName'],'ProposedAction':d['Recommendation'],'Restriction':d['Restriction'],'Owner':'Department lead (proposed)','Status':'Not approved'})
    band(60,'PREDICTIVE EVIDENCE AND GOVERNANCE')
    notes=[('Finance','Receipt amounts unavailable; no eligible observations.'),('Payroll','No dated source observations; no historical trend.'),('Procurement','Historical model discrimination is weak; no supplier risk ranking.'),('Manufacturing','Historical model did not improve on training median baseline; no operational deployment.'),('Governance','No certified business KPIs, enterprise health score or public release.'),('Interpretation','Monthly and quarterly observations overlap; counts are not unique business records.')]
    for i,(a,b) in enumerate(notes,61):
        put(i,2,a);ws.merge_cells(start_row=i,start_column=3,end_row=i,end_column=8);put(i,3,b);ws.row_dimensions[i].height=35
    for i,n in enumerate(['Advanced Analytics','Recommendations','Governance','Measure Eligibility'],68):
        c=put(i,2,n);c.hyperlink=f"#'{n}'!A1";c.font=Font(color='0563C1',underline='single')
    w.calculation=CalcProperties(calcMode='auto',fullCalcOnLoad=True,forceFullCalc=True)
    out=base/'Enterprise_Executive_Excel_Reporting_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True);p=out/'enterprise_executive_reporting.xlsx';w.save(p);v=load_workbook(p)
    check('Sheet inventory preserved',v.sheetnames==names)
    for n in names:
        for i,r in enumerate(original[n],1):check(f'{n} original row {i}',tuple(v[n].cell(i,j).value for j in range(1,len(r)+1))==r)
        check(n+' chart count',len(v[n]._charts)==chartcounts[n]+(2 if n==ws.title else 0))
    for coord,f in formulas.items():check('Executive formula '+coord,v[ws.title][coord].value==f and v[ws.title][coord].data_type=='f')
    for p0,h in snap.items():check('Unchanged '+str(p0),sha(p0)==h)
    if db:check('No database sidecars after',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    for n,items in [('validation_controls.csv',checks),('management_action_register.csv',actions)]:
        with (out/n).open('w',encoding='utf-8-sig',newline='') as f:wr=csv.DictWriter(f,fieldnames=list(items[0]));wr.writeheader();wr.writerows(items)
    summary={'Script':'58C','ArchiveOnlyTest':archive_only,'Controls_Assessed':len(checks),'Controls_Passed':len(checks),'Controls_Failed':0,'Charts':34,'Formulas':58+len(formulas),'OperationalApproval':False,'PublicReleaseApproved':False,'HealthScoringAuthorized':False,'ExcelEngineValidated':False}
    for n,data in [('summary.json',summary),('handover.json',{'RestrictedIndependentExcelValidationReady':not archive_only,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})]:(out/n).write_text(json.dumps(data,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir()},indent=2),encoding='utf-8');print('58C:', 'ARCHIVE TEST PASS' if archive_only else 'PASS','\nControls:',len(checks),'\nFailed: 0\nCharts: 34\nArchive:',out);return out

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a.add_argument('--departmental',type=Path);a.add_argument('--production-db',type=Path);a.add_argument('--authorize-restricted-executive-reporting',action='store_true');args=a.parse_args()
    if not args.authorize_restricted_executive_reporting:a.error('Explicit --authorize-restricted-executive-reporting required; no files created.')
    try:build(args.root,args.departmental or args.root/'04_SQL/Database/Backups/Enterprise_Departmental_Excel_Reporting_Runs/20261216_210330_670336',args.production_db)
    except Exception as e:print('58C: FAIL —',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
