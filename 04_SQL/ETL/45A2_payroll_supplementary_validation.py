
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================

Script: 45A2
Title: Payroll Supplementary Validation
Version: 1.0

Predecessor:
    Script 45A - Payroll Source Assessment

Objectives:
    1. Verify historical assessment evidence.
    2. Correct metadata classification exceptions.
    3. Validate monetary and numerical fields.
    4. Investigate unmatched relationships.
    5. Assess payroll calendar and analytical grains.
    6. Test payroll reconciliation formulas.
    7. Assess payment and remittance coverage.
    8. Assess workforce and commission integration.
    9. Establish controlled SQL design recommendations.

Restrictions:
    Read-only database access.
    No source-data modifications.
    No employee-level compensation exports.
    No currency assumptions.
    No business KPI certification.
"""

from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from collections import Counter, defaultdict
import sqlite3
import hashlib
import csv
import json
import re
import time

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "45A2"
SCRIPT_VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PRODUCTION_DB = (
    DB_DIR / "enterprise_business_health.db"
)

PREVIOUS_RUN_ID = "20261212_230047_188324"

PREVIOUS_SUMMARY_SHA256 = (
    "FE3DAEF57365993A992B9D7D1759F40042F65289D3B4B95151E71C87D8811C15"
)

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Source_Assessment_Runs"
    / PREVIOUS_RUN_ID
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Supplementary_Validation_Runs"
    / RUN_ID
)

DATABASES = {

    "Production": (
        PRODUCTION_DB,
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    ),

    "Finance Development": (
        DEV_DIR / "enterprise_business_health_dev.db",
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
    ),

    "Sales Development": (
        DEV_DIR / "enterprise_business_health_sales_dev.db",
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
    ),

    "Procurement Development": (
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11"
    ),

    "Manufacturing Development": (
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2"
    ),

    "Inventory Development": (
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998"
    ),

    "HR Development": (
        DEV_DIR / "enterprise_business_health_hr_dev.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    )
}

EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350
EXPECTED_VIEWS = 122
EXPECTED_VIEW_ROWS = 3107244
EXPECTED_VIEW_CELLS = 57508607

EXPECTED_SOURCE_COUNTS = {

    "Employee": 120,
    "PayrollPeriod": 79,
    "PayrollRegister": 8197,
    "PayrollRegisterLine": 127572,
    "PayrollPayment": 8194,
    "PayrollLiabilityRemittance": 231,
    "LaborTimeEntry": 68859,
    "TimeClockEntry": 52967,
    "SalesCommissionAccrual": 27933,
    "SalesCommissionAdjustment": 637,
    "SalesCommissionPayment": 196,
    "SalesCommissionPaymentLine": 27795
}

# Exact equality is the primary reconciliation test.
# The tolerance is supplementary diagnostic evidence only.
# It is not a currency rounding convention.

DIAGNOSTIC_TOLERANCE = Decimal("0.000001")

# ============================================================
# 2. METADATA CORRECTION REGISTRY
# ============================================================

CLASSIFICATION_CORRECTIONS = {

    ("Account", "NormalBalance"): (
        "MONETARY_CANDIDATE",
        "CATEGORICAL",
        104
    ),

    ("CostCenter", "CostCenterName"): (
        "MONETARY_CANDIDATE",
        "DESCRIPTIVE",
        10
    ),

    ("Account", "AccountName"): (
        "NUMERIC",
        "DESCRIPTIVE",
        104
    ),

    ("Account", "AccountType"): (
        "NUMERIC",
        "CATEGORICAL",
        104
    ),

    ("Account", "AccountSubType"): (
        "NUMERIC",
        "CATEGORICAL",
        104
    )
}

ADDITIONAL_MONETARY_FIELDS = {

    ("PayrollRegister", "EmployerBenefits"):
        "MONETARY_AMOUNT",

    ("PayrollRegisterLine", "Rate"):
        "MONETARY_RATE"
}

EXPLICIT_RATE_FIELDS = {

    ("Employee", "BaseHourlyRate"),
    ("LaborTimeEntry", "HourlyRateUsed"),
    ("PayrollRegisterLine", "Rate"),
    ("ServiceEngagement", "HourlyRate"),
    ("ServiceTimeEntry", "CostRateUsed")
}

# ============================================================
# 3. EXECUTION STATE
# ============================================================

START_TIME = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []

METADATA_CORRECTIONS = []
NUMERIC_VALIDATION = []
RELATIONSHIP_VALIDATION = []
GRAIN_VALIDATION = []
PERIOD_VALIDATION = []
FORMULA_VALIDATION = []
LINE_PROFILES = []
PAYMENT_VALIDATION = []
LIABILITY_VALIDATION = []
WORKFORCE_VALIDATION = []
FINANCE_VALIDATION = []
COMMISSION_VALIDATION = []
DESIGN_REGISTER = []
GOVERNANCE = []
PRESERVATION = []

BEFORE_HASHES = {}
AFTER_HASHES = {}

PROTECTED_EVIDENCE = {}
PREVIOUS_REPORTS = {}

TABLE_COLUMNS = {}
TABLE_COUNTS = {}

EXECUTION_ERROR = None
CONNECTION = None

# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def log(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    EVENTS.append({

        "Timestamp": datetime.now().isoformat(),
        "Event": message
    })

    print(f"[{timestamp}] {message}", flush=True)

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()

def qi(value):

    return '"' + str(value).replace('"', '""') + '"'

def normalize(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )

def control(category, description, expected, actual):

    passed = expected == actual

    CONTROLS.append({

        "Control_ID":
            f"PAY45A2_{len(CONTROLS) + 1:06d}",

        "Category": category,

        "Description": description,

        "Expected": expected,

        "Actual": actual,

        "Status": "PASS" if passed else "FAIL"
    })

    return passed

def require(category, description, expected, actual):

    if not control(
        category,
        description,
        expected,
        actual
    ):

        raise RuntimeError(
            f"{description}: "
            f"expected={expected!r}; "
            f"actual={actual!r}"
        )

def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]

def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))

def write_csv(filename, records):

    path = RUN_ARCHIVE / filename

    fields = list(dict.fromkeys(

        key

        for record in records

        for key in record
    ))

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        if not fields:

            csv.writer(file).writerow(["No_Records"])

        else:

            writer = csv.DictWriter(

                file,
                fieldnames=fields,
                quoting=csv.QUOTE_ALL
            )

            writer.writeheader()

            writer.writerows(records)

    return path

def write_json(filename, content):

    path = RUN_ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(

            content,
            file,
            indent=2,
            ensure_ascii=False,
            default=str
        )

    return path

def sidecars_absent(path):

    return not any(

        Path(str(path) + suffix).exists()

        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )

def decimal_value(value):

    if value is None:

        return None

    if isinstance(value, bytes):

        raise ValueError("Binary numeric value")

    result = Decimal(str(value).strip())

    if not result.is_finite():

        raise ValueError("Nonfinite numeric value")

    return result

def missing(value):

    return (

        value is None

        or (
            isinstance(value, str)
            and not value.strip()
        )
    )

def exact_key(value):

    # Preserve storage-class distinctions.

    return type(value).__name__, value

def normalized_key(value):

    if missing(value):

        return None

    if isinstance(value, bytes):

        return None

    return str(value).strip()

def parse_date(value):

    if missing(value):

        return None

    try:

        return date.fromisoformat(str(value).strip())

    except ValueError:

        try:

            return datetime.fromisoformat(

                str(value).strip().replace(
                    "Z", "+00:00"
                )

            ).date()

        except ValueError:

            return None

def fetch_rows(connection, table, columns):

    require(
        "Schema",
        f"{table}: required columns available",
        True,
        set(columns).issubset(
            TABLE_COLUMNS.get(table, set())
        )
    )

    sql = (

        "SELECT "

        + ", ".join(qi(c) for c in columns)

        + " FROM "

        + qi(table)
    )

    return connection.execute(sql)

# ============================================================
# 5. DATABASE PRESERVATION
# ============================================================

def verify_databases_before():

    log("[1/15] Verifying seven protected databases")

    for name, (path, expected) in DATABASES.items():

        require(
            "Database",
            f"{name}: exists",
            True,
            path.is_file()
        )

        require(
            "Database",
            f"{name}: sidecars absent",
            True,
            sidecars_absent(path)
        )

        actual = sha256_file(path)

        BEFORE_HASHES[name] = actual

        require(
            "Database",
            f"{name}: initial SHA256",
            expected,
            actual
        )

        log(f"{name}: PASS")

def verify_databases_after():

    log("[14/15] Verifying final database fingerprints")

    for name, (path, expected) in DATABASES.items():

        try:

            actual = (
                sha256_file(path)
                if path.is_file()
                else None
            )

            sidecars = sidecars_absent(path)

        except OSError:

            actual = None
            sidecars = False

        AFTER_HASHES[name] = actual

        unchanged = (

            BEFORE_HASHES.get(name) == expected

            and actual == expected

            and sidecars
        )

        PRESERVATION.append({

            "Database": name,

            "Expected_SHA256": expected,

            "SHA256_Before": BEFORE_HASHES.get(name),

            "SHA256_After": actual,

            "Sidecars_Absent": sidecars,

            "Unchanged": unchanged
        })

        control(
            "Database",
            f"{name}: final preservation",
            True,
            unchanged
        )

# ============================================================
# 6. HISTORICAL EVIDENCE
# ============================================================

def verify_evidence(path, expected):

    require(
        "Historical Evidence",
        f"{path.name}: exists",
        True,
        path.is_file()
    )

    actual = sha256_file(path)

    require(
        "Historical Evidence",
        f"{path.name}: SHA256",
        expected,
        actual
    )

    PROTECTED_EVIDENCE[path] = actual

    EVIDENCE.append({

        "File": path.name,

        "Expected_SHA256": expected,

        "Actual_SHA256": actual,

        "Status": "PASS"
    })

def verify_previous_assessment():

    log("[2/15] Verifying Script 45A evidence")

    summary_path = (

        PREVIOUS_ARCHIVE

        / "890_payroll_source_assessment_summary.json"
    )

    verify_evidence(
        summary_path,
        PREVIOUS_SUMMARY_SHA256
    )

    summary = json.loads(

        summary_path.read_text(
            encoding="utf-8-sig"
        )
    )

    expected = {

        "Run_ID": PREVIOUS_RUN_ID,

        "Script": "45A",

        "Script_Version": "1.0",

        "Controls_Assessed": 1293,

        "Controls_Passed": 1293,

        "Controls_Failed": 0,

        "Payroll_Candidate_Tables": 36,

        "Candidate_Columns_Profiled": 392,

        "Candidate_Keys_Assessed": 36,

        "Candidate_Relationships_Assessed": 73,

        "Monetary_Candidate_Fields": 39,

        "Other_Numerical_Fields_Assessed": 29,

        "Invalid_Monetary_Candidate_Values": 114,

        "Invalid_Other_Numerical_Values": 312,

        "All_Databases_Unchanged": True,

        "Source_Data_Modifications": 0,

        "Payroll_Source_Assessment_Passed": True,

        "Ready_For_Script_45A2": True,

        "Business_KPIs_Certified": 0,

        "Public_Release_Approved": False,

        "Execution_Error": None
    }

    for key, value in expected.items():

        require(
            "Historical Evidence",
            f"Script 45A: {key}",
            value,
            summary.get(key)
        )

    reports = summary["Report_SHA256"]

    require(
        "Historical Evidence",
        "Supporting report count",
        16,
        len(reports)
    )

    for filename, expected_hash in reports.items():

        require(
            "Historical Evidence",
            "Safe evidence filename",
            filename,
            Path(filename).name
        )

        path = PREVIOUS_ARCHIVE / filename

        verify_evidence(
            path,
            expected_hash
        )

        PREVIOUS_REPORTS[filename[:3]] = read_csv(path)

    require(
        "Historical Evidence",
        "Total historical evidence files",
        17,
        len(EVIDENCE)
    )

    log("All 17 historical evidence files verified")

def verify_evidence_after():

    for path, expected in PROTECTED_EVIDENCE.items():

        try:

            actual = (
                sha256_file(path)
                if path.is_file()
                else None
            )

        except OSError:

            actual = None

        control(
            "Historical Preservation",
            f"{path.name}: unchanged",
            expected,
            actual
        )

# ============================================================
# 7. DATABASE CONNECTION AND INVENTORY
# ============================================================

def connect_read_only():

    connection = sqlite3.connect(

        PRODUCTION_DB.resolve().as_uri()

        + "?mode=ro",

        uri=True,

        timeout=60
    )

    try:

        connection.execute("PRAGMA query_only = ON")

        connection.execute("PRAGMA temp_store = MEMORY")

        require(
            "Database Access",
            "Query-only mode",
            1,
            scalar(connection, "PRAGMA query_only")
        )

        connection.execute("BEGIN")

        require(
            "Database Integrity",
            "SQLite integrity check",
            [("ok",)],
            connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()
        )

        require(
            "Database Integrity",
            "Declared foreign-key violations",
            0,
            sum(
                1
                for _ in connection.execute(
                    "PRAGMA foreign_key_check"
                )
            )
        )

        return connection

    except Exception:

        connection.close()

        raise

def assess_inventory(connection):

    log("[3/15] Verifying enterprise inventory")

    objects = connection.execute("""

        SELECT name, type

        FROM sqlite_master

        WHERE type IN ('table', 'view')

        AND name NOT LIKE 'sqlite_%'

        ORDER BY type, name

    """).fetchall()

    tables = 0
    table_rows = 0

    views = 0
    view_rows = 0
    view_cells = 0

    for name, object_type in objects:

        columns = connection.execute(

            f"PRAGMA table_info({qi(name)})"

        ).fetchall()

        count = scalar(

            connection,

            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        if object_type == "table":

            tables += 1
            table_rows += count

            TABLE_COLUMNS[name] = {

                column[1]

                for column in columns
            }

            TABLE_COUNTS[name] = count

        else:

            views += 1
            view_rows += count
            view_cells += count * len(columns)

    checks = [

        ("Tables", EXPECTED_TABLES, tables),

        ("Source rows", EXPECTED_SOURCE_ROWS, table_rows),

        ("Views", EXPECTED_VIEWS, views),

        ("View rows", EXPECTED_VIEW_ROWS, view_rows),

        ("View cells", EXPECTED_VIEW_CELLS, view_cells)
    ]

    for description, expected, actual in checks:

        require(
            "Enterprise Inventory",
            description,
            expected,
            actual
        )

    for table, expected in EXPECTED_SOURCE_COUNTS.items():

        require(
            "Source Inventory",
            f"{table}: source rows",
            expected,
            TABLE_COUNTS.get(table)
        )

    # Independently inspect all schema column names for
    # currency-related evidence, including noncandidate tables.

    currency_fields = []

    for table, columns in TABLE_COLUMNS.items():

        for column in columns:

            name = normalize(column)

            if (

                "currency" in name

                or "exchangerate" in name

                or name in (
                    "fxrate",
                    "currencycode",
                    "currencyid"
                )
            ):

                currency_fields.append(
                    f"{table}.{column}"
                )

    FINANCE_VALIDATION.append({

        "Diagnostic": "ENTERPRISE_CURRENCY_SCHEMA_SCAN",

        "Candidate_Fields": len(currency_fields),

        "Field_Names": "|".join(sorted(currency_fields)),

        "Currency_Confirmed": False,

        "Interpretation":
            "Column-name evidence alone cannot establish currency."
    })

# ============================================================
# 8. METADATA CORRECTION
# ============================================================

def build_numeric_registry():

    log("[4/15] Correcting numerical metadata classifications")

    previous_monetary = {

        (row["Table"], row["Column"]): row

        for row in PREVIOUS_REPORTS["880"]
    }

    previous_numeric = {

        (row["Table"], row["Column"]): row

        for row in PREVIOUS_REPORTS["881"]
    }

    previous_columns = {

        (row["Table"], row["Column"]): row

        for row in PREVIOUS_REPORTS["877"]
    }

    require(
        "Metadata",
        "Previous monetary fields",
        39,
        len(previous_monetary)
    )

    require(
        "Metadata",
        "Previous numerical fields",
        29,
        len(previous_numeric)
    )

    registry = {}

    for key in previous_monetary:

        registry[key] = (

            "MONETARY_RATE"

            if key in EXPLICIT_RATE_FIELDS

            else "MONETARY_AMOUNT_CANDIDATE"
        )

    for key in previous_numeric:

        registry[key] = "NUMERIC"

    resolved = 0

    for key, (
        old_class,
        new_class,
        expected_invalid
    ) in CLASSIFICATION_CORRECTIONS.items():

        source = (

            previous_monetary

            if old_class == "MONETARY_CANDIDATE"

            else previous_numeric
        )

        require(
            "Metadata",
            f"{key}: historical classification",
            True,
            key in source
        )

        invalid = int(
            source[key]["Invalid_Numeric_Values"]
        )

        require(
            "Metadata",
            f"{key}: historical invalid values",
            expected_invalid,
            invalid
        )

        registry.pop(key)

        resolved += invalid

        METADATA_CORRECTIONS.append({

            "Table": key[0],

            "Column": key[1],

            "Previous_Classification": old_class,

            "Revised_Classification": new_class,

            "Historical_Invalid_Values": invalid,

            "Source_Data_Modified": False,

            "Resolution": "METADATA_RECLASSIFICATION"
        })

    for key, classification in ADDITIONAL_MONETARY_FIELDS.items():

        require(
            "Metadata",
            f"{key}: source column exists",
            True,
            key in previous_columns
        )

        old = previous_columns[key][
            "Column_Classification"
        ]

        registry[key] = classification

        METADATA_CORRECTIONS.append({

            "Table": key[0],

            "Column": key[1],

            "Previous_Classification": old,

            "Revised_Classification": classification,

            "Historical_Invalid_Values": 0,

            "Source_Data_Modified": False,

            "Resolution": "REGISTRY_EXPANSION"
        })

    require(
        "Metadata",
        "Historical classification exceptions addressed",
        426,
        resolved
    )

    require(
        "Metadata",
        "Explicit metadata changes",
        7,
        len(METADATA_CORRECTIONS)
    )

    require(
        "Metadata",
        "Revised numerical registry size",
        64,
        len(registry)
    )

    # 39 original monetary fields - 2 descriptive
    # + EmployerBenefits + Rate = 39.
    #
    # 29 original numeric fields - 3 descriptive
    # - Rate = 25.

    require(
        "Metadata",
        "Revised monetary candidate fields",
        39,
        sum(
            value.startswith("MONETARY")
            for value in registry.values()
        )
    )

    require(
        "Metadata",
        "Revised nonmonetary numerical fields",
        25,
        sum(
            value == "NUMERIC"
            for value in registry.values()
        )
    )

    log("426 historical exceptions addressed in metadata")

    return registry

# ============================================================
# 9. NUMERICAL AND MONETARY VALIDATION
# ============================================================

def validate_numeric_registry(connection, registry):

    log("[5/15] Independently validating numerical fields")

    for (table, column), classification in sorted(
        registry.items()
    ):

        counts = Counter()
        scales = Counter()
        storage = Counter()

        for (value,) in fetch_rows(
            connection,
            table,
            [column]
        ):

            counts["Rows"] += 1

            storage[type(value).__name__] += 1

            if value is None:

                counts["Null"] += 1

                continue

            if missing(value):

                counts["Blank"] += 1

                continue

            try:

                number = decimal_value(value)

            except (
                InvalidOperation,
                ValueError,
                TypeError
            ):

                counts["Invalid"] += 1

                continue

            counts["Valid"] += 1

            if number == number.to_integral_value():

                counts["Integer"] += 1

            else:

                counts["Noninteger"] += 1

            if number < 0:

                counts["Negative"] += 1

            elif number == 0:

                counts["Zero"] += 1

            else:

                counts["Positive"] += 1

            scale = max(
                0,
                -number.as_tuple().exponent
            )

            scales[scale] += 1

        require(
            "Numeric Validation",
            f"{table}.{column}: row coverage",
            TABLE_COUNTS[table],
            counts["Rows"]
        )

        require(
            "Numeric Validation",
            f"{table}.{column}: value accounting",
            counts["Rows"],
            counts["Null"]
            + counts["Blank"]
            + counts["Invalid"]
            + counts["Valid"]
        )

        require(
            "Numeric Validation",
            f"{table}.{column}: scale accounting",
            counts["Valid"],
            sum(scales.values())
        )

        require(
            "Numeric Validation",
            f"{table}.{column}: integer accounting",
            counts["Valid"],
            counts["Integer"] + counts["Noninteger"]
        )

        require(
            "Numeric Validation",
            f"{table}.{column}: sign accounting",
            counts["Valid"],
            counts["Negative"]
            + counts["Zero"]
            + counts["Positive"]
        )

        NUMERIC_VALIDATION.append({

            "Table": table,

            "Column": column,

            "Classification": classification,

            "Rows": counts["Rows"],

            "Null_Values": counts["Null"],

            "Blank_Values": counts["Blank"],

            "Valid_Numeric_Values": counts["Valid"],

            "Invalid_Numeric_Values": counts["Invalid"],

            "Integer_Values": counts["Integer"],

            "Noninteger_Values": counts["Noninteger"],

            "Negative_Values": counts["Negative"],

            "Zero_Values": counts["Zero"],

            "Positive_Values": counts["Positive"],

            "Observed_Decimal_Scales":
                json.dumps(dict(scales), sort_keys=True),

            "Python_Storage_Types":
                json.dumps(dict(storage), sort_keys=True),

            "Currency_Confirmed": False,

            "Monetary_Unit_Confirmed": False,

            "Original_Source_Precision_Certified": False
        })

    log(
        f"Revised numerical fields validated: "
        f"{len(NUMERIC_VALIDATION)}"
    )

# ============================================================
# 10. UNMATCHED RELATIONSHIP INVESTIGATION
# ============================================================

def validate_unmatched_relationships(connection):

    log("[6/15] Investigating unmatched relationships")

    candidates = [

        row

        for row in PREVIOUS_REPORTS["879"]

        if int(row["Exact_Unmatched_References"]) > 0
    ]

    require(
        "Relationship",
        "Previously unmatched relationships",
        11,
        len(candidates)
    )

    for candidate in candidates:

        ct = candidate["Child_Table"]
        cc = candidate["Child_Column"]

        pt = candidate["Parent_Table"]
        pc = candidate["Parent_Column"]

        parents_exact = Counter()
        parents_normalized = Counter()

        for (value,) in fetch_rows(
            connection,
            pt,
            [pc]
        ):

            if value is None:

                continue

            parents_exact[exact_key(value)] += 1

            key = normalized_key(value)

            if key is not None:

                parents_normalized[key] += 1

        counts = Counter()

        for (value,) in fetch_rows(
            connection,
            ct,
            [cc]
        ):

            counts["Rows"] += 1

            if missing(value):

                counts["Missing"] += 1

                continue

            exact = parents_exact.get(
                exact_key(value),
                0
            )

            if exact == 1:

                counts["Exact"] += 1

                continue

            if exact > 1:

                counts["Ambiguous"] += 1

                continue

            counts["Unmatched"] += 1

            normalized = parents_normalized.get(

                normalized_key(value),

                0
            )

            if normalized == 1:

                counts["NormalizedRecovery"] += 1

            elif normalized > 1:

                counts["NormalizedAmbiguity"] += 1

            else:

                counts["StillUnmatched"] += 1

        require(
            "Relationship",
            f"{ct}.{cc}: row accounting",
            counts["Rows"],
            counts["Missing"]
            + counts["Exact"]
            + counts["Ambiguous"]
            + counts["Unmatched"]
        )

        require(
            "Relationship",
            f"{ct}.{cc}: unmatched accounting",
            counts["Unmatched"],
            counts["NormalizedRecovery"]
            + counts["NormalizedAmbiguity"]
            + counts["StillUnmatched"]
        )

        historical_unmatched = int(
            candidate["Exact_Unmatched_References"]
        )

        RELATIONSHIP_VALIDATION.append({

            "Child_Table": ct,

            "Child_Column": cc,

            "Parent_Table": pt,

            "Parent_Column": pc,

            "Child_Rows": counts["Rows"],

            "Missing_References": counts["Missing"],

            "Exact_Matches": counts["Exact"],

            "Exact_Ambiguity": counts["Ambiguous"],

            "Historical_Unmatched":
                historical_unmatched,

            "Independent_Unmatched":
                counts["Unmatched"],

            "Historical_Count_Agreement":
                historical_unmatched
                == counts["Unmatched"],

            "Unique_Normalized_Recovery":
                counts["NormalizedRecovery"],

            "Ambiguous_Normalized_Recovery":
                counts["NormalizedAmbiguity"],

            "Remaining_Unmatched":
                counts["StillUnmatched"],

            "Normalization_Applied_To_Source": False,

            "Relationship_Approved": False
        })

        log(
            f"{ct}.{cc} -> {pt}.{pc}: "
            f"{counts['Unmatched']:,} unmatched"
        )

# ============================================================
# 11. ANALYTICAL GRAIN VALIDATION
# ============================================================

def validate_grain(connection, table, columns):

    keys = Counter()

    missing_rows = 0
    total = 0

    for row in fetch_rows(
        connection,
        table,
        columns
    ):

        total += 1

        if any(missing(value) for value in row):

            missing_rows += 1

            continue

        key = tuple(
            exact_key(value)
            for value in row
        )

        keys[key] += 1

    duplicate_excess = sum(

        count - 1

        for count in keys.values()
    )

    require(
        "Grain",
        f"{table}: {'|'.join(columns)} accounting",
        total,
        missing_rows + len(keys) + duplicate_excess
    )

    result = {

        "Table": table,

        "Candidate_Grain": "|".join(columns),

        "Rows": total,

        "Missing_Key_Rows": missing_rows,

        "Distinct_Complete_Keys": len(keys),

        "Duplicate_Excess_Rows": duplicate_excess,

        "Technically_Unique_And_Complete":

            total > 0

            and missing_rows == 0

            and duplicate_excess == 0,

        "Business_Grain_Approved": False
    }

    GRAIN_VALIDATION.append(result)

    return result

def validate_payroll_grains(connection):

    log("[7/15] Validating payroll analytical grains")

    registry = [

        ("PayrollPeriod", ["PayrollPeriodID"]),

        ("PayrollRegister", ["PayrollRegisterID"]),

        (
            "PayrollRegister",
            ["EmployeeID", "PayrollPeriodID"]
        ),

        (
            "PayrollRegisterLine",
            ["PayrollRegisterLineID"]
        ),

        (
            "PayrollRegisterLine",
            ["PayrollRegisterID", "LineNumber"]
        ),

        ("PayrollPayment", ["PayrollPaymentID"]),

        ("PayrollPayment", ["PayrollRegisterID"]),

        (
            "PayrollLiabilityRemittance",
            ["PayrollLiabilityRemittanceID"]
        ),

        (
            "PayrollLiabilityRemittance",
            ["PayrollPeriodID", "LiabilityType"]
        ),

        (
            "SalesCommissionPayment",
            ["SalesCommissionPaymentID"]
        ),

        (
            "SalesCommissionPaymentLine",
            ["SalesCommissionPaymentLineID"]
        )
    ]

    for table, columns in registry:

        validate_grain(
            connection,
            table,
            columns
        )

    employee_period = next(

        row

        for row in GRAIN_VALIDATION

        if row["Table"] == "PayrollRegister"

        and row["Candidate_Grain"]
        == "EmployeeID|PayrollPeriodID"
    )

    require(
        "Grain",
        "Payroll employee-period groups",
        8197,
        employee_period["Distinct_Complete_Keys"]
    )

    require(
        "Grain",
        "Payroll employee-period uniqueness",
        True,
        employee_period[
            "Technically_Unique_And_Complete"
        ]
    )

# ============================================================
# 12. PAYROLL CALENDAR VALIDATION
# ============================================================

def validate_payroll_calendar(connection):

    log("[8/15] Validating payroll calendar")

    intervals = []

    counts = Counter()
    durations = Counter()

    for row in fetch_rows(

        connection,

        "PayrollPeriod",

        [
            "PayrollPeriodID",
            "PeriodStartDate",
            "PeriodEndDate",
            "PayDate",
            "FiscalYear",
            "FiscalPeriod"
        ]
    ):

        period_id, start, end, pay, year, period = row

        counts["Rows"] += 1

        start = parse_date(start)
        end = parse_date(end)
        pay = parse_date(pay)

        if start is None or end is None:

            counts["InvalidBoundaries"] += 1

            continue

        if end < start:

            counts["Reversed"] += 1

            continue

        counts["Valid"] += 1

        duration = (end - start).days + 1

        durations[duration] += 1

        intervals.append((start, end))

        if pay is None:

            counts["MissingOrInvalidPayDate"] += 1

        elif pay < end:

            counts["PayDateBeforePeriodEnd"] += 1

    intervals.sort()

    gap_events = 0
    gap_days = 0
    overlap_events = 0

    latest_end = None

    for start, end in intervals:

        if latest_end is not None:

            expected_start = latest_end + timedelta(days=1)

            if start > expected_start:

                gap_events += 1

                gap_days += (
                    start - expected_start
                ).days

            elif start <= latest_end:

                overlap_events += 1

        if latest_end is None or end > latest_end:

            latest_end = end

    require(
        "Payroll Calendar",
        "Payroll period accounting",
        79,
        counts["Valid"]
        + counts["InvalidBoundaries"]
        + counts["Reversed"]
    )

    PERIOD_VALIDATION.append({

        "Diagnostic": "PAYROLL_CALENDAR",

        "Rows": counts["Rows"],

        "Valid_Intervals": counts["Valid"],

        "Invalid_Boundaries":
            counts["InvalidBoundaries"],

        "Reversed_Intervals": counts["Reversed"],

        "Missing_Or_Invalid_Pay_Dates":
            counts["MissingOrInvalidPayDate"],

        "Pay_Dates_Before_Period_End":
            counts["PayDateBeforePeriodEnd"],

        "Gap_Events": gap_events,

        "Gap_Days": gap_days,

        "Overlap_Events": overlap_events,

        "Observed_Period_Durations":
            json.dumps(dict(durations), sort_keys=True),

        "Earliest_Period_Start":
            intervals[0][0].isoformat()
            if intervals else None,

        "Latest_Period_End":
            latest_end.isoformat()
            if latest_end else None,

        "Historical_Completeness_Confirmed": False
    })

    periods = {

        exact_key(value)

        for (value,) in fetch_rows(
            connection,
            "PayrollPeriod",
            ["PayrollPeriodID"]
        )
    }

    register_periods = Counter(

        exact_key(value)

        for (value,) in fetch_rows(
            connection,
            "PayrollRegister",
            ["PayrollPeriodID"]
        )

        if not missing(value)
    )

    PERIOD_VALIDATION.append({

        "Diagnostic": "PAYROLL_REGISTER_PERIOD_COVERAGE",

        "Source_Periods": len(periods),

        "Periods_With_Register_Records":
            len(periods.intersection(register_periods)),

        "Periods_Without_Register_Records":
            len(periods.difference(register_periods)),

        "Unmatched_Register_Periods":
            len(set(register_periods).difference(periods)),

        "Historical_Completeness_Confirmed": False
    })

# ============================================================
# 13. RECONCILIATION UTILITIES
# ============================================================

def new_formula_result(name, expression):

    return {

        "Formula": name,

        "Expression": expression,

        "Rows_Assessed": 0,

        "Comparable_Rows": 0,

        "Missing_Or_Invalid_Inputs": 0,

        "Exact_Matches": 0,

        "Nonexact_Within_Tolerance": 0,

        "Differences_Outside_Tolerance": 0,

        "Diagnostic_Tolerance":
            str(DIAGNOSTIC_TOLERANCE),

        "Business_Formula_Approved": False
    }

def compare_formula(result, actual, expected):

    result["Rows_Assessed"] += 1

    if actual is None or expected is None:

        result["Missing_Or_Invalid_Inputs"] += 1

        return

    result["Comparable_Rows"] += 1

    difference = abs(actual - expected)

    if difference == 0:

        result["Exact_Matches"] += 1

    elif difference <= DIAGNOSTIC_TOLERANCE:

        result["Nonexact_Within_Tolerance"] += 1

    else:

        result["Differences_Outside_Tolerance"] += 1

def finish_formula(result):

    require(
        "Formula Accounting",
        result["Formula"] + ": row accounting",
        result["Rows_Assessed"],
        result["Comparable_Rows"]
        + result["Missing_Or_Invalid_Inputs"]
    )

    require(
        "Formula Accounting",
        result["Formula"] + ": comparison accounting",
        result["Comparable_Rows"],
        result["Exact_Matches"]
        + result["Nonexact_Within_Tolerance"]
        + result["Differences_Outside_Tolerance"]
    )

    result["Full_Exact_Reconciliation"] = (

        result["Rows_Assessed"] > 0

        and result["Rows_Assessed"]
        == result["Exact_Matches"]
    )

    FORMULA_VALIDATION.append(result)

def safe_decimal(value):

    try:

        return decimal_value(value)

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return None

# ============================================================
# 14. PAYROLL REGISTER RECONCILIATION
# ============================================================

def validate_payroll_register(connection):

    log("[9/15] Testing payroll register formulas")

    net_formula = new_formula_result(

        "GROSS_TO_NET",

        "GrossPay - EmployeeWithholdings = NetPay"
    )

    counts = Counter()

    for row in fetch_rows(

        connection,

        "PayrollRegister",

        [
            "GrossPay",
            "EmployeeWithholdings",
            "EmployerPayrollTax",
            "EmployerBenefits",
            "NetPay"
        ]
    ):

        gross, withholding, tax, benefits, net = [

            safe_decimal(value)

            for value in row
        ]

        expected_net = (

            gross - withholding

            if gross is not None
            and withholding is not None

            else None
        )

        compare_formula(
            net_formula,
            net,
            expected_net
        )

        counts["Rows"] += 1

        if any(

            value is None

            for value in (gross, tax, benefits)
        ):

            counts["IncompleteEmployerCost"] += 1

        else:

            candidate_cost = gross + tax + benefits

            counts["ComputableEmployerCost"] += 1

            if candidate_cost < 0:

                counts["NegativeEmployerCost"] += 1

        if gross is not None and gross < 0:

            counts["NegativeGross"] += 1

        if net is not None and net < 0:

            counts["NegativeNet"] += 1

        if withholding is not None and withholding < 0:

            counts["NegativeWithholding"] += 1

    finish_formula(net_formula)

    require(
        "Employer Cost",
        "Employer-cost input accounting",
        counts["Rows"],
        counts["ComputableEmployerCost"]
        + counts["IncompleteEmployerCost"]
    )

    LIABILITY_VALIDATION.append({

        "Diagnostic": "EMPLOYER_COST_FORMULA_FEASIBILITY",

        "Candidate_Formula":
            "GrossPay + EmployerPayrollTax + EmployerBenefits",

        "Rows_Assessed": counts["Rows"],

        "Computable_Rows":
            counts["ComputableEmployerCost"],

        "Incomplete_Rows":
            counts["IncompleteEmployerCost"],

        "Negative_Candidate_Cost_Rows":
            counts["NegativeEmployerCost"],

        "Negative_Gross_Rows": counts["NegativeGross"],

        "Negative_Net_Rows": counts["NegativeNet"],

        "Negative_Withholding_Rows":
            counts["NegativeWithholding"],

        "Independent_Employer_Cost_Total_Available": False,

        "Employer_Cost_Certified": False
    })

    log(
        "Gross-to-net exact matches: "
        f"{net_formula['Exact_Matches']:,}/"
        f"{net_formula['Rows_Assessed']:,}"
    )

# ============================================================
# 15. PAYROLL REGISTER LINE VALIDATION
# ============================================================

def validate_payroll_lines(connection):

    log("[10/15] Assessing payroll line composition")

    registers = {}

    for row in fetch_rows(

        connection,

        "PayrollRegister",

        [
            "PayrollRegisterID",
            "GrossPay",
            "EmployeeWithholdings",
            "EmployerPayrollTax",
            "EmployerBenefits",
            "NetPay"
        ]
    ):

        registers[exact_key(row[0])] = [

            safe_decimal(value)

            for value in row[1:]
        ]

    profiles = defaultdict(Counter)

    line_amounts = defaultdict(
        lambda: defaultdict(Decimal)
    )

    invalid_groups = set()

    register_line_counts = Counter()

    counts = Counter()

    for row in fetch_rows(

        connection,

        "PayrollRegisterLine",

        [
            "PayrollRegisterID",
            "LineType",
            "Hours",
            "Rate",
            "Amount"
        ]
    ):

        register_id, line_type, hours, rate, amount = row

        key = exact_key(register_id)

        category = (

            str(line_type)

            if line_type is not None

            else "__MISSING_LINE_TYPE__"
        )

        profile = profiles[category]

        profile["Rows"] += 1

        counts["Rows"] += 1

        if key in registers:

            counts["Matched"] += 1

        else:

            counts["Unmatched"] += 1

        register_line_counts[key] += 1

        hours = safe_decimal(hours)
        rate = safe_decimal(rate)
        amount = safe_decimal(amount)

        if amount is None:

            profile["MissingOrInvalidAmount"] += 1

            invalid_groups.add(key)

        else:

            profile["ValidAmount"] += 1

            line_amounts[key][category] += amount

            if amount < 0:

                profile["NegativeAmount"] += 1

            elif amount == 0:

                profile["ZeroAmount"] += 1

            else:

                profile["PositiveAmount"] += 1

        if (
            hours is None
            or rate is None
            or amount is None
        ):

            profile["HoursRateNotComparable"] += 1

        else:

            profile["HoursRateComparable"] += 1

            difference = abs(
                hours * rate - amount
            )

            if difference == 0:

                profile["HoursRateExact"] += 1

            elif difference <= DIAGNOSTIC_TOLERANCE:

                profile["HoursRateWithinTolerance"] += 1

            else:

                profile["HoursRateDifferent"] += 1

    require(
        "Payroll Lines",
        "Register-line relationship accounting",
        127572,
        counts["Matched"] + counts["Unmatched"]
    )

    for category, profile in sorted(profiles.items()):

        require(
            "Payroll Lines",
            f"{category}: amount accounting",
            profile["Rows"],
            profile["ValidAmount"]
            + profile["MissingOrInvalidAmount"]
        )

        require(
            "Payroll Lines",
            f"{category}: formula accounting",
            profile["Rows"],
            profile["HoursRateComparable"]
            + profile["HoursRateNotComparable"]
        )

        LINE_PROFILES.append({

            "Line_Type": category,

            "Rows": profile["Rows"],

            "Valid_Amounts": profile["ValidAmount"],

            "Missing_Or_Invalid_Amounts":
                profile["MissingOrInvalidAmount"],

            "Negative_Amounts":
                profile["NegativeAmount"],

            "Zero_Amounts":
                profile["ZeroAmount"],

            "Positive_Amounts":
                profile["PositiveAmount"],

            "Hours_Rate_Comparable":
                profile["HoursRateComparable"],

            "Hours_Rate_Not_Comparable":
                profile["HoursRateNotComparable"],

            "Hours_Times_Rate_Exact":
                profile["HoursRateExact"],

            "Hours_Times_Rate_Within_Tolerance":
                profile["HoursRateWithinTolerance"],

            "Hours_Times_Rate_Different":
                profile["HoursRateDifferent"],

            "Line_Type_Semantics_Approved": False
        })

    PAYMENT_VALIDATION.append({

        "Diagnostic": "PAYROLL_REGISTER_LINE_COVERAGE",

        "Register_Records": len(registers),

        "Line_Records": counts["Rows"],

        "Matched_Line_Records": counts["Matched"],

        "Unmatched_Line_Records": counts["Unmatched"],

        "Registers_With_Lines":
            len(
                set(registers).intersection(
                    register_line_counts
                )
            ),

        "Registers_Without_Lines":
            len(
                set(registers).difference(
                    register_line_counts
                )
            )
    })

    # Test each observed line category against each
    # recorded header component independently.
    #
    # These are exploratory mapping diagnostics.
    # No category mapping is approved automatically.

    targets = [

        "GrossPay",

        "EmployeeWithholdings",

        "EmployerPayrollTax",

        "EmployerBenefits",

        "NetPay"
    ]

    for category in sorted(profiles):

        for index, target in enumerate(targets):

            for sign in (1, -1):

                result = new_formula_result(

                    f"LINE_CATEGORY_{category}_{target}_{sign}",

                    f"{sign} * SUM({category} Amount) = {target}"
                )

                for key, amounts in registers.items():

                    # Compare only registers containing
                    # this category. Do not treat absent
                    # categories as verified zero amounts.

                    if category not in line_amounts.get(
                        key,
                        {}
                    ):

                        continue

                    if key in invalid_groups:

                        expected = None

                    else:

                        expected = (

                            line_amounts[key][category]

                            * sign
                        )

                    compare_formula(

                        result,

                        amounts[index],

                        expected
                    )

                finish_formula(result)

    log(
        f"Observed payroll line categories: "
        f"{len(LINE_PROFILES)}"
    )

# ============================================================
# 16. PAYMENT AND LIABILITY COVERAGE
# ============================================================

def validate_payments_and_liabilities(connection):

    log("[11/15] Assessing payments and liability remittances")

    registers = {

        exact_key(value)

        for (value,) in fetch_rows(

            connection,

            "PayrollRegister",

            ["PayrollRegisterID"]
        )
    }

    payment_counts = Counter()

    counts = Counter()

    for register_id, payment_date, cleared_date in fetch_rows(

        connection,

        "PayrollPayment",

        [
            "PayrollRegisterID",
            "PaymentDate",
            "ClearedDate"
        ]
    ):

        counts["Rows"] += 1

        key = exact_key(register_id)

        if key in registers:

            counts["Matched"] += 1

            payment_counts[key] += 1

        else:

            counts["Unmatched"] += 1

        paid = parse_date(payment_date)
        cleared = parse_date(cleared_date)

        if paid is None:

            counts["InvalidOrMissingPaymentDate"] += 1

        if missing(cleared_date):

            counts["MissingClearedDate"] += 1

        elif cleared is None:

            counts["InvalidClearedDate"] += 1

        elif paid is not None and cleared < paid:

            counts["ClearedBeforePayment"] += 1

    require(
        "Payment Coverage",
        "Payment row accounting",
        8194,
        counts["Matched"] + counts["Unmatched"]
    )

    PAYMENT_VALIDATION.append({

        "Diagnostic": "PAYROLL_PAYMENT_COVERAGE",

        "Register_Records": len(registers),

        "Payment_Records": counts["Rows"],

        "Matched_Payment_Records": counts["Matched"],

        "Unmatched_Payment_Records": counts["Unmatched"],

        "Registers_With_Payment_Records":
            len(payment_counts),

        "Registers_Without_Payment_Records":
            len(registers.difference(payment_counts)),

        "Registers_With_Multiple_Payment_Records":
            sum(
                count > 1
                for count in payment_counts.values()
            ),

        "Missing_Or_Invalid_Payment_Dates":
            counts["InvalidOrMissingPaymentDate"],

        "Missing_Cleared_Dates":
            counts["MissingClearedDate"],

        "Invalid_Cleared_Dates":
            counts["InvalidClearedDate"],

        "Cleared_Before_Payment":
            counts["ClearedBeforePayment"],

        "Payment_Amount_Column_Available":
            "Amount" in TABLE_COLUMNS["PayrollPayment"],

        "Actual_Payment_Amount_Certified": False
    })

    periods = {

        exact_key(value)

        for (value,) in fetch_rows(

            connection,

            "PayrollPeriod",

            ["PayrollPeriodID"]
        )
    }

    categories = defaultdict(Counter)

    for period_id, liability_type, amount, remitted, cleared in (
        fetch_rows(

            connection,

            "PayrollLiabilityRemittance",

            [
                "PayrollPeriodID",
                "LiabilityType",
                "Amount",
                "RemittanceDate",
                "ClearedDate"
            ]
        )
    ):

        category = str(liability_type)

        counts = categories[category]

        counts["Rows"] += 1

        if exact_key(period_id) in periods:

            counts["MatchedPeriod"] += 1

        else:

            counts["UnmatchedPeriod"] += 1

        number = safe_decimal(amount)

        if number is None:

            counts["InvalidOrMissingAmount"] += 1

        else:

            counts["ValidAmount"] += 1

            if number < 0:

                counts["NegativeAmount"] += 1

        if missing(cleared):

            counts["MissingClearedDate"] += 1

        remittance_date = parse_date(remitted)
        cleared_date = parse_date(cleared)

        if (
            remittance_date is not None
            and cleared_date is not None
            and cleared_date < remittance_date
        ):

            counts["ClearedBeforeRemittance"] += 1

    require(
        "Liability",
        "Remittance category row coverage",
        231,
        sum(
            counts["Rows"]
            for counts in categories.values()
        )
    )

    for category, counts in sorted(categories.items()):

        LIABILITY_VALIDATION.append({

            "Diagnostic": "LIABILITY_TYPE_PROFILE",

            "Liability_Type": category,

            "Rows": counts["Rows"],

            "Matched_Period_Records":
                counts["MatchedPeriod"],

            "Unmatched_Period_Records":
                counts["UnmatchedPeriod"],

            "Valid_Amounts": counts["ValidAmount"],

            "Invalid_Or_Missing_Amounts":
                counts["InvalidOrMissingAmount"],

            "Negative_Amounts": counts["NegativeAmount"],

            "Missing_Cleared_Dates":
                counts["MissingClearedDate"],

            "Cleared_Before_Remittance":
                counts["ClearedBeforeRemittance"],

            "Liability_Classification_Approved": False,

            "Statutory_Compliance_Certified": False
        })

# ============================================================
# 17. WORKFORCE INTEGRATION
# ============================================================

def assess_workforce_integration(connection):

    log("[12/15] Assessing workforce and finance integration")

    payroll_keys = {

        tuple(exact_key(value) for value in row)

        for row in fetch_rows(

            connection,

            "PayrollRegister",

            ["EmployeeID", "PayrollPeriodID"]
        )

        if not any(missing(value) for value in row)
    }

    workforce_groups = {}

    for table in (
        "LaborTimeEntry",
        "TimeClockEntry",
        "OvertimeApproval",
        "EmployeeAbsence"
    ):

        groups = Counter()

        missing_rows = 0

        for row in fetch_rows(

            connection,

            table,

            ["EmployeeID", "PayrollPeriodID"]
        ):

            if any(missing(value) for value in row):

                missing_rows += 1

                continue

            key = tuple(
                exact_key(value)
                for value in row
            )

            groups[key] += 1

        workforce_groups[table] = set(groups)

        matched_rows = sum(

            count

            for key, count in groups.items()

            if key in payroll_keys
        )

        unmatched_rows = sum(

            count

            for key, count in groups.items()

            if key not in payroll_keys
        )

        require(
            "Workforce Integration",
            f"{table}: payroll relationship accounting",
            TABLE_COUNTS[table],
            matched_rows + unmatched_rows + missing_rows
        )

        WORKFORCE_VALIDATION.append({

            "Diagnostic": "EMPLOYEE_PERIOD_COVERAGE",

            "Source_Table": table,

            "Source_Rows": TABLE_COUNTS[table],

            "Missing_Key_Rows": missing_rows,

            "Distinct_Employee_Period_Groups":
                len(groups),

            "Matched_Payroll_Groups":
                len(set(groups).intersection(payroll_keys)),

            "Unmatched_Payroll_Groups":
                len(set(groups).difference(payroll_keys)),

            "Matched_Source_Rows": matched_rows,

            "Unmatched_Source_Rows": unmatched_rows,

            "Relationship_Approved": False
        })

    clock = workforce_groups["TimeClockEntry"]

    labor = workforce_groups["LaborTimeEntry"]

    WORKFORCE_VALIDATION.append({

        "Diagnostic": "WORKFORCE_GROUP_OVERLAP",

        "Time_Clock_Groups": len(clock),

        "Manufacturing_Labor_Groups": len(labor),

        "Overlapping_Groups": len(clock.intersection(labor)),

        "Time_Clock_Only_Groups":
            len(clock.difference(labor)),

        "Manufacturing_Labor_Only_Groups":
            len(labor.difference(clock)),

        "Combined_Distinct_Groups":
            len(clock.union(labor)),

        "Hours_Combined": False,

        "Interpretation":
            "Overlap prevents unconditional addition of hours."
    })

    # Investigate direct register-line labor references.

    labor_registry = {}

    for labor_id, employee_id, period_id in fetch_rows(

        connection,

        "LaborTimeEntry",

        [
            "LaborTimeEntryID",
            "EmployeeID",
            "PayrollPeriodID"
        ]
    ):

        labor_registry[exact_key(labor_id)] = (

            exact_key(employee_id),

            exact_key(period_id)
        )

    register_registry = {}

    for register_id, employee_id, period_id in fetch_rows(

        connection,

        "PayrollRegister",

        [
            "PayrollRegisterID",
            "EmployeeID",
            "PayrollPeriodID"
        ]
    ):

        register_registry[exact_key(register_id)] = (

            exact_key(employee_id),

            exact_key(period_id)
        )

    counts = Counter()

    for register_id, labor_id in fetch_rows(

        connection,

        "PayrollRegisterLine",

        ["PayrollRegisterID", "LaborTimeEntryID"]
    ):

        counts["Rows"] += 1

        if missing(labor_id):

            counts["MissingLaborReference"] += 1

            continue

        labor_group = labor_registry.get(
            exact_key(labor_id)
        )

        payroll_group = register_registry.get(
            exact_key(register_id)
        )

        if labor_group is None:

            counts["UnmatchedLaborReference"] += 1

        elif payroll_group is None:

            counts["UnmatchedPayrollRegister"] += 1

        elif labor_group == payroll_group:

            counts["EmployeePeriodAgreement"] += 1

        else:

            counts["EmployeePeriodDisagreement"] += 1

    require(
        "Workforce Integration",
        "Payroll line labor-reference accounting",
        127572,
        sum(

            value

            for key, value in counts.items()

            if key != "Rows"
        )
    )

    WORKFORCE_VALIDATION.append({

        "Diagnostic": "PAYROLL_LINE_LABOR_REFERENCE",

        **dict(counts),

        "Relationship_Approved": False
    })

# ============================================================
# 18. FINANCIAL INTEGRATION FEASIBILITY
# ============================================================

def assess_financial_integration(connection):

    payroll_reference_names = {

        "payrollregisterid",

        "payrollperiodid",

        "payrollpaymentid",

        "payrollliabilityremittanceid"
    }

    for table, columns in sorted(TABLE_COLUMNS.items()):

        table_name = normalize(table)

        if not any(

            term in table_name

            for term in (
                "journal",
                "ledger",
                "account",
                "posting",
                "disbursement"
            )
        ):

            continue

        direct_references = [

            column

            for column in columns

            if normalize(column)
            in payroll_reference_names
        ]

        generic_references = [

            column

            for column in columns

            if any(

                term in normalize(column)

                for term in (
                    "sourcedocument",
                    "reference",
                    "transactionid",
                    "sourceid",
                    "documentid"
                )
            )
        ]

        FINANCE_VALIDATION.append({

            "Diagnostic": "PAYROLL_FINANCE_SCHEMA_LINKAGE",

            "Table": table,

            "Rows": TABLE_COUNTS[table],

            "Direct_Payroll_Reference_Columns":
                "|".join(sorted(direct_references)),

            "Generic_Reference_Columns":
                "|".join(sorted(generic_references)),

            "Direct_Reference_Identified":
                bool(direct_references),

            "Posting_Grain_Approved": False,

            "Payroll_To_Finance_Reconciled": False
        })

# ============================================================
# 19. COMMISSION RECONCILIATION
# ============================================================

def validate_commissions(connection):

    log("[13/15] Validating commission payment structure")

    payments = {}

    header_formula = new_formula_result(

        "COMMISSION_HEADER_NET",

        "GrossAccrualAmount + AdjustmentAmount = NetPaymentAmount"
    )

    alternate_formula = new_formula_result(

        "COMMISSION_HEADER_NET_ALTERNATIVE",

        "GrossAccrualAmount - AdjustmentAmount = NetPaymentAmount"
    )

    for row in fetch_rows(

        connection,

        "SalesCommissionPayment",

        [
            "SalesCommissionPaymentID",
            "GrossAccrualAmount",
            "AdjustmentAmount",
            "NetPaymentAmount"
        ]
    ):

        key = exact_key(row[0])

        gross, adjustment, net = [

            safe_decimal(value)

            for value in row[1:]
        ]

        payments[key] = net

        compare_formula(

            header_formula,

            net,

            gross + adjustment

            if gross is not None
            and adjustment is not None

            else None
        )

        compare_formula(

            alternate_formula,

            net,

            gross - adjustment

            if gross is not None
            and adjustment is not None

            else None
        )

    finish_formula(header_formula)
    finish_formula(alternate_formula)

    line_totals = defaultdict(Decimal)

    line_counts = Counter()

    invalid_groups = set()

    categories = Counter()

    unmatched = 0

    for payment_id, source_type, amount in fetch_rows(

        connection,

        "SalesCommissionPaymentLine",

        [
            "SalesCommissionPaymentID",
            "SourceDocumentType",
            "Amount"
        ]
    ):

        key = exact_key(payment_id)

        categories[str(source_type)] += 1

        line_counts[key] += 1

        if key not in payments:

            unmatched += 1

        number = safe_decimal(amount)

        if number is None:

            invalid_groups.add(key)

        else:

            line_totals[key] += number

    result = new_formula_result(

        "COMMISSION_PAYMENT_LINE_TOTAL",

        "SUM(PaymentLine.Amount) = NetPaymentAmount"
    )

    for key, net in payments.items():

        expected = (

            line_totals.get(key)

            if key not in invalid_groups

            and key in line_counts

            else None
        )

        compare_formula(
            result,
            net,
            expected
        )

    finish_formula(result)

    require(
        "Commission",
        "Commission payment line coverage",
        27795,
        sum(line_counts.values())
    )

    COMMISSION_VALIDATION.append({

        "Diagnostic": "COMMISSION_PAYMENT_LINE_COVERAGE",

        "Payment_Records": len(payments),

        "Payment_Line_Records": sum(line_counts.values()),

        "Unmatched_Payment_Line_Records": unmatched,

        "Payments_With_Lines":
            len(set(payments).intersection(line_counts)),

        "Payments_Without_Lines":
            len(set(payments).difference(line_counts)),

        "Observed_Source_Document_Types":
            json.dumps(dict(categories), sort_keys=True),

        "Payroll_Overlap_Resolved": False,

        "Commission_Business_Approval": False
    })

# ============================================================
# 20. CONTROLLED SQL DESIGN REGISTER
# ============================================================

def build_design_register():

    definitions = [

        (
            "vw_payroll_period",
            "PayrollPeriod",
            "PayrollPeriodID",
            "Recorded payroll calendar",
            "SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_register",
            "PayrollRegister",
            "PayrollRegisterID",
            "Recorded payroll components",
            "RESTRICTED_SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_register_line",
            "PayrollRegisterLine",
            "PayrollRegisterLineID",
            "Recorded payroll line components",
            "RESTRICTED_SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_payment",
            "PayrollPayment",
            "PayrollPaymentID",
            "Payment reference and date coverage",
            "RESTRICTED_SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_liability_remittance",
            "PayrollLiabilityRemittance",
            "PayrollLiabilityRemittanceID",
            "Recorded liability remittance amounts",
            "RESTRICTED_SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_employee_compensation",
            "Employee",
            "EmployeeID",
            "Recorded compensation attributes",
            "RESTRICTED_SOURCE_LEVEL_CANDIDATE"
        ),

        (
            "vw_payroll_gross_net_reconciliation",
            "PayrollRegister",
            "PayrollRegisterID",
            "Gross-to-net diagnostic",
            "REQUIRES_FORMULA_REVIEW"
        ),

        (
            "vw_payroll_employer_cost",
            "PayrollRegister",
            "PayrollRegisterID",
            "Candidate employer cost",
            "REQUIRES_FORMULA_REVIEW"
        ),

        (
            "vw_payroll_line_reconciliation",
            "PayrollRegister|PayrollRegisterLine",
            "PayrollRegisterID",
            "Header-to-line reconciliation",
            "REQUIRES_LINE_TYPE_MAPPING"
        ),

        (
            "vw_payroll_payment_reconciliation",
            "PayrollRegister|PayrollPayment",
            "PayrollRegisterID",
            "Payment coverage, not payment amount",
            "REQUIRES_RELATIONSHIP_REVIEW"
        ),

        (
            "vw_payroll_period_summary",
            "PayrollRegister|PayrollPeriod",
            "PayrollPeriodID",
            "Recorded period-level payroll totals",
            "REQUIRES_MONETARY_AND_GRAIN_REVIEW"
        ),

        (
            "vw_payroll_cost_center_summary",
            "PayrollRegister|CostCenter",
            "CostCenterID",
            "Recorded payroll by cost center",
            "REQUIRES_MONETARY_AND_GRAIN_REVIEW"
        ),

        (
            "vw_payroll_monthly_summary",
            "PayrollRegister|PayrollPeriod",
            "YearMonth",
            "Recorded payroll trends",
            "REQUIRES_DATE_BASIS_REVIEW"
        ),

        (
            "vw_payroll_liability_summary",
            "PayrollLiabilityRemittance",
            "PayrollPeriodID|LiabilityType",
            "Recorded remittance summaries",
            "REQUIRES_LIABILITY_MAPPING"
        ),

        (
            "vw_payroll_workforce_reconciliation",
            "PayrollRegister|TimeClockEntry|LaborTimeEntry",
            "EmployeeID|PayrollPeriodID",
            "Separate workforce coverage measures",
            "REQUIRES_OVERLAP_REVIEW"
        ),

        (
            "vw_payroll_commission_reconciliation",
            "SalesCommissionPayment|SalesCommissionPaymentLine",
            "SalesCommissionPaymentID",
            "Commission payment reconciliation",
            "REQUIRES_FORMULA_REVIEW"
        ),

        (
            "vw_payroll_finance_reconciliation",
            "PayrollRegister|FinancialPostingSources",
            "UNCONFIRMED",
            "Payroll-to-finance reconciliation",
            "BLOCKED_PENDING_POSTING_MAPPING"
        ),

        (
            "vw_payroll_data_quality",
            "Validated payroll sources",
            "DiagnosticCode",
            "Aggregate payroll diagnostics",
            "CANDIDATE"
        )
    ]

    for view, source, grain, purpose, status in definitions:

        DESIGN_REGISTER.append({

            "Proposed_View": view,

            "Source_Tables": source,

            "Candidate_Grain": grain,

            "Purpose": purpose,

            "Design_Status": status,

            "SQL_Created": False,

            "Final_Design_Approved": False,

            "Business_KPI_Certified": False,

            "Public_Release_Approved": False
        })

# ============================================================
# 21. GOVERNANCE
# ============================================================

def build_governance():

    rules = [

        "Preserve all seven protected databases.",

        "Preserve all historical assessment evidence.",

        "Use read-only SQLite connections.",

        "Do not modify source records.",

        "Metadata correction is not source-data correction.",

        "Do not infer currency from geographical context.",

        "Do not assume monetary major or minor units.",

        "Do not sum compensation rates.",

        "Do not treat Decimal conversion as recovery of original precision.",

        "Do not silently replace missing monetary amounts with zero.",

        "Keep exact reconciliation separate from tolerance-based comparison.",

        "Do not approve payroll formulas solely from matching values.",

        "Do not automatically approve payroll line category mappings.",

        "Do not infer actual payment amounts from payment reference records.",

        "Distinguish missing payment references from confirmed unpaid payroll.",

        "Do not infer historical payroll completeness from period continuity.",

        "Preserve recorded payroll cost center references.",

        "Do not substitute current employee cost center for historical payroll allocation.",

        "Prevent payroll register-to-line join multiplication.",

        "Do not combine overlapping workforce hours.",

        "Keep commission accruals, adjustments and payments separate.",

        "Do not add commissions to payroll without overlap validation.",

        "Do not certify payroll-to-finance reconciliation without posting evidence.",

        "Do not approve relationships solely from normalized identifier matches.",

        "Do not create foreign keys during assessment.",

        "Do not export employee-level compensation records.",

        "Do not export direct personal identifiers.",

        "Treat employee identifiers as restricted information.",

        "Keep payroll diagnostic reports internal.",

        "Do not upload restricted payroll data to GitHub.",

        "Operating system permissions remain unverified.",

        "No compensation policy approval is granted.",

        "No statutory payroll compliance certification is granted.",

        "No business KPI certification is granted.",

        "No public release approval is granted."
    ]

    for index, rule in enumerate(rules, start=1):

        GOVERNANCE.append({

            "Rule_ID": f"PAY45A2_GOV_{index:03d}",

            "Rule": rule,

            "Business_Approval_Completed": False,

            "Public_Release_Approved": False
        })

# ============================================================
# 22. CONSOLIDATED VALIDATION
# ============================================================

def consolidate():

    checks = [

        (
            "Historical evidence",
            17,
            len(EVIDENCE)
        ),

        (
            "Metadata corrections",
            7,
            len(METADATA_CORRECTIONS)
        ),

        (
            "Numerical fields",
            64,
            len(NUMERIC_VALIDATION)
        ),

        (
            "Unmatched relationship investigations",
            11,
            len(RELATIONSHIP_VALIDATION)
        ),

        (
            "Candidate analytical grains",
            11,
            len(GRAIN_VALIDATION)
        ),

        (
            "Payroll calendar diagnostics",
            2,
            len(PERIOD_VALIDATION)
        ),

        (
            "Candidate SQL designs",
            18,
            len(DESIGN_REGISTER)
        ),

        (
            "Governance rules",
            35,
            len(GOVERNANCE)
        )
    ]

    for description, expected, actual in checks:

        require(
            "Consolidation",
            description,
            expected,
            actual
        )

    require(
        "Consolidation",
        "Payroll line categories identified",
        True,
        bool(LINE_PROFILES)
    )

    require(
        "Consolidation",
        "Formula diagnostics completed",
        True,
        len(FORMULA_VALIDATION) >= 4
    )

    require(
        "Governance",
        "Approved SQL designs",
        0,
        sum(
            row["Final_Design_Approved"]
            for row in DESIGN_REGISTER
        )
    )

    require(
        "Governance",
        "Certified business KPIs",
        0,
        sum(
            row["Business_KPI_Certified"]
            for row in DESIGN_REGISTER
        )
    )

# ============================================================
# 23. REPORT GENERATION
# ============================================================

def generate_reports():

    log("[15/15] Generating supplementary validation reports")

    registry = {

        "891_payroll_supplementary_evidence.csv":
            EVIDENCE,

        "892_payroll_metadata_corrections.csv":
            METADATA_CORRECTIONS,

        "893_payroll_numeric_monetary_validation.csv":
            NUMERIC_VALIDATION,

        "894_payroll_relationship_investigation.csv":
            RELATIONSHIP_VALIDATION,

        "895_payroll_grain_validation.csv":
            GRAIN_VALIDATION,

        "896_payroll_calendar_validation.csv":
            PERIOD_VALIDATION,

        "897_payroll_formula_reconciliation.csv":
            FORMULA_VALIDATION,

        "898_payroll_line_type_profiles.csv":
            LINE_PROFILES,

        "899_payroll_payment_coverage.csv":
            PAYMENT_VALIDATION,

        "900_payroll_liability_validation.csv":
            LIABILITY_VALIDATION,

        "901_payroll_workforce_integration.csv":
            WORKFORCE_VALIDATION,

        "902_payroll_finance_integration.csv":
            FINANCE_VALIDATION,

        "903_payroll_commission_validation.csv":
            COMMISSION_VALIDATION,

        "904_payroll_sql_design_feasibility.csv":
            DESIGN_REGISTER,

        "905_payroll_supplementary_governance.csv":
            GOVERNANCE,

        "906_payroll_database_preservation.csv":
            PRESERVATION,

        "907_payroll_supplementary_controls.csv":
            CONTROLS,

        "908_payroll_supplementary_events.csv":
            EVENTS
    }

    hashes = {}

    for filename, records in registry.items():

        path = write_csv(filename, records)

        hashes[filename] = sha256_file(path)

    return hashes

# ============================================================
# 24. FINAL SUMMARY
# ============================================================

def build_summary(report_hashes):

    passed = sum(

        row["Status"] == "PASS"

        for row in CONTROLS
    )

    failed = sum(

        row["Status"] == "FAIL"

        for row in CONTROLS
    )

    databases_unchanged = (

        len(PRESERVATION) == 7

        and all(

            row["Unchanged"]

            for row in PRESERVATION
        )
    )

    historical_controls = [

        row

        for row in CONTROLS

        if row["Category"] == "Historical Preservation"
    ]

    evidence_preserved = (

        len(EVIDENCE) == 17

        and len(historical_controls) == 17

        and all(

            row["Status"] == "PASS"

            for row in historical_controls
        )
    )

    monetary = [

        row

        for row in NUMERIC_VALIDATION

        if row["Classification"].startswith("MONETARY")
    ]

    numeric = [

        row

        for row in NUMERIC_VALIDATION

        if row["Classification"] == "NUMERIC"
    ]

    invalid_monetary = sum(

        row["Invalid_Numeric_Values"]

        for row in monetary
    )

    invalid_numeric = sum(

        row["Invalid_Numeric_Values"]

        for row in numeric
    )

    gross_net = next(

        (

            row

            for row in FORMULA_VALIDATION

            if row["Formula"] == "GROSS_TO_NET"
        ),

        {}
    )

    assessment_passed = (

        EXECUTION_ERROR is None

        and failed == 0

        and databases_unchanged

        and evidence_preserved

        and len(NUMERIC_VALIDATION) == 64

        and len(RELATIONSHIP_VALIDATION) == 11

        and len(GRAIN_VALIDATION) == 11

        and len(DESIGN_REGISTER) == 18

        and len(report_hashes) == 18
    )

    return {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": SCRIPT_VERSION,

        "Previous_Run_ID": PREVIOUS_RUN_ID,

        "Previous_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Historical_Evidence_Preserved":
            evidence_preserved,

        "Metadata_Changes":
            len(METADATA_CORRECTIONS),

        "Historical_Classification_Exceptions_Addressed":
            sum(

                row["Historical_Invalid_Values"]

                for row in METADATA_CORRECTIONS
            ),

        "Revised_Monetary_Fields":
            len(monetary),

        "Revised_Other_Numerical_Fields":
            len(numeric),

        "Total_Numerical_Fields_Validated":
            len(NUMERIC_VALIDATION),

        "Monetary_Value_Positions_Assessed":
            sum(row["Rows"] for row in monetary),

        "Monetary_Null_Values":
            sum(row["Null_Values"] for row in monetary),

        "Monetary_Blank_Values":
            sum(row["Blank_Values"] for row in monetary),

        "Invalid_Monetary_Values":
            invalid_monetary,

        "Invalid_Other_Numerical_Values":
            invalid_numeric,

        "Monetary_Noninteger_Values":
            sum(
                row["Noninteger_Values"]
                for row in monetary
            ),

        "Unmatched_Relationships_Investigated":
            len(RELATIONSHIP_VALIDATION),

        "Historical_Relationship_Count_Agreements":
            sum(

                row["Historical_Count_Agreement"]

                for row in RELATIONSHIP_VALIDATION
            ),

        "Normalized_Reference_Recoveries":
            sum(

                row["Unique_Normalized_Recovery"]

                for row in RELATIONSHIP_VALIDATION
            ),

        "Remaining_Unmatched_References":
            sum(

                row["Remaining_Unmatched"]

                for row in RELATIONSHIP_VALIDATION
            ),

        "Analytical_Grains_Assessed":
            len(GRAIN_VALIDATION),

        "Unique_Complete_Grains":
            sum(

                row["Technically_Unique_And_Complete"]

                for row in GRAIN_VALIDATION
            ),

        "Payroll_Calendar_Diagnostics":
            len(PERIOD_VALIDATION),

        "Payroll_Line_Types_Identified":
            len(LINE_PROFILES),

        "Formula_Diagnostics":
            len(FORMULA_VALIDATION),

        "Gross_To_Net_Rows_Assessed":
            gross_net.get("Rows_Assessed", 0),

        "Gross_To_Net_Exact_Matches":
            gross_net.get("Exact_Matches", 0),

        "Gross_To_Net_Within_Tolerance":
            gross_net.get(
                "Nonexact_Within_Tolerance",
                0
            ),

        "Gross_To_Net_Differences_Outside_Tolerance":
            gross_net.get(
                "Differences_Outside_Tolerance",
                0
            ),

        "Gross_To_Net_Missing_Or_Invalid_Inputs":
            gross_net.get(
                "Missing_Or_Invalid_Inputs",
                0
            ),

        "Gross_To_Net_Full_Exact_Reconciliation":
            gross_net.get(
                "Full_Exact_Reconciliation",
                False
            ),

        "Payment_Coverage_Diagnostics":
            len(PAYMENT_VALIDATION),

        "Liability_Diagnostics":
            len(LIABILITY_VALIDATION),

        "Workforce_Integration_Diagnostics":
            len(WORKFORCE_VALIDATION),

        "Finance_Integration_Diagnostics":
            len(FINANCE_VALIDATION),

        "Commission_Diagnostics":
            len(COMMISSION_VALIDATION),

        "Candidate_SQL_Designs":
            len(DESIGN_REGISTER),

        "Governance_Rules":
            len(GOVERNANCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed": passed,

        "Controls_Failed": failed,

        "Database_SHA256_Before":
            BEFORE_HASHES,

        "Database_SHA256_After":
            AFTER_HASHES,

        "All_Databases_Unchanged":
            databases_unchanged,

        "Source_Data_Modifications": 0,

        "SQL_Views_Created": 0,

        "SQL_Definitions_Modified": False,

        "New_Foreign_Keys_Created": 0,

        "Employee_Level_Personal_Records_Exported": 0,

        "Employee_Level_Compensation_Records_Exported": 0,

        "Approved_Payroll_Relationships": 0,

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Monetary_Unit_Confirmed": False,

        "Full_Monetary_Precision_Certified": False,

        "Gross_To_Net_Business_Formula_Approved": False,

        "Payroll_Line_Type_Mapping_Approved": False,

        "Actual_Payment_Amount_Certified": False,

        "Employer_Labor_Cost_Certified": False,

        "Payroll_To_Finance_Reconciliation_Certified": False,

        "Payroll_Period_Completeness_Confirmed": False,

        "Historical_Compensation_Completeness_Confirmed": False,

        "Commission_Payroll_Overlap_Resolved": False,

        "Compensation_Approved": False,

        "Statutory_Payroll_Compliance_Certified": False,

        "Operating_System_Access_Permissions_Verified": False,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Production_Database_Promoted": False,

        "Final_Payroll_SQL_Design_Approved": False,

        "Payroll_Supplementary_Validation_Passed":
            assessment_passed,

        "Ready_For_Script_45B_Design_Review":
            assessment_passed,

        "Ready_For_Unconditional_SQL_Development":
            False,

        "Execution_Error": EXECUTION_ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2
            ),

        "Run_Archive": str(RUN_ARCHIVE),

        "Report_SHA256": report_hashes
    }

# ============================================================
# 25. MAIN EXECUTION
# ============================================================

def main():

    global CONNECTION
    global EXECUTION_ERROR

    RUN_ARCHIVE.mkdir(

        parents=True,

        exist_ok=False
    )

    print("=" * 75)

    print("PAYROLL SUPPLEMENTARY VALIDATION")

    print("=" * 75)

    print("Run ID:", RUN_ID)

    print("Script version:", SCRIPT_VERSION)

    print("Previous run:", PREVIOUS_RUN_ID)

    print("Database access: READ ONLY")

    print("Employee compensation export: PROHIBITED")

    print("Currency assumptions: PROHIBITED")

    print("Business approval: NOT GRANTED")

    print("=" * 75)

    try:

        verify_databases_before()

        verify_previous_assessment()

        CONNECTION = connect_read_only()

        assess_inventory(CONNECTION)

        registry = build_numeric_registry()

        # Use expanded Decimal precision for intermediate
        # arithmetic. Original source precision remains
        # unconfirmed.

        with localcontext() as context:

            context.prec = 80

            validate_numeric_registry(
                CONNECTION,
                registry
            )

            validate_unmatched_relationships(
                CONNECTION
            )

            validate_payroll_grains(
                CONNECTION
            )

            validate_payroll_calendar(
                CONNECTION
            )

            validate_payroll_register(
                CONNECTION
            )

            validate_payroll_lines(
                CONNECTION
            )

            validate_payments_and_liabilities(
                CONNECTION
            )

            assess_workforce_integration(
                CONNECTION
            )

            assess_financial_integration(
                CONNECTION
            )

            validate_commissions(
                CONNECTION
            )

        build_design_register()

        build_governance()

        consolidate()

    except Exception as error:

        EXECUTION_ERROR = (

            f"{type(error).__name__}: {error}"
        )

        log(
            f"EXECUTION ERROR: {EXECUTION_ERROR}"
        )

        control(
            "Execution",
            "Supplementary validation completed",
            True,
            False
        )

    finally:

        if CONNECTION is not None:

            try:

                CONNECTION.rollback()

            finally:

                CONNECTION.close()

                CONNECTION = None

        verify_evidence_after()

        verify_databases_after()

    report_hashes = generate_reports()

    summary = build_summary(report_hashes)

    summary_path = write_json(

        "909_payroll_supplementary_summary.json",

        summary
    )

    summary_hash = sha256_file(summary_path)

    print()

    print("=" * 75)

    print("PAYROLL SUPPLEMENTARY VALIDATION COMPLETION")

    print("=" * 75)

    for key, value in summary.items():

        if key in (

            "Database_SHA256_Before",

            "Database_SHA256_After",

            "Report_SHA256"
        ):

            continue

        print(

            key.replace("_", " ") + ":",

            value
        )

    print("Summary SHA256:", summary_hash)

    print("=" * 75)

    print()

    print("FINAL SUMMARY JSON")

    print(

        json.dumps(

            summary,

            indent=2,

            ensure_ascii=False,

            default=str
        )
    )

    print("=" * 75)

    if summary["Payroll_Supplementary_Validation_Passed"]:

        print("PAYROLL SUPPLEMENTARY VALIDATION PASSED.")

        print("READY FOR SCRIPT 45B DESIGN REVIEW.")

        print("UNCONDITIONAL SQL DEVELOPMENT NOT APPROVED.")

    else:

        print("PAYROLL SUPPLEMENTARY VALIDATION FAILED.")

        print("REVIEW VALIDATION CONTROLS BEFORE PROCEEDING.")

        raise SystemExit(1)

if __name__ == "__main__":

    main()