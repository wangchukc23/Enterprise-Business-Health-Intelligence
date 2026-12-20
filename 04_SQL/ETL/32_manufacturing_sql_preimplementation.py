
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
=======================================================================
Stage 4.7.5.3
Script 32: Manufacturing SQL Preimplementation Validation
Version: 1.0

Purpose:
    1. Verify manufacturing assessment and metric certificates.
    2. Independently reproduce manufacturing benchmarks.
    3. Reconcile monetary assessment coverage.
    4. Validate manufacturing analytical relationships.
    5. Evaluate aggregation and join fanout risks.
    6. Preserve original enterprise KPI definitions.
    7. Prepare manufacturing analytical view specifications.
    8. Investigate manufacturing financial linkage.
    9. Preserve all existing databases and evidence.

Database modifications: None
Source data modifications: None
SQL views created: None
Business KPI certification: None
=======================================================================
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, getcontext, ROUND_HALF_UP
from collections import defaultdict, Counter
from contextlib import closing

import csv
import hashlib
import json
import sqlite3
import traceback
import time
import shutil
import re


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

getcontext().prec = 40

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DATABASE = SQL / "Database"
VALIDATION = SQL / "Validation"
REFERENCE = ROOT / "02_Data" / "Reference"
DOCUMENTATION = ROOT / "09_Documentation"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Manufacturing_Preimplementation_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

DATABASES = {
    "Production":
        DATABASE / "enterprise_business_health.db",

    "Finance Development":
        DATABASE / "Development"
        / "enterprise_business_health_dev.db",

    "Sales Development":
        DATABASE / "Development"
        / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DATABASE / "Development"
        / "enterprise_business_health_procurement_dev.db"
}

ASSESSMENT_CERTIFICATE = (
    VALIDATION
    / "486_manufacturing_data_assessment_certificate.json"
)

METRIC_CERTIFICATE = (
    VALIDATION
    / "510_manufacturing_metric_definition_certificate.json"
)

DOCUMENT_NAME = (
    "Manufacturing_SQL_Implementation_Contract.md"
)

LOG_PATH = (
    ARCHIVE
    / "535_manufacturing_preimplementation_execution.log"
)

ZERO = Decimal("0")
TOLERANCE = Decimal("0.000001")

START_TIME = time.perf_counter()

CONTROLS = []
REVIEWS = []
REPORTS = {}
METRICS = {}
INPUT_HASHES = {}
DATABASE_HASHES = {}

EXPECTED_TABLES = {
    "BillOfMaterial": (83, 7),
    "BillOfMaterialLine": (300, 6),
    "LaborTimeEntry": (68859, 14),
    "MaterialIssue": (19240, 7),
    "MaterialIssueLine": (70126, 7),
    "ProductionCompletion": (17352, 7),
    "ProductionCompletionLine": (17352, 11),
    "Routing": (83, 6),
    "RoutingOperation": (310, 9),
    "WorkCenter": (5, 8),
    "WorkCenterCalendar": (5900, 6),
    "WorkOrder": (13668, 16),
    "WorkOrderClose": (12998, 10),
    "WorkOrderOperation": (50969, 12),
    "WorkOrderOperationSchedule": (52004, 5)
}

MONETARY_FIELDS = {
    "LaborTimeEntry": [
        "HourlyRateUsed",
        "ExtendedLaborCost"
    ],

    "MaterialIssueLine": [
        "ExtendedStandardCost"
    ],

    "ProductionCompletionLine": [
        "ExtendedStandardMaterialCost",
        "ExtendedStandardDirectLaborCost",
        "ExtendedStandardVariableOverheadCost",
        "ExtendedStandardFixedOverheadCost",
        "ExtendedStandardTotalCost"
    ],

    "WorkOrderClose": [
        "MaterialVarianceAmount",
        "DirectLaborVarianceAmount",
        "OverheadVarianceAmount",
        "ConversionVarianceAmount",
        "TotalVarianceAmount"
    ]
}


# =====================================================================
# 2. SUPPORT FUNCTIONS
# =====================================================================

def log(message):

    message = str(message)

    print(message, flush=True)

    with LOG_PATH.open("a", encoding="utf-8") as file:

        file.write(message + "\n")


def section(title):

    log("\n" + "=" * 78)
    log(title)
    log("=" * 78)


def require(control, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": control,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(f"{'PASS' if passed else 'FAIL'}: {control}")

    if details:

        log(f"    {details}")

    if not passed:

        raise RuntimeError(f"{control}: {details}")


def review(category, description, details=""):

    REVIEWS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })

    log(f"REVIEW: {category}: {description}")


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def verify_input(path, expected=None):

    path = Path(path).resolve()

    require(
        f"Input exists: {path.name}",
        path.is_file()
    )

    actual = sha256(path)

    if expected is not None:

        require(
            f"Input checksum verified: {path.name}",
            actual == str(expected).upper()
        )

    INPUT_HASHES[str(path)] = actual

    return actual


def quote(identifier):

    return '"' + str(identifier).replace('"', '""') + '"'


def normalise(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def decimal_value(value):

    if value is None or str(value).strip() == "":

        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def decimal_sum(values):

    total = ZERO

    for value in values:

        value = decimal_value(value)

        if value is not None:

            total += value

    return total


def minor_units(value):

    value = decimal_value(value)

    if value is None:

        return None

    return int(
        (value * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def ratio(numerator, denominator):

    if denominator is None:

        return None

    denominator = Decimal(str(denominator))

    if denominator <= ZERO:

        return None

    return (
        Decimal(str(numerator)) / denominator
    ).quantize(TOLERANCE)


def percentage(numerator, denominator):

    if denominator is None:

        return None

    denominator = Decimal(str(denominator))

    if denominator <= ZERO:

        return None

    return (
        Decimal(str(numerator))
        / denominator
        * Decimal("100")
    ).quantize(TOLERANCE)


def parse_date(value):

    if value is None or str(value).strip() == "":

        return None

    return date.fromisoformat(str(value)[:10])


def serialise(value):

    if isinstance(value, Decimal):

        return format(value, "f")

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    if isinstance(value, Path):

        return str(value)

    return value


def json_default(value):

    result = serialise(value)

    if result is value:

        raise TypeError(
            f"Unsupported JSON value: {type(value)}"
        )

    return result


def save_report(filename, rows):

    REPORTS[filename] = list(rows)

    log(
        f"Prepared report: {filename} "
        f"({len(REPORTS[filename]):,} rows)"
    )


def write_csv(path, rows):

    rows = list(rows)

    columns = list(dict.fromkeys(
        key
        for row in rows
        for key in row
    ))

    if not columns:

        columns = ["Run_ID", "Status"]

    with Path(path).open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()

        for row in rows:

            writer.writerow({
                key: serialise(value)
                for key, value in row.items()
            })


def read_csv(path):

    with Path(path).open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def add_metric(name, value):

    METRICS[name] = serialise(value)

    log(f"{name}: {serialise(value)}")


def fetch_rows(connection, table):

    return [
        dict(row)
        for row in connection.execute(
            f"SELECT * FROM {quote(table)}"
        )
    ]


def group_rows(rows, *keys):

    groups = defaultdict(list)

    for row in rows:

        key = tuple(row[column] for column in keys)

        if len(key) == 1:

            key = key[0]

        groups[key].append(row)

    return groups


def index_rows(rows, key):

    result = {}

    for row in rows:

        value = row[key]

        if value is None or value in result:

            raise ValueError(
                f"Invalid unique key: {key}={value}"
            )

        result[value] = row

    return result


def get_field(row, aliases, default=None):

    lookup = {
        normalise(key): value
        for key, value in row.items()
    }

    for alias in aliases:

        key = normalise(alias)

        if key in lookup:

            return lookup[key]

    return default


def resolve_evidence(filename):

    path = Path(filename)

    if path.is_absolute():

        return path

    candidates = [
        VALIDATION / path,
        ROOT / path,
        DOCUMENTATION / path,
        REFERENCE / path
    ]

    existing = [
        candidate
        for candidate in candidates
        if candidate.is_file()
    ]

    if existing:

        return existing[0]

    return VALIDATION / path


# =====================================================================
# 3. CERTIFICATE AND EVIDENCE VERIFICATION
# =====================================================================

def load_certificate(path, readiness_flag):

    verify_input(path)

    certificate = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    for flag in [
        "Technical_Validation_Passed",
        "Evidence_Publication_Completed",
        "All_Databases_Unchanged",
        readiness_flag
    ]:

        require(
            f"{path.name}: {flag}",
            certificate.get(flag) is True
        )

    require(
        f"{path.name}: no failed controls",
        certificate.get("Validation_Controls_Failed") == 0
    )

    require(
        f"{path.name}: no critical exceptions",
        certificate.get("Critical_Exceptions") == 0
    )

    require(
        f"{path.name}: all controls reconciled",
        certificate.get("Validation_Controls_Assessed")
        == certificate.get("Validation_Controls_Passed")
        and certificate.get(
            "Validation_Controls_Assessed", 0
        ) > 0
    )

    return certificate


def verify_prerequisites():

    section("CERTIFICATE AND HISTORICAL EVIDENCE VERIFICATION")

    assessment = load_certificate(
        ASSESSMENT_CERTIFICATE,
        "Ready_For_Script_31"
    )

    metric = load_certificate(
        METRIC_CERTIFICATE,
        "Ready_For_Script_32"
    )

    require(
        "Manufacturing certificate chain reconciled",
        metric.get("Previous_Assessment_Run_ID")
        == assessment.get("Run_ID")
    )

    evidence = []

    for certificate in [assessment, metric]:

        for register_name in [
            "Input_Evidence_SHA256",
            "Validation_Report_SHA256"
        ]:

            register = certificate.get(register_name, {})

            require(
                f"{certificate['Run_ID']}: "
                f"{register_name} available",
                isinstance(register, dict)
                and bool(register)
            )

            for filename, expected in register.items():

                path = resolve_evidence(filename)

                actual = verify_input(path, expected)

                evidence.append({
                    "Run_ID": RUN_ID,
                    "Certificate_Run_ID":
                        certificate["Run_ID"],
                    "Evidence_Register": register_name,
                    "Evidence": str(path),
                    "SHA256": actual,
                    "Status": "PASS"
                })

    previous_hashes = metric.get(
        "Database_SHA256_After", {}
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not any(
                Path(str(path) + suffix).exists()
                for suffix in [
                    "-wal",
                    "-shm",
                    "-journal"
                ]
            )
        )

        actual = sha256(path)

        expected = previous_hashes.get(name)

        if expected is None:

            expected = previous_hashes.get(str(path))

        require(
            f"{name}: certified checksum preserved",
            expected is not None
            and actual == str(expected).upper()
        )

        DATABASE_HASHES[name] = actual

    document = metric.get(
        "Metric_Definition_Document"
    )

    document_hash = metric.get(
        "Metric_Definition_Document_SHA256"
    )

    require(
        "Previous metric documentation identified",
        bool(document) and bool(document_hash)
    )

    verify_input(
        resolve_evidence(document),
        document_hash
    )

    save_report(
        "511_manufacturing_preimplementation_prerequisites.csv",
        evidence
    )

    add_metric(
        "Previous_Assessment_Run_ID",
        assessment["Run_ID"]
    )

    add_metric(
        "Previous_Metric_Definition_Run_ID",
        metric["Run_ID"]
    )

    return assessment, metric


# =====================================================================
# 4. DATABASE STRUCTURE AND SOURCE VALIDATION
# =====================================================================

def assess_database(connection):

    section("DATABASE STRUCTURE AND SOURCE VALIDATION")

    require(
        "Read-only query protection enabled",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1
    )

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        "SQLite integrity check passed",
        len(integrity) == 1
        and integrity[0][0] == "ok"
    )

    require(
        "No database foreign key violations",
        not connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

    tables = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    views = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    ]

    business_tables = [
        table for table in tables
        if not table.startswith("audit_")
    ]

    require("85 database tables preserved", len(tables) == 85)
    require("82 business tables preserved", len(business_tables) == 82)
    require("48 existing SQL views preserved", len(views) == 48)

    inventory = []

    enterprise_records = 0
    enterprise_columns = 0
    enterprise_primary_keys = 0
    enterprise_foreign_keys = 0

    for table in business_tables:

        count = connection.execute(
            f"SELECT COUNT(*) FROM {quote(table)}"
        ).fetchone()[0]

        columns = connection.execute(
            f"PRAGMA table_info({quote(table)})"
        ).fetchall()

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        pk_columns = [
            row["name"]
            for row in columns
            if row["pk"] > 0
        ]

        fk_count = len({
            row["id"]
            for row in foreign_keys
        })

        enterprise_records += count
        enterprise_columns += len(columns)
        enterprise_primary_keys += bool(pk_columns)
        enterprise_foreign_keys += fk_count

        if table in EXPECTED_TABLES:

            require(
                f"{table}: source count and schema reconciled",
                (count, len(columns))
                == EXPECTED_TABLES[table]
            )

        inventory.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Records": count,
            "Columns": len(columns),
            "Primary_Key": "|".join(pk_columns),
            "Foreign_Keys": fk_count,
            "Manufacturing_Table":
                table in EXPECTED_TABLES
        })

    require(
        "Enterprise source records preserved",
        enterprise_records == 2270230
    )

    require(
        "Enterprise source attributes preserved",
        enterprise_columns == 922
    )

    require(
        "Enterprise primary keys preserved",
        enterprise_primary_keys == 82
    )

    require(
        "Enterprise foreign keys preserved",
        enterprise_foreign_keys == 98
    )

    data = {
        table: fetch_rows(connection, table)
        for table in EXPECTED_TABLES
    }

    require(
        "329249 manufacturing records available",
        sum(len(rows) for rows in data.values())
        == 329249
    )

    save_report(
        "512_manufacturing_preimplementation_source_validation.csv",
        inventory
    )

    add_metric("Enterprise_Tables", len(tables))
    add_metric("Enterprise_Records", enterprise_records)
    add_metric("Enterprise_Attributes", enterprise_columns)
    add_metric("Enterprise_Primary_Keys", enterprise_primary_keys)
    add_metric("Enterprise_Foreign_Keys", enterprise_foreign_keys)
    add_metric("Existing_SQL_Views", len(views))
    add_metric("Manufacturing_Tables", len(data))
    add_metric("Manufacturing_Records", 329249)

    return data, tables, views


