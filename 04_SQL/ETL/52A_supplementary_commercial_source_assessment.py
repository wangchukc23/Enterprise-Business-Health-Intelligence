"""52A: read-only commercial source profiling; no business certification."""
import argparse, datetime, hashlib, json, sqlite3, sys, re
from pathlib import Path
from collections import Counter
from decimal import Decimal, InvalidOperation
from contextlib import closing
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='E5C116FF523DE1D3FACF76E4BAD83C2B3B3D9FED7B3E96FF0A9FE394229F1EFC'
DB='41E4A2A4469170EB7C2D1ED434393BCC8B61A60143097C3D2F401766DD30C190'
TARGET={'PriceList':(14,11),'PriceListLine':(2346,7),'PriceOverrideApproval':(412,13),'CreditMemoLine':(637,14),'PromotionProgram':(9,13)}
CUTOFF='2026-12-13'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def q(s):return '"'+s.replace('"','""')+'"'
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and p.name.lower().endswith(('.db','.sqlite','.db-journal','.db-wal','.db-shm','.sqlite-journal','.sqlite-wal','.sqlite-shm'))}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve()
    out=root/'Backups'/'Supplementary_Commercial_Source_Assessment_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    reports={};controls=[];before={};initial=None;error=None;prod=root/'enterprise_business_health.db'
    def check(n,ok):
        controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
        if not ok:raise RuntimeError(n)
    try:
        initial=inventory(root);before={p:sha(p) for p in sorted(initial)}
        folder=root/'Backups'/'Supplementary_Financial_Technical_Closure_Runs'/'20261214_052332_258278';p=folder/'summary.json';before[p]=sha(p);check('51G pinned summary',before[p]==PIN);s=load(p)
        check('51G approval',s['Script']=='51G' and s['Technical_Closure_Passed'] and s['Ready_For_Commercial_Source_Assessment'] and s['Controls_Assessed']==s['Controls_Passed']==301 and s['Controls_Failed']==0 and s['Execution_Error'] is None and len(s['Report_SHA256'])==10)
        for n,h in s['Report_SHA256'].items():
            check('Safe report name '+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report hash '+n,before[p]==h)
        b=load(folder/'production_baseline.json');check('Baseline',b['Production_SHA256']==DB and b['Views']==188 and b['Business_Records']==2270230 and b['Business_Columns']==922 and set(b['Remaining_Tables'])==set(TARGET)|{'RoughCutCapacityPlan'})
        check('Production fingerprint',before[prod]==DB);check('Production journal absence',clean(prod))
        reports['governance.json']=load(folder/'governance.json');reports['promotion_status.json']=load(folder/'promotion_status.json')
        with closing(sqlite3.connect(prod.as_uri()+'?mode=ro',uri=True)) as c:
            c.execute('PRAGMA query_only=ON');c.execute('BEGIN');check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None)
            schema=c.execute('SELECT type,name FROM sqlite_master').fetchall();check('Schema counts',Counter(t for t,n in schema)=={'table':85,'index':82,'view':188});tables={n for t,n in schema if t=='table' and not n.startswith('audit_')};cols={t:c.execute('PRAGMA table_info('+q(t)+')').fetchall() for t in tables};counts={t:c.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0] for t in tables};check('Business baseline',len(tables)==82 and sum(counts.values())==2270230 and sum(map(len,cols.values()))==922)
            tp=[];cp=[];np=[];dp=[];rp=[];gr=[];domains=[];support=set();candidates=[]
            for t,(rows,ncols) in TARGET.items():
                check('Source dimensions '+t,(counts[t],len(cols[t]))==(rows,ncols));pk=[r[1] for r in sorted(cols[t],key=lambda r:r[5]) if r[5]];check('Primary key declared '+t,bool(pk));keys=','.join(map(q,pk));null=' OR '.join(q(k)+' IS NULL' for k in pk);dups=c.execute(f'SELECT COUNT(*) FROM (SELECT {keys} FROM {q(t)} GROUP BY {keys} HAVING COUNT(*)>1)').fetchone()[0];nulls=c.execute(f'SELECT COUNT(*) FROM {q(t)} WHERE {null}').fetchone()[0];check('Primary key integrity '+t,dups==nulls==0)
                tp.append(dict(Table=t,Rows=rows,Columns=ncols,Primary_Key=pk,Duplicate_Key_Groups=dups,Null_Key_Rows=nulls,Schema=[dict(Column=r[1],Type=r[2],NotNull=bool(r[3]),PrimaryKeyPosition=r[5]) for r in cols[t]]))
                for _,col,typ,nn,default,pos in cols[t]:
                    vals=[r[0] for r in c.execute(f'SELECT {q(col)} FROM {q(t)}')];non=[v for v in vals if v is not None];distinct=len(set(non));blank=sum(isinstance(v,str) and not v.strip() for v in non);cp.append(dict(Table=t,Column=col,Type=typ,Rows=rows,Nulls=rows-len(non),Blank=blank,Distinct_NonNull=distinct,Storage_Types=dict(Counter(type(v).__name__ for v in non))))
                    if re.search(r'price|amount|quantity|discount|percent|rate|cost|tax|freight|total|pct',col,re.I) and not col.lower().endswith('id'):
                        nums=[];invalid=0
                        for v in non:
                            try:
                                d=Decimal(str(v));assert d.is_finite();nums.append(d)
                            except (InvalidOperation,AssertionError,ValueError):invalid+=1
                        np.append(dict(Table=t,Column=col,NonNull=len(non),Invalid=invalid,Negative=sum(d<0 for d in nums),Zero=sum(d==0 for d in nums),Maximum_Decimal_Places=max((max(0,-d.as_tuple().exponent) for d in nums),default=0),Minimum=str(min(nums)) if nums else None,Maximum=str(max(nums)) if nums else None,Sum=str(sum(nums,Decimal(0)))))
                    if re.search(r'date|timestamp',col,re.I):
                        dates=[];invalid=0
                        for v in non:
                            try:dates.append(datetime.date.fromisoformat(str(v)[:10]).isoformat())
                            except ValueError:invalid+=1
                        dp.append(dict(Table=t,Column=col,Nulls=rows-len(non),Invalid=invalid,Minimum=min(dates,default=None),Maximum=max(dates,default=None),After_Provisional_Cutoff=sum(d>CUTOFF for d in dates)))
                    if col.lower() in {'status','isactive','discounttype','promotiontype','pricetype','approvalstatus','currency','currencycode','customersegment','channel'}:
                        domains.append(dict(Table=t,Column=col,Counts=[dict(Value=str(v),Rows=n) for v,n in Counter(non).most_common()]))
                fks=c.execute('PRAGMA foreign_key_list('+q(t)+')').fetchall();groups={}
                for r in fks:groups.setdefault(r[0],[]).append(r)
                for fid,rs in groups.items():
                    target=rs[0][2];support.add(target);pairs=[(r[3],r[4]) for r in rs];nonnull=' AND '.join('a.'+q(a)+' IS NOT NULL' for a,z in pairs);join=' AND '.join('a.'+q(a)+'=b.'+q(z) for a,z in pairs);eligible=c.execute(f'SELECT COUNT(*) FROM {q(t)} a WHERE {nonnull}').fetchone()[0];matched=c.execute(f'SELECT COUNT(*) FROM {q(t)} a WHERE {nonnull} AND EXISTS(SELECT 1 FROM {q(target)} b WHERE {join})').fetchone()[0];rp.append(dict(Table=t,Target=target,Pairs=pairs,Declared=True,Eligible=eligible,Matched=matched,Unmatched=eligible-matched));check('Declared relationship '+t+'/'+str(fid),eligible==matched)
                for r in cols[t]:
                    col=r[1]
                    if not col.lower().endswith('id') or col in pk:continue
                    for target in sorted(tables-{t}):
                        if any(z[1].lower()==col.lower() and z[5]==1 for z in cols[target]) and sum(bool(z[5]) for z in cols[target])==1:
                            z=next(z[1] for z in cols[target] if z[1].lower()==col.lower());eligible=c.execute(f'SELECT COUNT(*) FROM {q(t)} WHERE {q(col)} IS NOT NULL').fetchone()[0];matched=c.execute(f'SELECT COUNT(*) FROM {q(t)} a WHERE a.{q(col)} IS NOT NULL AND EXISTS(SELECT 1 FROM {q(target)} b WHERE a.{q(col)}=b.{q(z)})').fetchone()[0];candidates.append(dict(Table=t,Column=col,Target=target,TargetColumn=z,Eligible=eligible,Matched=matched,Unmatched=eligible-matched));support.add(target)
                grain=[r[1] for r in cols[t] if r[1] not in pk and re.search(r'id$|date|minimumquantity|linenumber',r[1],re.I) and not re.search(r'employee|approved|created|recorded',r[1],re.I)]
                if grain:
                    k=','.join(map(q,grain));g=c.execute(f'SELECT COUNT(*),COALESCE(SUM(n>1),0),COALESCE(MAX(n),0) FROM (SELECT COUNT(*) n FROM {q(t)} GROUP BY {k})').fetchone();gr.append(dict(Table=t,Candidate_Grain=grain,Groups=g[0],Repeated_Groups=g[1],Maximum_Group_Size=g[2]))
            support.update(tables & {'SalesOrder','SalesOrderLine','SalesInvoice','SalesInvoiceLine','SalesReturn','SalesReturnLine','CreditMemo','Customer','Item','Employee','CustomerRefund','GLEntry'})
            reports.update({'table_profiles.json':tp,'column_profiles.json':cp,'numeric_profiles.json':np,'date_profiles.json':dp,'relationship_profiles.json':rp,'relationship_candidates.json':candidates,'grain_profiles.json':gr,'domain_profiles.json':domains,'supporting_schema.json':[dict(Table=t,Rows=counts[t],Columns=[dict(Name=r[1],Type=r[2],PK=r[5]) for r in cols[t]]) for t in sorted(support)]})
            check('Complete commercial profiles',len(tp)==5 and len(cp)==58 and sum(r['Rows'] for r in tp)==3418)
        reports['methodology.json']=dict(Cutoff=CUTOFF,Limitations=['Numeric and temporal candidates selected by column names; invalid values are diagnostics, not silently converted.','Date checks examine ISO date prefixes only.','Candidate grain and matching IDs do not prove business relationships.','No promotion attribution, price leakage, credit reconciliation or KPI certification at this stage.','Historical journals hashed only; no source rows exported.'])
    except Exception as e:error=f'{type(e).__name__}: {e}';print(error)
    finally:
        try:
            reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.exists() else None) for p,h in sorted(before.items())];check('File preservation',bool(before) and all(r['Before_SHA256']==r['After_SHA256'] for r in reports['preservation.json']));check('Database inventory unchanged',initial is not None and inventory(root)==initial);check('Production journal absence after assessment',clean(prod))
        except Exception as e:error=(error+'; ' if error else '')+str(e)
        reports['controls.json']=controls
        for n,r in reports.items():(out/n).write_text(json.dumps(r,indent=2),encoding='utf-8')
        passed=error is None and 'table_profiles.json' in reports and all(r['Status']=='PASS' for r in controls)
        summary=dict(Script='52A',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(r['Status']=='PASS' for r in controls),Controls_Failed=sum(r['Status']=='FAIL' for r in controls),Tables_Profiled=len(reports.get('table_profiles.json',[])),Columns_Profiled=len(reports.get('column_profiles.json',[])),Source_Assessment_Passed=passed,Ready_For_Relationship_Review=passed,Business_KPIs_Certified=0,Public_Release_Approved=False,Database_Write_Operations_Performed=0,Execution_Error=error,Archive=str(out),Report_SHA256={n:sha(out/n) for n in reports});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
