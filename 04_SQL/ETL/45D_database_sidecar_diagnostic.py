
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
==============================================================
Script: 45D_database_sidecar_diagnostic.py
Version: 1.0

Purpose:
    Investigate SQLite database sidecar files before
    controlled payroll production promotion.

Protection:
    No database connections.
    No database modifications.
    No journal deletion.
    No transaction recovery.
    No source data modifications.
==============================================================
"""

from pathlib import Path
from datetime import datetime
import hashlib
import json


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE_DIR = ROOT / "04_SQL" / "Database"

PRODUCTION = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

EXPECTED_SHA256 = (
    "737345E8B2F1A6685F23FF4D57F574AC"
    "5841D01B719162131EBF794A8634E0E1"
)

JOURNAL_MAGIC = bytes.fromhex(
    "D9D505F920A163D7"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)


# ============================================================
# 2. UTILITIES
# ============================================================

def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def inspect_file(path):

    result = {
        "File": path.name,
        "Path": str(path),
        "Exists": path.is_file(),
    }

    if not path.is_file():
        return result

    try:

        before = path.stat()

        with path.open("rb") as handle:
            header = handle.read(28)

        fingerprint = sha256(path)

        after = path.stat()

        result.update({
            "Size_Bytes": after.st_size,
            "Modified": datetime.fromtimestamp(
                after.st_mtime
            ).isoformat(),
            "SHA256": fingerprint,
            "Header_Hex": header.hex().upper(),
            "Stable_During_Inspection": (
                before.st_size == after.st_size
                and before.st_mtime_ns
                == after.st_mtime_ns
            ),
        })

        if path.name.endswith("-journal"):

            if after.st_size == 0:

                classification = (
                    "EMPTY_JOURNAL"
                )

            elif header and not any(header):

                classification = (
                    "ZEROED_JOURNAL_HEADER"
                )

            elif header.startswith(JOURNAL_MAGIC):

                classification = (
                    "SQLITE_ROLLBACK_JOURNAL_MAGIC_PRESENT"
                )

            else:

                classification = (
                    "OTHER_OR_INCOMPLETE_JOURNAL_HEADER"
                )

            result["Journal_Classification"] = (
                classification
            )

            result["Recovery_Requirement_Confirmed"] = (
                False
            )

    except OSError as error:

        result["Inspection_Error"] = (
            f"{type(error).__name__}: {error}"
        )

    return result


# ============================================================
# 3. EXECUTION HEADER
# ============================================================

print("=" * 76)
print("PAYROLL DATABASE SIDECAR DIAGNOSTIC")
print("=" * 76)

print(f"Run ID: {RUN_ID}")
print("Version: 1.0")
print(f"Production database: {PRODUCTION}")
print("Database modifications: PROHIBITED")
print("Journal deletion: PROHIBITED")
print("=" * 76)


# ============================================================
# 4. PRODUCTION DATABASE FINGERPRINT
# ============================================================

if not PRODUCTION.is_file():

    raise FileNotFoundError(
        f"Production database missing: {PRODUCTION}"
    )

production_before = sha256(PRODUCTION)

baseline_matches = (
    production_before == EXPECTED_SHA256
)

print()
print("[1/3] Production database fingerprint")
print(f"Expected SHA256: {EXPECTED_SHA256}")
print(f"Actual SHA256:   {production_before}")
print(f"Baseline matches: {baseline_matches}")


# ============================================================
# 5. INSPECT SQLITE SIDECARS
# ============================================================

print()
print("[2/3] Inspecting SQLite sidecar files")

sidecar_results = []

for suffix in ("-journal", "-wal", "-shm"):

    sidecar = Path(
        str(PRODUCTION) + suffix
    )

    result = inspect_file(sidecar)

    sidecar_results.append(result)

    print()
    print("-" * 76)

    for key, value in result.items():

        print(f"{key}: {value}")


# ============================================================
# 6. FINAL PRESERVATION ASSESSMENT
# ============================================================

print()
print("[3/3] Verifying production preservation")

production_after = sha256(PRODUCTION)

production_unchanged = (
    production_before == production_after
)

existing_sidecars = [
    item["File"]
    for item in sidecar_results
    if item["Exists"]
]

inspection_errors = [
    item["Inspection_Error"]
    for item in sidecar_results
    if "Inspection_Error" in item
]

unstable_files = [
    item["File"]
    for item in sidecar_results
    if item.get("Stable_During_Inspection") is False
]

# Recheck existence in case a sidecar appeared
# during the inspection.

final_sidecars = [
    PRODUCTION.name + suffix
    for suffix in ("-journal", "-wal", "-shm")
    if Path(str(PRODUCTION) + suffix).exists()
]

sidecar_free = (
    not existing_sidecars
    and not final_sidecars
)

ready_for_retry = (
    baseline_matches
    and production_unchanged
    and sidecar_free
    and not inspection_errors
    and not unstable_files
)

summary = {
    "Run_ID": RUN_ID,
    "Script": "45D_Sidecar_Diagnostic",
    "Script_Version": "1.0",
    "Expected_Production_SHA256": EXPECTED_SHA256,
    "Production_Before_SHA256": production_before,
    "Production_After_SHA256": production_after,
    "Production_Baseline_Matches": baseline_matches,
    "Production_Unchanged": production_unchanged,
    "Sidecars_Detected": len(existing_sidecars),
    "Existing_Sidecars": existing_sidecars,
    "Final_Sidecars": final_sidecars,
    "Inspection_Errors": inspection_errors,
    "Unstable_Files": unstable_files,
    "Sidecar_Free": sidecar_free,
    "Sidecar_Details": sidecar_results,
    "Database_Connections_Opened": 0,
    "Database_Modifications_By_Script": 0,
    "Journal_Files_Deleted_By_Script": 0,
    "Recovery_Attempted": False,
    "SQLite_Integrity_Check_Performed": False,
    "Concurrent_Writers_Ruled_Out": False,
    "Ready_For_45D_Retry_Subject_To_Exclusive_Access":
        ready_for_retry,
}


# ============================================================
# 7. SAVE DIAGNOSTIC EVIDENCE
# ============================================================

archive = (
    DATABASE_DIR
    / "Backups"
    / "Payroll_Sidecar_Diagnostic_Runs"
    / RUN_ID
)

archive.mkdir(
    parents=True,
    exist_ok=False
)

summary_path = (
    archive
    / "payroll_sidecar_diagnostic_summary.json"
)

with summary_path.open(
    "x",
    encoding="utf-8"
) as handle:

    json.dump(
        summary,
        handle,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# 8. COMPLETION SUMMARY
# ============================================================

print()
print("=" * 76)
print("DATABASE SIDECAR DIAGNOSTIC COMPLETION")
print("=" * 76)

for key, value in summary.items():

    if key != "Sidecar_Details":
        print(f"{key}: {value}")

print(f"Run Archive: {archive}")
print(f"Summary SHA256: {sha256(summary_path)}")

print()
print("FINAL SUMMARY JSON")

print(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False
    )
)

print("=" * 76)

if ready_for_retry:

    print("DATABASE BASELINE MATCHES.")
    print("NO SQLITE SIDECARS DETECTED.")
    print("45D RETRY MAY BE CONSIDERED")
    print("AFTER CONFIRMING EXCLUSIVE ACCESS.")

else:

    print("DATABASE SIDECAR REVIEW REQUIRED.")
    print("DO NOT DELETE JOURNAL FILES.")
    print("DO NOT PROCEED TO SCRIPT 46.")

print("=" * 76)
