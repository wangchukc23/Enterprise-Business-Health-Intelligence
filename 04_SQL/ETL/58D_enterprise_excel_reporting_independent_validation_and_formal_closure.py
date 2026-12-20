"""Independent, read-only Excel technical closure. No Excel engine certification."""
import argparse,csv,json,hashlib,math,sys,re
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def records(ws):
    h=[c.value for c in ws[5]][1:];return [dict(zip(h,r[1:])) for r in ws.iter_rows(min_row=6,values_only=True)]
def run(root,db=None,archive_only=False):
    base=root/'04_SQL/Database/Backups';out=base/'Enterprise_Excel_Validation_Closure_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    checks=[];snap={}; formulas={}; chart_refs=[]; error=None
    def check(group,name,ok):
        checks.append(dict(Group=group,Control=name,Passed=bool(ok)))
    def verify(p,h):
        ok=p.is_file() and sha(p)==h.upper();check('Archive',str(p),ok)
        if not ok:raise ValueError('Hash mismatch: '+str(p))
        snap[p]=h.upper()
    def archive(folder,runid,count):
        p=base/folder/runid;m=read(p/'manifest.json');snap[p/'manifest.json']=sha(p/'manifest.json')
        check('Archive',folder+' inventory',set(m)=={x.name for x in p.iterdir() if x.is_file()}-{'manifest.json'})
        for n,h in m.items():
            q=(p/n).resolve();q.relative_to(p.resolve());verify(q,h)
        s=read(p/'summary.json');h=read(p/'handover.json');r=csvrows(p/'validation_controls.csv')
        check('Archive',folder+' recorded controls',len(r)==count and all(x['Passed']=='True' for x in r) and s['Controls_Assessed']==count and s['Controls_Failed']==0 and s['ArchiveOnlyTest'] is False)
        check('Governance',folder+' restrictions',h['OperationalApproval'] is False and h['PublicReleaseApproved'] is False)
        return p
    def formula(ws,coord,expected,value):
        formulas[(ws.title,coord)]=expected;check('Formula',ws.title+'!'+coord,ws[coord].data_type=='f' and ws[coord].value==expected)
        formula_report.append(dict(Sheet=ws.title,Cell=coord,Formula=expected,IndependentExpectedValue=value,ExcelEngineValidated=False))
    def chart(ws,c,cat,val):
        chart_refs.append((ws.title,cat,val));s=c.series[0]; actualcat=s.cat.numRef.f if s.cat.numRef else s.cat.strRef.f
        check('Chart',ws.title+' '+cat,len(c.series)==1 and actualcat==cat and s.val.numRef.f==val)
    def ref(ws,col,a,b):return "'"+ws.title.replace("'","''")+f"'!${col}${a}:${col}${b}"
    formula_report=[]; indicators=[]
    try:
        a=archive('Enterprise_Excel_Architecture_Runs','20261217_015701_236501',2022)
        b=archive('Enterprise_Departmental_Excel_Reporting_Runs','20261216_210330_670336',9228)
        c=archive('Enterprise_Executive_Excel_Reporting_Runs','20261216_211228_746300',10349)
        closure=base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118';cs=read(closure/'summary.json');snap[closure/'summary.json']=sha(closure/'summary.json')
        for n,h in cs['Report_SHA256'].items():verify(closure/n,h)
        inv=csvrows(closure/'bi_evidence_inventory.csv');check('Archive','Historical inventory count',len(inv)==709)
        if not archive_only:
            for x in inv:
                p=(base/x['RelativePath']).resolve();p.relative_to(base.resolve());verify(p,x['SHA256'])
            if db is None:
                matches=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==cs['Production_SHA256'].upper()]
                if len(matches)!=1:raise ValueError('Unique production database not found')
                db=matches[0]
            verify(db,cs['Production_SHA256']);check('Database','No sidecars before',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
        wa=load_workbook(a/'enterprise_reporting_foundation.xlsx');wb=load_workbook(b/'enterprise_departmental_reporting.xlsx');w=load_workbook(c/'enterprise_executive_reporting.xlsx')
        support=[n for n in w.sheetnames if n.startswith('D_')];check('Structure','Sheet inventory',w.sheetnames==wa.sheetnames==wb.sheetnames and len(w.sheetnames)==83 and len(support)==67)
        check('Structure','Supporting rows',sum(w[n].max_row-5 for n in support)==6122)
        check('Structure','Tables',sum(len(s.tables) for s in w)==83)
        for old,label in [(wa,'58A'),(wb,'58B')]:
            for s in old:
                for i,r in enumerate(s.values,1):check('Data',f'{label} {s.title} row {i}',tuple(w[s.title].cell(i,j).value for j in range(1,len(r)+1))==r)
        for s in w:
            check('Structure',s.title+' freeze panes',bool(s.freeze_panes))
            for t in s.tables.values():check('Structure',s.title+' table '+t.name,t.ref==wa[s.title].tables[t.name].ref)
            for row in s:
                for cell in row:
                    if cell.hyperlink and cell.hyperlink.target and cell.hyperlink.target.startswith('#'):
                        target=cell.hyperlink.target[1:].split('!')[0].strip("'").replace("''", "'");check('Navigation',s.title+'!'+cell.coordinate,target in w.sheetnames)
        depts=records(wa['D_Departments']);groups=defaultdict(list)
        for period in ['Monthly','Quarterly']:
            for r in records(wa['D_'+period]):groups[(r['Department'],period,r['Measure'],r['Unit'])].append(r)
        audit=[]
        for d in depts:
            s=w[d['DepartmentName']];code=d['Department'];total=d['SourceRows'];check('Data',code+' source accounting',total==d['HistoricalDatedRows']+d['UndatedRows']+d['AfterCutoff'])
            for i,key in enumerate(['HistoricalDatedRows','UndatedRows','AfterCutoff'],25):formula(s,f'C{i}',f'=IF(C10=0,"Unavailable",C{i-14}/C10)',d[key]/total if total else 'Unavailable')
            check('Management',code+' restrictions',s['C29'].value==d['Restriction'] and s['C30'].value==d['Recommendation'])
            chart_index=0;row=31
            for (dep,period,measure,unit),rr in sorted(groups.items()):
                if dep!=code:continue
                rr=sorted(rr,key=lambda r:r['Index']);good=0;first=row+5;last=first+len(rr)-1
                check('Data',code+' '+period+' '+measure+' heading',s.cell(row,2).value==f'{period.upper()} | {measure}')
                for i,r in enumerate(rr,first):
                    v=r['Value'];ok=r['Complete'] is True and r['Eligible'] is True and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v);good+=ok
                    check('Data',f'{code} {measure} {period} {i}',[s.cell(i,j).value for j in range(2,6)]==[r['Period'],v if ok else None,'Eligible' if ok else 'Excluded',r['SourceRows']])
                formula(s,f'C{row+2}',f'=COUNT(C{first}:C{last})',good)
                if good:
                    chart(s,s._charts[chart_index],ref(s,'B',first,last),ref(s,'C',first,last));check('Chart',code+' blank gap '+measure,s._charts[chart_index].display_blanks=='gap');chart_index+=1
                audit.append(dict(Department=code,Period=period,Measure=measure,Unit=unit,Eligible=str(good),Excluded=str(len(rr)-good),Chart=str(bool(good))))
                row=max(last+4,first-1+20)
            check('Chart',code+' count',len(s._charts)==chart_index)
        check('Data','Independent measure audit',audit==csvrows(b/'measure_reporting_audit.csv'))
        s=w['Executive Overview'];actions=csvrows(c/'management_action_register.csv');tot=[0,0,0,0]
        for i,d in enumerate(depts,15):
            aa=[x for x in audit if x['Department']==d['Department']];v=[len(aa),sum(x['Chart']=='True' for x in aa),sum(int(x['Eligible']) for x in aa),sum(int(x['Excluded']) for x in aa)];tot=[x+y for x,y in zip(tot,v)]
            check('Executive',d['DepartmentName']+' indicators',[s.cell(i,j).value for j in range(2,7)]==[d['DepartmentName']]+v)
            rate=v[2]/(v[2]+v[3]) if v[2]+v[3] else 'Unavailable';formula(s,f'G{i}',f'=IF(E{i}+F{i}=0,"Unavailable",E{i}/(E{i}+F{i}))',rate)
            indicators.append(dict(Department=d['DepartmentName'],Measures=v[0],Visualized=v[1],Eligible=v[2],Excluded=v[3],Eligibility=rate))
            action=dict(Department=d['DepartmentName'],ProposedAction=d['Recommendation'],Restriction=d['Restriction'],Owner='Department lead (proposed)',Status='Not approved');check('Management',d['DepartmentName']+' action',actions[i-15]==action and [s.cell(i+36,j).value for j in [2,3,6,8]]==[action[k] for k in ['Department','ProposedAction','Restriction','Owner']])
        for j,v in enumerate(tot,3):
            col=get_column_letter(j);formula(s,col+'23',f'=SUM({col}15:{col}22)',v)
        formula(s,'G23','=IF(E23+F23=0,"Unavailable",E23/(E23+F23))',tot[2]/sum(tot[2:]));formula(s,'L28','=E23',tot[2]);formula(s,'L29','=F23',tot[3]);check('Executive','Totals',tot==[34,32,724,92]);check('Management','Eight actions',len(actions)==8)
        chart(s,s._charts[0],ref(s,'B',15,22),ref(s,'D',15,22));chart(s,s._charts[1],ref(s,'K',28,29),ref(s,'L',28,29))
        actual={(s.title,c.coordinate):c.value for s in w for row in s for c in row if c.data_type=='f'};check('Formula','Full formula coverage',actual==formulas and len(actual)==73);check('Chart','Full chart coverage',sum(len(s._charts) for s in w)==len(chart_refs)==34)
        check('Governance','Executive restrictions',all(read(c/'summary.json')[k] is False for k in ['OperationalApproval','PublicReleaseApproved','HealthScoringAuthorized','ExcelEngineValidated']))
    except Exception as e:error=str(e);check('Execution',error,False)
    for p,h in snap.items():check('Preservation',str(p),p.is_file() and sha(p)==h)
    if db:check('Database','No sidecars after',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    failed=sum(not x['Passed'] for x in checks);passed=failed==0
    def writecsv(n,rows):
        if not rows:return
        with (out/n).open('w',encoding='utf-8-sig',newline='') as f:wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    writecsv('excel_independent_validation_controls.csv',checks);writecsv('formula_validation.csv',formula_report);writecsv('executive_indicator_reconciliation.csv',indicators)
    for group,name in [('Structure','workbook_structure_validation'),('Data','supporting_data_reconciliation'),('Chart','chart_validation'),('Management','management_action_validation'),('Navigation','navigation_validation'),('Governance','governance_validation')]:writecsv(name+'.csv',[x for x in checks if x['Group']==group])
    summary=dict(Script='58D',ArchiveOnlyTest=archive_only,Controls_Assessed=len(checks),Controls_Passed=len(checks)-failed,Controls_Failed=failed,TechnicalClosurePassed=passed and not archive_only,ExcelEngineValidated=False,VisualRenderingValidated=False,OperationalApproval=False,PublicReleaseApproved=False,HealthScoringAuthorized=False,Error=error)
    handover=dict(RestrictedPowerBIDevelopmentReady=passed and not archive_only,NextStageRequiresSeparateApproval=True,ExcelEngineValidated=False,VisualRenderingValidated=False,OperationalApproval=False,PublicReleaseApproved=False,HealthScoringAuthorized=False)
    for n,data in [('summary.json',summary),('handover.json',handover),('powerbi_readiness_assessment.json',handover)]: (out/n).write_text(json.dumps(data,indent=2),encoding='utf-8')
    (out/'excel_formal_closure_report.md').write_text('# Excel technical closure\n\n'+f'Controls: {len(checks)}; failed: {failed}. Archive-only: {archive_only}.\n\nTechnical closure: {summary["TechnicalClosurePassed"]}. Excel recalculation and visual inspection remain outstanding. No operational certification, health scoring or public release.\n',encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir()},indent=2),encoding='utf-8');print('58D:',('ARCHIVE TEST PASS' if archive_only else 'PASS') if passed else 'FAIL','\nControls:',len(checks),'\nFailed:',failed,'\nArchive:',out,'\nError:',error);return out,passed

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a.add_argument('--production-db',type=Path);a.add_argument('--authorize-restricted-excel-closure',action='store_true');args=a.parse_args()
    if not args.authorize_restricted_excel_closure:a.error('Explicit --authorize-restricted-excel-closure required; no files created.')
    return 0 if run(args.root,args.production_db)[1] else 1
if __name__=='__main__':sys.exit(main())
