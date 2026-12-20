"""54B: read-only relationship diagnostics; no business join approval."""
import argparse, datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='FF4978005CF33D35A3EA418AFD8BC68E7E3347FBC01AC1F187DFCC399A9258A5'
DB='E0CA8C18CD1E2BFBC615C47905A468D9ED9DCA9F0B49F89E77566C9CDF9AFE2D'
RUN='20261215_203232_673522'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(tuple(x+y for x in ('.db','.sqlite','.sqlite3') for y in ('','-journal','-wal','-shm')))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def trace(c,v):
    reads=set()
    def auth(a,b,d,e,f):
        if a==sqlite3.SQLITE_READ:reads.add((b or '',d or '',f or ''))
        return sqlite3.SQLITE_OK
    c.set_authorizer(auth)
    try:c.execute('EXPLAIN SELECT * FROM '+q(v)).fetchall()
    finally:c.set_authorizer(None)
    return reads

def profile(c,child,cc,parent,pc):
    # Parent on left of equality to respect its SQLite affinity/collation.
    ck=', '.join(q(x) for x in cc);pk=', '.join(q(x) for x in pc)
    cn=' AND '.join(q(x)+' IS NOT NULL' for x in cc);pn=' AND '.join(q(x)+' IS NOT NULL' for x in pc)
    eq=' AND '.join('p.'+q(y)+' = k.'+q(x) for x,y in zip(cc,pc))
    total=c.execute('SELECT count(*) FROM '+q(child)).fetchone()[0]
    sql=f'''WITH k AS (SELECT {ck}, count(*) AS __n FROM {q(child)} WHERE {cn} GROUP BY {ck}),
    m AS (SELECT k.*, (SELECT count(*) FROM {q(parent)} p WHERE {eq}) AS __matches FROM k)
    SELECT count(*),coalesce(sum(__n),0),coalesce(sum(CASE WHEN __matches=0 THEN __n ELSE 0 END),0),
    coalesce(sum(CASE WHEN __matches>1 THEN __n ELSE 0 END),0),coalesce(sum(__n*__matches),0),
    coalesce(max(__n),0),coalesce(max(__matches),0),coalesce(sum(CASE WHEN __matches>0 THEN 1 ELSE 0 END),0) FROM m'''
    distinct,eligible,orph,multi,joined,maxchild,maxparent,matchedkeys=c.execute(sql).fetchone()
    pt=c.execute('SELECT count(*) FROM '+q(parent)).fetchone()[0]
    pe=c.execute(f'SELECT count(*) FROM {q(parent)} WHERE {pn}').fetchone()[0]
    pd=c.execute(f'SELECT count(*) FROM (SELECT {pk} FROM {q(parent)} WHERE {pn} GROUP BY {pk})').fetchone()[0]
    matched=eligible-orph
    return dict(Child=child,Child_Columns=cc,Parent=parent,Parent_Columns=pc,Child_Rows=total,Null_Key_Rows=total-eligible,Eligible_Rows=eligible,Matched_Rows=matched,Orphan_Rows=orph,Child_Distinct_Keys=distinct,Matched_Child_Keys=matchedkeys,Parent_Rows=pt,Parent_Nonnull_Rows=pe,Parent_Distinct_Keys=pd,Parent_Duplicate_Excess=pe-pd,Max_Child_Rows_Per_Key=maxchild,Max_Parent_Matches=maxparent,Multi_Match_Child_Rows=multi,Inner_Join_Rows=joined,Left_Join_Rows=joined+orph+total-eligible,Extra_Join_Rows=joined-matched,Match_Rate=matched/eligible if eligible else None,Cardinality=('unobserved' if not matched else ('many' if maxchild>1 else 'one')+'-to-'+('many' if maxparent>1 else 'one')),Business_Approved=False)

