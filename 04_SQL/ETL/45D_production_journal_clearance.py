from pathlib import Path
import hashlib, shutil, sqlite3, datetime, json, sys

ROOT = Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DB = ROOT / 'enterprise_business_health.db'
J = Path(str(DB)+'-journal')
DB_HASH = '737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1'
J_HASH = '47FC0A00F1C73D9886DFCBA171C7DDE6218E7EC9F1D92B8DC5A2CFBBB794B812'
BACKUPS = ROOT / 'Backups'
DIAG = BACKUPS / 'Payroll_Sidecar_Diagnostic_Runs' / '20261213_075648_088097' / 'payroll_sidecar_diagnostic_summary.json'
ASSESS = BACKUPS / 'Payroll_Journal_Recovery_Assessment_Runs' / '20261213_074814_536052' / 'journal_recovery_assessment_summary.json'
TEST = BACKUPS / 'Payroll_Isolated_Clearance_Tests' / '20261213_081307_411353' / DB.name
PROBE = '__isolated_clearance_probe__'

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest().upper()

def sidecars(p):
    return [s for s in ('-journal','-wal','-shm') if Path(str(p)+s).exists()]

def inventory(c):
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    views = c.execute("SELECT count(*) FROM sqlite_master WHERE type='view'").fetchone()[0]
    rows = sum(c.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables)
    return [len(tables), views, rows]

def main():
    print('45D PRODUCTION JOURNAL CLEARANCE', flush=True)
    if input('Close all other database applications and stop automated access. Type AUTHORIZE to confirm: ').strip() != 'AUTHORIZE':
        print('Cancelled. No changes made.'); return 1
    run = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    archive = BACKUPS / 'Payroll_Production_Journal_Clearance_Runs' / run
    archive.mkdir(parents=True, exist_ok=False)
    backup = archive / DB.name
    journal = Path(str(backup)+'-journal')
    controls = []
    error = None
    def require(ok,label):
        controls.append({'Control':label,'Passed':bool(ok)})
        print(('PASS: ' if ok else 'FAIL: ')+label,flush=True)
        if not ok: raise RuntimeError(label)
    try:
        require(sha(DIAG)=='A7A159BB9FC9FDC088DB9D3E350B90237360B962A1A9A2890C3B5436E565C757','Diagnostic evidence authenticated')
        require(sha(ASSESS)=='F917D1F859C19C5A3A272E1EAED95B2AB121082895655126D32769CD680401B6','Recovery evidence authenticated')
        require(sha(TEST)==DB_HASH and not sidecars(TEST),'Successful isolated test database verified')
        require(sha(DB)==DB_HASH and sha(J)==J_HASH,'Original fingerprints')
        require(sidecars(DB)==['-journal'],'Expected sidecars')
        shutil.copy2(DB,backup); shutil.copy2(J,journal)
        require(sha(backup)==DB_HASH and sha(journal)==J_HASH,'Verified backup pair')
        require(sha(DB)==DB_HASH and sha(J)==J_HASH,'Originals stable after copying')
        c = sqlite3.connect(DB.resolve().as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        try:
            require(c.execute('PRAGMA journal_mode').fetchone()[0]=='delete','DELETE journal mode')
            c.execute('BEGIN EXCLUSIVE')
            try:
                require(c.in_transaction,'Exclusive transaction acquired')
                require(sha(DB)==DB_HASH and sha(J)==J_HASH and sidecars(DB)==['-journal'],'Locked original fingerprints and sidecars')
                require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Initial integrity')
                require(inventory(c)==[85,122,2270350],'Initial inventory')
                require(c.execute('SELECT count(*) FROM sqlite_master WHERE name=?',(PROBE,)).fetchone()[0]==0,'Probe name unused')
                c.execute('CREATE TABLE "__isolated_clearance_probe__" (id INTEGER)')
            finally:
                if c.in_transaction: c.execute('ROLLBACK')
            require(not c.in_transaction,'Probe transaction rolled back')
            require(c.execute('SELECT count(*) FROM sqlite_master WHERE name=?',(PROBE,)).fetchone()[0]==0,'Probe absent')
            require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Final integrity')
            require(inventory(c)==[85,122,2270350],'Final inventory')
        finally:
            c.close()
        require(sha(DB)==DB_HASH,'Production byte-for-byte unchanged')
        require(not sidecars(DB),'Production sidecar free')
        require(sha(backup)==DB_HASH and sha(journal)==J_HASH,'Backup pair preserved')
    except Exception as exc:
        error=f'{type(exc).__name__}: {exc}'
        print('ERROR:',error)
    passed=error is None and all(x['Passed'] for x in controls)
    summary={'Run_ID':run,'Controls':controls,'Controls_Passed':sum(x['Passed'] for x in controls),'Controls_Failed':sum(not x['Passed'] for x in controls),'Production_Clearance_Passed':passed,'Ready_For_45D_Retry_Subject_To_Exclusive_Access':passed,'Production_Database_Promoted':False,'Ready_For_Script_46':False,'Execution_Error':error,'Archive':str(archive)}
    p=archive/'production_journal_clearance_summary.json'
    p.write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2)); print('Summary SHA256:',sha(p))
    if not passed: print('STOP. Preserve all files. Do not automatically restore or retry.')
    return 0 if passed else 1

if __name__=='__main__':
    sys.exit(main())