# =====================================================================
# 5. INDEPENDENT MONETARY PRECISION
# =====================================================================

def assess_monetary_precision(connection):

    section("INDEPENDENT MONETARY PRECISION VALIDATION")

    previous_path = (
        VALIDATION
        / "490_manufacturing_monetary_precision.csv"
    )

    verify_input(previous_path)

    previous = {
        (row["Table"], row["Column"]): row
        for row in read_csv(previous_path)
    }

    reports = []

    total_values = 0
    total_mismatches = 0

    for table, fields in MONETARY_FIELDS.items():

        for field in fields:

            column = quote(field)

            sql = f"""
                SELECT
                    {column} AS Source_Value,
                    CAST(
                        ROUND(
                            CAST({column} AS REAL) * 100,
                            0
                        ) AS INTEGER
                    ) AS SQLite_Minor
                FROM {quote(table)}
            """

            exact_total = ZERO
            minor_total = 0
            populated = 0
            missing = 0
            mismatches = 0
            maximum_scale = 0
            maximum_minor = 0

            for row in connection.execute(sql):

                source = decimal_value(
                    row["Source_Value"]
                )

                if source is None:

                    missing += 1

                    if row["SQLite_Minor"] is not None:

                        mismatches += 1

                    continue

                populated += 1

                expected_minor = minor_units(source)

                exact_total += source
                minor_total += expected_minor

                maximum_minor = max(
                    maximum_minor,
                    abs(expected_minor)
                )

                maximum_scale = max(
                    maximum_scale,
                    max(0, -source.as_tuple().exponent)
                )

                if expected_minor != row["SQLite_Minor"]:

                    mismatches += 1

            historical = previous[(table, field)]

            require(
                f"{table}.{field}: populated count reconciled",
                populated
                == int(historical["Populated_Values"])
            )

            require(
                f"{table}.{field}: exact decimal total reconciled",
                exact_total
                == Decimal(historical["Exact_Decimal_Total"])
            )

            require(
                f"{table}.{field}: minor-unit total reconciled",
                minor_total
                == int(historical["Rounded_Minor_Unit_Total"])
            )

            require(
                f"{table}.{field}: SQLite conversion exact",
                mismatches == 0
            )

            safe_bound = maximum_minor * populated

            require(
                f"{table}.{field}: integer aggregation safe",
                safe_bound <= 9223372036854775807
            )

            reports.append({
                "Run_ID": RUN_ID,
                "Table": table,
                "Column": field,
                "Populated_Values": populated,
                "Null_Values": missing,
                "Maximum_Decimal_Scale": maximum_scale,
                "Exact_Decimal_Total": exact_total,
                "Minor_Unit_Total": minor_total,
                "Conversion_Mismatches": mismatches,
                "Conservative_Integer_Bound": safe_bound,
                "Rate_Field": field == "HourlyRateUsed",
                "Additive_Measure": field != "HourlyRateUsed",
                "Currency_Confirmed": False,
                "Status": "PASS"
            })

            total_values += populated
            total_mismatches += mismatches

    require(
        "13 monetary candidates independently validated",
        len(reports) == 13
    )

    require(
        "Script 31 monetary value count reconciled",
        total_values == 359594
    )

    save_report(
        "513_manufacturing_monetary_precision_validation.csv",
        reports
    )

    add_metric("Monetary_Fields_Validated", len(reports))
    add_metric("Monetary_Values_Validated", total_values)
    add_metric("Monetary_Conversion_Mismatches", total_mismatches)

    return reports


# =====================================================================
# 6. MONETARY COVERAGE CONTINUITY
# =====================================================================

def reconcile_monetary_coverage(assessment, current):

    section("MONETARY ASSESSMENT COVERAGE CONTINUITY")

    historical_total = 308087
    current_total = sum(
        row["Populated_Values"]
        for row in current
    )

    candidates = []

    # Inspect actual Script 30 report headers rather than
    # assuming a specific monetary assessment filename.

    for path in sorted(VALIDATION.glob("*.csv")):

        prefix = path.name.split("_", 1)[0]

        if not prefix.isdigit():

            continue

        if not 470 <= int(prefix) <= 484:

            continue

        with path.open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            headers = reader.fieldnames or []

        normalised = {
            normalise(header)
            for header in headers
        }

        has_table = bool(
            normalised.intersection({
                "table",
                "tablename",
                "sourcetable"
            })
        )

        has_column = bool(
            normalised.intersection({
                "column",
                "columnname",
                "attributename",
                "attribute"
            })
        )

        if has_table and has_column:

            candidates.append(path)

    historical_profiles = {}

    for path in candidates:

        verify_input(path)

        for row in read_csv(path):

            table = get_field(
                row,
                ["Table", "Table_Name", "Source_Table"]
            )

            column = get_field(
                row,
                [
                    "Column",
                    "Column_Name",
                    "Attribute",
                    "Attribute_Name"
                ]
            )

            if table not in EXPECTED_TABLES:

                continue

            monetary_flag = get_field(
                row,
                [
                    "Potential_Monetary",
                    "Monetary_Candidate",
                    "Is_Monetary_Candidate",
                    "Potential_Monetary_Attribute",
                    "Is_Monetary"
                ]
            )

            explicit_monetary = (
                str(monetary_flag).strip().lower()
                in ["true", "yes", "1"]
            )

            monetary_filename = (
                "monetary" in path.name.lower()
            )

            if not (
                explicit_monetary
                or monetary_filename
            ):

                continue

            count = get_field(
                row,
                [
                    "Numeric_Values_Assessed",
                    "Populated_Values",
                    "Non_Null_Values",
                    "Non_Null_Count",
                    "Valid_Numeric_Values",
                    "Numeric_Values",
                    "Values_Assessed"
                ]
            )

            try:

                count = int(
                    str(count).replace(",", "")
                )

            except (ValueError, TypeError):

                continue

            key = (table, column)

            historical_profiles.setdefault(
                key, []
            ).append({
                "Count": count,
                "Evidence": path.name
            })

    current_index = {
        (row["Table"], row["Column"]): row
        for row in current
    }

    keys = set(historical_profiles) | set(current_index)

    reports = []

    for key in sorted(keys):

        old_records = historical_profiles.get(key, [])

        old_counts = {
            row["Count"]
            for row in old_records
        }

        old_count = (
            next(iter(old_counts))
            if len(old_counts) == 1
            else None
        )

        new_count = (
            current_index[key]["Populated_Values"]
            if key in current_index
            else 0
        )

        reports.append({
            "Run_ID": RUN_ID,
            "Table": key[0],
            "Column": key[1],
            "Script_30_Values": old_count,
            "Script_31_Values": new_count,
            "Difference":
                new_count - old_count
                if old_count is not None
                else None,
            "Script_30_Evidence":
                "|".join(sorted({
                    row["Evidence"]
                    for row in old_records
                })),
            "Historical_Count_Resolved":
                old_count is not None
        })

    historical_reconstructed = sum(
        row["Script_30_Values"]
        for row in reports
        if row["Script_30_Values"] is not None
    )

    resolved = (
        len(historical_profiles) == 13
        and all(
            len({
                record["Count"]
                for record in records
            }) == 1
            for records in historical_profiles.values()
        )
        and historical_reconstructed == historical_total
    )

    if not resolved:

        review(
            "Monetary coverage continuity",
            "Script 30 monetary field coverage could not "
            "be fully reconstructed automatically.",
            "Inspect the field-level evidence before "
            "final manufacturing certification."
        )

    else:

        require(
            "Historical monetary coverage reconciled",
            historical_reconstructed == historical_total
        )

    save_report(
        "514_manufacturing_monetary_coverage_continuity.csv",
        reports
    )

    add_metric(
        "Script_30_Monetary_Values",
        historical_total
    )

    add_metric(
        "Script_31_Monetary_Values",
        current_total
    )

    add_metric(
        "Monetary_Coverage_Difference",
        current_total - historical_total
    )

    add_metric(
        "Historical_Monetary_Fields_Resolved",
        len(historical_profiles)
    )

    add_metric(
        "Historical_Monetary_Coverage_Reconciled",
        resolved
    )


# =====================================================================
# 7. RELATIONSHIP VALIDATION
# =====================================================================

