"""Prepare a restricted Power BI model implementation package; never deploy a model."""
import argparse,csv,json,hashlib,shutil
from pathlib import Path
from datetime import datetime
from collections import Counter

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return r.fieldnames,list(r)
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def dump(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def run(root,source=None,archive_only=False):
    base=root/'04_SQL/Database/Backups';source=source or base/'Enterprise_PowerBI_Source_Preparation_Runs/20261216_212428_280081'
    out=base/'Enterprise_PowerBI_Semantic_Implementation_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    checks=[];error=None
    def req(n,v):
        checks.append(dict(Control=n,Passed=bool(v)))
        if not v:raise ValueError(n)
    try:
        m=read(source/'manifest.json');snapshot={source/'manifest.json':sha(source/'manifest.json')}
        req('59A inventory',set(m)=={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}-{'manifest.json'})
        for n,h in m.items():
            p=(source/n).resolve();p.relative_to(source.resolve());req('59A hash '+n,sha(p)==h.upper());snapshot[p]=h.upper()
        s=read(source/'summary.json');h=read(source/'handover.json');_,controls=rows(source/'validation_controls.csv')
        req('59A successful local execution',s['Script']=='59A' and s['SourcePreparationPassed'] and not s['ArchiveOnlyTest'] and s['Controls_Assessed']==s['Controls_Passed']==len(controls)==50790 and s['Controls_Failed']==0 and all(x['Passed']=='True' for x in controls))
        req('59A governance',h['RestrictedSemanticDevelopmentReady'] is True and all(h[k] is False for k in ['PowerQueryEngineValidated','DAXEngineValidated','RelationshipActivationAuthorized','OperationalApproval','HealthScoringAuthorized','PublicReleaseApproved']))
        _,inv=rows(source/'source_inventory.csv');_,cols=rows(source/'column_metadata.csv');_,keys=rows(source/'candidate_keys.csv');_,rels=rows(source/'candidate_relationships.csv');_,measures=rows(source/'draft_measure_registry.csv');_,elig=rows(source/'measure_eligibility.csv')
        req('Registry counts',len(inv)==len(keys)==67 and len(cols)==614 and len(rels)==42 and len(measures)==len(elig)==34)
        data={};tables=[];columns=[];relationships=[];evidence=[]
        (out/'PowerQuery').mkdir();(out/'Sources').mkdir()
        for t in inv:
            n=t['Table'];p=source/'Sources'/t['Filename'];header,rr=rows(p);data[n]=rr
            req(n+' source hash',sha(p)==t['SHA256']);req(n+' shape',len(rr)==int(t['Rows']) and len(header)==int(t['Columns']))
            cc=[x for x in cols if x['Table']==n];req(n+' columns',len(cc)==len(header) and set(header)=={x['Column'] for x in cc})
            key=next(x for x in keys if x['Table']==n)['CandidateKey'];fields=[x.strip() for x in key.split('|')];vv=[tuple(r[f] for f in fields) for r in rr];req(n+' key',len(vv)==len(set(vv)) and all(all(v!='' for v in z) for z in vv))
            role='Dimension' if n=='Departments' else 'Periodic analytical fact' if n in ('Monthly','Quarterly') else 'Supporting analytical or governance table'
            tables.append(dict(Table=n,Role=role,Rows=len(rr),Columns=len(header),CandidateKey=key,Description=t['Scope'],StorageMode='Import',ProposedHidden=role.startswith('Supporting'),EngineValidated=False))
            for c in cc:columns.append(dict(**c,ProposedSummarization='None',EngineValidated=False))
            for folder,filename in [('Sources',t['Filename']),('PowerQuery',n+'.m')]:
                src=source/folder/filename;dest=out/folder/filename;shutil.copyfile(src,dest);req(n+' copied '+folder,sha(src)==sha(dest))
            evidence.append(dict(Table=n,ExpectedRows=len(rr),ActualRows='',ExpectedColumns=len(header),ActualColumns='',TypeReview='',NullReview='',Status='Pending Desktop verification'))
        req('Total rows',sum(len(x) for x in data.values())==6122)
        edges=set()
        for r in rels:
            a,ak=r['From'].rstrip(']').split('[');b,bk=r['To'].rstrip(']').split('[');pv=[x[ak] for x in data[a]];cv=[x[bk] for x in data[b]];missing=sorted(set(cv)-set(pv));req(r['To']+' key match',len(pv)==len(set(pv)) and missing==json.loads(r['UnmatchedValues']) and r['Active']=='False');req(r['To']+' unique edge',(a,b) not in edges);edges.add((a,b))
            relationships.append(dict(**r,ProposedFilterDirection='Single parent to child' if not missing else 'None',ProposedConfiguration='Inactive candidate; do not create yet' if not missing else 'Blocked',EngineValidated=False))
        req('Candidate graph star',all(a=='Departments' and b!='Departments' for a,b in edges) and len({b for a,b in edges})==42)
        req('Relationship counts',sum(r['CardinalityCandidate']=='1:*' for r in rels)==41 and sum(r['CardinalityCandidate']=='Unverified' for r in rels)==1)
        req('Eligibility totals',sum(int(x['EligibleRows']) for x in elig)==724 and sum(int(x['ExcludedRows']) for x in elig)==92)
        for n,r in [('table_configuration.csv',tables),('column_configuration.csv',columns),('relationship_configuration.csv',relationships),('desktop_import_validation_template.csv',evidence)]:write(out/n,r)
        for n in ['draft_measure_registry.csv','measure_eligibility.csv','candidate_keys.csv','source_inventory.csv']:shutil.copyfile(source/n,out/n)
        # A single staging query returns a record of typed tables; references expose individual model tables.
        def mq(s):return '"'+s.replace('"','""')+'"'
        lines=[]
        for t in inv:
            n=t['Table'];code=(out/'PowerQuery'/(n+'.m')).read_text(encoding='utf-8').strip();lines.append('    #'+mq(n)+' = ('+code+')')
        (out/'Consolidated_Staging.m').write_text('let\n'+',\n'.join(lines)+'\nin\n    ['+', '.join('#'+mq(t['Table'])+' = #'+mq(t['Table']) for t in inv)+']\n',encoding='utf-8')
        (out/'ReferenceQueries').mkdir()
        for t in inv:
            n=t['Table'];(out/'ReferenceQueries'/(n+'.m')).write_text('= Record.Field(EnterpriseStaging, '+mq(n)+')\n',encoding='utf-8')
        (out/'README.md').write_text('''# Restricted semantic model implementation\n\n1. Open a new Power BI Desktop report. In Options > Current File > Data Load, disable automatic relationship detection and automatic date/time.\n2. In Transform Data create a Text parameter pSourceFolder pointing to this run's Sources folder, without a trailing slash.\n3. Create a blank query named EnterpriseStaging. Paste Consolidated_Staging.m into Advanced Editor. Disable load for this staging query.\n4. Create 67 blank queries, named exactly as table_configuration.csv. Paste each matching ReferenceQueries file into its formula bar (including =). Alternatively use the individual PowerQuery files in Advanced Editor, not both approaches.\n5. Check row counts, column types, nulls and errors for each query; complete desktop_import_validation_template.csv in a separate working copy. Close & Apply only after review.\n6. In Model view verify no automatically created relationships. Set default summarization to None for numeric columns; use explicit measures later. Apply descriptions and proposed visibility only after reviewing reporting needs.\n7. Do not create or activate candidate relationships yet. The 41 matched candidates have proposed single-direction filtering; the enterprise-level unmatched candidate is blocked.\n8. Save a local PBIX or PBIP in a separate development folder. Do not publish. Return the completed evidence template and screenshots of the model and query errors review.\n\nThe consolidated M and reference expressions are generated source code, not engine-tested. No PBIX, DAX measures or live relationships are created by Python. The package verifies the 59A archive, not the production database or all earlier evidence anew.\n''',encoding='utf-8')
        for p,v in snapshot.items():req('Input unchanged '+p.name,sha(p)==v)
    except Exception as e:error=str(e);checks.append(dict(Control='Execution completed',Passed=False))
    write(out/'validation_controls.csv',checks);passed=sum(x['Passed'] for x in checks);ok=error is None and passed==len(checks)
    summary=dict(Script='59B',ArchiveOnlyTest=archive_only,Controls_Assessed=len(checks),Controls_Passed=passed,Controls_Failed=len(checks)-passed,ImplementationPackagePassed=ok,DesktopImplementationReady=ok and not archive_only,PowerQueryEngineValidated=False,SemanticModelImplemented=False,DAXEngineValidated=False,RelationshipActivationAuthorized=False,OperationalApproval=False,HealthScoringAuthorized=False,PublicReleaseApproved=False,Error=error)
    dump(out/'summary.json',summary);dump(out/'handover.json',{k:v for k,v in summary.items() if k not in ['Script','Controls_Assessed','Controls_Passed','Controls_Failed','Error']});dump(out/'manifest.json',{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    print('59B:',('ARCHIVE TEST PASS' if archive_only else 'PASS') if ok else 'FAIL','\nControls:',len(checks),'\nFailed:',len(checks)-passed,'\nArchive:',out,'\nError:',error);return ok
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--source',type=Path);p.add_argument('--authorize-restricted-semantic-implementation',action='store_true');a=p.parse_args()
    if not a.authorize_restricted_semantic_implementation:p.error('Explicit --authorize-restricted-semantic-implementation required; no files created.')
    raise SystemExit(0 if run(a.root,a.source) else 1)