def assess(c,base,check):
    reports={};schema=c.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall();check('Schema inventory',Counter(r[0] for r in schema)=={'table':85,'index':82,'view':242})
    tables=sorted(n for t,n,s in schema if t=='table' and not n.startswith('audit_'));views={n:s for t,n,s in schema if t=='view'}
    info={t:c.execute('PRAGMA table_info('+q(t)+')').fetchall() for t in tables};cols={t:[r[1] for r in a] for t,a in info.items()};pks={t:[r[1] for r in sorted(a,key=lambda r:r[5]) if r[5]] for t,a in info.items()}
    check('Source inventory',len(tables)==82 and sum(map(len,cols.values()))==922 and sum(c.execute('SELECT count(*) FROM '+q(t)).fetchone()[0] for t in tables)==2270230)
    catalog=load(base/'enterprise_view_catalog.json');check('Catalog SQL',len(catalog)==242 and {r['View']:r['SQL'] for r in catalog}==views)
    raw=[];groups=defaultdict(list)
    for t in tables:
        for r in c.execute('PRAGMA foreign_key_list('+q(t)+')'):
            raw.append(dict(Table=t,Constraint_ID=r[0],Sequence=r[1],Parent=r[2],Child_Column=r[3],Parent_Column=r[4],On_Update=r[5],On_Delete=r[6]));groups[t,r[0]].append(r)
    check('Declared FK inventory',raw==load(base/'declared_relationships.json'))
    declared=[];seen=set()
    for (t,i),rs in sorted(groups.items()):
        rs.sort(key=lambda r:r[1]);p=rs[0][2];cc=[r[3] for r in rs];pc=[r[4] or pks[p][j] for j,r in enumerate(rs)];seen.add((t,tuple(cc),p,tuple(pc)))
        r=profile(c,t,cc,p,pc);r.update(Constraint_ID=i,Kind='Declared');declared.append(r);check(f'Declared relationship {t}/{i}',r['Orphan_Rows']==0 and r['Multi_Match_Child_Rows']==0)
    candidates=[]
    # Exact case-insensitive column-name to single-column PK candidates only.
    for p,pk in sorted(pks.items()):
        if len(pk)!=1:continue
        for t in tables:
            if t==p:continue
            for col in cols[t]:
                if col.casefold()!=pk[0].casefold() or (t,(col,),p,tuple(pk)) in seen:continue
                r=profile(c,t,[col],p,pk);r['Kind']='Name-matched candidate';candidates.append(r);check(f'Candidate profiled {t}.{col}->{p}',r['Eligible_Rows']==r['Matched_Rows']+r['Orphan_Rows'] and r['Left_Join_Rows']==r['Child_Rows']+r['Extra_Join_Rows'])
    reports['declared_relationship_profiles.json']=declared;reports['candidate_relationship_profiles.json']=candidates
    reads=set();edges=set();bytable=defaultdict(set);bycol=set();coverage=[]
    for v in sorted(views):
        ts=set()
        for t,col,ctx in trace(c,v):
            reads.add((v,t,col,ctx))
            if t in views and t!=v:edges.add((v,t))
            if t in cols:
                ts.add(t);bytable[t].add(v.split('_')[1]);
                if col in cols[t]:bycol.add((t,col))
        coverage.append((v,tuple(sorted(ts))))
    old=load(base/'observed_reads.json');check('Observed reads exact set',reads=={(r['Root_View'],r['Object'],r['Column'],r['Context']) for r in old});check('Coverage',len(bytable)==82 and len(bycol)==805)
    check('View source coverage',coverage==[(r['View'],tuple(r['Source_Tables'])) for r in load(base/'view_coverage.json')]);check('Dependency edges',edges=={(r['Root_View'],r['Referenced_View']) for r in load(base/'view_dependencies.json')})
    shared=[dict(Table=t,Departments=sorted(ds)) for t,ds in sorted(bytable.items()) if len(ds)>1];check('Shared source inventory',shared==load(base/'shared_tables.json'))
    deps=sorted({v.split('_')[1] for v in views});matrix=[]
    for a in deps:
        for b in deps:
            matrix.append(dict(From=a,To=b,Shared_Source_Tables=sum(a in ds and b in ds for ds in bytable.values()),Observed_View_Edges=sum(x.split('_')[1]==a and y.split('_')[1]==b for x,y in edges)))
    reports['department_dependency_matrix.json']=matrix;reports['shared_tables.json']=shared;reports['view_dependencies.json']=[dict(Root_View=a,Referenced_View=b) for a,b in sorted(edges)]
    # Fact-to-fact risk via common parent: exact single-key group counts, no raw fanout materialization.
    bridges=defaultdict(list)
    for r in declared+candidates:
        if len(r['Parent_Columns'])==1:bridges[r['Parent'],r['Parent_Columns'][0]].append(r)
    risks=[]
    for (p,k),rs in sorted(bridges.items()):
        for a,b in combinations(rs,2):
            if a['Child']==b['Child']:continue
            da=bytable[a['Child']];db=bytable[b['Child']]
            if not any(x!=y for x in da for y in db):continue
            ac=q(a['Child_Columns'][0]);bc=q(b['Child_Columns'][0]);key=q(k)
            sql=f'''WITH a AS (SELECT {ac} k,count(*) n FROM {q(a['Child'])} WHERE {ac} IS NOT NULL GROUP BY {ac}), b AS (SELECT {bc} k,count(*) n FROM {q(b['Child'])} WHERE {bc} IS NOT NULL GROUP BY {bc}) SELECT count(*),coalesce(sum(a.n*b.n),0),coalesce(sum(a.n),0),coalesce(sum(b.n),0),coalesce(sum(CASE WHEN a.n>1 AND b.n>1 THEN 1 ELSE 0 END),0) FROM {q(p)} p JOIN a ON p.{key}=a.k JOIN b ON p.{key}=b.k'''
            common,j,ar,br,mm=c.execute(sql).fetchone();risks.append(dict(Parent=p,Parent_Key=k,Left=a['Child'],Left_Key=a['Child_Columns'][0],Right=b['Child'],Right_Key=b['Child_Columns'][0],Left_Departments=sorted(da),Right_Departments=sorted(db),Common_Parent_Rows=common,Joined_Rows=j,Left_Group_Rows_Summed=ar,Right_Group_Rows_Summed=br,Many_To_Many_Parent_Rows=mm,Potential_Fanout=j>ar or j>br,Business_Approved=False))
    reports['shared_parent_join_risks.json']=risks
    reports['relationship_exceptions.json']=[r for r in declared+candidates if r['Null_Key_Rows'] or r['Orphan_Rows'] or r['Multi_Match_Child_Rows'] or r['Parent_Duplicate_Excess']]
    reports['governance.json']=load(base/'enterprise_governance_register.json');check('Governance unapproved',all(r['Approved'] is False for r in reports['governance.json']))
    reports['methodology.json']={'Candidate_scope':'Exact case-insensitive name match to single-column primary key; declared composite keys assessed jointly. Role aliases and undocumented composite candidates not exhaustive.','Limitations':['Null keys excluded from eligible match rate; blank strings are not null.','Cardinality is observed, not business-approved; maximum child multiplicity includes unmatched keys.','Shared-parent risk is a hypothetical join via parent, not a proposed production join. Department membership is observed source usage, not ownership.','SQLite affinity and collation apply; grouped keys may differ from business normalization.','Observed dependencies are compiled references, not semantic lineage. No view-level join or KPI certification.']}
    return reports