def assess_relationships(connection, tables):

    section("MANUFACTURING RELATIONSHIP VALIDATION")

    declared = set()

    for child in tables:

        for row in connection.execute(
            f"PRAGMA foreign_key_list({quote(child)})"
        ):

            parent = row["table"]

            if (
                child in EXPECTED_TABLES
                or parent in EXPECTED_TABLES
            ):

                declared.add((
                    parent,
                    row["to"],
                    child,
                    row["from"]
                ))

    require(
        "20 declared manufacturing relationships identified",
        len(declared) == 20
    )

    candidates = {
        (
            "WorkOrder", "WorkOrderID",
            "LaborTimeEntry", "WorkOrderID"
        ),
        (
            "WorkOrderOperation", "WorkOrderOperationID",
            "LaborTimeEntry", "WorkOrderOperationID"
        ),
        (
            "WorkCenter", "WorkCenterID",
            "WorkOrderOperationSchedule", "WorkCenterID"
        ),
        (
            "BillOfMaterialLine", "BOMLineID",
            "MaterialIssueLine", "BOMLineID"
        ),
        (
            "RoutingOperation", "RoutingOperationID",
            "WorkOrderOperation", "RoutingOperationID"
        ),
        (
            "Item", "ItemID",
            "BillOfMaterial", "ParentItemID"
        ),
        (
            "Item", "ItemID",
            "BillOfMaterialLine", "ComponentItemID"
        ),
        (
            "Item", "ItemID",
            "Routing", "ParentItemID"
        ),
        (
            "Warehouse", "WarehouseID",
            "MaterialIssue", "WarehouseID"
        ),
        (
            "Warehouse", "WarehouseID",
            "ProductionCompletion", "WarehouseID"
        ),
        (
            "Warehouse", "WarehouseID",
            "WorkCenter", "WarehouseID"
        ),
        (
            "Warehouse", "WarehouseID",
            "WorkOrder", "WarehouseID"
        ),
        (
            "Employee", "EmployeeID",
            "WorkOrder", "ReleasedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "WorkOrder", "ClosedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "LaborTimeEntry", "ApprovedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "MaterialIssue", "IssuedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "ProductionCompletion", "ReceivedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "WorkOrderClose", "ClosedByEmployeeID"
        ),
        (
            "Employee", "EmployeeID",
            "WorkCenter", "ManagerEmployeeID"
        ),
        (
            "PayrollPeriod", "PayrollPeriodID",
            "LaborTimeEntry", "PayrollPeriodID"
        ),
        (
            "TimeClockEntry", "TimeClockEntryID",
            "LaborTimeEntry", "TimeClockEntryID"
        ),
        (
            "SupplyPlanRecommendation",
            "SupplyPlanRecommendationID",
            "WorkOrder",
            "SupplyPlanRecommendationID"
        )
    }

    relationships = declared | candidates

    reports = []

    for parent, parent_key, child, child_key in sorted(
        relationships
    ):

        is_declared = (
            parent, parent_key, child, child_key
        ) in declared

        if parent not in tables or child not in tables:

            review(
                "Relationship candidate",
                "Candidate table unavailable.",
                f"{parent} -> {child}"
            )

            continue

        parent_columns = {
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({quote(parent)})"
            )
        }

        child_columns = {
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({quote(child)})"
            )
        }

        if (
            parent_key not in parent_columns
            or child_key not in child_columns
        ):

            require(
                f"Declared relationship fields available: "
                f"{parent} -> {child}",
                not is_declared
            )

            review(
                "Relationship candidate",
                "Candidate attribute unavailable.",
                f"{parent}.{parent_key} -> "
                f"{child}.{child_key}"
            )

            continue

        parent_rows = connection.execute(f"""
            SELECT
                COUNT(*),
                COUNT({quote(parent_key)}),
                COUNT(DISTINCT {quote(parent_key)})
            FROM {quote(parent)}
        """).fetchone()

        child_rows = connection.execute(f"""
            SELECT
                COUNT(*),
                COUNT({quote(child_key)}),
                COUNT(DISTINCT {quote(child_key)})
            FROM {quote(child)}
        """).fetchone()

        parent_unique = (
            parent_rows[0]
            == parent_rows[1]
            == parent_rows[2]
        )

        orphan_count = connection.execute(f"""
            SELECT COUNT(*)
            FROM {quote(child)} AS c
            WHERE c.{quote(child_key)} IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM {quote(parent)} AS p
                  WHERE p.{quote(parent_key)}
                      = c.{quote(child_key)}
              )
        """).fetchone()[0]

        maximum_children = connection.execute(f"""
            SELECT COALESCE(MAX(n), 0)
            FROM (
                SELECT COUNT(*) AS n
                FROM {quote(child)}
                WHERE {quote(child_key)} IS NOT NULL
                GROUP BY {quote(child_key)}
            )
        """).fetchone()[0]

        technically_valid = (
            parent_unique
            and orphan_count == 0
            and child_rows[1] > 0
        )

        if is_declared:

            require(
                f"Declared relationship reconciled: "
                f"{parent}.{parent_key} -> "
                f"{child}.{child_key}",
                parent_unique and orphan_count == 0
            )

        elif not technically_valid:

            review(
                "Undeclared relationship",
                "Candidate requires further validation.",
                f"{parent} -> {child}; "
                f"Orphans={orphan_count}"
            )

        reports.append({
            "Run_ID": RUN_ID,
            "Parent_Table": parent,
            "Parent_Key": parent_key,
            "Child_Table": child,
            "Child_Key": child_key,
            "Declared_Foreign_Key": is_declared,
            "Parent_Records": parent_rows[0],
            "Parent_Key_Unique": parent_unique,
            "Child_Records": child_rows[0],
            "Populated_Child_Keys": child_rows[1],
            "Null_Child_Keys":
                child_rows[0] - child_rows[1],
            "Distinct_Child_Keys": child_rows[2],
            "Orphans": orphan_count,
            "Maximum_Children_Per_Parent":
                maximum_children,
            "Fanout_Risk": maximum_children > 1,
            "Technically_Valid": technically_valid,
            "New_Foreign_Key_Approved": False
        })

    save_report(
        "515_manufacturing_relationship_validation.csv",
        reports
    )

    add_metric(
        "Declared_Manufacturing_Relationships",
        sum(
            row["Declared_Foreign_Key"]
            for row in reports
        )
    )

    add_metric(
        "Undeclared_Relationships_Assessed",
        sum(
            not row["Declared_Foreign_Key"]
            for row in reports
        )
    )

    add_metric(
        "Relationship_Observations",
        sum(
            row["Populated_Child_Keys"]
            for row in reports
        )
    )

    add_metric(
        "Declared_Relationship_Orphans",
        sum(
            row["Orphans"]
            for row in reports
            if row["Declared_Foreign_Key"]
        )
    )

    add_metric(
        "Relationships_With_Fanout_Risk",
        sum(
            row["Fanout_Risk"]
            for row in reports
        )
    )

    return reports


# =====================================================================
# 8. CROSS-ATTRIBUTE CONSISTENCY
# =====================================================================

def assess_structural_consistency(connection):

    section("MANUFACTURING CROSS-ATTRIBUTE CONSISTENCY")

    checks = [
        (
            "Production completion item",
            """
            SELECT COUNT(*)
            FROM ProductionCompletionLine AS l
            JOIN ProductionCompletion AS h
              ON h.ProductionCompletionID
               = l.ProductionCompletionID
            JOIN WorkOrder AS w
              ON w.WorkOrderID = h.WorkOrderID
            WHERE l.ItemID IS NOT w.ItemID
            """
        ),
        (
            "Material BOM alignment",
            """
            SELECT COUNT(*)
            FROM MaterialIssueLine AS l
            JOIN MaterialIssue AS h
              ON h.MaterialIssueID = l.MaterialIssueID
            JOIN WorkOrder AS w
              ON w.WorkOrderID = h.WorkOrderID
            LEFT JOIN BillOfMaterialLine AS b
              ON b.BOMLineID = l.BOMLineID
            WHERE b.BOMLineID IS NULL
               OR b.BOMID IS NOT w.BOMID
            """
        ),
        (
            "Material component alignment",
            """
            SELECT COUNT(*)
            FROM MaterialIssueLine AS l
            LEFT JOIN BillOfMaterialLine AS b
              ON b.BOMLineID = l.BOMLineID
            WHERE b.BOMLineID IS NULL
               OR b.ComponentItemID IS NOT l.ItemID
            """
        ),
        (
            "Labour operation work order alignment",
            """
            SELECT COUNT(*)
            FROM LaborTimeEntry AS l
            JOIN WorkOrderOperation AS o
              ON o.WorkOrderOperationID
               = l.WorkOrderOperationID
            WHERE l.WorkOrderID IS NOT o.WorkOrderID
            """
        ),
        (
            "Schedule work centre alignment",
            """
            SELECT COUNT(*)
            FROM WorkOrderOperationSchedule AS s
            JOIN WorkOrderOperation AS o
              ON o.WorkOrderOperationID
               = s.WorkOrderOperationID
            WHERE s.WorkCenterID IS NOT o.WorkCenterID
            """
        ),
        (
            "Work order BOM parent item alignment",
            """
            SELECT COUNT(*)
            FROM WorkOrder AS w
            JOIN BillOfMaterial AS b
              ON b.BOMID = w.BOMID
            WHERE w.ItemID IS NOT b.ParentItemID
            """
        ),
        (
            "Work order routing parent item alignment",
            """
            SELECT COUNT(*)
            FROM WorkOrder AS w
            JOIN Routing AS r
              ON r.RoutingID = w.RoutingID
            WHERE w.ItemID IS NOT r.ParentItemID
            """
        ),
        (
            "Operation routing alignment",
            """
            SELECT COUNT(*)
            FROM WorkOrderOperation AS o
            JOIN WorkOrder AS w
              ON w.WorkOrderID = o.WorkOrderID
            LEFT JOIN RoutingOperation AS r
              ON r.RoutingOperationID
               = o.RoutingOperationID
            WHERE r.RoutingOperationID IS NULL
               OR r.RoutingID IS NOT w.RoutingID
            """
        )
    ]

    reports = []

    for name, sql in checks:

        mismatches = connection.execute(sql).fetchone()[0]

        reports.append({
            "Run_ID": RUN_ID,
            "Consistency_Check": name,
            "Mismatches": mismatches,
            "Status": "PASS" if mismatches == 0 else "REVIEW"
        })

        if mismatches:

            review(
                "Structural consistency",
                name,
                mismatches
            )

    save_report(
        "516_manufacturing_structural_consistency.csv",
        reports
    )

    add_metric(
        "Structural_Consistency_Checks",
        len(reports)
    )

    add_metric(
        "Structural_Consistency_Mismatches",
        sum(row["Mismatches"] for row in reports)
    )


# =====================================================================
# 9. INDEPENDENT PRODUCTION RECONCILIATION
# =====================================================================

def assess_production(connection):

    section("INDEPENDENT PRODUCTION BENCHMARKS")

    rows = connection.execute("""
        SELECT
            w.WorkOrderID,
            w.ItemID,
            w.PlannedQuantity,
            w.Status,
            w.ReleasedDate,
            w.DueDate,
            w.CompletedDate,
            l.ProductionCompletionLineID,
            l.ItemID AS CompletionItemID,
            l.QuantityCompleted
        FROM WorkOrder AS w
        LEFT JOIN ProductionCompletion AS h
          ON h.WorkOrderID = w.WorkOrderID
        LEFT JOIN ProductionCompletionLine AS l
          ON l.ProductionCompletionID
           = h.ProductionCompletionID
        ORDER BY w.WorkOrderID
    """).fetchall()

    groups = defaultdict(list)

    for row in rows:

        groups[row["WorkOrderID"]].append(dict(row))

    reports = []

    fully_produced = 0
    partial = 0
    no_completion = 0

    eligible_schedule = 0
    on_time = 0
    late = 0

    valid_cycles = []
    negative_cycles = []

    for order_id, group in groups.items():

        order = group[0]

        planned = decimal_value(
            order["PlannedQuantity"]
        )

        lines = [
            row for row in group
            if row["ProductionCompletionLineID"] is not None
        ]

        matching = [
            row for row in lines
            if row["CompletionItemID"] == order["ItemID"]
        ]

        if not lines:

            completed = ZERO

        elif not matching:

            completed = None

        elif any(
            decimal_value(row["QuantityCompleted"]) is None
            for row in matching
        ):

            completed = None

        else:

            completed = decimal_sum(
                row["QuantityCompleted"]
                for row in matching
            )

        if (
            planned is None
            or planned <= ZERO
            or completed is None
            or completed < ZERO
        ):

            classification = "INDETERMINATE"

        elif completed >= planned:

            classification = "FULL_OR_OVER"
            fully_produced += 1

        elif completed == ZERO:

            classification = "NO_COMPLETION"
            no_completion += 1

        else:

            classification = "PARTIAL"
            partial += 1

        released = parse_date(order["ReleasedDate"])
        due = parse_date(order["DueDate"])
        finished = parse_date(order["CompletedDate"])

        cycle = (
            (finished - released).days
            if released and finished
            else None
        )

        if cycle is not None:

            if cycle < 0:

                negative_cycles.append({
                    "Run_ID": RUN_ID,
                    "WorkOrderID": order_id,
                    "Status": order["Status"],
                    "Released_Date": released,
                    "Due_Date": due,
                    "Completed_Date": finished,
                    "Cycle_Days": cycle,
                    "Excluded_From_Cycle_Benchmark": True,
                    "Source_Modified": False
                })

            else:

                valid_cycles.append(cycle)

        schedule_eligible = (
            finished is not None
            and due is not None
            and (
                released is None
                or finished >= released
            )
        )

        if schedule_eligible:

            eligible_schedule += 1

            if finished <= due:

                on_time += 1

            else:

                late += 1

        reports.append({
            "Run_ID": RUN_ID,
            "WorkOrderID": order_id,
            "ItemID": order["ItemID"],
            "Status": order["Status"],
            "Planned_Quantity": planned,
            "Recorded_Completed_Quantity": completed,
            "Quantity_Classification": classification,
            "Schedule_Eligible": schedule_eligible,
            "On_Time":
                finished <= due
                if schedule_eligible else None,
            "Cycle_Days": cycle,
            "Completion_Lines": len(lines)
        })

    require(
        "Independent work order population reconciled",
        len(reports) == 13668
    )

    require(
        "Production completion line coverage reconciled",
        sum(row["Completion_Lines"] for row in reports)
        == 17352
    )

    save_report(
        "517_manufacturing_production_reconciliation.csv",
        reports
    )

    save_report(
        "518_manufacturing_date_sequence_exceptions.csv",
        negative_cycles
    )

    if negative_cycles:

        review(
            "Production date sequence",
            "Invalid production cycles excluded from "
            "the cycle-time benchmark.",
            len(negative_cycles)
        )

    results = {
        "Work_Orders": len(reports),
        "Fully_Produced_Orders": fully_produced,
        "Partially_Produced_Orders": partial,
        "Orders_With_No_Completion": no_completion,
        "Work_Orders_Meeting_Planned_Quantity_Pct":
            percentage(fully_produced, len(reports)),
        "Schedule_Eligible_Orders": eligible_schedule,
        "On_Time_Completed_Orders": on_time,
        "Late_Completed_Orders": late,
        "On_Time_Production_Completion_Pct":
            percentage(on_time, eligible_schedule),
        "Average_Production_Cycle_Days":
            ratio(sum(valid_cycles), len(valid_cycles)),
        "Negative_Production_Cycles": len(negative_cycles)
    }

    return results


