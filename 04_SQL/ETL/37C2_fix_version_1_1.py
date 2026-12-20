
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 37C2 - Automatic Correction Utility
Upgrade Version 1.0 to Version 1.1

Purpose:
    Correct the CSV field-size limitation and database
    fingerprint verification sequence while preserving
    the original independent aggregation validation.

Restrictions:
    - No database modifications.
    - No source data modifications.
    - No historical evidence modifications.
    - No validation threshold changes.
"""

import ast
import re
import hashlib
import shutil

from pathlib import Path
from datetime import datetime


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SCRIPT_PATH = (
    ROOT
    / "04_SQL"
    / "ETL"
    / "37C2_inventory_independent_aggregation_validation.py"
)

BACKUP_ROOT = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Backups"
    / "Script_Correction_Backups"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")


# ============================================================
# 2. FILE HASH UTILITY
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


# ============================================================
# 3. CORRECTION EXECUTION
# ============================================================

def main():

    print("=" * 75)
    print("SCRIPT 37C2 - AUTOMATIC VERSION 1.1 CORRECTION")
    print("=" * 75)

    if not SCRIPT_PATH.is_file():

        raise FileNotFoundError(
            f"Original script not found: {SCRIPT_PATH}"
        )

    original_hash = sha256_file(SCRIPT_PATH)

    original = SCRIPT_PATH.read_text(
        encoding="utf-8-sig"
    )

    if 'VERSION = "1.1"' in original:

        print("Script is already identified as Version 1.1.")
        print("No changes applied.")
        return

    if 'VERSION = "1.0"' not in original:

        raise RuntimeError(
            "Expected Version 1.0 was not identified."
        )

    corrected = original


    # ========================================================
    # CORRECTION 1: CSV FIELD-SIZE LIMIT
    # ========================================================

    print("\n[1/6] Correcting CSV field-size limitation")

    old_import = "import csv\n"

    new_import = '''import csv
import sys

# Support large historical validation evidence fields.
# Handle platform-specific integer limits on Windows.

csv_limit = sys.maxsize

while True:
    try:
        csv.field_size_limit(csv_limit)
        break

    except OverflowError:
        csv_limit //= 10

'''

    if corrected.count(old_import) != 1:

        raise RuntimeError(
            "Expected CSV import statement was not uniquely found."
        )

    corrected = corrected.replace(
        old_import,
        new_import,
        1
    )

    print("    CSV field-size correction applied.")


    # ========================================================
    # CORRECTION 2: VERSION IDENTIFICATION
    # ========================================================

    print("\n[2/6] Updating version identification")

    corrected = corrected.replace(
        'VERSION = "1.0"',
        'VERSION = "1.1"',
        1
    )

    corrected = corrected.replace(
        "Version: 1.0",
        "Version: 1.1",
        1
    )

    print("    Version updated to 1.1.")


    # ========================================================
    # CORRECTION 3: DATABASE FINGERPRINT SEQUENCE
    # ========================================================

    print("\n[3/6] Correcting database fingerprint sequence")

    history_start = (
        '        print("\\n[1/13] Verifying historical evidence")'
    )

    database_start = (
        '        print("\\n[2/13] Verifying six database fingerprints")'
    )

    if corrected.count(history_start) != 1:

        raise RuntimeError(
            "Historical verification section not uniquely found."
        )

    if corrected.count(database_start) != 1:

        raise RuntimeError(
            "Database fingerprint section not uniquely found."
        )

    history_position = corrected.index(history_start)

    database_position = corrected.index(
        database_start,
        history_position
    )

    next_step = re.search(
        r'^        print\("\\n\[3/13\]',
        corrected[database_position:],
        flags=re.MULTILINE
    )

    if next_step is None:

        raise RuntimeError(
            "Unable to identify the end of database verification."
        )

    end_position = (
        database_position
        + next_step.start()
    )

    history_block = corrected[
        history_position:database_position
    ]

    database_block = corrected[
        database_position:end_position
    ]

    if "verify_history()" not in history_block:

        raise RuntimeError(
            "Historical evidence verification call not found."
        )

    if "database_before.update(database_hashes())" not in database_block:

        raise RuntimeError(
            "Database fingerprint collection call not found."
        )

    database_block = database_block.replace(
        "[2/13]",
        "[1/13]",
        1
    )

    history_block = history_block.replace(
        "[1/13]",
        "[2/13]",
        1
    )

    corrected = (
        corrected[:history_position]
        + database_block
        + history_block
        + corrected[end_position:]
    )

    print("    Database fingerprints will be collected first.")
    print("    Historical evidence will be verified second.")


    # ========================================================
    # 4. VALIDATE CORRECTED SOURCE
    # ========================================================

    print("\n[4/6] Validating corrected Python source")

    ast.parse(corrected)

    compile(
        corrected,
        str(SCRIPT_PATH),
        "exec"
    )

    required_statements = [
        'VERSION = "1.1"',
        "csv.field_size_limit(csv_limit)",
        "database_before.update(database_hashes())",
        "verify_history()",
        "EXPECTED_TOTAL_VIEWS = 25",
        "EXPECTED_TOTAL_COLUMNS = 348",
        "EXPECTED_TOTAL_ROWS = 689847",
        "EXPECTED_TOTAL_CELLS = 10489746",
        "EXPECTED_PREVIOUS_FIELDS = 258",
        "EXPECTED_NEW_FIELDS = 90",
        "EXPECTED_PREVIOUS_COMPARISONS = 8874240",
        "EXPECTED_NEW_COMPARISONS = 1615506",
        "EXPECTED_PREVIOUS_CONTROLS = 19249",
        "EXPECTED_PREVIOUS_BENCHMARKS = 34",
        "EXPECTED_NEW_BENCHMARKS = 7"
    ]

    for statement in required_statements:

        if statement not in corrected:

            raise RuntimeError(
                f"Required validation statement missing: {statement}"
            )

    if corrected.index(
        'print("\\n[1/13] Verifying six database fingerprints")'
    ) >= corrected.index(
        'print("\\n[2/13] Verifying historical evidence")'
    ):

        raise RuntimeError(
            "Database verification sequence remains incorrect."
        )

    original_tree = ast.parse(original)
    corrected_tree = ast.parse(corrected)

    original_functions = {
        node.name: ast.dump(node)
        for node in original_tree.body
        if isinstance(node, ast.FunctionDef)
    }

    corrected_functions = {
        node.name: ast.dump(node)
        for node in corrected_tree.body
        if isinstance(node, ast.FunctionDef)
    }

    if set(original_functions) != set(corrected_functions):

        raise RuntimeError(
            "Original function registry was modified."
        )

    for name, definition in original_functions.items():

        if name == "main":
            continue

        if corrected_functions[name] != definition:

            raise RuntimeError(
                f"Original validation function changed: {name}"
            )

    print("    Python syntax validation passed.")
    print("    Original validation functions preserved.")
    print("    Validation thresholds preserved.")


    # ========================================================
    # 5. PRESERVE ORIGINAL SCRIPT
    # ========================================================

    print("\n[5/6] Creating original script backup")

    BACKUP_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    backup_path = (
        BACKUP_ROOT
        / (
            f"{RUN_ID}_"
            "37C2_inventory_independent_"
            "aggregation_validation_v1_0.py"
        )
    )

    shutil.copy2(
        SCRIPT_PATH,
        backup_path
    )

    backup_hash = sha256_file(backup_path)

    if backup_hash != original_hash:

        raise RuntimeError(
            "Original script backup hash mismatch."
        )

    print("    Original Version 1.0 preserved.")
    print(f"    Backup: {backup_path}")


    # ========================================================
    # 6. PUBLISH CORRECTED SCRIPT
    # ========================================================

    print("\n[6/6] Publishing corrected Version 1.1")

    temporary_path = SCRIPT_PATH.with_suffix(
        ".corrected.tmp"
    )

    temporary_path.write_text(
        corrected,
        encoding="utf-8"
    )

    compile(
        temporary_path.read_text(encoding="utf-8"),
        str(SCRIPT_PATH),
        "exec"
    )

    if sha256_file(SCRIPT_PATH) != original_hash:

        raise RuntimeError(
            "Original script changed during correction."
        )

    temporary_path.replace(SCRIPT_PATH)

    corrected_hash = sha256_file(SCRIPT_PATH)

    print("\n" + "=" * 75)
    print("SCRIPT CORRECTION COMPLETED SUCCESSFULLY")
    print("=" * 75)

    print("Original version: 1.0")
    print("Corrected version: 1.1")
    print("CSV field-size correction: True")
    print("Database fingerprint sequence corrected: True")
    print("Python syntax validation passed: True")
    print("Original validation functions preserved: True")
    print("Validation thresholds preserved: True")
    print("Original script backup verified: True")

    print(
        f"Original function count: "
        f"{len(original_functions)}"
    )

    print(
        f"Corrected function count: "
        f"{len(corrected_functions)}"
    )

    print("Database modifications: 0")
    print("Source data modifications: 0")
    print("Historical evidence modifications: 0")
    print("Production database promoted: False")
    print("Ready to execute Script 37C2 Version 1.1: True")

    print(f"\nOriginal SHA256: {original_hash}")
    print(f"Corrected SHA256: {corrected_hash}")
    print(f"\nBackup location: {backup_path}")
    print(f"Corrected script: {SCRIPT_PATH}")

    print("=" * 75)


if __name__ == "__main__":

    main()
