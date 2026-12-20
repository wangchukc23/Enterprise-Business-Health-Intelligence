"""57A: read-only verification of 56L reporting handover. No operational authorization."""
import argparse, csv, hashlib, json, sqlite3, sys
from pathlib import Path
from datetime import datetime, timezone
from openpyxl import load_workbook

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def safe(base, name):
    p=(base/name).resolve(); p.relative_to(base.resolve()); return p

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument('--closure',type=Path)
    ap.add_argument('--production-db',type=Path)
    a=ap.parse_args(); root=a.root.resolve(); backups=root/'04_SQL/Database/Backups'
    closure=(a.closure or backups/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118').resolve()
    controls=[]; tables=[]; error=None
    def check(name, passed): controls.append({'Control':name,'Passed':bool(passed)})
    def eq(name,actual,expected): check(name,actual==expected)
    def verify(base,name,digest):
        p=safe(base,name); check('SHA256 '+name,p.is_file() and sha(p)==digest.upper()); return p
    try:
        s=read(closure/'summary.json'); h=read(closure/'stage57_handover.json'); r=read(closure/'stage57_readiness.json')
        eq('Closure script',s['Script'],'56L')
        for k,v in {'Controls_Assessed':2826,'Controls_Passed':2826,'Controls_Failed':0,'Technical_Closure_Passed':True,'Ready_For_Stage57':True,'Execution_Error':None,'Phases_Completed':24,'Business_KPIs_Certified':0,'Health_Scores_Calculated':0,'Models_Trained':0,'New_Model_Predictions_Produced':0,'Database_Write_Operations_Performed':0,'Financial_Benefits_Certified':0}.items(): eq(k,s[k],v)
        for k in ['Health_Scoring_Authorized','Model_Training_Authorized','Model_Tuning_Performed','Test_Reselection_Performed','Causal_Claims_Authorized','Operational_Model_Approved','Deployment_Authorized','Public_Release_Approved']: eq(k,s[k],False)
        for k in ['Technical_Closure_Passed','Ready_For_Stage57','TechnicalClosureOnly','RestrictedInternalReportingPreparation']: eq(k,r[k],True)
        for k in ['OperationalModelApproved','DeploymentAuthorized','HealthScoringAuthorized','PublicReleaseApproved']:
            eq('Readiness '+k,r[k],False); eq('Handover '+k,h[k],False)
        eq('Handover training',h['ModelTrainingAuthorized'],False)
        eq('Handover financial benefits',h['FinancialBenefitsCertified'],0)
        eq('Report count',len(s['Report_SHA256']),86)
        for name,digest in s['Report_SHA256'].items(): verify(closure,name,digest)
        c=read(closure/'controls.json'); eq('Closure control count',len(c),2826); check('All closure controls passed',all(x['Passed'] is True for x in c))
        inv=rows(closure/'bi_evidence_inventory.csv'); eq('Historical inventory count',len(inv),709); eq('Unique historical paths',len({x['RelativePath'] for x in inv}),709)
        before={}
        for x in inv:
            p=verify(backups,x['RelativePath'],x['SHA256']); before[p]=x['SHA256'].upper(); check('Historical size '+x['RelativePath'],p.is_file() and p.stat().st_size==int(x['Bytes']))
        hist=rows(closure/'bi_historical_controls.csv'); eq('Historical runs',len(hist),20); eq('Historical controls',sum(int(x['Controls']) for x in hist),24329); check('Historical failures zero',all(int(x['Failed'])==0 for x in hist))
        figures=read(closure/'figure_register.json'); eq('Figure pairs',len(figures),72)
        for x in figures:
            for ext in ['PNG','SVG']: verify(backups,x[ext+'Path'],x['SHA256_'+ext])
        catalog=rows(closure/'bi_table_catalog.csv'); eq('Catalog tables',len(catalog),67)
        dictionary=rows(closure/'bi_data_dictionary.csv'); eq('Dictionary fields',len(dictionary),614)
        eq('CSV count',len(list(closure.glob('bi_*.csv'))),69)
        eq('Departments',len(rows(closure/'bi_departments.csv')),8)
        eq('Analytical stages',len(rows(closure/'bi_stage_closure.csv')),11)
        gates=rows(closure/'bi_operational_gates.csv'); eq('Operational gates',len(gates),22); eq('Blocked gates',sum(x['Status']=='BLOCKED_OR_UNVERIFIED' for x in gates),20); check('No operational approval',all(x['OperationalApproval']=='FALSE' for x in gates))
        lookup={(x['Stage'],x['Name'],x['SHA256'].upper()) for x in inv}
        wb=load_workbook(closure/'enterprise_advanced_analytics_handover.xlsx',read_only=True,data_only=False)
        try:
            eq('Workbook sheets',len(wb.sheetnames),69)
            for x in catalog:
                n=x['Table']; p=safe(closure,x['Filename']); start=len(controls)
                with p.open(encoding='utf-8-sig',newline='') as f: data=list(csv.reader(f))
                header=data[0]; eq(n+' CSV rows',len(data)-1,int(x['Rows'])); eq(n+' CSV columns',len(header),int(x['Columns'])); check(n+' rectangular',all(len(y)==len(header) for y in data)); check(n+' unique headers',len(set(header))==len(header)); eq(n+' public release',x['PublicReleaseApproved'],'FALSE'); check(n+' scope and grain',bool(x['Scope'] and x['Grain']))
                lineage=json.loads(x['Lineage']); check(n+' lineage',bool(lineage) and all((y['Stage'],y['Report'],y['SHA256'].upper()) in lookup for y in lineage))
                check(n+' workbook sheet',n in wb.sheetnames)
                if n in wb.sheetnames:
                    cells=list(wb[n].iter_rows())
                    # 56L presentation layout: title B2, qualification B3, header B5.
                    eq(n+' workbook rows',len(cells)-4,len(data))
                    eq(n+' workbook header',[c.value for c in cells[4][1:]],header)
                    check(n+' workbook layout',len(cells)>=5 and isinstance(cells[1][1].value,str) and bool(cells[1][1].value.strip()) and all(row[0].value is None for row in cells))
                    def csv_value(v):
                        return '' if v is None else ('TRUE' if v else 'FALSE') if isinstance(v,bool) else str(v)
                    eq(n+' workbook data',[[csv_value(c.value) for c in row[1:]] for row in cells[5:]],data[1:])
                    check(n+' no formulas',all(c.data_type!='f' for row in cells for c in row))
                tables.append({'Table':n,'Filename':x['Filename'],'Rows':x['Rows'],'Grain':x['Grain'],'Scope':x['Scope'],'Passed':all(y['Passed'] for y in controls[start:])})
        finally: wb.close()
        eq('Aggregate rows',sum(int(x['Rows']) for x in catalog),6122)
        db=a.production_db
        if db is None:
            candidates=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==s['Production_SHA256']]; db=candidates[0] if len(candidates)==1 else None
        if db is None: raise ValueError('Production database not uniquely identified; supply --production-db explicitly.')
        db=db.resolve(); digest=sha(db); eq('Production baseline SHA256',digest,s['Production_SHA256']); check('No database sidecars',not any(Path(str(db)+suffix).exists() for suffix in ['-wal','-shm','-journal']))
        with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as con:
            eq('SQLite integrity',con.execute('PRAGMA integrity_check').fetchall(),[('ok',)]); eq('Foreign key violations',con.execute('PRAGMA foreign_key_check').fetchall(),[])
        eq('Production unchanged',sha(db),digest)
        for p,d in before.items(): check('Historical preservation '+str(p),p.is_file() and sha(p)==d)
        for n,d in s['Report_SHA256'].items(): verify(closure,n,d)
    except Exception as exc:
        error=f'{type(exc).__name__}: {exc}'; check(error,False)
    passed=bool(controls) and all(x['Passed'] for x in controls) and error is None
    out=backups/'Enterprise_Reporting_Readiness_Runs'/datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True,exist_ok=False)
    def dump(n,obj): (out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
    def csvout(n,data,fields):
        with (out/n).open('w',encoding='utf-8-sig',newline='') as f: w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(data)
    dump('summary.json',{'Script':'57A','Controls_Assessed':len(controls),'Controls_Passed':sum(x['Passed'] for x in controls),'Controls_Failed':sum(not x['Passed'] for x in controls),'Restricted_Reporting_Readiness_Passed':passed,'Operational_Approval':False,'Public_Release_Approved':False,'Health_Scoring_Authorized':False,'Execution_Error':error,'Closure_Path':str(closure)})
    csvout('validation_controls.csv',controls,['Control','Passed']); csvout('table_readiness.csv',tables,['Table','Filename','Rows','Grain','Scope','Passed'])
    dump('handover.json',{'RestrictedReportingPreparationReady':passed,'OperationalApproval':False,'PublicReleaseApproved':False,'NextStageRequiresSeparateApproval':True})
    dump('manifest.json',{p.name:sha(p) for p in out.iterdir() if p.is_file()})
    print('57A:', 'PASS' if passed else 'FAIL', '\nControls:',len(controls),'\nFailed:',sum(not x['Passed'] for x in controls),'\nArchive:',out,'\nError:',error)
    return 0 if passed else 1
if __name__=='__main__': sys.exit(main())