# =====================================================================
# 10. INDEPENDENT LABOUR RECONCILIATION
# =====================================================================

def assess_labor(connection):

    section("INDEPENDENT LABOUR BENCHMARKS")

    reports = []

    rows = connection.execute("""
        SELECT
            WorkOrderID,
            LaborTimeEntryID,
            RegularHours,
            OvertimeHours,
            ExtendedLaborCost
        FROM LaborTimeEntry
        ORDER BY WorkOrderID
    """)

    groups = defaultdict(list)

    for row in rows:

        groups[row["WorkOrderID"]].append(dict(row))

    regular_total = ZERO
    overtime_total = ZERO
    cost_total = ZERO
    missing = 0

    for order_id, group in groups.items():

        regular = decimal_sum(
            row["RegularHours"]
            for row in group
        )

        overtime = decimal_sum(
            row["OvertimeHours"]
            for row in group
        )

        cost = decimal_sum(
            row["ExtendedLaborCost"]
            for row in group
        )

        incomplete = sum(
            decimal_value(row["RegularHours"]) is None
            or decimal_value(row["OvertimeHours"]) is None
            for row in group
        )

        regular_total += regular
        overtime_total += overtime
        cost_total += cost
        missing += incomplete

        reports.append({
            "Run_ID": RUN_ID,
            "WorkOrderID": order_id,
            "Labor_Entries": len(group),
            "Regular_Hours": regular,
            "Overtime_Hours": overtime,
            "Recorded_Labor_Cost": cost,
            "Incomplete_Hour_Entries": incomplete
        })

    require(
        "All labour entries independently reconciled",
        sum(row["Labor_Entries"] for row in reports)
        == 68859
    )

    save_report(
        "519_manufacturing_labor_reconciliation.csv",
        reports
    )

    return {
        "Recorded_Regular_Hours": regular_total,
        "Recorded_Overtime_Hours": overtime_total,
        "Recorded_Labor_Cost": cost_total,
        "Labor_Entries_With_Missing_Hours": missing,
        "Overtime_Share_Pct": percentage(
            overtime_total,
            regular_total + overtime_total
        )
    }


# =====================================================================
# 11. INDEPENDENT CAPACITY RECONCILIATION
# =====================================================================

def assess_capacity(connection):

    section("INDEPENDENT CAPACITY BENCHMARKS")

    calendar = defaultdict(list)
    schedule = defaultdict(list)

    for row in connection.execute("""
        SELECT
            WorkCenterID,
            CalendarDate,
            AvailableHours
        FROM WorkCenterCalendar
    """):

        key = (
            row["WorkCenterID"],
            row["CalendarDate"]
        )

        calendar[key].append(
            decimal_value(row["AvailableHours"])
        )

    for row in connection.execute("""
        SELECT
            s.WorkCenterID,
            s.ScheduleDate,
            s.ScheduledHours,
            o.WorkCenterID AS OperationWorkCenterID
        FROM WorkOrderOperationSchedule AS s
        JOIN WorkOrderOperation AS o
          ON o.WorkOrderOperationID
           = s.WorkOrderOperationID
    """):

        key = (
            row["WorkCenterID"],
            row["ScheduleDate"]
        )

        schedule[key].append({
            "Hours": decimal_value(row["ScheduledHours"]),
            "Consistent":
                row["WorkCenterID"]
                == row["OperationWorkCenterID"]
        })

    reports = []

    total_available = ZERO
    total_scheduled = ZERO

    eligible = 0
    overloaded = 0
    unmatched = 0
    duplicate_days = 0

    for key in sorted(
        set(calendar) | set(schedule),
        key=str
    ):

        calendar_values = calendar.get(key, [])
        schedule_values = schedule.get(key, [])

        if len(calendar_values) > 1:

            duplicate_days += 1

        if not calendar_values and schedule_values:

            unmatched += 1

        available = (
            calendar_values[0]
            if len(calendar_values) == 1
            else None
        )

        scheduled = (
            sum(
                (row["Hours"] for row in schedule_values),
                ZERO
            )
            if all(
                row["Hours"] is not None
                for row in schedule_values
            )
            else None
        )

        valid = (
            available is not None
            and available >= ZERO
            and scheduled is not None
            and scheduled >= ZERO
            and all(
                row["Consistent"]
                for row in schedule_values
            )
        )

        if valid:

            eligible += 1
            total_available += available
            total_scheduled += scheduled

            if scheduled > available:

                overloaded += 1

        reports.append({
            "Run_ID": RUN_ID,
            "WorkCenterID": key[0],
            "Calendar_Date": key[1],
            "Calendar_Records": len(calendar_values),
            "Schedule_Records": len(schedule_values),
            "Available_Hours": available,
            "Scheduled_Hours": scheduled,
            "Eligible": valid,
            "Overload_Hours":
                max(scheduled - available, ZERO)
                if valid else None,
            "Unused_Capacity_Hours":
                max(available - scheduled, ZERO)
                if valid else None
        })

    require(
        "Calendar coverage reconciled",
        sum(row["Calendar_Records"] for row in reports)
        == 5900
    )

    require(
        "Schedule coverage reconciled",
        sum(row["Schedule_Records"] for row in reports)
        == 52004
    )

    save_report(
        "520_manufacturing_capacity_reconciliation.csv",
        reports
    )

    # Distinguish the full calendar horizon from the
    # actual scheduled activity horizon.

    scheduled_dates = [
        parse_date(key[1])
        for key in schedule
        if key[1] is not None
    ]

    start = min(scheduled_dates) if scheduled_dates else None
    end = max(scheduled_dates) if scheduled_dates else None

    period_rows = []

    for row in reports:

        day = parse_date(row["Calendar_Date"])

        if not row["Eligible"] or day is None:

            continue

        if start and end and start <= day <= end:

            period_rows.append(row)

    period_available = decimal_sum(
        row["Available_Hours"]
        for row in period_rows
    )

    period_scheduled = decimal_sum(
        row["Scheduled_Hours"]
        for row in period_rows
    )

    add_metric("Schedule_Horizon_Start", start)
    add_metric("Schedule_Horizon_End", end)

    add_metric(
        "Activity_Horizon_Available_Hours",
        period_available
    )

    add_metric(
        "Activity_Horizon_Scheduled_Hours",
        period_scheduled
    )

    add_metric(
        "Activity_Horizon_Capacity_Load_Pct",
        percentage(
            period_scheduled,
            period_available
        )
    )

    return {
        "Capacity_Eligible_Centre_Days": eligible,
        "Overloaded_Work_Centre_Days": overloaded,
        "Unmatched_Schedule_Days": unmatched,
        "Duplicate_Calendar_Days": duplicate_days,
        "Eligible_Available_Capacity_Hours":
            total_available,
        "Eligible_Scheduled_Load_Hours":
            total_scheduled,
        "Scheduled_Capacity_Load_Pct":
            percentage(total_scheduled, total_available),
        "Capacity_Overload_Day_Pct":
            percentage(overloaded, eligible)
    }


# =====================================================================
# 12. OPERATION SCHEDULE RECONCILIATION
# =====================================================================

def assess_operations(connection):

    section("INDEPENDENT OPERATION SCHEDULE BENCHMARKS")

    rows = connection.execute("""
        SELECT
            WorkOrderOperationID,
            WorkOrderID,
            WorkCenterID,
            Status,
            PlannedEndDate,
            ActualStartDate,
            ActualEndDate
        FROM WorkOrderOperation
    """).fetchall()

    reports = []

    eligible = 0
    on_time = 0

    for row in rows:

        planned_end = parse_date(row["PlannedEndDate"])
        actual_start = parse_date(row["ActualStartDate"])
        actual_end = parse_date(row["ActualEndDate"])

        valid = (
            planned_end is not None
            and actual_end is not None
            and (
                actual_start is None
                or actual_end >= actual_start
            )
        )

        completed_on_time = (
            actual_end <= planned_end
            if valid else None
        )

        if valid:

            eligible += 1

            if completed_on_time:

                on_time += 1

        reports.append({
            "Run_ID": RUN_ID,
            "WorkOrderOperationID":
                row["WorkOrderOperationID"],
            "WorkOrderID": row["WorkOrderID"],
            "WorkCenterID": row["WorkCenterID"],
            "Status": row["Status"],
            "Schedule_Eligible": valid,
            "On_Time": completed_on_time,
            "Delay_Days":
                (actual_end - planned_end).days
                if valid else None
        })

    require(
        "50969 production operations reconciled",
        len(reports) == 50969
    )

    save_report(
        "521_manufacturing_operation_reconciliation.csv",
        reports
    )

    return {
        "Production_Operations": len(reports),
        "Schedule_Eligible_Operations": eligible,
        "On_Time_Operations": on_time,
        "On_Time_Operation_Pct":
            percentage(on_time, eligible)
    }


# =====================================================================
# 13. MATERIAL AND COST RECONCILIATION
# =====================================================================

def assess_costs(connection):

    section("INDEPENDENT MATERIAL AND COST BENCHMARKS")

    results = {}

    material_rows = connection.execute("""
        SELECT ExtendedStandardCost
        FROM MaterialIssueLine
    """).fetchall()

    results["Material_Issue_Lines"] = len(material_rows)

    results["Recorded_Material_Issue_Cost"] = decimal_sum(
        row[0] for row in material_rows
    )

    completion_rows = connection.execute("""
        SELECT
            ProductionCompletionLineID,
            ExtendedStandardMaterialCost,
            ExtendedStandardDirectLaborCost,
            ExtendedStandardVariableOverheadCost,
            ExtendedStandardFixedOverheadCost,
            ExtendedStandardConversionCost,
            ExtendedStandardTotalCost
        FROM ProductionCompletionLine
    """).fetchall()

    fields = {
        "Production_Completion_Material_Cost":
            "ExtendedStandardMaterialCost",

        "Production_Completion_Direct_Labor_Cost":
            "ExtendedStandardDirectLaborCost",

        "Production_Completion_Variable_Overhead_Cost":
            "ExtendedStandardVariableOverheadCost",

        "Production_Completion_Fixed_Overhead_Cost":
            "ExtendedStandardFixedOverheadCost",

        "Production_Completion_Recorded_Total_Cost":
            "ExtendedStandardTotalCost"
    }

    for metric, field in fields.items():

        results[metric] = decimal_sum(
            row[field]
            for row in completion_rows
        )

    component_mismatches = 0
    conversion_mismatches = 0
    incomplete_components = 0

    reports = []

    for row in completion_rows:

        material = decimal_value(
            row["ExtendedStandardMaterialCost"]
        )

        labor = decimal_value(
            row["ExtendedStandardDirectLaborCost"]
        )

        variable = decimal_value(
            row["ExtendedStandardVariableOverheadCost"]
        )

        fixed = decimal_value(
            row["ExtendedStandardFixedOverheadCost"]
        )

        conversion = decimal_value(
            row["ExtendedStandardConversionCost"]
        )

        total = decimal_value(
            row["ExtendedStandardTotalCost"]
        )

        complete = all(
            value is not None
            for value in [
                material,
                labor,
                variable,
                fixed,
                total
            ]
        )

        if not complete:

            incomplete_components += 1

        component_difference = (
            total - material - labor - variable - fixed
            if complete else None
        )

        conversion_difference = (
            conversion - labor - variable - fixed
            if all(
                value is not None
                for value in [
                    conversion,
                    labor,
                    variable,
                    fixed
                ]
            )
            else None
        )

        if (
            component_difference is not None
            and component_difference != ZERO
        ):

            component_mismatches += 1

        if (
            conversion_difference is not None
            and conversion_difference != ZERO
        ):

            conversion_mismatches += 1

        reports.append({
            "Run_ID": RUN_ID,
            "ProductionCompletionLineID":
                row["ProductionCompletionLineID"],
            "Material_Cost": material,
            "Direct_Labor_Cost": labor,
            "Variable_Overhead_Cost": variable,
            "Fixed_Overhead_Cost": fixed,
            "Recorded_Conversion_Cost": conversion,
            "Recorded_Total_Cost": total,
            "Total_Component_Difference":
                component_difference,
            "Conversion_Component_Difference":
                conversion_difference,
            "Complete_Cost_Components": complete
        })

    results[
        "Completion_Cost_Component_Differences"
    ] = component_mismatches

    add_metric(
        "Completion_Conversion_Cost_Differences",
        conversion_mismatches
    )

    add_metric(
        "Incomplete_Completion_Cost_Components",
        incomplete_components
    )

    if conversion_mismatches:

        review(
            "Conversion cost formula",
            "Recorded conversion cost differs from "
            "the candidate component equation.",
            conversion_mismatches
        )

    save_report(
        "522_manufacturing_cost_reconciliation.csv",
        reports
    )

    return results


