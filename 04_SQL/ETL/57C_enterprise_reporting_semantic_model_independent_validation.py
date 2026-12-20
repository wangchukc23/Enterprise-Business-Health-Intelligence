"""Independent restricted semantic design review; no deployment or DAX engine certification."""
import argparse,csv,json,hashlib,sys,collections,decimal
from pathlib import Path
from datetime import datetime,timezone

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return r.fieldnames,list(r)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);ap.add_argument('--design',type=Path);ap.add_argument('--readiness',type=Path);ap.add_argument('--closure',type=Path);ap.add_argument('--production-db',type=Path);ap.add_argument('--authorize-restricted-semantic-validation',action='store_true');a=ap.parse_args()
    if not a.authorize_restricted_semantic_validation:ap.error('Explicit --authorize-restricted-semantic-validation required; no files created.')
    base=a.root.resolve()/'04_SQL/Database/Backups'; design=a.design or base/'Enterprise_Reporting_Semantic_Design_Runs/20261217_014511_382335'; ready=a.readiness or base/'Enterprise_Reporting_Readiness_Runs/20261217_013429_603689'; closure=a.closure or base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118'
    controls=[]; snapshots={}; keys=[]; rels=[]; measures=[]; payroll=[]; error=None
    def check(n,v):
        controls.append({'Control':n,'Passed':bool(v)});return bool(v)
    def require(n,v):
        if not check(n,v):raise ValueError(n)
    def verify(p,d):
        require('SHA256 '+str(p),p.is_file() and sha(p)==d.upper());snapshots[p]=d.upper()
    def manifest(folder,expected):
        p=folder/'manifest.json';m=read(p);snapshots[p]=sha(p);require('Manifest inventory '+folder.name,set(m)==set(expected))
        for n,d in m.items():verify(folder/n,d)
    def load(folder,n):return rows(folder/n)[1]
    try:
        manifest(design,['table_design.csv','column_design.csv','candidate_keys.csv','candidate_relationships.csv','draft_measure_registry.csv','dashboard_specifications.csv','excel_specifications.csv','validation_controls.csv','summary.json','handover.json'])
        manifest(ready,['summary.json','handover.json','validation_controls.csv','table_readiness.csv'])
        for folder,script,flag,count in [(design,'57B','Design_Generated',1747),(ready,'57A','Restricted_Reporting_Readiness_Passed',3374)]:
            s=read(folder/'summary.json');c=load(folder,'validation_controls.csv');require(script+' controls',s['Script']==script and s[flag] is True and s['Controls_Assessed']==s['Controls_Passed']==len(c)==count and s['Controls_Failed']==0 and s['Execution_Error'] is None and all(x['Passed']=='True' for x in c))
        s=read(design/'summary.json');require('57B restrictions',all(s[k] is False for k in ['OperationalApproval','PublicReleaseApproved','HealthScoringAuthorized','DAXEngineValidated']) and s['ManualReviewRequired'] is True)
        require('57B handover',read(design/'handover.json')=={'RestrictedDraftReviewReady':True,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})
        require('57A handover',read(ready/'handover.json')=={'RestrictedReportingPreparationReady':True,'OperationalApproval':False,'PublicReleaseApproved':False,'NextStageRequiresSeparateApproval':True})
        cs=read(closure/'summary.json');snapshots[closure/'summary.json']=sha(closure/'summary.json');require('56L closure',cs['Technical_Closure_Passed'] is True and cs['Controls_Failed']==0)
        for n,d in cs['Report_SHA256'].items():
            p=(closure/n).resolve();p.relative_to(closure.resolve());verify(p,d)
        inv=load(closure,'bi_evidence_inventory.csv');require('Historical inventory',len(inv)==len({x['RelativePath'] for x in inv})==709)
        for x in inv:
            p=(base/x['RelativePath']).resolve();p.relative_to(base.resolve());verify(p,x['SHA256'])
        db=a.production_db
        if db is None:
            matches=[p for p in (a.root/'04_SQL/Database').glob('*.db') if sha(p)==cs['Production_SHA256'].upper()];require('Unique production database',len(matches)==1);db=matches[0]
        verify(db,cs['Production_SHA256']);require('No database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
        cat=load(closure,'bi_table_catalog.csv');dd=load(closure,'bi_data_dictionary.csv');td=load(design,'table_design.csv');cd=load(design,'column_design.csv');kd=load(design,'candidate_keys.csv');rd=load(design,'candidate_relationships.csv');md=load(design,'draft_measure_registry.csv');pages=load(design,'dashboard_specifications.csv');excel=load(design,'excel_specifications.csv')
        require('Inventory counts',len(cat)==len(td)==len(kd)==len(excel)==67 and len(dd)==len(cd)==614 and len(rd)==42 and len(md)==34 and len(pages)==9 and sum(int(x['Rows']) for x in cat)==6122)
        def canon(rr,fields):return sorted(tuple(x[k] for k in fields) for x in rr)
        check('Table lineage and metadata',canon(cat,list(cat[0]))==canon(td,list(cat[0])))
        check('57A table readiness',canon(cat,['Table','Filename','Rows','Grain','Scope'])==canon(load(ready,'table_readiness.csv'),['Table','Filename','Rows','Grain','Scope']))
        check('Column metadata',canon(dd,list(dd[0]))==canon(cd,list(dd[0])))
        check('No implicit aggregation',all(x['PowerBI_Default']=='Do not summarize' for x in cd) and all(x['DefaultAggregation']=='Do not summarize' and x['RelationshipActivation']=='Not authorized' for x in td))
        data={};headers={}
        for x in cat:
            n=x['Table'];p=(closure/x['Filename']).resolve();p.relative_to(closure.resolve());require(n+' authenticated source',p in snapshots);header,r=rows(p);data[n]=r;headers[n]=header
            fields=[y for y in dd if y['Table']==n];check(n+' schema',len(header)==len(set(header))==int(x['Columns']) and set(header)=={y['Column'] for y in fields} and len(r)==int(x['Rows']) and all(None not in z and None not in z.values() for z in r));check(n+' release restriction',x['PublicReleaseApproved']=='FALSE')
            k=[y['Column'] for y in fields if y['GrainKey']=='TRUE'];vals=[tuple(z[j] for j in k) for z in r];unique=bool(k) and len(set(vals))==len(vals) and all(all(v.strip() for v in t) for t in vals);match=[z for z in kd if z['Table']==n];check(n+' independent key',unique and len(match)==1 and match[0]['CandidateKey']==' | '.join(k) and match[0]['UniqueNonblank']=='True');keys.append({'Table':n,'Key':' | '.join(k),'Rows':len(r),'DistinctKeys':len(set(vals)),'UniqueNonblank':unique})
        parent=[x['Department'] for x in data['Departments']];expected={n for n,h in headers.items() if 'Department' in h and n!='Departments'};check('Relationship coverage',len(rd)==len(expected) and {x['To'] for x in rd}=={n+'[Department]' for n in expected})
        for x in rd:
            n=x['To'].removesuffix('[Department]');child=[z['Department'] for z in data[n]];unmatched=sorted(set(child)-set(parent));unique=len(parent)==len(set(parent)) and all(parent);card='1:*' if unique and not unmatched else 'Unverified';check(n+' relationship reproduction',x['From']=='Departments[Department]' and x['ParentUnique']==str(bool(unique)) and json.loads(x['UnmatchedValues'])==unmatched and x['CardinalityCandidate']==card and x['Active']=='False');check(n+' unmatched disposition',not unmatched or (n=='Analytical_limitations' and unmatched==['enterprise']));rels.append({'Table':n,'Unmatched':json.dumps(unmatched),'CardinalityCandidate':card,'Active':False,'Disposition':'Keep enterprise scope standalone' if unmatched else 'Inactive pending business review'})
        expected={(n,z['Department'],z['Measure'],z['Unit']) for n in ['Monthly','Quarterly'] for z in data[n]};check('Measure coverage',len(md)==len(expected) and {(x['Table'],x['Department'],x['Measure'],x['Unit']) for x in md}==expected and len({x['Name'] for x in md})==len(md))
        for x in md:
            n=x['Table'];r=[z for z in data[n] if all(z[k]==x[k] for k in ['Department','Measure','Unit'])];eligible=[z for z in r if z['Complete']=='TRUE' and z['Eligible']=='TRUE' and z['Value'].strip()];periods=collections.Counter(z['Period'] for z in eligible);valid=True
            for z in eligible:
                try:valid=valid and decimal.Decimal(z['Value']).is_finite()
                except decimal.InvalidOperation:valid=False
            check(x['Name']+' eligible values',valid and all(v==1 for v in periods.values()) and all(z[k] in ['TRUE','FALSE'] for z in r for k in ['Complete','Eligible']))
            dax=x['DAX_Draft'];check(x['Name']+' static DAX guards',all(t in dax for t in ['HASONEVALUE','COUNTROWS','SELECTEDVALUE','BLANK()','KEEPFILTERS','[Complete] = TRUE()','[Eligible] = TRUE()','NOT ISBLANK']) and x['Status']=='Retrospective draft; not certified or engine tested');measures.append({'Name':x['Name'],'SourceRows':len(r),'EligibleRows':len(eligible),'ExcludedRows':len(r)-len(eligible),'EligiblePeriods':len(periods),'EngineTested':False})
        p=next(z for z in data['Departments'] if z['Department']=='payroll');check('Payroll temporal coverage',p['HistoricalDatedRows']=='0' and p['UndatedRows']==p['SourceRows']=='8197' and p['MonthlyRows']==p['QuarterlyRows']=='0' and not any(z['Department']=='payroll' for n in ['Monthly','Quarterly'] for z in data[n]) and not any(z['Department']=='payroll' for z in md));payroll=[dict(p,Disposition='Aggregate reconciliation only; no invented time measures')]
        check('Dashboard coverage',len({z['Page'] for z in pages})==9 and {z['Filter'] for z in pages}==set(parent)|{'None'} and all(z['Approval']=='Restricted design only' for z in pages));check('Excel coverage',canon(excel,['Table','Source','Scope'])==sorted((z['Table'],z['Filename'],z['Scope']) for z in cat) and all(z['Layout']=='Preserve grain and scope; no automatic totals' for z in excel))
    except Exception as e:error=f'{type(e).__name__}: {e}'
    finally:
        for p,d in snapshots.items():
            try:check('Unchanged '+str(p),sha(p)==d)
            except OSError:check('Unchanged '+str(p),False)
    passed=error is None and bool(controls) and all(x['Passed'] for x in controls);out=base/'Enterprise_Reporting_Semantic_Validation_Runs'/datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    def dump(n,o):(out/n).write_text(json.dumps(o,indent=2),encoding='utf-8')
    for n,rr in [('validation_controls.csv',controls),('key_validation.csv',keys),('relationship_validation.csv',rels),('measure_validation.csv',measures),('payroll_review.csv',payroll)]:
        if rr:
            with (out/n).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
    dump('summary.json',{'Script':'57C','RestrictedStaticValidationPassed':passed,'Controls_Assessed':len(controls),'Controls_Passed':sum(x['Passed'] for x in controls),'Controls_Failed':sum(not x['Passed'] for x in controls),'Execution_Error':error,'DAXEngineValidated':False,'OperationalApproval':False,'PublicReleaseApproved':False,'HealthScoringAuthorized':False,'RelationshipActivationAuthorized':False})
    dump('handover.json',{'RestrictedExcelPreparationReady':passed,'PowerBIDeploymentReady':False,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})
    dump('manifest.json',{p.name:sha(p) for p in out.iterdir() if p.is_file()});print('57C:', 'PASS' if passed else 'FAIL','\nControls:',len(controls),'\nFailed:',sum(not x['Passed'] for x in controls),'\nArchive:',out,'\nError:',error);return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
