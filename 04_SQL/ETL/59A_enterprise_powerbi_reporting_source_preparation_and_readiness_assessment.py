"""Restricted Power BI import preparation; no model deployment or engine certification."""
import argparse,csv,json,hashlib,math,shutil,sys
from pathlib import Path
from datetime import datetime,date
from collections import Counter

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return r.fieldnames,list(r)
def write(p,rs):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def run(root,db=None,archive_only=False):
    base=root/'04_SQL/Database/Backups';out=base/'Enterprise_PowerBI_Source_Preparation_Runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    checks=[];snap={};error=None
    def req(n,v):
        checks.append(dict(Control=n,Passed=bool(v)))
        if not v:raise ValueError(n)
    def verify(p,h):
        req('Hash '+str(p),p.is_file() and sha(p)==h.upper());snap[p]=h.upper()
    def archive(folder,id,script,count,flag,control='validation_controls.csv'):
        p=base/folder/id;m=read(p/'manifest.json');snap[p/'manifest.json']=sha(p/'manifest.json')
        req(script+' inventory',set(m)=={x.name for x in p.iterdir() if x.is_file()}-{'manifest.json'})
        for n,h in m.items():
            q=(p/n).resolve();q.relative_to(p.resolve());verify(q,h)
        s=read(p/'summary.json');_,r=rows(p/control);h=read(p/'handover.json')
        req(script+' closure',s['Script']==script and s[flag] is True and s['Controls_Assessed']==count==len(r) and s['Controls_Failed']==0 and all(x['Passed']=='True' for x in r))
        req(script+' governance',h['OperationalApproval'] is False and h['PublicReleaseApproved'] is False)
        return p
    try:
        a=archive('Enterprise_Reporting_Readiness_Runs','20261217_013429_603689','57A',3374,'Restricted_Reporting_Readiness_Passed')
        b=archive('Enterprise_Reporting_Semantic_Design_Runs','20261217_014511_382335','57B',1747,'Design_Generated')
        c=archive('Enterprise_Reporting_Semantic_Validation_Runs','20261217_015059_932700','57C',2064,'RestrictedStaticValidationPassed')
        d=archive('Enterprise_Excel_Validation_Closure_Runs','20261216_211756_264164','58D',19006,'TechnicalClosurePassed','excel_independent_validation_controls.csv')
        h=read(d/'handover.json');req('58D restricted readiness',h['RestrictedPowerBIDevelopmentReady'] is True and h==read(d/'powerbi_readiness_assessment.json') and read(d/'summary.json')['ArchiveOnlyTest'] is False and h['HealthScoringAuthorized'] is False)
        p=base/'Enterprise_Advanced_Analytics_Formal_Closure_Runs/20261216_200620_331118';s=read(p/'summary.json');snap[p/'summary.json']=sha(p/'summary.json');req('56L closure',s['Technical_Closure_Passed'] is True and s['Controls_Failed']==0 and s['Public_Release_Approved'] is False)
        for n,v in s['Report_SHA256'].items():
            q=(p/n).resolve();q.relative_to(p.resolve());verify(q,v)
        _,inv=rows(p/'bi_evidence_inventory.csv');req('Historical inventory',len(inv)==len({x['RelativePath'] for x in inv})==709)
        if not archive_only:
            for x in inv:
                q=(base/x['RelativePath']).resolve();q.relative_to(base.resolve());verify(q,x['SHA256'])
            if db is None:
                matches=[q for q in (root/'04_SQL/Database').glob('*.db') if sha(q)==s['Production_SHA256'].upper()];req('Unique production database',len(matches)==1);db=matches[0]
            verify(db,s['Production_SHA256']);req('Database sidecars absent',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
        _,cat=rows(p/'bi_table_catalog.csv');_,dd=rows(p/'bi_data_dictionary.csv');_,keys=rows(b/'candidate_keys.csv');_,rels=rows(b/'candidate_relationships.csv');_,measures=rows(b/'draft_measure_registry.csv');_,mv=rows(c/'measure_validation.csv')
        req('Inventory counts',len(cat)==len(keys)==67 and len(dd)==614 and len(rels)==42 and len(measures)==len(mv)==34)
        types={'text':'type text','whole number':'Int64.Type','decimal number':'type number','logical':'type logical','date':'type date'}
        data={};inventory=[];queries=[];source=out/'Sources';source.mkdir();mfolder=out/'PowerQuery';mfolder.mkdir()
        def mq(v):return '"'+str(v).replace('"','""')+'"'
        for t in cat:
            n=t['Table'];q=p/t['Filename'];req(n+' authenticated',q.resolve() in snap);header,rr=rows(q);cols=[x for x in dd if x['Table']==n];dt={x['Column']:x['Type'] for x in cols}
            req(n+' schema',len(header)==int(t['Columns'])==len(cols) and set(header)==set(dt) and len(rr)==int(t['Rows']))
            for i,r in enumerate(rr):
                for k,v in r.items():
                    typ=dt[k];ok=typ in types and v is not None
                    try:
                        if v!='':
                            if typ=='whole number':int(v)
                            elif typ=='decimal number':ok=ok and math.isfinite(float(v))
                            elif typ=='logical':ok=ok and v in ('TRUE','FALSE')
                            elif typ=='date':date.fromisoformat(v)
                    except (ValueError,TypeError):ok=False
                    req(f'{n} row {i+1} {k} type',ok)
            data[n]=rr;dest=source/q.name;shutil.copyfile(q,dest);req(n+' exact copy',sha(dest)==sha(q))
            # Preserve CSV literal text, including documented apostrophe escapes. Explicitly map empty fields to null.
            pairs=', '.join('{'+mq(k)+', '+types[dt[k]]+'}' for k in header)
            code='let\n    Source = Csv.Document(File.Contents(pSourceFolder & "\\'+q.name+'"), [Delimiter=",", Columns='+str(len(header))+', Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),\n    Typed = Table.TransformColumnTypes(EmptyToNull, {'+pairs+'}, "en-US")\nin\n    Typed\n'
            (mfolder/(n+'.m')).write_text(code,encoding='utf-8');inventory.append(dict(Table=n,Filename=q.name,Rows=len(rr),Columns=len(header),SHA256=sha(dest),Grain=t['Grain'],Scope=t['Scope']))
        req('Total reporting rows',sum(len(r) for r in data.values())==6122)
        for k in keys:
            n=k['Table'];fields=k['CandidateKey'].split('|');rr=data[n]
            # Stage 57 uses pipe-delimited composite keys; tolerate surrounding whitespace.
            fields=[x.strip() for x in fields];req(n+' key fields',all(x in rr[0] for x in fields));vals=[tuple(r[x] for x in fields) for r in rr];req(n+' key uniqueness',len(vals)==len(set(vals)) and all(all(v!='' for v in z) for z in vals))
        for r in rels:
            parent,pk=r['From'].rstrip(']').split('[');child,ck=r['To'].rstrip(']').split('[');pv=[x[pk] for x in data[parent]];unmatched=sorted(set(x[ck] for x in data[child])-set(pv));req(child+' relationship review',len(pv)==len(set(pv)) and unmatched==json.loads(r['UnmatchedValues']) and r['Active']=='False')
        elig=[]
        for m,v in zip(measures,mv):
            rr=[x for x in data[m['Table']] if all(x[k]==m[k] for k in ['Department','Measure','Unit'])];good=sum(x['Complete']=='TRUE' and x['Eligible']=='TRUE' and x['Value']!='' for x in rr);req(m['Name']+' eligibility',m['Name']==v['Name'] and len(rr)==int(v['SourceRows']) and good==int(v['EligibleRows']) and len(rr)-good==int(v['ExcludedRows']));elig.append(dict(Name=m['Name'],SourceRows=len(rr),EligibleRows=good,ExcludedRows=len(rr)-good,EngineTested=False))
        req('Eligibility totals',sum(x['EligibleRows'] for x in elig)==724 and sum(x['ExcludedRows'] for x in elig)==92)
        for name,rs in [('source_inventory.csv',inventory),('column_metadata.csv',dd),('candidate_keys.csv',keys),('candidate_relationships.csv',rels),('draft_measure_registry.csv',measures),('measure_eligibility.csv',elig)]:write(out/name,rs)
        (out/'README.md').write_text('''# Restricted Power BI import package\n\nCreate a blank Power BI Desktop report. Disable automatic relationship detection and automatic date/time. Create a text parameter named pSourceFolder pointing to this run's Sources directory (no trailing slash). For each .m file, create a blank query named exactly as the filename stem and paste the contents into Advanced Editor. Verify column types, row counts and nulls against the inventory before loading. Set numeric columns to Do not summarize by default where appropriate. CSV text escaping is preserved as supplied; review documented apostrophe prefixes before any decoding. Do not activate relationships or create certified KPIs. Draft DAX is provided for later engine testing only. No PBIX or live model has been created.\n''',encoding='utf-8')
        for q,v in snap.items():req('Unchanged '+str(q),sha(q)==v)
        if not archive_only:req('Database sidecars absent after',not any(Path(str(db)+x).exists() for x in ['-wal','-shm','-journal']))
    except Exception as e:error=str(e);checks.append(dict(Control='Execution completed',Passed=False))
    write(out/'validation_controls.csv',checks);passed=sum(x['Passed'] for x in checks);ok=error is None and passed==len(checks)
    summary=dict(Script='59A',ArchiveOnlyTest=archive_only,Controls_Assessed=len(checks),Controls_Passed=passed,Controls_Failed=len(checks)-passed,SourcePreparationPassed=ok,RestrictedSemanticDevelopmentReady=ok and not archive_only,PowerQueryEngineValidated=False,DAXEngineValidated=False,RelationshipActivationAuthorized=False,OperationalApproval=False,HealthScoringAuthorized=False,PublicReleaseApproved=False,Error=error)
    for n,obj in [('summary.json',summary),('handover.json',{k:summary[k] for k in ['RestrictedSemanticDevelopmentReady','PowerQueryEngineValidated','DAXEngineValidated','RelationshipActivationAuthorized','OperationalApproval','HealthScoringAuthorized','PublicReleaseApproved']})]: (out/n).write_text(json.dumps(obj,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps({q.relative_to(out).as_posix():sha(q) for q in out.rglob('*') if q.is_file()},indent=2),encoding='utf-8')
    print('59A:', 'PASS' if ok else 'FAIL','\nControls:',len(checks),'\nFailed:',len(checks)-passed,'\nArchive:',out,'\nError:',error);return ok
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);ap.add_argument('--production-db',type=Path);ap.add_argument('--authorize-restricted-powerbi-preparation',action='store_true');a=ap.parse_args()
    if not a.authorize_restricted_powerbi_preparation:ap.error('Explicit --authorize-restricted-powerbi-preparation required; no files created.')
    sys.exit(0 if run(a.root.resolve(),a.production_db) else 1)