# =====================================================================
# 14. WORK ORDER CLOSE VARIANCE RECONCILIATION
# =====================================================================

def assess_variances(connection):

    section("INDEPENDENT MANUFACTURING VARIANCE BENCHMARKS")

    rows = connection.execute("""
        SELECT
            WorkOrderCloseID,
            WorkOrderID,
            MaterialVarianceAmount,
            DirectLaborVarianceAmount,
            OverheadVarianceAmount,
            ConversionVarianceAmount,
            TotalVarianceAmount
        FROM WorkOrderClose
    """).fetchall()

    reports = []

    conversion_mismatches = 0
    total_mismatches = 0
    order_counts = Counter()

    for row in rows:

        order_counts[row["WorkOrderID"]] += 1

        material = decimal_value(
            row["MaterialVarianceAmount"]
        )

        labor = decimal_value(
            row["DirectLaborVarianceAmount"]
        )

        overhead = decimal_value(
            row["OverheadVarianceAmount"]
        )

        conversion = decimal_value(
            row["ConversionVarianceAmount"]
        )

        total = decimal_value(
            row["TotalVarianceAmount"]
        )

        conversion_difference = (
            conversion - labor - overhead
            if all(
                value is not None
                for value in [conversion, labor, overhead]
            )
            else None
        )

        total_difference = (
            total - material - conversion
            if all(
                value is not None
                for value in [total, material, conversion]
            )
            else None
        )

        if (
            conversion_difference is not None
            and conversion_difference != ZERO
        ):

            conversion_mismatches += 1

        if (
            total_difference is not None
            and total_difference != ZERO
        ):

            total_mismatches += 1

        reports.append({
            "Run_ID": RUN_ID,
            "WorkOrderCloseID": row["WorkOrderCloseID"],
            "WorkOrderID": row["WorkOrderID"],
            "Material_Variance": material,
            "Direct_Labor_Variance": labor,
            "Overhead_Variance": overhead,
            "Conversion_Variance": conversion,
            "Recorded_Total_Variance": total,
            "Conversion_Difference":
                conversion_difference,
            "Total_Difference": total_difference
        })

    require(
        "12998 work order close records reconciled",
        len(reports) == 12998
    )

    save_report(
        "523_manufacturing_variance_reconciliation.csv",
        reports
    )

    return {
        "Work_Order_Close_Records": len(reports),
        "Distinct_Orders_With_Close_Records":
            len(order_counts),
        "Orders_With_Multiple_Close_Records":
            sum(
                count > 1
                for count in order_counts.values()
            ),
        "Recorded_Total_Manufacturing_Variance":
            decimal_sum(
                row["Recorded_Total_Variance"]
                for row in reports
            ),
        "Conversion_Variance_Equation_Differences":
            conversion_mismatches,
        "Total_Variance_Equation_Differences":
            total_mismatches
    }


# =====================================================================
# 15. BENCHMARK RECONCILIATION REGISTER
# =====================================================================

def reconcile_benchmarks(metric_certificate, independent):

    section("HISTORICAL BENCHMARK RECONCILIATION")

    previous = metric_certificate.get(
        "Manufacturing_Metric_Benchmarks", {}
    )

    require(
        "Previous manufacturing benchmark register available",
        bool(previous)
    )

    reports = []

    for key, actual in independent.items():

        require(
            f"Historical benchmark available: {key}",
            key in previous
        )

        expected = decimal_value(previous[key])
        actual_decimal = decimal_value(actual)

        tolerance = (
            TOLERANCE
            if key.endswith("_Pct")
            or key == "Average_Production_Cycle_Days"
            else ZERO
        )

        if expected is None or actual_decimal is None:

            difference = None
            passed = expected is None and actual_decimal is None

        else:

            difference = actual_decimal - expected

            passed = abs(difference) <= tolerance

        reports.append({
            "Run_ID": RUN_ID,
            "Benchmark": key,
            "Expected_Result": expected,
            "Independent_Result": actual_decimal,
            "Difference": difference,
            "Tolerance": tolerance,
            "Status": "PASS" if passed else "FAIL"
        })

        require(
            f"Independent benchmark reconciled: {key}",
            passed,
            f"Expected={expected}; Actual={actual_decimal}"
        )

        add_metric(key, actual)

    save_report(
        "524_manufacturing_benchmark_reconciliation.csv",
        reports
    )

    add_metric(
        "Independent_Benchmarks_Assessed",
        len(reports)
    )

    add_metric(
        "Independent_Benchmarks_Passed",
        sum(
            row["Status"] == "PASS"
            for row in reports
        )
    )


# =====================================================================
# 16. JOIN FANOUT SIMULATION
# =====================================================================

def assess_fanout(connection):

    section("JOIN FANOUT AND DOUBLE-COUNTING RISK")

    streams = {
        "Completion": """
            SELECT
                h.WorkOrderID AS WorkOrderID,
                COUNT(*) AS Records
            FROM ProductionCompletionLine AS l
            JOIN ProductionCompletion AS h
              ON h.ProductionCompletionID
               = l.ProductionCompletionID
            GROUP BY h.WorkOrderID
        """,

        "Material": """
            SELECT
                h.WorkOrderID AS WorkOrderID,
                COUNT(*) AS Records
            FROM MaterialIssueLine AS l
            JOIN MaterialIssue AS h
              ON h.MaterialIssueID = l.MaterialIssueID
            GROUP BY h.WorkOrderID
        """,

        "Labor": """
            SELECT
                WorkOrderID,
                COUNT(*) AS Records
            FROM LaborTimeEntry
            WHERE WorkOrderID IS NOT NULL
            GROUP BY WorkOrderID
        """,

        "Operation": """
            SELECT
                WorkOrderID,
                COUNT(*) AS Records
            FROM WorkOrderOperation
            GROUP BY WorkOrderID
        """,

        "Close": """
            SELECT
                WorkOrderID,
                COUNT(*) AS Records
            FROM WorkOrderClose
            GROUP BY WorkOrderID
        """
    }

    counts = {}

    for name, sql in streams.items():

        counts[name] = {
            row["WorkOrderID"]: row["Records"]
            for row in connection.execute(sql)
        }

    order_ids = [
        row[0]
        for row in connection.execute(
            "SELECT WorkOrderID FROM WorkOrder"
        )
    ]

    combinations = [
        ("Completion", "Material"),
        ("Completion", "Labor"),
        ("Completion", "Operation"),
        ("Material", "Labor"),
        ("Material", "Operation"),
        ("Labor", "Operation"),
        ("Completion", "Close"),
        ("Material", "Close")
    ]

    reports = []

    for left, right in combinations:

        simulated_rows = 0
        affected_orders = 0

        left_extra = 0
        right_extra = 0

        for order_id in order_ids:

            left_count = counts[left].get(order_id, 0)
            right_count = counts[right].get(order_id, 0)

            simulated_rows += (
                max(left_count, 1)
                * max(right_count, 1)
            )

            left_extra += (
                left_count
                * max(right_count - 1, 0)
            )

            right_extra += (
                right_count
                * max(left_count - 1, 0)
            )

            if (
                left_count > 0 and right_count > 1
            ) or (
                right_count > 0 and left_count > 1
            ):

                affected_orders += 1

        reports.append({
            "Run_ID": RUN_ID,
            "Left_Stream": left,
            "Right_Stream": right,
            "Join_Key": "WorkOrderID",
            "Work_Orders": len(order_ids),
            "Simulated_Raw_Left_Join_Rows":
                simulated_rows,
            "Orders_With_Duplication_Risk":
                affected_orders,
            "Extra_Left_Measure_Observations":
                left_extra,
            "Extra_Right_Measure_Observations":
                right_extra,
            "Safe_Preaggregated_Join_Rows":
                len(order_ids),
            "Raw_Join_Safe":
                left_extra == 0 and right_extra == 0,
            "Required_Method":
                "Aggregate each stream independently "
                "to WorkOrderID before joining."
        })

    # Verify that the proposed preaggregation method
    # actually preserves the work order grain.

    sql = """
        WITH completion AS (
            SELECT
                h.WorkOrderID,
                COUNT(*) AS n
            FROM ProductionCompletionLine AS l
            JOIN ProductionCompletion AS h
              ON h.ProductionCompletionID
               = l.ProductionCompletionID
            GROUP BY h.WorkOrderID
        ),
        material AS (
            SELECT
                h.WorkOrderID,
                COUNT(*) AS n
            FROM MaterialIssueLine AS l
            JOIN MaterialIssue AS h
              ON h.MaterialIssueID = l.MaterialIssueID
            GROUP BY h.WorkOrderID
        ),
        labor AS (
            SELECT
                WorkOrderID,
                COUNT(*) AS n
            FROM LaborTimeEntry
            WHERE WorkOrderID IS NOT NULL
            GROUP BY WorkOrderID
        ),
        operation AS (
            SELECT
                WorkOrderID,
                COUNT(*) AS n
            FROM WorkOrderOperation
            GROUP BY WorkOrderID
        ),
        closing AS (
            SELECT
                WorkOrderID,
                COUNT(*) AS n
            FROM WorkOrderClose
            GROUP BY WorkOrderID
        )
        SELECT
            COUNT(*) AS Rows,
            COUNT(DISTINCT w.WorkOrderID) AS UniqueOrders,
            SUM(COALESCE(c.n, 0)) AS CompletionLines,
            SUM(COALESCE(m.n, 0)) AS MaterialLines,
            SUM(COALESCE(l.n, 0)) AS LaborEntries,
            SUM(COALESCE(o.n, 0)) AS Operations,
            SUM(COALESCE(x.n, 0)) AS CloseRecords
        FROM WorkOrder AS w
        LEFT JOIN completion AS c
          ON c.WorkOrderID = w.WorkOrderID
        LEFT JOIN material AS m
          ON m.WorkOrderID = w.WorkOrderID
        LEFT JOIN labor AS l
          ON l.WorkOrderID = w.WorkOrderID
        LEFT JOIN operation AS o
          ON o.WorkOrderID = w.WorkOrderID
        LEFT JOIN closing AS x
          ON x.WorkOrderID = w.WorkOrderID
    """

    result = dict(
        connection.execute(sql).fetchone()
    )

    require(
        "Safe work order aggregation preserves unique grain",
        result["Rows"]
        == result["UniqueOrders"]
        == 13668
    )

    for column, expected in {
        "CompletionLines": 17352,
        "MaterialLines": 70126,
        "Operations": 50969,
        "CloseRecords": 12998
    }.items():

        require(
            f"Safe aggregation preserves {column}",
            result[column] == expected
        )

    labor_unassigned = connection.execute("""
        SELECT COUNT(*)
        FROM LaborTimeEntry AS l
        WHERE l.WorkOrderID IS NULL
           OR NOT EXISTS (
               SELECT 1
               FROM WorkOrder AS w
               WHERE w.WorkOrderID = l.WorkOrderID
           )
    """).fetchone()[0]

    require(
        "Assigned and unassigned labour entries reconciled",
        result["LaborEntries"] + labor_unassigned
        == 68859
    )

    save_report(
        "525_manufacturing_join_fanout_validation.csv",
        reports
    )

    add_metric("Fanout_Scenarios_Assessed", len(reports))

    add_metric(
        "Unsafe_Raw_Join_Scenarios",
        sum(
            not row["Raw_Join_Safe"]
            for row in reports
        )
    )

    add_metric(
        "Safe_Work_Order_Aggregation_Rows",
        result["Rows"]
    )

    add_metric(
        "Unassigned_Labor_Entries",
        labor_unassigned
    )


# =====================================================================
# 17. ORIGINAL ENTERPRISE KPI CONTINUITY
# =====================================================================