def selftest():
    with closing(sqlite3.connect(':memory:')) as c:
        c.executescript('CREATE TABLE p(id TEXT PRIMARY KEY); CREATE TABLE a(id TEXT); INSERT INTO p VALUES (\'1\'),(\'2\'); INSERT INTO a VALUES (\'1\'),(\'1\'),(\'3\'),(NULL);')
        r=profile(c,'a',['id'],'p',['id']);assert (r['Matched_Rows'],r['Orphan_Rows'],r['Null_Key_Rows'],r['Left_Join_Rows'])==(2,1,1,4)
        c.executescript('CREATE TABLE d(id TEXT); INSERT INTO d VALUES (\'1\'),(\'1\');');r=profile(c,'a',['id'],'d',['id']);assert (r['Multi_Match_Child_Rows'],r['Extra_Join_Rows'],r['Left_Join_Rows'])==(2,2,6)
        c.executescript('CREATE TABLE cp(x TEXT,y TEXT,PRIMARY KEY(x,y)); CREATE TABLE ca(x TEXT,y TEXT); INSERT INTO cp VALUES (\'a\',\'b\'); INSERT INTO ca VALUES (\'a\',\'b\'),(\'a\',\'c\'),(\'a\',NULL);');r=profile(c,'ca',['x','y'],'cp',['x','y']);assert (r['Matched_Rows'],r['Orphan_Rows'],r['Null_Key_Rows'])==(1,1,1)
    print('3 synthetic relationship tests passed')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    if args.self_test:selftest();return 0
    root=args.root.resolve();prod=root/'enterprise_business_health.db';base=root/'Backups'/'Enterprise_Analytical_Baseline_Runs'/RUN;out=root/'Backups'/'Enterprise_Relationship_Validation_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};before={};initial=None;error=None
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)};p=base/'summary.json';before[p]=sha(p);check('54A summary fingerprint',before[p]==PIN);s=load(p)
        check('54A acceptance',s['Script']=='54A' and s['Controls_Assessed']==s['Controls_Passed']==677 and s['Controls_Failed']==0 and s['Enterprise_Baseline_Passed'] is True and s['Ready_For_Cross_Departmental_Validation'] is True and s['Execution_Error'] is None and s['Production_SHA256']==DB and len(s['Report_SHA256'])==19)
        for n,h in s['Report_SHA256'].items():
            check('Safe evidence name '+n,Path(n).name==n and '/' not in n and '\\' not in n and n.endswith('.json'));p=base/n;before[p]=sha(p);check('Evidence fingerprint '+n,before[p]==h)
        ctl=load(base/'controls.json');check('54A controls',len(ctl)==len({r['ID'] for r in ctl})==677 and all(r['Status']=='PASS' for r in ctl));check('Production fingerprint',before.get(prod)==DB);check('Operational journals absent',clean(prod));selftest();check('Synthetic relationship tests',True)
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True,cached_statements=0)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);reports.update(assess(c,base,check))
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Operational journals absent at exit',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'shared_parent_join_risks.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='54B',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Relationship_Validation_Passed=passed,Ready_For_Grain_Assessment=passed,Declared_Relationships=len(reports.get('declared_relationship_profiles.json',[])),Candidate_Relationships=len(reports.get('candidate_relationship_profiles.json',[])),Shared_Parent_Join_Assessments=len(reports.get('shared_parent_join_risks.json',[])),Potential_Fanout_Assessments=sum(r['Potential_Fanout'] for r in reports.get('shared_parent_join_risks.json',[])),Relationship_Exception_Profiles=len(reports.get('relationship_exceptions.json',[])),Production_SHA256=before.get(prod),Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));print('Summary SHA256:',sha(out/'summary.json'))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
