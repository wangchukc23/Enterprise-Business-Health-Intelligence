"""50B v1.0: read-only gap profiling and provisional prioritization."""
import argparse,csv,datetime,hashlib,json,pathlib,sqlite3,re,sys
from collections import Counter,defaultdict
from contextlib import closing
P=pathlib.Path
ROOT=P(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='30194FDCFC28F31A68E28F0209FD528229E24A68940C12C965C634D6C2C4F5DC'
DBPIN='FED032A4D6BF040637E0C0CDC765C18CA14D68CF4FC2D920C290E7397AC63427'
MODULES={
'Budget':('Budget control','Critical','Budget variance'), 'BudgetLine':('Budget control','Critical','Detailed budget variance'),
'CashReceipt':('Treasury','Critical','Recorded collections'), 'CashReceiptApplication':('Treasury','Critical','Payment allocation and receivables'),
'DebtAgreement':('Debt','Critical','Contractual debt exposure'), 'DebtScheduleLine':('Debt','Critical','Scheduled debt service'),
'FixedAsset':('Fixed assets','High','Asset carrying value'), 'FixedAssetEvent':('Fixed assets','High','Asset lifecycle movements'),
'CreditMemoLine':('Commercial controls','High','Line-level credit adjustments'), 'PriceList':('Commercial controls','High','Effective pricing'), 'PriceListLine':('Commercial controls','High','Product price variance'), 'PriceOverrideApproval':('Commercial controls','High','Override governance'), 'PromotionProgram':('Promotion','Medium','Promotion-linked sales'), 'RoughCutCapacityPlan':('Capacity','High','Planned capacity load')}

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def journals(p):return [P(str(p)+s) for s in ('-wal','-shm','-journal') if P(str(p)+s).exists()]
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and (p.suffix.lower()=='.db' or p.name.lower().endswith(('.db-wal','.db-shm','.db-journal')))}
def classify(c,fks):
    n=c['Column'].lower()
    if re.search(r'password|ssn|socialsecurity|bankaccount|routingnumber|email|phone|address|birth|taxid|nationalid|firstname|lastname|salary|medical|employeeid|contact|fullname',n):return 'Restricted review'
    if c['Primary_Key_Position'] or (c['Table'],c['Column']) in fks or n.endswith('id'):return 'Key or relationship candidate'
    if re.search(r'created|updated|modified|approvedby|reviewedby|description|comment|note|number$',n):return 'Administrative or descriptive review'
    if re.search(r'date|month|year|period|week|time',n):return 'Temporal or period candidate'
    if re.search(r'amount|cost|price|rate|quantity|hours|balance|value|percent|capacity|discount|debit|credit|total|margin|weight',n):return 'Measure candidate'
    return 'Business attribute review'