def assess_kpi_continuity():

    section("ORIGINAL ENTERPRISE KPI CONTINUITY")

    candidate_path = (
        VALIDATION
        / "505_manufacturing_metric_definition_register.csv"
    )

    verify_input(candidate_path)

    candidates = read_csv(candidate_path)

    require(
        "Ten candidate manufacturing metrics preserved",
        len(candidates) == 10
    )

    original_registers = []

    # Restrict discovery to early enterprise assessment
    # evidence rather than later departmental registers.

    for directory in [VALIDATION, REFERENCE]:

        if not directory.exists():

            continue

        for path in sorted(directory.glob("*.csv")):

            if "kpi" not in path.name.lower():

                continue

            prefix = path.name.split("_", 1)[0]

            if not prefix.isdigit():

                continue

            if int(prefix) >= 100:

                continue

            rows = read_csv(path)

            original_rows = []

            for row in rows:

                kpi_id = get_field(
                    row,
                    [
                        "KPI_ID",
                        "KPI_Code",
                        "Metric_ID",
                        "Metric_Code"
                    ],
                    ""
                )

                kpi_id = str(kpi_id).strip()

                if re.fullmatch(
                    r"MFG[-_ ]?\d+",
                    kpi_id,
                    flags=re.IGNORECASE
                ):

                    original_rows.append(row)

            if original_rows:

                original_registers.append(
                    (path, original_rows)
                )

    valid_registers = []

    for path, rows in original_registers:

        identifiers = {
            str(get_field(
                row,
                [
                    "KPI_ID",
                    "KPI_Code",
                    "Metric_ID",
                    "Metric_Code"
                ],
                ""
            )).strip()
            for row in rows
        }

        if len(identifiers) == 10 and len(rows) == 10:

            valid_registers.append((path, rows))

    reports = []

    if len(valid_registers) == 1:

        path, original_rows = valid_registers[0]

        verify_input(path)

        for row in original_rows:

            original_id = get_field(
                row,
                [
                    "KPI_ID",
                    "KPI_Code",
                    "Metric_ID",
                    "Metric_Code"
                ]
            )

            original_name = get_field(
                row,
                [
                    "KPI_Name",
                    "KPI",
                    "Metric_Name",
                    "Metric"
                ],
                ""
            )

            original_formula = get_field(
                row,
                [
                    "Formula",
                    "Proposed_Formula",
                    "Calculation",
                    "Calculation_Logic"
                ],
                ""
            )

            matches = [
                candidate
                for candidate in candidates
                if normalise(candidate["Metric_Name"])
                == normalise(original_name)
            ]

            reports.append({
                "Run_ID": RUN_ID,
                "Record_Type": "ORIGINAL_KPI",
                "Original_KPI_ID": original_id,
                "Original_KPI_Name": original_name,
                "Original_Formula": original_formula,
                "Original_Source": path.name,
                "Candidate_Metric_ID":
                    matches[0]["Candidate_Metric_ID"]
                    if len(matches) == 1 else None,
                "Mapping_Status":
                    "EXACT_NAME_CANDIDATE"
                    if len(matches) == 1
                    else "MANUAL_MAPPING_REQUIRED",
                "Original_Definition_JSON":
                    json.dumps(row, ensure_ascii=False),
                "Business_Mapping_Approved": False,
                "KPI_Certified": False
            })

        add_metric("Original_Manufacturing_KPIs_Recovered", 10)

    else:

        add_metric("Original_Manufacturing_KPIs_Recovered", 0)

        review(
            "Original KPI register",
            "A unique original ten-KPI manufacturing "
            "register could not be established automatically.",
            f"Candidate registers={len(valid_registers)}"
        )

        for path, rows in original_registers:

            verify_input(path)

            reports.append({
                "Run_ID": RUN_ID,
                "Record_Type": "REGISTER_DISCOVERY",
                "Original_Source": path.name,
                "Original_KPI_Records": len(rows),
                "Mapping_Status": "REGISTER_REVIEW_REQUIRED",
                "Business_Mapping_Approved": False,
                "KPI_Certified": False
            })

    for candidate in candidates:

        reports.append({
            "Run_ID": RUN_ID,
            "Record_Type": "CANDIDATE_METRIC",
            "Candidate_Metric_ID":
                candidate["Candidate_Metric_ID"],
            "Candidate_Metric_Name":
                candidate["Metric_Name"],
            "Candidate_Formula":
                candidate["Formula"],
            "Technical_Status":
                candidate["Technical_Status"],
            "Mapping_Status": "PROVISIONAL",
            "Business_Mapping_Approved": False,
            "KPI_Certified": False
        })

    save_report(
        "526_manufacturing_kpi_continuity_register.csv",
        reports
    )

    add_metric(
        "Candidate_Manufacturing_Metrics",
        len(candidates)
    )

    add_metric(
        "Provisional_Manufacturing_Metrics",
        sum(
            row["Technical_Status"] == "PROVISIONAL"
            for row in candidates
        )
    )

    add_metric(
        "Deferred_Manufacturing_Metrics",
        sum(
            row["Technical_Status"] == "DEFERRED"
            for row in candidates
        )
    )

    add_metric("Manufacturing_KPIs_Certified", 0)

    review(
        "KPI mapping",
        "Original and candidate metric identifiers remain "
        "separate until formula-level continuity is approved."
    )


# =====================================================================
# 18. BOM AND MATERIAL METHODOLOGY
# =====================================================================

def assess_bom_methodology(data):

    section("BOM AND MATERIAL METHODOLOGY")

    bom_index = index_rows(
        data["BillOfMaterial"],
        "BOMID"
    )

    reports = []

    for row in data["BillOfMaterialLine"]:

        header = bom_index[row["BOMID"]]

        batch = decimal_value(
            header["StandardBatchQuantity"]
        )

        quantity = decimal_value(
            row["QuantityPerUnit"]
        )

        scrap = decimal_value(
            row["ScrapFactorPct"]
        )

        reports.append({
            "Run_ID": RUN_ID,
            "BOMID": row["BOMID"],
            "BOMLineID": row["BOMLineID"],
            "ParentItemID": header["ParentItemID"],
            "ComponentItemID": row["ComponentItemID"],
            "Version_Number": header["VersionNumber"],
            "BOM_Status": header["Status"],
            "Standard_Batch_Quantity": batch,
            "Quantity_Per_Unit": quantity,
            "Scrap_Factor_Raw": scrap,
            "Positive_Batch_Quantity":
                batch is not None and batch > ZERO,
            "Nonnegative_Quantity":
                quantity is not None and quantity >= ZERO,
            "Scrap_Within_Zero_One":
                scrap is not None
                and ZERO <= scrap <= Decimal("1"),
            "Scrap_Within_Zero_Hundred":
                scrap is not None
                and ZERO <= scrap <= Decimal("100"),
            "Scrap_Scale_Confirmed": False,
            "Standard_Consumption_Formula_Approved": False
        })

    require(
        "All BOM components assessed",
        len(reports) == 300
    )

    save_report(
        "527_manufacturing_bom_methodology.csv",
        reports
    )

    add_metric("BOM_Headers_Assessed", len(bom_index))
    add_metric("BOM_Components_Assessed", len(reports))

    add_metric(
        "BOM_Components_With_Positive_Batch",
        sum(
            row["Positive_Batch_Quantity"]
            for row in reports
        )
    )

    add_metric(
        "BOM_Scrap_Values_Within_Zero_One",
        sum(
            row["Scrap_Within_Zero_One"]
            for row in reports
        )
    )

    review(
        "BOM methodology",
        "Observed numeric ranges do not establish "
        "the intended scrap factor scale or "
        "standard consumption formula."
    )


# =====================================================================
# 19. LEDGER LINKAGE INVESTIGATION
# =====================================================================

def assess_ledger_linkage(connection, tables):

    section("MANUFACTURING FINANCIAL LINKAGE INVESTIGATION")

    reports = []

    if "GLEntry" not in tables:

        review(
            "Financial integration",
            "GLEntry table unavailable."
        )

        save_report(
            "528_manufacturing_ledger_linkage.csv",
            reports
        )

        return

    columns = [
        row["name"]
        for row in connection.execute(
            'PRAGMA table_info("GLEntry")'
        )
    ]

    manufacturing_tokens = [
        "manufactur",
        "production",
        "workorder",
        "work order",
        "material",
        "labor",
        "labour",
        "overhead",
        "variance",
        "completion",
        "inventory"
    ]

    candidate_columns = [
        column
        for column in columns
        if any(
            token in column.lower()
            for token in [
                "source",
                "reference",
                "document",
                "description",
                "transaction",
                "type",
                "workorder"
            ]
        )
    ]

    for column in candidate_columns:

        distinct_count = connection.execute(f"""
            SELECT COUNT(DISTINCT {quote(column)})
            FROM GLEntry
        """).fetchone()[0]

        if distinct_count > 5000:

            reports.append({
                "Run_ID": RUN_ID,
                "Ledger_Column": column,
                "Distinct_Values": distinct_count,
                "Candidate_Value": None,
                "Matching_Records": None,
                "Assessment_Status":
                    "HIGH_CARDINALITY_FIELD",
                "Financial_Link_Approved": False
            })

            continue

        values = connection.execute(f"""
            SELECT
                {quote(column)} AS SourceValue,
                COUNT(*) AS Records
            FROM GLEntry
            WHERE {quote(column)} IS NOT NULL
            GROUP BY {quote(column)}
        """)

        for row in values:

            value = str(row["SourceValue"])

            if any(
                token in value.lower()
                for token in manufacturing_tokens
            ):

                reports.append({
                    "Run_ID": RUN_ID,
                    "Ledger_Column": column,
                    "Distinct_Values": distinct_count,
                    "Candidate_Value": value,
                    "Matching_Records": row["Records"],
                    "Assessment_Status":
                        "SEMANTIC_LINK_CANDIDATE",
                    "Financial_Link_Approved": False
                })

    save_report(
        "528_manufacturing_ledger_linkage.csv",
        reports
    )

    add_metric(
        "Ledger_Candidate_Columns_Assessed",
        len(candidate_columns)
    )

    add_metric(
        "Ledger_Linkage_Candidates",
        len(reports)
    )

    review(
        "Manufacturing financial integration",
        "Ledger source labels are exploratory evidence. "
        "No accounting linkage or expense reconciliation "
        "is approved by this assessment."
    )


# =====================================================================
# 20. ANALYTICAL VIEW IMPLEMENTATION SPECIFICATIONS
# =====================================================================

