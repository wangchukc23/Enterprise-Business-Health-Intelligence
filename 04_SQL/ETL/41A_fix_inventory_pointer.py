
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================
Script: 41A_fix_inventory_pointer.py
Purpose: Upgrade Script 41A from Version 1.0 to Version 1.1

Correction:
    Align inventory publication pointer verification with the
    actual certified JSON structure.

Restrictions:
    - No database modifications.
    - No source data modifications.
    - No historical evidence modifications.
    - Preserve the original Script 41A.
===========================================================================
"""

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import re


ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SCRIPT_PATH = (
    ROOT
    / "04_SQL"
    / "ETL"
    / "41A_hr_workforce_source_assessment.py"
)

POINTER_PATH = (
    ROOT
    / "03_Processed_Data"
    / "Inventory"
    / "Latest_Certified_Run.json"
)

BACKUP_DIR = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Backups"
    / "Script_Correction_Backups"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

EXPECTED_POINTER = {
    "Department": "Inventory and Warehouse Management",
    "Certification_Status": "TECHNICALLY_CERTIFIED",
    "Certification_Run_ID": "20261212_093335_808444",
    "Export_Run_ID": "20261212_091957_887353",

    "Certificate_SHA256":
        "FE7F8AB491EDB2523BD8A35B8D0B26AFBE78F678F353D3F8B00118C398A299C8",

    "Certification_Summary_SHA256":
        "ECE737C18B70F77D90BE662CC5C8DA028FE31B693C541D4A638AAF0871E59A58",

    "Certification_Manifest_SHA256":
        "12DBD53D026DAFB613190B6F08FA454FDC9B05C3228AB9F427DE2B00C74872D8",

    "Export_Manifest_SHA256":
        "EE6291E3A404F83B94172EF3F8CC57B8354B682F19C0BD8DCBED2809C80BA246",

    "Production_Database_SHA256":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",

    "Business_KPIs_Certified": 0,
    "Business_Approval_Completed": False,
    "Ready_For_Enterprise_Integration": True,
}


def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:
        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest().upper()


print("=" * 75)
print("SCRIPT 41A CORRECTION UTILITY")
print("=" * 75)
print(f"Run ID: {RUN_ID}")

# -------------------------------------------------------------------------
# 1. Validate required files
# -------------------------------------------------------------------------

if not SCRIPT_PATH.is_file():
    raise FileNotFoundError(SCRIPT_PATH)

if not POINTER_PATH.is_file():
    raise FileNotFoundError(POINTER_PATH)

original_hash = sha256_file(SCRIPT_PATH)
pointer_hash_before = sha256_file(POINTER_PATH)

with POINTER_PATH.open(
    "r",
    encoding="utf-8-sig",
) as file:

    pointer = json.load(file)

print("Required files located.")

# -------------------------------------------------------------------------
# 2. Verify the actual inventory publication pointer
# -------------------------------------------------------------------------

for field, expected in EXPECTED_POINTER.items():

    actual = pointer.get(field)

    if type(actual) is not type(expected) or actual != expected:

        raise RuntimeError(
            f"Pointer verification failed: {field}\n"
            f"Expected: {expected!r}\n"
            f"Actual: {actual!r}"
        )

    print(f"PASS: {field}")

# -------------------------------------------------------------------------
# 3. Verify the three published certification files
# -------------------------------------------------------------------------

FILE_CHECKS = {
    "Certificate_File":
        "Certificate_SHA256",

    "Certification_Summary_File":
        "Certification_Summary_SHA256",

    "Certification_Manifest_File":
        "Certification_Manifest_SHA256",
}

for path_field, hash_field in FILE_CHECKS.items():

    path = Path(pointer[path_field])

    if not path.is_file():
        raise FileNotFoundError(path)

    actual_hash = sha256_file(path)

    if actual_hash != EXPECTED_POINTER[hash_field]:
        raise RuntimeError(
            f"Certification file fingerprint mismatch: {path}"
        )

    print(f"PASS: {path.name}")

# -------------------------------------------------------------------------
# 4. Load the original Script 41A
# -------------------------------------------------------------------------

source = SCRIPT_PATH.read_text(encoding="utf-8-sig")

if not re.search(
    r'(?m)^VERSION\s*=\s*["\']1\.0["\']\s*$',
    source,
):
    raise RuntimeError(
        "Expected Script 41A Version 1.0. "
        "Correction stopped to avoid modifying an unexpected version."
    )

# -------------------------------------------------------------------------
# 5. Identify the incorrect publication pointer block
# -------------------------------------------------------------------------

start_marker = "    pointer = read_json(INVENTORY_POINTER)"
end_marker = "    POINTER_VERIFIED = True"

if source.count(start_marker) != 1:
    raise RuntimeError(
        "Publication pointer start marker is not unique."
    )

if source.count(end_marker) != 1:
    raise RuntimeError(
        "Publication pointer end marker is not unique."
    )

start_position = source.index(start_marker)

end_position = source.index(
    end_marker,
    start_position,
)

# -------------------------------------------------------------------------
# 6. Prepare the corrected publication verification block
# -------------------------------------------------------------------------

replacement = '''    pointer = read_json(INVENTORY_POINTER)

    pointer_expectations = {
        "Department":
            "Inventory and Warehouse Management",

        "Certification_Status":
            "TECHNICALLY_CERTIFIED",

        "Certification_Run_ID":
            INVENTORY_RUN_ID,

        "Export_Run_ID":
            "20261212_091957_887353",

        "Certificate_SHA256":
            EXPECTED_CERTIFICATE_HASH,

        "Certification_Summary_SHA256":
            EXPECTED_SUMMARY_HASH,

        "Certification_Manifest_SHA256":
            EXPECTED_MANIFEST_HASH,

        "Export_Manifest_SHA256":
            EXPECTED_EXPORT_MANIFEST_HASH,

        "Production_Database_SHA256":
            EXPECTED_DATABASE_HASHES["Production"],

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Ready_For_Enterprise_Integration":
            True,
    }

    for field, expected in pointer_expectations.items():

        actual = pointer.get(field)

        require(
            "Inventory publication",
            f"Pointer field type: {field}",
            type(expected).__name__,
            type(actual).__name__,
        )

        require(
            "Inventory publication",
            f"Pointer field: {field}",
            expected,
            actual,
        )

    pointer_files = {
        "Certificate_File":
            EXPECTED_CERTIFICATE_HASH,

        "Certification_Summary_File":
            EXPECTED_SUMMARY_HASH,

        "Certification_Manifest_File":
            EXPECTED_MANIFEST_HASH,
    }

    for field, expected_hash in pointer_files.items():

        require(
            "Inventory publication",
            f"Pointer file field exists: {field}",
            True,
            bool(pointer.get(field)),
        )

        pointed_file = Path(pointer[field])

        require(
            "Inventory publication",
            f"Pointed file exists: {field}",
            True,
            pointed_file.is_file(),
        )

        require(
            "Inventory publication",
            f"Pointed file fingerprint: {field}",
            expected_hash,
            sha256_file(pointed_file),
        )

'''

corrected = (
    source[:start_position]
    + replacement
    + source[end_position:]
)

# -------------------------------------------------------------------------
# 7. Upgrade the script version
# -------------------------------------------------------------------------

corrected, version_replacements = re.subn(
    r'(?m)^VERSION\s*=\s*["\']1\.0["\']\s*$',
    'VERSION = "1.1"',
    corrected,
)

if version_replacements != 1:
    raise RuntimeError(
        "Unexpected number of version declarations."
    )

corrected = re.sub(
    r"(?m)^(\s*Version\s*:\s*)1\.0\b",
    r"\g<1>1.1",
    corrected,
    count=1,
)

# -------------------------------------------------------------------------
# 8. Validate Python syntax before replacing the script
# -------------------------------------------------------------------------

compile(
    corrected,
    str(SCRIPT_PATH),
    "exec",
)

print("PASS: Corrected Python syntax.")

# -------------------------------------------------------------------------
# 9. Preserve the original script
# -------------------------------------------------------------------------

BACKUP_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

backup_path = (
    BACKUP_DIR
    / (
        f"{RUN_ID}_"
        "41A_hr_workforce_source_assessment_v1_0.py"
    )
)

shutil.copy2(
    SCRIPT_PATH,
    backup_path,
)

if sha256_file(backup_path) != original_hash:
    raise RuntimeError(
        "Original script backup verification failed."
    )

print("PASS: Original script backup verified.")

# -------------------------------------------------------------------------
# 10. Publish the corrected script
# -------------------------------------------------------------------------

temporary_path = SCRIPT_PATH.with_suffix(".py.tmp")

try:

    temporary_path.write_text(
        corrected,
        encoding="utf-8",
    )

    compile(
        temporary_path.read_text(encoding="utf-8"),
        str(SCRIPT_PATH),
        "exec",
    )

    if sha256_file(SCRIPT_PATH) != original_hash:
        raise RuntimeError(
            "Original script changed during correction."
        )

    if sha256_file(POINTER_PATH) != pointer_hash_before:
        raise RuntimeError(
            "Publication pointer changed during correction."
        )

    temporary_path.replace(SCRIPT_PATH)

finally:

    if temporary_path.exists():
        temporary_path.unlink()

corrected_hash = sha256_file(SCRIPT_PATH)

if corrected_hash == original_hash:
    raise RuntimeError(
        "Corrected script fingerprint did not change."
    )

# -------------------------------------------------------------------------
# 11. Final correction report
# -------------------------------------------------------------------------

print()
print("=" * 75)
print("SCRIPT 41A CORRECTION COMPLETED")
print("=" * 75)

print("Previous version: 1.0")
print("Corrected version: 1.1")
print("Pointer fields verified:", len(EXPECTED_POINTER))
print("Published certification files verified:", len(FILE_CHECKS))
print("Python syntax validation: PASS")
print("Original script backup verified: True")
print("Historical evidence modified: False")
print("Database modifications: 0")
print("Source data modifications: 0")
print("Correction completed: True")
print("Ready to rerun Script 41A: True")

print()
print(f"Original script SHA-256: {original_hash}")
print(f"Corrected script SHA-256: {corrected_hash}")
print(f"Backup: {backup_path}")
print(f"Corrected script: {SCRIPT_PATH}")

print("=" * 75)