def profile(conn,t,c,kind):
    x=q(c); table=q(t)
    # Aggregate counts only; never export source values or free text.
    row=conn.execute(f"SELECT COUNT(*),COUNT({x}),SUM(CASE WHEN {x} IS NOT NULL AND trim(CAST({x} AS TEXT))='' THEN 1 ELSE 0 END),SUM(CASE WHEN typeof({x}) IN ('integer','real') THEN 1 ELSE 0 END),SUM(CASE WHEN typeof({x})='text' THEN 1 ELSE 0 END) FROM {table}").fetchone()
    result=dict(Rows=row[0],Non_Null=row[1],Null=row[0]-row[1],Blank=row[2] or 0,Numeric_Storage=row[3] or 0,Text_Storage=row[4] or 0)
    if kind=='Temporal or period candidate' and 'date' in c.lower():
        a=conn.execute(f"SELECT COUNT(date({x})),MIN(date({x})),MAX(date({x})) FROM {table} WHERE {x} IS NOT NULL").fetchone();result.update(SQLite_Parseable_Dates=a[0],Earliest_Parsed_Date=a[1],Latest_Parsed_Date=a[2])
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=P,default=ROOT);args=ap.parse_args();root=args.root.resolve()
    src=root/'Backups'/'Enterprise_Coverage_Assessment_Runs'/'20261213_181439_236980';db=root/'enterprise_business_health.db'
    out=root/'Backups'/'Enterprise_Gap_Classification_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    controls=[];reports={};error=None;before={};pres=[];files=set();tables=[];columns=[];road=[]
    def check(name,ok):
        controls.append(dict(Control_ID=f'50B-{len(controls)+1:04}',Control=name,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],name,flush=True)
        if not ok:raise RuntimeError(name)
    print('50B v1.0: starting read-only gap classification',flush=True)
    try:
        check('Pinned 50A summary',sha(src/'summary.json')==PIN);s=load(src/'summary.json');check('50A passed',s['Coverage_Assessment_Passed'] is True and s['Ready_For_Gap_Review'] is True and s['Controls_Failed']==0)
        check('18 registered reports',len(s['Report_SHA256'])==18)
        for n,h in s['Report_SHA256'].items():check('Evidence '+n,sha(src/n)==h)
        ts=load(src/'table_coverage.json');cs=load(src/'column_coverage.json');vs=load(src/'view_inventory.json');fk=load(src/'foreign_keys.json');g=load(src/'gap_candidates.json')
        gaps=[c for c in cs if c['Status']=='NO_OBSERVED_REFERENCE'];missing=[t for t in ts if t['Status']=='NO_OBSERVED_REFERENCE']
        check('Inventory counts',len(ts)==82 and len(cs)==922 and len(vs)==164 and len(gaps)==241 and len(g)==255 and len(missing)==14)
        check('Gap identity reconciliation',{t['Table'] for t in missing}==set(MODULES) and {(c['Table'],c['Column']) for c in gaps}=={(c['Table'],c['Column']) for c in g if c['Type']=='Column'} and {t['Table'] for t in missing}=={c['Table'] for c in g if c['Type']=='Table'})
        check('No unresolved views',load(src/'unresolved_views.json')==[])
        check('Production journal-free',not journals(db));files=inventory(root);protected=files|{src/n for n in s['Report_SHA256']}|{src/'summary.json'}
        before={p:sha(p) for p in sorted(protected)};check('Production fingerprint',before[db]==DBPIN)
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as con:
            con.execute('PRAGMA query_only=ON');con.execute('BEGIN');check('Integrity',con.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',not con.execute('PRAGMA foreign_key_check').fetchone())
            schema=con.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall(); names={n for typ,n,sql in schema if typ=='table' and not n.startswith('audit_')};check('Business table names',names=={t['Table'] for t in ts});check('View definitions',{n:sql for typ,n,sql in schema if typ=='view'}=={v['View']:v['SQL'] for v in vs})
            fks={(f['Table'],f['Column']) for f in fk};by=defaultdict(list)
            for c in cs:by[c['Table']].append(c)
            for t in ts:
                name=t['Table'];actual=con.execute('PRAGMA table_info('+q(name)+')').fetchall();check('Column schema '+name,{(r[1],r[2],r[5]) for r in actual}=={(c['Column'],c['Type'],c['Primary_Key_Position']) for c in by[name]})
                if name not in MODULES:continue
                m,p,k=MODULES[name];n=con.execute('SELECT COUNT(*) FROM '+q(name)).fetchone()[0];check('Source count '+name,n==t['Rows']);pk=[r[1] for r in sorted(actual,key=lambda r:r[5]) if r[5]];unique=False
                if pk:
                    keys=','.join(map(q,pk));nulls=' OR '.join(q(x)+' IS NULL' for x in pk);unique=not con.execute(f'SELECT 1 FROM {q(name)} WHERE {nulls} LIMIT 1').fetchone() and not con.execute(f'SELECT 1 FROM {q(name)} GROUP BY {keys} HAVING COUNT(*)>1 LIMIT 1').fetchone()
                tables.append(dict(Table=name,Rows=n,Columns=len(actual),Module=m,Priority=p,KPI_Candidate=k,Primary_Key=pk,Key_Unique_Nonnull=unique,Declared_Relationships=[f for f in fk if f['Table']==name or f['Target_Table']==name],Decision='Profiled; business grain and KPI feasibility pending'))
            for c in gaps:
                kind=classify(c,fks);t=c['Table'];columns.append(dict(Table=t,Column=c['Column'],Declared_Type=c['Type'],Classification=kind,Module=MODULES.get(t,('Existing layer',))[0],**profile(con,t,c['Column'],kind),Decision='Manual review required; not certified'))
            con.rollback()
        for m in dict.fromkeys(x[0] for x in MODULES.values()):
            group=[t for t in tables if t['Module']==m];road.append(dict(Module=m,Priority=group[0]['Priority'],Tables=[t['Table'] for t in group],Records=sum(t['Rows'] for t in group),Candidate_Metrics=[t['KPI_Candidate'] for t in group],Next='Validate grain, joins, dates, units, reconciliation and metric definitions before SQL development'))
        check('Complete profiling',len(tables)==14 and len(columns)==241)
        reports['governance.json']=load(src/'governance.json');reports['methodology.json']={'Classification':'Provisional name-based rules plus aggregate source profiling; not semantic certification','Limitations':['Numeric storage is not numeric validity; numeric text requires separate validation','SQLite date parsing is not date-domain certification','Declared relationships do not establish business grain','No sensitive source values exported; classifications are not a complete privacy assessment','No proof of KPI feasibility or public release authorization']}
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error,flush=True)
    finally:
        if before:
            try:
                for p,h in before.items():
                    after=sha(p) if p.exists() else None;pres.append(dict(File=str(p),Before_SHA256=h,After_SHA256=after,Unchanged=h==after))
                check('Protected files unchanged',all(r['Unchanged'] for r in pres));check('Database and sidecar inventory unchanged',inventory(root)==files);check('Production journal-free at exit',not journals(db))
            except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports.update({'controls.json':controls,'table_gap_profiles.json':tables,'column_gap_profiles.json':columns,'module_roadmap.json':road,'preservation.json':pres})
        for n,data in reports.items():(out/n).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
        for n,data in [('table_gap_profiles.csv',tables),('column_gap_profiles.csv',columns),('module_roadmap.csv',road)]:
            if data:
                with (out/n).open('w',encoding='utf-8-sig',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)));w.writeheader();w.writerows(data)
        passed=error is None and len(tables)==14 and len(columns)==241 and all(c['Status']=='PASS' for c in controls)
        summary=dict(Script='50B',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(c['Status']=='PASS' for c in controls),Controls_Failed=sum(c['Status']=='FAIL' for c in controls),Tables_Profiled=len(tables),Columns_Profiled=len(columns),Modules_Proposed=len(road),Gap_Assessment_Passed=passed,Ready_For_Manual_Gap_Review=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
