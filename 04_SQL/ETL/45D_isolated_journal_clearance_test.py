from pathlib import Path
import hashlib, shutil, sqlite3, datetime

ROOT = Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
DB = ROOT / 'enterprise_business_health.db'
J = Path(str(DB) + '-journal')
DB_HASH = '737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1'
J_HASH = '47FC0A00F1C73D9886DFCBA171C7DDE6218E7EC9F1D92B8DC5A2CFBBB794B812'
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest().upper()
def require(ok, label):
    print(('PASS: ' if ok else 'FAIL: ') + label, flush=True)
    if not ok:
        raise RuntimeError(label)
def sidecars(p):
    return [s for s in ('-journal','-wal','-shm') if Path(str(p)+s).exists()]
def main():
    print('45D ISOLATED JOURNAL CLEARANCE TEST', flush=True)
    require(sha(DB)==DB_HASH, 'Production baseline')
    require(sha(J)==J_HASH, 'Journal baseline')
    require(sidecars(DB)==['-journal'], 'Expected sidecars')
    archive = ROOT / 'Backups' / 'Payroll_Isolated_Clearance_Tests' / datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    archive.mkdir(parents=True, exist_ok=False)
    copy = archive / DB.name
    journal = Path(str(copy)+'-journal')
    shutil.copy2(DB, copy)
    shutil.copy2(J, journal)
    require(sha(copy)==DB_HASH and sha(journal)==J_HASH, 'Isolated copies verified')
    require(sha(DB)==DB_HASH and sha(J)==J_HASH, 'Originals unchanged after copying')
    c = sqlite3.connect(copy.resolve().as_uri()+'?mode=rw', uri=True, isolation_level=None, timeout=5)
    try:
        require(c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]=='delete', 'DELETE journal mode')
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)], 'Initial integrity')
        c.execute('BEGIN EXCLUSIVE')
        try:
            c.execute('CREATE TABLE "__isolated_clearance_probe__" (id INTEGER)')
        finally:
            c.execute('ROLLBACK')
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)], 'Final integrity')
        require(c.execute("SELECT count(*) FROM sqlite_master WHERE name='__isolated_clearance_probe__'").fetchone()[0]==0, 'Probe rolled back')
    finally:
        c.close()
    require(sha(copy)==DB_HASH, 'Isolated database byte-for-byte unchanged')
    require(sha(DB)==DB_HASH and sha(J)==J_HASH and sidecars(DB)==['-journal'], 'Original files preserved')
    print('Isolated remaining sidecars:', sidecars(copy))
    print('Archive:', archive)
    print('Isolated clearance passed:', not sidecars(copy))
    print('Production clearance authorized: False')
    print('Ready for Script 46: False')
if __name__ == '__main__':
    main()
