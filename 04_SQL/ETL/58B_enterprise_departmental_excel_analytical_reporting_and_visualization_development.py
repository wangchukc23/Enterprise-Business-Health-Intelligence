"""Restricted departmental Excel reporting; preserves authenticated foundation."""
import argparse,csv,json,hashlib,math,sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.chart import LineChart,Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def records(ws):
    h=[c.value for c in ws[5]][1:]; return [dict(zip(h,r[1:])) for r in ws.iter_rows(min_row=6,values_only=True)]
def build(root,foundation,db=None,archive_only=False):
    checks=[];snap={}
    def check(n,v):
        checks.append({'Control':n,'Passed':bool(v)})
        if not v:raise ValueError(n)
    def verify(p,h):
        check('Hash '+str(p),p.is_file() and sha(p)==h.upper());snap[p]=h.upper()
    m=read(foundation/'manifest.json');snap[foundation/'manifest.json']=sha(foundation/'manifest.json')
    check('Foundation inventory',set(m)=={'enterprise_reporting_foundation.xlsx','summary.json','handover.json','validation_controls.csv'})
    for n,h in m.items():verify(foundation/n,h)
    s=read(foundation/'summary.json');h=read(foundation/'handover.json')
    check('Foundation closure',s['WorkbookArchitecturePassed'] is True and s['Controls_Failed']==0 and s['Controls_Assessed']==2022 and s['ArchiveOnlyTest'] is False)
    check('Governance',h['RestrictedDepartmentalReportingReady'] is True and h['OperationalApproval'] is False and h['PublicReleaseApproved'] is False)
    with (foundation/'validation_controls.csv').open(encoding='utf-8-sig') as f:r=list(csv.DictReader(f))
    check('Foundation controls',len(r)==2022 and all(x['Passed']=='True' for x in r))
    base=root/'04_SQL/Database/Backups'
    if not archive_only:
        closure=base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118'; cs=read(closure/'summary.json');snap[closure/'summary.json']=sha(closure/'summary.json')
        for n,h in cs['Report_SHA256'].items():verify(closure/n,h)
        with (closure/'bi_evidence_inventory.csv').open(encoding='utf-8-sig') as f:inv=list(csv.DictReader(f))
        check('Historical inventory',len(inv)==709)
        for x in inv:
            p=(base/x['RelativePath']).resolve();p.relative_to(base.resolve());verify(p,x['SHA256'])
        if db is None:
            matches=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==cs['Production_SHA256'].upper()];check('Unique production DB',len(matches)==1);db=matches[0]
        verify(db,cs['Production_SHA256']);check('No database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    w=load_workbook(foundation/'enterprise_reporting_foundation.xlsx'); names=w.sheetnames[:]
    check('83 worksheets',len(names)==83); support=[n for n in names if n.startswith('D_')];check('67 supporting sheets',len(support)==67)
    original={n:list(w[n].values) for n in names};check('6122 supporting rows',sum(w[n].max_row-5 for n in support)==6122)
    depts=records(w['D_Departments']); eligibility={r['Measure']:r for r in records(w['Measure Eligibility'])}; groups=defaultdict(list)
    for period in ['Monthly','Quarterly']:
        for r in records(w['D_'+period]):groups[(r['Department'],period,r['Measure'],r['Unit'])].append(r)
    check('34 measure groups',len(groups)==34); check('8 departments',len(depts)==8)
    expected={}; chart_count=0; audit=[]
    navy='17365D'; teal='087F8C'
    def heading(ws,row,text):
        ws.merge_cells(start_row=row,start_column=2,end_row=row,end_column=8);c=ws.cell(row,2,text);c.font=Font(bold=True,color='FFFFFF',size=12);c.fill=PatternFill('solid',fgColor=navy);ws.row_dimensions[row].height=23
    def put(ws,row,col,value):
        c=ws.cell(row,col,value)
        if isinstance(value,str) and value.startswith('='):c.data_type='s'
        return c
    for d in depts:
        code=d['Department'];ws=w[d['DepartmentName']]; row=24
        for col,width in {'B':36,'C':22,'D':18,'E':18,'F':18,'G':18,'H':22}.items():ws.column_dimensions[col].width=max(ws.column_dimensions[col].width or 0,width)
        heading(ws,row,'SOURCE COVERAGE | formula-driven');row+=1
        for label,formula in [('Historical dated share','=IF(C10=0,"Unavailable",C11/C10)'),('Undated share','=IF(C10=0,"Unavailable",C12/C10)'),('After-cutoff share','=IF(C10=0,"Unavailable",C13/C10)')]:
            put(ws,row,2,label);c=ws.cell(row,3,formula);c.number_format='0.0%';expected[(ws.title,c.coordinate)]=formula;row+=1
        check(code+' coverage accounting',d['SourceRows']==d['HistoricalDatedRows']+d['UndatedRows']+d['AfterCutoff'])
        heading(ws,row,'INTERPRETATION AND PROPOSED ACTION');row+=1
        for label,value in [('Restriction',d['Restriction']),('Recommendation',d['Recommendation'])]:
            put(ws,row,2,label);ws.merge_cells(start_row=row,start_column=3,end_row=row,end_column=8);c=put(ws,row,3,value);c.alignment=Alignment(wrap_text=True,vertical='center');ws.row_dimensions[row].height=42;row+=1
        if code=='payroll':
            heading(ws,row,'AGGREGATE RECONCILIATION | no dated observations');row+=1
            for r in records(w['D_Distributions']):
                if r['Department']==code:
                    for label,key in [('Measure','Measure'),('Observations','N'),('Minimum','Min'),('Maximum','Max'),('Zero observations','Zero')]:put(ws,row,2,label);put(ws,row,3,r[key]);row+=1
            put(ws,row,2,'No monthly or quarterly trends available.');continue
        for (dep,period,measure,unit),rr in sorted(groups.items()):
            if dep!=code:continue
            rr=sorted(rr,key=lambda x:x['Index']);key=f'{period}_{code}_{measure}';e=eligibility[key]
            check(key+' unique periods',len({r['Period'] for r in rr})==len(rr))
            good=[r for r in rr if r['Complete'] is True and r['Eligible'] is True and isinstance(r['Value'],(int,float)) and not isinstance(r['Value'],bool) and math.isfinite(r['Value'])]
            check(key+' eligibility',len(rr)==e['Source rows'] and len(good)==e['Eligible rows'] and len(rr)-len(good)==e['Excluded rows'])
            heading(ws,row,f'{period.upper()} | {measure}');row+=1
            put(ws,row,2,'Unit');put(ws,row,3,unit);row+=1
            put(ws,row,2,'Eligible observations');first=row+3;last=first+len(rr)-1
            formula=f'=COUNT(C{first}:C{last})';c=ws.cell(row,3,formula);expected[(ws.title,c.coordinate)]=formula;row+=1
            put(ws,row,2,'Eligibility status');put(ws,row,3,'Available for retrospective review' if good else 'Unavailable — No Eligible Data');row+=1
            for j,label in enumerate(['Period','Eligible value','Status','Source row count'],2):c=put(ws,row,j,label);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor=teal)
            header=row;row+=1;check(key+' range',row==first)
            for r in rr:
                valid=r in good;put(ws,row,2,r['Period']);c=put(ws,row,3,r['Value'] if valid else None);c.number_format='0.00' if unit!='records' else '#,##0';put(ws,row,4,'Eligible' if valid else 'Excluded');put(ws,row,5,r['SourceRows']);row+=1
            ws.conditional_formatting.add(f'D{first}:D{last}',CellIsRule(operator='equal',formula=['"Excluded"'],fill=PatternFill('solid',fgColor='FCE4D6')))
            if good:
                chart=LineChart();chart.title=f'{period} {measure}';chart.y_axis.title=unit;chart.x_axis.title='Period';chart.display_blanks='gap';chart.add_data(Reference(ws,min_col=3,min_row=header,max_row=last),titles_from_data=True);chart.set_categories(Reference(ws,min_col=2,min_row=first,max_row=last));chart.legend=None;chart.width=19;chart.height=9;ws.add_chart(chart,f'J{header}');chart_count+=1
            audit.append({'Department':code,'Period':period,'Measure':measure,'Unit':unit,'Eligible':len(good),'Excluded':len(rr)-len(good),'Chart':bool(good)})
            row=max(row+3,header+20)
    check('32 eligible charts',chart_count==32);check('34 measure audits',len(audit)==34)
    out=base/'Enterprise_Departmental_Excel_Reporting_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    p=out/'enterprise_departmental_reporting.xlsx';w.save(p);v=load_workbook(p)
    check('Sheet inventory preserved',v.sheetnames==names)
    for n in names:
        for i,r in enumerate(original[n],1):check(f'{n} original row {i}',tuple(v[n].cell(i,j).value for j in range(1,len(r)+1))==r)
    for (n,c),f in expected.items():check(f'Formula {n}!{c}',v[n][c].value==f and v[n][c].data_type=='f')
    check('Chart count after reload',sum(len(s._charts) for s in v)==chart_count)
    for p0,h in snap.items():check('Unchanged '+str(p0),sha(p0)==h)
    if db:check('No database sidecars after',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    for name,items in [('validation_controls.csv',checks),('measure_reporting_audit.csv',audit)]:
        with (out/name).open('w',encoding='utf-8-sig',newline='') as f:wr=csv.DictWriter(f,fieldnames=list(items[0]));wr.writeheader();wr.writerows(items)
    summary={'Script':'58B','ArchiveOnlyTest':archive_only,'Controls_Assessed':len(checks),'Controls_Passed':len(checks),'Controls_Failed':0,'Charts':chart_count,'Formulas':len(expected),'OperationalApproval':False,'PublicReleaseApproved':False,'ExcelEngineValidated':False}
    for name,data in [('summary.json',summary),('handover.json',{'RestrictedExecutiveDevelopmentReady':not archive_only,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})]: (out/name).write_text(json.dumps(data,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir()},indent=2),encoding='utf-8');print('58B:', 'ARCHIVE TEST PASS' if archive_only else 'PASS','\nControls:',len(checks),'\nFailed: 0\nCharts:',chart_count,'\nArchive:',out);return out

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a.add_argument('--foundation',type=Path);a.add_argument('--production-db',type=Path);a.add_argument('--authorize-restricted-departmental-reporting',action='store_true');args=a.parse_args()
    if not args.authorize_restricted_departmental_reporting:a.error('Explicit --authorize-restricted-departmental-reporting required; no files created.')
    try:build(args.root,args.foundation or args.root/'04_SQL/Database/Backups/Enterprise_Excel_Architecture_Runs/20261217_015701_236501',args.production_db)
    except Exception as e:print('58B: FAIL —',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
