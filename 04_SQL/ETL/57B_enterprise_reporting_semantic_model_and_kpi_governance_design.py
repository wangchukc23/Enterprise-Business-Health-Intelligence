"""57B: restricted reporting design, not operational certification or deployment."""
import argparse,csv,json,hashlib,sys
from pathlib import Path
from datetime import datetime,timezone

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvread(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f); return r.fieldnames,list(r)
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]); ap.add_argument('--readiness',type=Path); ap.add_argument('--closure',type=Path); ap.add_argument('--production-db',type=Path); ap.add_argument('--authorize-restricted-reporting-design',action='store_true'); a=ap.parse_args()
    if not a.authorize_restricted_reporting_design:ap.error('Explicit --authorize-restricted-reporting-design required; no files created.')
    root=a.root.resolve(); base=root/'04_SQL/Database/Backups'; ready=a.readiness or base/'Enterprise_Reporting_Readiness_Runs/20261217_013429_603689'; closure=a.closure or base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118'
    controls=[]; snapshots={}; outputs={}; error=None
    def check(n,v):
        controls.append({'Control':n,'Passed':bool(v)})
        if not v:raise ValueError(n)
    def verify(p,d):
        check('SHA256 '+str(p),p.is_file() and sha(p)==d.upper()); snapshots[p]=d.upper()
    try:
        m=read(ready/'manifest.json'); check('57A manifest inventory',set(m)=={'summary.json','handover.json','validation_controls.csv','table_readiness.csv'}); snapshots[ready/'manifest.json']=sha(ready/'manifest.json')
        for n,d in m.items():verify(ready/n,d)
        s=read(ready/'summary.json'); h=read(ready/'handover.json'); _,c=csvread(ready/'validation_controls.csv'); _,tr=csvread(ready/'table_readiness.csv')
        check('57A closure',s['Script']=='57A' and s['Restricted_Reporting_Readiness_Passed'] is True and s['Execution_Error'] is None and s['Controls_Assessed']==s['Controls_Passed']==len(c)==3374 and s['Controls_Failed']==0 and all(x['Passed']=='True' for x in c))
        check('57A restrictions',h=={'RestrictedReportingPreparationReady':True,'OperationalApproval':False,'PublicReleaseApproved':False,'NextStageRequiresSeparateApproval':True} and all(s[k] is False for k in ['Operational_Approval','Public_Release_Approved','Health_Scoring_Authorized']))
        cs=read(closure/'summary.json'); snapshots[closure/'summary.json']=sha(closure/'summary.json'); check('56L closure',cs['Technical_Closure_Passed'] is True and cs['Controls_Failed']==0)
        for n,d in cs['Report_SHA256'].items():
            p=(closure/n).resolve(); p.relative_to(closure.resolve()); verify(p,d)
        _,inv=csvread(closure/'bi_evidence_inventory.csv'); check('Historical inventory',len(inv)==709 and len({x['RelativePath'] for x in inv})==709)
        for x in inv:
            p=(base/x['RelativePath']).resolve(); p.relative_to(base.resolve()); verify(p,x['SHA256'])
        db=a.production_db
        if db is None:
            matches=[p for p in (root/'04_SQL/Database').glob('*.db') if sha(p)==cs['Production_SHA256'].upper()]; check('Unique production database',len(matches)==1); db=matches[0]
        verify(db,cs['Production_SHA256']); check('No database sidecars',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
        _,cat=csvread(closure/'bi_table_catalog.csv'); _,dictionary=csvread(closure/'bi_data_dictionary.csv'); check('Catalog and dictionary totals',len(cat)==67 and len(dictionary)==614 and sum(int(x['Rows']) for x in cat)==6122)
        check('57A table reconciliation',len(tr)==67 and all(x['Passed']=='True' for x in tr) and {tuple(x[k] for k in ['Table','Filename','Rows','Grain','Scope']) for x in tr}=={tuple(x[k] for k in ['Table','Filename','Rows','Grain','Scope']) for x in cat})
        tables=[]; keys=[]; relationships=[]; measures=[]; pages=[]; data={}; columns=[]
        for x in cat:
            n=x['Table']; header,r=csvread(closure/x['Filename']); data[n]=r; dd=[y for y in dictionary if y['Table']==n]; check(n+' schema',len(header)==int(x['Columns']) and set(header)=={y['Column'] for y in dd} and len(r)==int(x['Rows']))
            check(n+' restricted',x['PublicReleaseApproved']=='FALSE'); k=[y['Column'] for y in dd if y['GrainKey']=='TRUE']; vals=[tuple(y[j] for j in k) for y in r]; unique=bool(k) and len(set(vals))==len(vals) and all(all(v!='' for v in t) for t in vals)
            keys.append({'Table':n,'CandidateKey':' | '.join(k),'UniqueNonblank':unique,'Status':'Candidate only' if unique else 'Manual review required'})
            role='Dimension candidate' if n=='Departments' and unique else 'Aggregate fact candidate' if 'Department' in header and 'Measure' in header else 'Standalone analytical evidence'
            tables.append(dict(x,Role=role,DefaultAggregation='Do not summarize',RelationshipActivation='Not authorized'))
            columns.extend(dict(y,PowerBI_Default='Do not summarize') for y in dd)
            if 'Department' in header and n!='Departments':
                parent={y['Department'] for y in data.get('Departments',[])}; child={y['Department'] for y in r}; relationships.append({'From':'Departments[Department]','To':n+'[Department]','ParentUnique':len(parent)==len(data.get('Departments',[])),'UnmatchedValues':json.dumps(sorted(child-parent)),'CardinalityCandidate':'1:*' if len(parent)==len(data.get('Departments',[])) and not child-parent else 'Unverified','Active':False,'Review':'Business semantics and filter propagation require approval'})
        for n in ['Monthly','Quarterly']:
            for dep,measure,unit in sorted({(r['Department'],r['Measure'],r['Unit']) for r in data[n]}):
                esc=lambda v:v.replace('"','""'); name=f'{n}_{dep}_{measure}'; dax=f'{name} = CALCULATE(SELECTEDVALUE(\'{n}\'[Value]), KEEPFILTERS(\'{n}\'[Department] = "{esc(dep)}"), KEEPFILTERS(\'{n}\'[Measure] = "{esc(measure)}"), KEEPFILTERS(\'{n}\'[Unit] = "{esc(unit)}"), KEEPFILTERS(\'{n}\'[Complete] = TRUE()), KEEPFILTERS(\'{n}\'[Eligible] = TRUE()), KEEPFILTERS(FILTER(\'{n}\', NOT ISBLANK(\'{n}\'[Value]))))'; dax=dax.replace('SELECTEDVALUE(',f'IF(HASONEVALUE(\'{n}\'[Period]) && COUNTROWS(\'{n}\') = 1, SELECTEDVALUE(',1).replace('[Value]), KEEPFILTERS','[Value]), BLANK()), KEEPFILTERS',1)
                measures.append({'Name':name,'Table':n,'Department':dep,'Measure':measure,'Unit':unit,'DAX_Draft':dax,'Status':'Retrospective draft; not certified or engine tested','RequiredTypes':'Value numeric; Complete and Eligible Boolean; Period text','Aggregation':'Single eligible row only; blank otherwise'})
        for d in data['Departments']:
            pages.append({'Page':d['DepartmentName'],'Filter':d['Department'],'Sources':'Monthly; Quarterly; Departments','Visuals':'Eligible single-period trends; scope and limitations','Approval':'Restricted design only'})
        pages.append({'Page':'Executive overview','Filter':'None','Sources':'Overview; Departments; Governance; Operational_gates','Visuals':'Evidence coverage and restrictions; no health score','Approval':'Restricted design only'})
        check('Design coverage',len(tables)==67 and len(columns)==614 and len(keys)==67 and len(pages)==9 and bool(measures)); check('No active relationships',all(not x['Active'] for x in relationships))
        outputs={'table_design.csv':tables,'column_design.csv':columns,'candidate_keys.csv':keys,'candidate_relationships.csv':relationships,'draft_measure_registry.csv':measures,'dashboard_specifications.csv':pages,'excel_specifications.csv':[{'Table':x['Table'],'Source':x['Filename'],'Layout':'Preserve grain and scope; no automatic totals','Scope':x['Scope']} for x in cat]}
        for p,d in snapshots.items():check('Unchanged '+str(p),sha(p)==d)
    except Exception as e:error=f'{type(e).__name__}: {e}'
    passed=error is None and bool(controls) and all(x['Passed'] for x in controls)
    out=base/'Enterprise_Reporting_Semantic_Design_Runs'/datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True,exist_ok=False)
    def dump(n,o):(out/n).write_text(json.dumps(o,indent=2),encoding='utf-8')
    for n,rr in dict(outputs if passed else {},**{'validation_controls.csv':controls}).items():
        if rr:
            with (out/n).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
    dump('summary.json',{'Script':'57B','Design_Generated':passed,'Controls_Assessed':len(controls),'Controls_Passed':sum(x['Passed'] for x in controls),'Controls_Failed':sum(not x['Passed'] for x in controls),'Execution_Error':error,'OperationalApproval':False,'PublicReleaseApproved':False,'HealthScoringAuthorized':False,'DAXEngineValidated':False,'ManualReviewRequired':True})
    dump('handover.json',{'RestrictedDraftReviewReady':passed,'NextStageRequiresSeparateApproval':True,'OperationalApproval':False,'PublicReleaseApproved':False})
    dump('manifest.json',{p.name:sha(p) for p in out.iterdir() if p.is_file()}); print('57B:', 'PASS' if passed else 'FAIL','\nControls:',len(controls),'\nArchive:',out,'\nError:',error); return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
