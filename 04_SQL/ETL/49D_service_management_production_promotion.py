"""Controlled SQLite view promotion. Default is rollback-only rehearsal."""
import argparse, sqlite3, hashlib, json, datetime, pathlib, re, sys
P=pathlib.Path
ROOT=P(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
RUN='20261213_164151_526718'
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def qi(s): return '"'+s.replace('"','""')+'"'
def connect(p,mode): return sqlite3.connect(p.resolve().as_uri()+'?mode='+mode,uri=True,timeout=30,isolation_level=None)
def schema(c): return c.execute('SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name').fetchall()
def fingerprint(c,name):
    cur=c.execute('SELECT * FROM '+qi(name)); h=hashlib.sha256(); n=0
    # Order-independent multiset comparison, preserving duplicates and value types.
    rows=[]
    for row in cur:
        rows.append(hashlib.sha256(repr(row).encode('utf-8')).digest()); n+=1
    for r in sorted(rows): h.update(r)
    return {'rows':n,'columns':[d[0] for d in cur.description],'sha256':h.hexdigest()}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=P,default=ROOT); ap.add_argument('--commit',action='store_true'); ap.add_argument('--approve-internal-promotion',action='store_true'); a=ap.parse_args()
    root=a.root; evidence=root/'Backups'/'Service_Management_SQL_Design_Review_Runs'/RUN
    out=root/'Backups'/'Service_Management_Production_Promotion_Runs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    controls=[]; result={'Script':'49D','Production_Database_Promoted':False,'Business_KPIs_Certified':0,'Execution_Error':None,'Mode':'commit' if a.commit else 'rehearsal'}; prod=dev=None
    def check(label,ok):
        controls.append({'Control':label,'Status':'PASS' if ok else 'FAIL'}); print(controls[-1]['Status'],label,flush=True)
        if not ok: raise RuntimeError(label)
    def save(name,obj): (out/name).write_text(json.dumps(obj,indent=2,default=str),encoding='utf-8')
    try:
        s=load(evidence/'1138_service_design_summary.json')
        check('Approved evidence run',s['Run_ID']==RUN and s['Script']=='49C3' and s['Controls_Passed']==s['Controls_Assessed']==644 and s['Controls_Failed']==0 and s['SQL_Design_Review_Passed'] is True and s['Technical_Prerequisites_For_49D'] is True and s['Ready_For_Independent_Evidence_Review'] is True and s['Production_Database_Promoted'] is False and s['Execution_Error'] is None)
        expected=EXPECTED_REPORTS
        check('Pinned report registry',s['Report_SHA256']==expected)
        for name,digest in expected.items(): check('Report '+name,sha(evidence/name)==digest)
        for r in load(evidence/'1131_service_design_evidence.json'): check('Historical '+r['File'],sha(P(r['File']))==r['SHA256'])
        preservation=load(evidence/'1135_service_design_preservation.json')
        for r in preservation:
            p=P(r.get('Database',r.get('File'))); check('Preservation '+str(p),r['Unchanged'] is True and r['Before_SHA256']==r['After_SHA256']==sha(p))
        review=load(evidence/'1132_service_design_review.json'); names=[r['View'] for r in review]
        check('Approved view allowlist',len(names)==len(set(names))==16 and all(r['Passed'] is True and re.fullmatch(r'vw_service_[a-z_]+',r['View']) for r in review))
        governance=load(evidence/'1134_service_design_governance.json'); check('Governance restrictions retained',all(r['Status'] is False for r in governance)); save('governance.json',governance)
        check('Explicit internal promotion approval',not a.commit or a.approve_internal_promotion)
        pp=root/'enterprise_business_health.db'; dp=root/'Development'/'enterprise_business_health_service_dev.db'
        for p in (pp,dp): check('No pending journal '+p.name,not any(P(str(p)+suffix).exists() for suffix in ('-wal','-journal','-shm')))
        prod=connect(pp,'rw'); dev=connect(dp,'ro'); prod.execute('PRAGMA foreign_keys=ON'); dev.execute('PRAGMA query_only=ON'); dev.execute('BEGIN'); prod.execute('BEGIN IMMEDIATE')
        for p in (pp,dp):
            r=next(r for r in preservation if r.get('Database')==str(p)); check('Locked database fingerprint '+p.name,sha(p)==r['After_SHA256'])
        for c,label in ((prod,'production'),(dev,'development')):
            check(label+' integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check(label+' foreign keys',not c.execute('PRAGMA foreign_key_check').fetchone())
        before=schema(prod); ds=schema(dev); defs={r[1]:r[3] for r in ds if r[0]=='view' and r[1] in names}; check('Exact service view inventory',set(defs)==set(names) and not set(names)&{r[1] for r in before})
        check('Source table schemas match',[r for r in before if r[0]=='table']==[r for r in ds if r[0]=='table'])
        backup=out/'enterprise_business_health_before_service.db'
        with connect(pp,'ro') as reader, sqlite3.connect(backup) as dest: reader.backup(dest); check('Backup integrity',dest.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check('Backup schema',schema(dest)==before)
        result['Backup_SHA256']=sha(backup)
        tables=[r[1] for r in before if r[0]=='table']; baseline={n:fingerprint(prod,n) for n in tables}; save('source_baseline.json',baseline)
        with connect(backup,'ro') as b:
            for n in tables: check('Backup content '+n,fingerprint(b,n)==baseline[n])
        # Only CREATE VIEW is authorized; no executescript (implicit commits).
        def auth(action,arg1,arg2,db,trigger):
            if action==sqlite3.SQLITE_CREATE_VIEW: return sqlite3.SQLITE_OK if arg1 in names else sqlite3.SQLITE_DENY
            if action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE): return sqlite3.SQLITE_OK if arg1 in ('sqlite_master','sqlite_schema') else sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_READ,sqlite3.SQLITE_SELECT,sqlite3.SQLITE_FUNCTION) else sqlite3.SQLITE_DENY
        prod.set_authorizer(auth)
        try:
            for n in names: prod.execute(defs[n]); check('Created '+n,True)
        finally: prod.set_authorizer(None)
        after=schema(prod); check('Only approved views added',[r for r in after if r[1] not in names]==before and {r[1]:r[3] for r in after if r[1] in names}==defs)
        comparisons=[]
        for n in names:
            x,y=fingerprint(prod,n),fingerprint(dev,n); comparisons.append({'View':n,'Production':x,'Development':y}); check('View reconciliation '+n,x==y)
        save('view_reconciliation.json',comparisons)
        for n in tables: check('Source unchanged '+n,fingerprint(prod,n)==baseline[n])
        check('Final integrity',prod.execute('PRAGMA integrity_check').fetchall()==[('ok',)]); check('Final foreign keys',not prod.execute('PRAGMA foreign_key_check').fetchone()); check('Transaction active',prod.in_transaction)
        save('controls.json',controls); save('approved_view_definitions.json',defs)
        if a.commit: prod.commit(); result['Production_Database_Promoted']=True
        else: prod.rollback(); check('Rehearsal rollback schema',schema(prod)==before)
    except Exception as e:
        if prod and prod.in_transaction: prod.rollback()
        result['Execution_Error']=str(e)
    finally:
        if prod: prod.close()
        if dev: dev.close()
        result.update(Controls_Assessed=len(controls),Controls_Passed=sum(c['Status']=='PASS' for c in controls),Controls_Failed=sum(c['Status']=='FAIL' for c in controls),Archive=str(out))
        save('controls.json',controls); result['Report_SHA256']={p.name:sha(p) for p in out.glob('*.json') if p.name!='summary.json'}; save('summary.json',result); print(json.dumps(result,indent=2));
    return int(result['Execution_Error'] is not None)

EXPECTED_REPORTS = {'1131_service_design_evidence.json': '2DCD6545FC38FD5B4A0D343DF6307CA446C54762E884168F8B4A719D749B9027', '1132_service_design_review.json': '435E74E5CABF8576D11E713CDCBF34CDAB3164647419D0FCFB68D947C781A59D', '1133_service_design_synthetic_tests.json': 'DE4259EDAC07B81AC3109A7789E1B2B40A96F5F103536A8ABE2D458E567CB6FB', '1134_service_design_governance.json': '9669BA88D07C0DFEB92689787423F4CC3AB1535B5FC3DED0FC6639E8B89E537C', '1135_service_design_preservation.json': 'E937537648E4E71855D0090878C316AA2463C7C40FDD8D851B9F813EA8C4DF26', '1136_service_design_controls.json': 'B3579B13A17E53D69DD87B61EC3CD767BBB142FE4A816444979ABA57627B92F2', '1137_service_design_events.json': 'B7F6C64293887934F0F6EC88EDC8541217903FC286600711ADC52A333ACD53ED'}
if __name__ == "__main__": sys.exit(main())