def define_view_specs(connection, tables, existing_views):

    section("MANUFACTURING ANALYTICAL VIEW SPECIFICATIONS")

    specs = [
        (
            "vw_mfg_work_center",
            "Master Data",
            "Work centre",
            "WorkCenterID",
            "WorkCenter",
            5,
            "Preserve work centre identifiers and capacity metadata."
        ),
        (
            "vw_mfg_bom_header",
            "Master Data",
            "BOM version",
            "BOMID",
            "BillOfMaterial",
            83,
            "Preserve batch quantity and effective dates."
        ),
        (
            "vw_mfg_bom_component",
            "Master Data",
            "BOM component line",
            "BOMLineID",
            "BillOfMaterialLine;vw_mfg_bom_header",
            300,
            "Preserve raw quantity and scrap factor."
        ),
        (
            "vw_mfg_routing",
            "Master Data",
            "Routing version",
            "RoutingID",
            "Routing",
            83,
            "Preserve routing version and effective dates."
        ),
        (
            "vw_mfg_routing_operation",
            "Master Data",
            "Routing operation",
            "RoutingOperationID",
            "RoutingOperation;vw_mfg_routing",
            310,
            "Preserve standard setup, run and queue values."
        ),
        (
            "vw_mfg_work_order",
            "Production",
            "Work order",
            "WorkOrderID",
            "WorkOrder",
            13668,
            "Preserve planned quantity, status and lifecycle dates."
        ),
        (
            "vw_mfg_completion_header",
            "Production",
            "Production completion event",
            "ProductionCompletionID",
            "ProductionCompletion",
            17352,
            "Preserve recorded completion event."
        ),
        (
            "vw_mfg_completion_line",
            "Production",
            "Production completion line",
            "ProductionCompletionLineID",
            "ProductionCompletionLine;"
            "vw_mfg_completion_header",
            17352,
            "Preserve quantity and separate standard cost components."
        ),
        (
            "vw_mfg_production_attainment",
            "Production",
            "Work order",
            "WorkOrderID",
            "vw_mfg_work_order;vw_mfg_completion_line",
            13668,
            "Preaggregate matching-item completion quantities "
            "before comparison with planned quantity."
        ),
        (
            "vw_mfg_schedule_performance",
            "Production",
            "Work order",
            "WorkOrderID",
            "vw_mfg_work_order",
            13668,
            "Evaluate due-date performance and valid cycle days."
        ),
        (
            "vw_mfg_labor_entry",
            "Resource Management",
            "Labour entry",
            "LaborTimeEntryID",
            "LaborTimeEntry",
            68859,
            "Preserve regular hours, overtime and recorded cost."
        ),
        (
            "vw_mfg_labor_order",
            "Resource Management",
            "Assigned work order",
            "WorkOrderID",
            "vw_mfg_labor_entry;vw_mfg_work_order",
            None,
            "Aggregate valid assigned labour records by work order."
        ),
        (
            "vw_mfg_operation",
            "Resource Management",
            "Work order operation",
            "WorkOrderOperationID",
            "WorkOrderOperation;vw_mfg_work_order",
            50969,
            "Preserve planned and actual operation dates."
        ),
        (
            "vw_mfg_operation_schedule",
            "Resource Management",
            "Operation schedule record",
            "WorkOrderOperationScheduleID",
            "WorkOrderOperationSchedule;vw_mfg_operation",
            52004,
            "Preserve scheduled hours and work centre consistency."
        ),
        (
            "vw_mfg_daily_capacity",
            "Resource Management",
            "Work centre and calendar date",
            "WorkCenterID|CalendarDate",
            "WorkCenterCalendar;vw_mfg_operation_schedule",
            None,
            "Aggregate schedules before joining calendar days."
        ),
        (
            "vw_mfg_material_issue_header",
            "Material Management",
            "Material issue event",
            "MaterialIssueID",
            "MaterialIssue",
            19240,
            "Preserve material issue event and work order."
        ),
        (
            "vw_mfg_material_issue_line",
            "Material Management",
            "Material issue line",
            "MaterialIssueLine;"
            .replace(";", "ID"),
            "MaterialIssueLine;vw_mfg_material_issue_header;"
            "vw_mfg_bom_component",
            70126,
            "Preserve issued quantity, cost and BOM consistency."
        ),
        (
            "vw_mfg_material_component",
            "Material Management",
            "Work order, component and BOM line",
            "WorkOrderID|ItemID|BOMLineID",
            "vw_mfg_material_issue_line",
            None,
            "Aggregate component quantities at compatible grain."
        ),
        (
            "vw_mfg_work_order_close",
            "Cost Management",
            "Work order close record",
            "WorkOrderCloseID",
            "WorkOrderClose",
            12998,
            "Preserve recorded variance components."
        ),
        (
            "vw_mfg_standard_cost",
            "Cost Management",
            "Work order",
            "WorkOrderID",
            "vw_mfg_completion_line;vw_mfg_work_order",
            13668,
            "Aggregate recorded standard completion costs "
            "without adding material issue or labour expenses."
        ),
        (
            "vw_mfg_cost_variance",
            "Cost Management",
            "Work order close record",
            "WorkOrderCloseID",
            "vw_mfg_work_order_close",
            12998,
            "Reconcile variance equations without "
            "assuming favourable or unfavourable signs."
        ),
        (
            "vw_mfg_item_performance",
            "Management Reporting",
            "Production item",
            "ItemID",
            "vw_mfg_production_attainment;"
            "vw_mfg_schedule_performance",
            83,
            "Calculate item-level production performance."
        ),
        (
            "vw_mfg_monthly_performance",
            "Management Reporting",
            "Calendar year and month",
            "CalendarYear|CalendarMonth",
            "vw_mfg_work_order;"
            "vw_mfg_schedule_performance;"
            "vw_mfg_completion_line",
            None,
            "Separate release, completion and production event "
            "date bases; aggregate each independently."
        ),
        (
            "vw_mfg_work_center_performance",
            "Management Reporting",
            "Work centre",
            "WorkCenterID",
            "vw_mfg_work_center;vw_mfg_daily_capacity;"
            "vw_mfg_operation",
            5,
            "Combine preaggregated capacity and operation measures."
        )
    ]

    # Establish dynamic expected grains from actual source data.

    dynamic_counts = {
        "vw_mfg_labor_order":
            connection.execute("""
                SELECT COUNT(DISTINCT l.WorkOrderID)
                FROM LaborTimeEntry AS l
                JOIN WorkOrder AS w
                  ON w.WorkOrderID = l.WorkOrderID
            """).fetchone()[0],

        "vw_mfg_daily_capacity":
            connection.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT
                        WorkCenterID,
                        CalendarDate AS ActivityDate
                    FROM WorkCenterCalendar

                    UNION

                    SELECT
                        WorkCenterID,
                        ScheduleDate AS ActivityDate
                    FROM WorkOrderOperationSchedule
                )
            """).fetchone()[0],

        "vw_mfg_material_component":
            connection.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT
                        h.WorkOrderID,
                        l.ItemID,
                        l.BOMLineID
                    FROM MaterialIssueLine AS l
                    JOIN MaterialIssue AS h
                      ON h.MaterialIssueID
                       = l.MaterialIssueID
                    GROUP BY
                        h.WorkOrderID,
                        l.ItemID,
                        l.BOMLineID
                )
            """).fetchone()[0],

        "vw_mfg_monthly_performance":
            connection.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT substr(ReleasedDate, 1, 7) AS MonthKey
                    FROM WorkOrder
                    WHERE ReleasedDate IS NOT NULL

                    UNION

                    SELECT substr(CompletedDate, 1, 7)
                    FROM WorkOrder
                    WHERE CompletedDate IS NOT NULL

                    UNION

                    SELECT substr(CompletionDate, 1, 7)
                    FROM ProductionCompletion
                    WHERE CompletionDate IS NOT NULL
                )
            """).fetchone()[0]
    }

    require(
        "24 manufacturing view specifications prepared",
        len(specs) == 24
    )

    names = [spec[0] for spec in specs]

    require(
        "Manufacturing view names unique",
        len(set(names)) == len(names)
    )

    require(
        "No collision with existing analytical views",
        not set(names).intersection(existing_views)
    )

    reports = []
    dependencies = []

    available = set(tables) | set(existing_views)

    for position, spec in enumerate(specs, start=1):

        (
            name,
            category,
            grain,
            primary_key,
            sources,
            expected_rows,
            purpose
        ) = spec

        if expected_rows is None:

            expected_rows = dynamic_counts[name]

        require(
            f"{name}: expected analytical grain defined",
            expected_rows > 0
        )

        source_names = sources.split(";")

        for source in source_names:

            require(
                f"{name}: dependency available: {source}",
                source in available
            )

            dependencies.append({
                "Run_ID": RUN_ID,
                "View_Name": name,
                "Dependency": source,
                "Dependency_Type":
                    "ANALYTICAL_VIEW"
                    if source.startswith("vw_")
                    else "SOURCE_TABLE",
                "Implementation_Order": position
            })

        reports.append({
            "Run_ID": RUN_ID,
            "Implementation_Order": position,
            "View_Name": name,
            "Analytical_Category": category,
            "Analytical_Grain": grain,
            "Expected_Primary_Key": primary_key,
            "Expected_Rows": expected_rows,
            "Dependencies": sources,
            "Purpose": purpose,
            "Implementation_Status": "PROPOSED",
            "Business_Approved": False
        })

        available.add(name)

    save_report(
        "529_manufacturing_view_specifications.csv",
        reports
    )

    save_report(
        "530_manufacturing_view_dependencies.csv",
        dependencies
    )

    add_metric(
        "Proposed_Manufacturing_SQL_Views",
        len(reports)
    )

    add_metric(
        "Proposed_View_Dependencies",
        len(dependencies)
    )

    add_metric(
        "Expected_Manufacturing_View_Rows",
        sum(
            row["Expected_Rows"]
            for row in reports
        )
    )

    add_metric(
        "Expected_Enterprise_SQL_Views",
        len(existing_views) + len(reports)
    )

    return reports


# =====================================================================
# 21. AGGREGATION AND CALCULATION STANDARDS
# =====================================================================

def define_aggregation_standards():

    section("MANUFACTURING AGGREGATION STANDARDS")

    standards = [
        (
            "Production quantity",
            "Item and compatible unit",
            "SUM",
            "Never combine incompatible units."
        ),
        (
            "Planned quantity",
            "Work order",
            "SUM within item",
            "Do not duplicate across completion lines."
        ),
        (
            "Completed quantity",
            "Completion line",
            "SUM within item",
            "Preserve item consistency and status restrictions."
        ),
        (
            "Production attainment",
            "Item",
            "Ratio of sums",
            "Do not average percentages across work orders."
        ),
        (
            "Orders meeting plan",
            "Work order",
            "Eligible count ratio",
            "Preserve explicit denominator."
        ),
        (
            "On-time production completion",
            "Eligible work order",
            "Eligible count ratio",
            "Exclude invalid date sequences."
        ),
        (
            "Production cycle days",
            "Completed work order",
            "Arithmetic mean",
            "Exclude negative cycles."
        ),
        (
            "Regular labour hours",
            "Labour entry",
            "SUM",
            "Preserve missing-hour flags."
        ),
        (
            "Overtime hours",
            "Labour entry",
            "SUM",
            "Preserve missing-hour flags."
        ),
        (
            "Overtime share",
            "Labour entry",
            "Ratio of sums",
            "Do not average employee percentages."
        ),
        (
            "Hourly rate",
            "Labour entry",
            "Nonadditive",
            "Use approved weighting before averaging."
        ),
        (
            "Recorded labour cost",
            "Labour entry",
            "SUM",
            "Do not treat as reconciled payroll expense."
        ),
        (
            "Available capacity",
            "Work centre and day",
            "SUM",
            "One calendar capacity record per eligible day."
        ),
        (
            "Scheduled hours",
            "Schedule record",
            "SUM",
            "Preaggregate to work centre and date."
        ),
        (
            "Capacity loading",
            "Work centre and day",
            "Ratio of sums",
            "Use comparable calendar periods."
        ),
        (
            "Overload hours",
            "Work centre and day",
            "SUM of positive daily excess",
            "Do not offset overload with unused capacity."
        ),
        (
            "Unused capacity hours",
            "Work centre and day",
            "SUM of positive daily unused hours",
            "Do not label as machine downtime."
        ),
        (
            "Operation on-time rate",
            "Eligible operation",
            "Eligible count ratio",
            "Use valid actual and planned end dates."
        ),
        (
            "Material issue quantity",
            "Component item",
            "SUM within compatible unit",
            "Issue quantity is not confirmed consumption."
        ),
        (
            "Material issue standard cost",
            "Material issue line",
            "SUM",
            "Do not add to standard completion cost."
        ),
        (
            "Standard production cost",
            "Production completion line",
            "SUM",
            "Preserve cost component hierarchy."
        ),
        (
            "Conversion cost",
            "Production completion line",
            "SUM",
            "Do not add again to constituent cost components."
        ),
        (
            "Recorded manufacturing variance",
            "Work order close record",
            "SUM",
            "Sign interpretation remains unconfirmed."
        ),
        (
            "BOM scrap factor",
            "BOM component",
            "Nonadditive",
            "Scale and formula remain unapproved."
        ),
        (
            "Material efficiency",
            "Work order and component",
            "Deferred",
            "Requires approved standard consumption formula."
        ),
        (
            "Labour efficiency",
            "Production operation",
            "Deferred",
            "Requires equivalent labour resource standards."
        ),
        (
            "Monetary values",
            "Native transaction grain",
            "Exact decimal or validated scaled integer",
            "Reporting currency remains unconfirmed."
        ),
        (
            "Monthly performance",
            "Calendar month",
            "Independent date-role aggregation",
            "Do not join raw events across date roles."
        )
    ]

    reports = []

    for number, standard in enumerate(
        standards, start=1
    ):

        measure, grain, method, restriction = standard

        reports.append({
            "Run_ID": RUN_ID,
            "Standard_ID": f"MFG-AGG-{number:02d}",
            "Measure": measure,
            "Analytical_Grain": grain,
            "Aggregation_Method": method,
            "Restriction": restriction,
            "Technical_Status": "PROPOSED",
            "Business_Approved": False
        })

    save_report(
        "531_manufacturing_aggregation_standards.csv",
        reports
    )

    add_metric(
        "Manufacturing_Aggregation_Standards",
        len(reports)
    )


# =====================================================================
# 22. DATABASE AND EVIDENCE PRESERVATION
# =====================================================================

def verify_preservation():

    section("DATABASE AND HISTORICAL EVIDENCE PRESERVATION")

    reports = []

    for name, path in DATABASES.items():

        actual = sha256(path)

        require(
            f"{name}: database unchanged",
            actual == DATABASE_HASHES[name]
        )

        require(
            f"{name}: no SQLite sidecars created",
            not any(
                Path(str(path) + suffix).exists()
                for suffix in [
                    "-wal",
                    "-shm",
                    "-journal"
                ]
            )
        )

        reports.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "Path": str(path),
            "SHA256_Before": DATABASE_HASHES[name],
            "SHA256_After": actual,
            "Unchanged": True
        })

    for filename, expected in INPUT_HASHES.items():

        require(
            f"Historical evidence preserved: "
            f"{Path(filename).name}",
            sha256(filename) == expected
        )

    save_report(
        "532_manufacturing_database_preservation.csv",
        reports
    )

    add_metric("Databases_Preserved", len(reports))

    add_metric(
        "Historical_Evidence_Files_Verified",
        len(INPUT_HASHES)
    )


# =====================================================================
# 23. GOVERNANCE AND IMPLEMENTATION READINESS
# =====================================================================

def assess_readiness():

    section("MANUFACTURING IMPLEMENTATION READINESS")

    historical_coverage = METRICS.get(
        "Historical_Monetary_Coverage_Reconciled",
        False
    )

    original_kpis = METRICS.get(
        "Original_Manufacturing_KPIs_Recovered",
        0
    )

    if not historical_coverage:

        review(
            "Implementation restriction",
            "Monetary coverage continuity remains unresolved. "
            "Only controlled development setup is permitted "
            "until the discrepancy is reconciled."
        )

    if original_kpis != 10:

        review(
            "Implementation restriction",
            "Original manufacturing KPI register requires "
            "manual identification before KPI mapping."
        )

    review(
        "Business governance",
        "Status eligibility, currency, variance signs, "
        "BOM semantics and financial integration remain "
        "subject to approval."
    )

    review(
        "Manufacturing view contract",
        "View specifications are proposed. Exact output "
        "columns, nullable keys and SQL expressions must "
        "be validated in the implementation preflight."
    )

    add_metric(
        "Ready_For_Development_Database_Setup",
        True
    )

    add_metric(
        "Unrestricted_SQL_Implementation_Approved",
        False
    )

    add_metric(
        "Historical_Coverage_Review_Required",
        not historical_coverage
    )

    add_metric(
        "Original_KPI_Register_Review_Required",
        original_kpis != 10
    )


# =====================================================================
# 24. IMPLEMENTATION CONTRACT DOCUMENT
# =====================================================================

def build_document():

    lines = [
        "# Manufacturing SQL Implementation Contract",
        "",
        "## Technical information",
        "",
        f"- Run ID: {RUN_ID}",
        "- Stage: 4.7.5.3",
        "- Script: 32",
        "- Version: 1.0",
        "- Database modifications: None",
        "- Business approval: Pending",
        "",
        "## Independent validation benchmarks",
        "",
        "| Benchmark | Result |",
        "|---|---|"
    ]

    for key, value in METRICS.items():

        lines.append(f"| {key} | {value} |")

    lines.extend([
        "",
        "## Proposed analytical views",
        "",
        "| Order | View | Grain | Expected rows |",
        "|---|---|---|---:|"
    ])

    for row in REPORTS.get(
        "529_manufacturing_view_specifications.csv",
        []
    ):

        lines.append(
            f"| {row['Implementation_Order']} | "
            f"{row['View_Name']} | "
            f"{row['Analytical_Grain']} | "
            f"{row['Expected_Rows']} |"
        )

    lines.extend([
        "",
        "## Required implementation controls",
        "",
        "- Create a separate manufacturing development database.",
        "- Preserve all previously certified analytical views.",
        "- Do not modify source tables.",
        "- Do not create inferred database foreign keys.",
        "- Preserve native transaction grains.",
        "- Use independently validated scaled integers.",
        "- Reconcile all historical manufacturing benchmarks.",
        "- Validate every output key and analytical dependency.",
        "- Publish only after independent validation.",
        "",
        "## Outstanding governance reviews",
        ""
    ])

    for row in REVIEWS:

        lines.append(
            f"- **{row['Category']}:** "
            f"{row['Description']} "
            f"{row['Details']}"
        )

    lines.extend([
        "",
        "## Certification boundary",
        "",
        "This contract supports controlled development setup "
        "and implementation preflight. It does not certify "
        "manufacturing KPIs or authorize production promotion.",
        "",
        "No source data or existing SQL view has been modified."
    ])

    path = ARCHIVE / DOCUMENT_NAME

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return path


# =====================================================================
# 25. EXECUTION SUMMARY
# =====================================================================

def build_summary(passed, published=False):

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    critical = sum(
        row["Severity"] == "CRITICAL"
        for row in REVIEWS
    )

    review_count = sum(
        row["Severity"] == "REVIEW"
        for row in REVIEWS
    )

    lines = [
        "=" * 78,
        "MANUFACTURING SQL PREIMPLEMENTATION VALIDATION",
        "STAGE 4.7.5.3 — SCRIPT 32",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        "",
        f"Status: {'PASSED' if passed else 'FAILED'}",
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {len(CONTROLS) - failed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {critical}",
        f"Review Exceptions: {review_count}",
        "",
        "PREIMPLEMENTATION METRICS",
        "-" * 78
    ]

    for key, value in METRICS.items():

        lines.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        "GOVERNANCE AND REVIEW REGISTER",
        "-" * 78
    ])

    for row in REVIEWS:

        lines.append(
            f"[{row['Severity']}] "
            f"{row['Category']}: {row['Description']}"
        )

        if row["Details"]:

            lines.append(f"    {row['Details']}")

    lines.extend([
        "",
        "FINAL TECHNICAL STATUS",
        "-" * 78,
        f"Technical Validation Passed: {passed}",
        f"Stage 4.7.5.3 Technically Completed: "
        f"{passed and published}",
        f"Evidence Publication Completed: {published}",
        f"All Databases Unchanged: "
        f"{passed and published}",
        "Source Data Modifications: 0",
        "Manufacturing SQL Views Created: 0",
        "New Database Foreign Keys Created: 0",
        "Business Metric Approval Completed: False",
        "Original Enterprise KPI Mapping Approved: False",
        "Manufacturing KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        "Unrestricted SQL Implementation Approved: False",
        f"Ready For Script 33A: {passed and published}",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Run Archive: {ARCHIVE}"
    ])

    return "\n".join(lines)


# =====================================================================
# 26. CONTROLLED EVIDENCE PUBLICATION
# =====================================================================

def publish_results():

    section("CONTROLLED EVIDENCE PUBLICATION")

    require(
        "All technical validation controls passed",
        all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
    )

    require(
        "No critical exceptions",
        not any(
            row["Severity"] == "CRITICAL"
            for row in REVIEWS
        )
    )

    controls_name = (
        "533_manufacturing_preimplementation_controls.csv"
    )

    reviews_name = (
        "534_manufacturing_preimplementation_review_register.csv"
    )

    summary_name = (
        "536_manufacturing_preimplementation_summary.txt"
    )

    certificate_name = (
        "537_manufacturing_preimplementation_certificate.json"
    )

    names = list(REPORTS) + [
        controls_name,
        reviews_name,
        LOG_PATH.name,
        summary_name,
        certificate_name
    ]

    require(
        "No existing preimplementation evidence collision",
        not any(
            (VALIDATION / name).exists()
            for name in names
        )
    )

    require(
        "No implementation contract document collision",
        not (DOCUMENTATION / DOCUMENT_NAME).exists()
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: final database checksum preserved",
            sha256(path) == DATABASE_HASHES[name]
        )

    document = build_document()

    for filename, rows in REPORTS.items():

        write_csv(
            ARCHIVE / filename,
            rows
        )

    write_csv(
        ARCHIVE / controls_name,
        CONTROLS
    )

    write_csv(
        ARCHIVE / reviews_name,
        REVIEWS
    )

    summary = build_summary(True, True)

    (ARCHIVE / summary_name).write_text(
        summary,
        encoding="utf-8"
    )

    log(summary)

    report_hashes = {
        name: sha256(ARCHIVE / name)
        for name in names
        if name != certificate_name
    }

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage": "4.7.5.3",

        "Script":
            "32_manufacturing_sql_preimplementation.py",

        "Version": "1.0",

        "Run_ID": RUN_ID,

        "Previous_Assessment_Run_ID":
            METRICS["Previous_Assessment_Run_ID"],

        "Previous_Metric_Definition_Run_ID":
            METRICS["Previous_Metric_Definition_Run_ID"],

        "Status": "PASSED",

        "Technical_Validation_Passed": True,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS),

        "Validation_Controls_Failed": 0,

        "Critical_Exceptions": 0,

        "Review_Exceptions": len(REVIEWS),

        "Stage_4_7_5_3_Technically_Completed": True,

        "Database_SHA256_Before": DATABASE_HASHES,

        "Database_SHA256_After": {
            name: sha256(path)
            for name, path in DATABASES.items()
        },

        "All_Databases_Unchanged": True,

        "Source_Data_Modifications": 0,

        "Manufacturing_SQL_Views_Created": 0,

        "New_Database_Foreign_Keys_Created": 0,

        "Business_Metric_Approval_Completed": False,

        "Original_Enterprise_KPI_Mapping_Approved": False,

        "Manufacturing_KPIs_Certified": 0,

        "Enterprise_Reporting_Currency_Confirmed": False,

        "Financial_Integration_Approved": False,

        "Historical_Monetary_Coverage_Reconciled":
            METRICS.get(
                "Historical_Monetary_Coverage_Reconciled",
                False
            ),

        "Original_Manufacturing_KPIs_Recovered":
            METRICS.get(
                "Original_Manufacturing_KPIs_Recovered",
                0
            ),

        "Unrestricted_SQL_Implementation_Approved": False,

        "Ready_For_Development_Database_Setup": True,

        "Ready_For_Script_33A": True,

        "Manufacturing_Preimplementation_Metrics":
            METRICS,

        "Input_Evidence_SHA256": INPUT_HASHES,

        "Validation_Report_SHA256": report_hashes,

        "Implementation_Contract_Document":
            str(DOCUMENTATION / DOCUMENT_NAME),

        "Implementation_Contract_Document_SHA256":
            sha256(document),

        "Evidence_Publication_Completed": True,

        "Completion_Date":
            datetime.now().isoformat()
    }

    certificate_path = ARCHIVE / certificate_name

    certificate_path.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=json_default
        ),
        encoding="utf-8"
    )

    published = []

    def publish_file(source, destination):

        with destination.open("xb") as target:

            published.append(destination)

            with source.open("rb") as original:

                shutil.copyfileobj(original, target)

        if sha256(source) != sha256(destination):

            raise RuntimeError(
                f"Publication checksum mismatch: "
                f"{destination}"
            )

    try:

        for name in names:

            if name == certificate_name:

                continue

            publish_file(
                ARCHIVE / name,
                VALIDATION / name
            )

        publish_file(
            document,
            DOCUMENTATION / DOCUMENT_NAME
        )

        # Publish the successful certificate last.

        publish_file(
            certificate_path,
            VALIDATION / certificate_name
        )

    except Exception:

        for path in reversed(published):

            path.unlink(missing_ok=True)

        raise

    print(
        "\nManufacturing preimplementation evidence "
        "published successfully."
    )

    print(
        "Ready for controlled manufacturing "
        "development setup: Script 33A."
    )


# =====================================================================
# 27. MAIN EXECUTION
# =====================================================================

def main():

    section("MANUFACTURING SQL PREIMPLEMENTATION VALIDATION")

    log(f"Run ID: {RUN_ID}")
    log(f"Project directory: {ROOT}")

    try:

        assessment, metric = verify_prerequisites()

        uri = DATABASES["Production"].resolve().as_uri()

        with closing(
            sqlite3.connect(
                uri + "?mode=ro",
                uri=True
            )
        ) as connection:

            connection.row_factory = sqlite3.Row

            connection.execute(
                "PRAGMA query_only = ON"
            )

            connection.execute(
                "PRAGMA foreign_keys = ON"
            )

            data, tables, existing_views = assess_database(
                connection
            )

            monetary = assess_monetary_precision(
                connection
            )

            reconcile_monetary_coverage(
                assessment,
                monetary
            )

            assess_relationships(
                connection,
                tables
            )

            assess_structural_consistency(
                connection
            )

            independent = {}

            independent.update(
                assess_production(connection)
            )

            independent.update(
                assess_labor(connection)
            )

            independent.update(
                assess_capacity(connection)
            )

            independent.update(
                assess_operations(connection)
            )

            independent.update(
                assess_costs(connection)
            )

            independent.update(
                assess_variances(connection)
            )

            reconcile_benchmarks(
                metric,
                independent
            )

            assess_fanout(connection)

            assess_kpi_continuity()

            assess_bom_methodology(data)

            assess_ledger_linkage(
                connection,
                tables
            )

            define_view_specs(
                connection,
                tables,
                existing_views
            )

            define_aggregation_standards()

        verify_preservation()

        assess_readiness()

        publish_results()

    except Exception as error:

        REVIEWS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Execution",
            "Description": str(error),
            "Details": traceback.format_exc()
        })

        log(traceback.format_exc())

        # Preserve failed-run evidence privately.
        # Do not publish a successful certificate.

        for filename, rows in REPORTS.items():

            write_csv(
                ARCHIVE / filename,
                rows
            )

        write_csv(
            ARCHIVE
            / "533_manufacturing_preimplementation_controls.csv",
            CONTROLS
        )

        write_csv(
            ARCHIVE
            / "534_manufacturing_preimplementation_review_register.csv",
            REVIEWS
        )

        summary = build_summary(False, False)

        (
            ARCHIVE
            / "536_manufacturing_preimplementation_summary.txt"
        ).write_text(
            summary,
            encoding="utf-8"
        )

        log(summary)

        raise SystemExit(1)


if __name__ == "__main__":

    main()
