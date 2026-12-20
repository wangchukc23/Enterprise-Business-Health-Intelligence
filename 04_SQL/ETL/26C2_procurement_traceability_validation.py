"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Stage 4.7.4.3.2C2

Supplementary Procurement Traceability Validation

Script:
26C2_procurement_traceability_validation.py

Version: 1.1

Purpose:
    Complete benchmark traceability and SQL dependency
    reconciliation before controlled production promotion.

Database policy:
    READ ONLY
    No database modifications.
    No production promotion.
    No business KPI approval.
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, getcontext
from collections import defaultdict
import sqlite3
import hashlib
import csv
import json
import time
import traceback


# ============================================================
# 1. CONFIGURATION
# ============================================================

getcontext().prec = 100

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

VALIDATION = SQL_ROOT / "Validation"

DATABASE = SQL_ROOT / "Database"

DEVELOPMENT = DATABASE / "Development"

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Procurement_Traceability_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

DATABASES = {
    "Production":
        DATABASE / "enterprise_business_health.db",

    "Procurement Development":
        DEVELOPMENT /
        "enterprise_business_health_procurement_dev.db",

    "Finance Development":
        DEVELOPMENT /
        "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT /
        "enterprise_business_health_sales_dev.db",
}

EXPECTED_PRODUCTION_HASH = (
    "A5E569601036852E665055562091165D"
    "84D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_DEVELOPMENT_HASH = (
    "E2D785C29B4205FBAD7D4F8521F68DF"
    "DAF3723031C245AD96A0D5181FB350B11"
)

EXPECTED_INDEPENDENT_RUN = "20261211_051421_471419"

EXPECTED_PREIMPLEMENTATION_RUN = "20261211_044204_411738"

REPORTING_CUTOFF = "2027-02-23"

TOLERANCE = Decimal("0.000001")

OUTPUTS = {
    "prerequisites":
        "384_procurement_traceability_prerequisites.csv",

    "benchmarks":
        "385_procurement_benchmark_traceability.csv",

    "dependencies":
        "386_procurement_actual_dependency_register.csv",

    "dependency_comparison":
        "387_procurement_dependency_reconciliation.csv",

    "preservation":
        "388_procurement_traceability_database_preservation.csv",

    "controls":
        "389_procurement_traceability_validation_controls.csv",

    "exceptions":
        "390_procurement_traceability_exceptions.csv",

    "summary":
        "391_procurement_traceability_summary.txt",

    "certificate":
        "392_procurement_traceability_certificate.json",

    "log":
        "393_procurement_traceability_execution.log",
}

CONTROLS = []
EXCEPTIONS = []
PREREQUISITES = []
BENCHMARK_RESULTS = []
DEPENDENCY_RESULTS = []
DEPENDENCY_COMPARISON = []
PRESERVATION = []

HASHES_BEFORE = {}
HASHES_AFTER = {}

CONNECTIONS = {}

INPUT_HASHES = {}

METRICS = {}

TECHNICAL_PASSED = False
PUBLICATION_COMPLETED = False


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    line = f"[{timestamp}] {message}"

    print(line, flush=True)

    with (
        ARCHIVE / OUTPUTS["log"]
    ).open("a", encoding="utf-8") as file:

        file.write(line + "\n")


def section(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def control(name, passed, details=""):

    passed = bool(passed)

    status = "PASS" if passed else "FAIL"

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": status,
        "Details": str(details),
    })

    log(f"{status}: {name}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Validation control",
            "Description": name,
            "Details": str(details),
        })

    return passed


def require(name, passed, details=""):

    if not control(name, passed, details):

        raise RuntimeError(
            f"Required control failed: {name}"
        )


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details),
    })

    log(f"REVIEW: {description}")


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_csv(path, rows, fields):

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()

        writer.writerows(rows)


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def decimal(value):

    return Decimal(str(value))


def minor(value):

    return int(
        (decimal(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def rounded(value, places=2):

    return decimal(value).quantize(
        Decimal("1").scaleb(-places),
        rounding=ROUND_HALF_UP
    )


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):

    result = connection.execute(
        sql,
        parameters
    ).fetchone()

    return result[0]


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute("PRAGMA query_only = ON")

    return connection


def sidecars(path):

    return [
        Path(str(path) + suffix)
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
        if Path(str(path) + suffix).exists()
    ]


def schema_objects(connection, object_type):

    return {
        row[0]: row[1]
        for row in connection.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,
            (object_type,)
        )
    }


# ============================================================
# 3. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    section("PREREQUISITE VALIDATION")

    require(
        "Project directory exists",
        ROOT.is_dir()
    )

    require(
        "Validation directory exists",
        VALIDATION.is_dir()
    )

    existing_outputs = [
        name
        for name in OUTPUTS.values()
        if (VALIDATION / name).exists()
    ]

    require(
        "Canonical output destinations unused",
        not existing_outputs,
        existing_outputs
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path),
            sidecars(path)
        )

        HASHES_BEFORE[name] = sha256(path)

        PREREQUISITES.append({
            "Run_ID": RUN_ID,
            "File": str(path),
            "SHA256": HASHES_BEFORE[name],
            "Status": "PASS",
        })

    require(
        "All database paths are distinct",
        len({
            path.resolve()
            for path in DATABASES.values()
        }) == 4
    )

    require(
        "Production checksum matches certified baseline",
        HASHES_BEFORE["Production"]
        == EXPECTED_PRODUCTION_HASH
    )

    require(
        "Procurement development checksum matches implementation",
        HASHES_BEFORE["Procurement Development"]
        == EXPECTED_DEVELOPMENT_HASH
    )

    required_files = [
        "332_procurement_sql_view_dependencies.csv",
        "335_procurement_sql_measure_reconciliation.csv",
        "339_procurement_sql_preimplementation_certificate.json",
        "376_procurement_benchmark_reconciliation.csv",
        "377_procurement_dependency_validation.csv",
        "382_procurement_independent_validation_certificate.json",
    ]

    for filename in required_files:

        path = VALIDATION / filename

        require(
            f"Required evidence exists: {filename}",
            path.is_file()
        )

        INPUT_HASHES[filename] = sha256(path)

        PREREQUISITES.append({
            "Run_ID": RUN_ID,
            "File": filename,
            "SHA256": INPUT_HASHES[filename],
            "Status": "PASS",
        })

    preimplementation = read_json(
        VALIDATION /
        "339_procurement_sql_preimplementation_certificate.json"
    )

    independent = read_json(
        VALIDATION /
        "382_procurement_independent_validation_certificate.json"
    )

    require(
        "Preimplementation run ID correct",
        preimplementation.get("Run_ID")
        == EXPECTED_PREIMPLEMENTATION_RUN
    )

    require(
        "Independent validation run ID correct",
        independent.get("Run_ID")
        == EXPECTED_INDEPENDENT_RUN
    )

    for name, certificate in [
        ("Preimplementation", preimplementation),
        ("Independent validation", independent)
    ]:

        require(
            f"{name}: technical validation passed",
            certificate.get(
                "Technical_Validation_Passed"
            ) is True
        )

        require(
            f"{name}: zero failed controls",
            certificate.get(
                "Validation_Controls_Failed"
            ) == 0
        )

        require(
            f"{name}: zero critical exceptions",
            certificate.get(
                "Critical_Exceptions"
            ) == 0
        )

    require(
        "Independent validation passed 825 controls",
        independent.get(
            "Validation_Controls_Passed"
        ) == 825
    )

    require(
        "Independent validation ready for promotion review",
        independent.get(
            "Ready_For_Production_Promotion_Review"
        ) is True
    )

    # Verify evidence against previous certificate hashes.
    evidence_checks = [
        (
            preimplementation,
            "332_procurement_sql_view_dependencies.csv"
        ),
        (
            preimplementation,
            "335_procurement_sql_measure_reconciliation.csv"
        ),
        (
            independent,
            "376_procurement_benchmark_reconciliation.csv"
        ),
        (
            independent,
            "377_procurement_dependency_validation.csv"
        ),
    ]

    for certificate, filename in evidence_checks:

        register = certificate.get(
            "Validation_Report_SHA256",
            {}
        )

        expected = register.get(filename)

        require(
            f"Certified evidence checksum available: {filename}",
            isinstance(expected, str)
        )

        require(
            f"Certified evidence checksum matches: {filename}",
            INPUT_HASHES[filename] == expected.upper()
        )

    for name in [
        "Production",
        "Procurement Development"
    ]:

        connection = readonly_connection(
            DATABASES[name]
        )

        CONNECTIONS[name] = connection

        require(
            f"{name}: read-only connection",
            scalar(
                connection,
                "PRAGMA query_only"
            ) == 1
        )


# ============================================================
# 4. SUPPLEMENTARY SOURCE RECONSTRUCTION
# ============================================================

def reconstruct_source_measures(connection):

    section("SUPPLEMENTARY SOURCE RECONSTRUCTION")

    results = {}

    # Purchase order header versus line totals.

    order_headers = {
        key: minor(amount)
        for key, amount in connection.execute(
            """
            SELECT PurchaseOrderID, OrderTotal
            FROM PurchaseOrder
            """
        )
    }

    order_lines = defaultdict(int)

    for key, amount in connection.execute(
        """
        SELECT PurchaseOrderID, LineTotal
        FROM PurchaseOrderLine
        """
    ):

        order_lines[key] += minor(amount)

    require(
        "Purchase order header and line keys reconcile",
        set(order_headers) == set(order_lines)
    )

    results["Purchase order header mismatches"] = sum(
        order_headers[key] != order_lines[key]
        for key in order_headers
    )

    results["Average purchase order value"] = rounded(
        Decimal(sum(order_headers.values()))
        / 100
        / len(order_headers)
    )

    # Invoice header and line reconciliation.

    invoices = {}

    for row in connection.execute(
        """
        SELECT
            PurchaseInvoiceID,
            SubTotal,
            TaxAmount,
            GrandTotal,
            SupplierID,
            InvoiceDate
        FROM PurchaseInvoice
        """
    ):

        key, subtotal, tax, grand, supplier, date = row

        invoices[key] = {
            "Subtotal": minor(subtotal),
            "Tax": minor(tax),
            "GrandTotal": minor(grand),
            "SupplierID": supplier,
            "InvoiceDate": date,
        }

    invoice_lines = defaultdict(int)

    for key, amount in connection.execute(
        """
        SELECT PurchaseInvoiceID, LineTotal
        FROM PurchaseInvoiceLine
        """
    ):

        invoice_lines[key] += minor(amount)

    require(
        "Invoice header and line keys reconcile",
        set(invoices) == set(invoice_lines)
    )

    results["Invoice subtotal mismatches"] = sum(
        data["Subtotal"] != invoice_lines[key]
        for key, data in invoices.items()
    )

    results["Invoice grand total mismatches"] = sum(
        data["Subtotal"] + data["Tax"]
        != data["GrandTotal"]
        for data in invoices.values()
    )

    # Receipt relationship not enforced as a foreign key.

    results["Undeclared receipt link orphans"] = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM PurchaseInvoiceLine AS i
        LEFT JOIN GoodsReceiptLine AS r
          ON i.GoodsReceiptLineID = r.GoodsReceiptLineID
        WHERE i.GoodsReceiptLineID IS NOT NULL
          AND r.GoodsReceiptLineID IS NULL
        """
    )

    # Independently reconstruct eligible payment allocation.

    eligible_minor = 0
    eligible_count = 0

    for row in connection.execute(
        """
        SELECT
            PurchaseInvoiceID,
            SupplierID,
            PaymentDate,
            Amount
        FROM DisbursementPayment
        """
    ):

        invoice_id, supplier, date, amount = row

        invoice = invoices.get(invoice_id)

        if invoice is None:
            continue

        if supplier != invoice["SupplierID"]:
            continue

        if not date or not invoice["InvoiceDate"]:
            continue

        if not (
            invoice["InvoiceDate"]
            <= date
            <= REPORTING_CUTOFF
        ):
            continue

        eligible_minor += minor(amount)

        eligible_count += 1

    results[
        "Eligible allocated payments minor units"
    ] = eligible_minor

    METRICS[
        "Supplementary_Eligible_Payment_Records"
    ] = eligible_count

    # Distinguish fully received from overreceived.

    columns = {
        row[1]
        for row in connection.execute(
            'PRAGMA table_info("vw_prc_order_fulfilment")'
        )
    }

    require(
        "Fulfilment classification column available",
        "FulfilmentClassification" in columns
    )

    classifications = dict(
        connection.execute(
            """
            SELECT FulfilmentClassification, COUNT(*)
            FROM vw_prc_order_fulfilment
            GROUP BY FulfilmentClassification
            """
        )
    )

    results["Fulfilment: Fully received"] = (
        classifications.get("Fully received", 0)
    )

    METRICS["Overreceived_Order_Lines"] = (
        classifications.get("Overreceived", 0)
    )

    require(
        "Fully received and overreceived categories distinguished",
        sum(classifications.values()) == 24842,
        classifications
    )

    return results


# ============================================================
# 5. COMPLETE BENCHMARK TRACEABILITY
# ============================================================

def validate_benchmarks(connection):

    section("ORIGINAL BENCHMARK TRACEABILITY")

    original = read_csv(
        VALIDATION /
        "335_procurement_sql_measure_reconciliation.csv"
    )

    independent = read_csv(
        VALIDATION /
        "376_procurement_benchmark_reconciliation.csv"
    )

    require(
        "33 original benchmark records",
        len(original) == 33
    )

    require(
        "40 independent benchmark records",
        len(independent) == 40
    )

    require(
        "Original benchmark names unique",
        len({r["Measure"] for r in original}) == 33
    )

    require(
        "Independent benchmark names unique",
        len({r["Benchmark"] for r in independent}) == 40
    )

    require(
        "All original benchmark records passed",
        all(r["Status"] == "PASS" for r in original)
    )

    require(
        "All independent benchmark records passed",
        all(r["Status"] == "PASS" for r in independent)
    )

    require(
        "Original benchmark lineage correct",
        all(
            r["Run_ID"] == EXPECTED_PREIMPLEMENTATION_RUN
            for r in original
        )
    )

    require(
        "Independent benchmark lineage correct",
        all(
            r["Run_ID"] == EXPECTED_INDEPENDENT_RUN
            for r in independent
        )
    )

    independent_map = {
        row["Benchmark"]: row
        for row in independent
    }

    supplementary = reconstruct_source_measures(
        connection
    )

    # Explicit semantic mapping.
    # Format:
    # original measure: (independent benchmark, divisor)

    mapping = {

        "Recorded purchase commitments minor units":
            ("Recorded commitments minor units", 1),

        "Purchase order count":
            ("Purchase order records", 1),

        "Purchase invoice SubTotal minor units":
            ("Invoice subtotal minor units", 1),

        "Purchase invoice TaxAmount minor units":
            ("Invoice tax minor units", 1),

        "Purchase invoice GrandTotal minor units":
            ("Invoice grand total minor units", 1),

        "Converted requisitions":
            ("Converted requisitions", 1),

        "Average procurement cycle days":
            ("Average requisition conversion days", 1),

        "Fulfilment: No observed eligible receipt":
            ("Unreceived order lines", 1),

        "Fulfilment: Partially received":
            ("Partially received order lines", 1),

        "Completed purchase orders":
            ("Completed orders", 1),

        "On-time completed purchase orders":
            ("On-time completed orders", 1),

        "On-time delivery percentage":
            ("On-time delivery percentage", 1),

        "Comparable invoice lines":
            ("Comparable price lines", 1),

        "Diagnostic purchase price variance":
            ("Purchase price variance minor units", 100),

        "Matching: Structurally matched":
            ("Structurally matched invoice lines", 1),

        "Matching: Non-PO invoice line":
            ("Non-PO invoice lines", 1),

        "Recorded payments minor units":
            ("Recorded payment minor units", 1),

        "Outstanding invoice balance minor units":
            ("Outstanding invoice balance minor units", 1),

        "Overpayment balance minor units":
            ("Excess payment minor units", 1),

        "Overdue invoice balance minor units":
            ("Overdue invoice balance minor units", 1),

        "Fully settled invoices":
            ("Settled invoices", 1),

        "On-time settled invoices":
            ("On-time settled invoices", 1),

        "On-time settlement percentage":
            ("On-time settlement percentage", 1),

        "Top five supplier concentration percentage":
            ("Top-five supplier concentration percentage", 1),

        "Approved suppliers":
            ("Approved suppliers", 1),

        "Orders from currently unapproved suppliers":
            ("Orders from unapproved suppliers", 1),
    }

    used_independent = set()

    direct_count = 0
    reconstructed_count = 0

    for row in original:

        measure = row["Measure"]

        expected = decimal(
            row["Independent_SQL_Value"]
        )

        previous = decimal(
            row["Previous_Value"]
        )

        require(
            f"Original measure internally reconciled: {measure}",
            previous == expected
            and decimal(row["Difference"]) == 0
        )

        if measure in mapping:

            target, divisor = mapping[measure]

            require(
                f"Independent benchmark available: {target}",
                target in independent_map
            )

            reference = independent_map[target]

            actual = (
                decimal(reference["Independent_Result"])
                / Decimal(divisor)
            )

            method = "Independent benchmark mapping"

            used_independent.add(target)

            direct_count += 1

        elif measure in supplementary:

            target = "Supplementary reconstruction"

            divisor = 1

            actual = decimal(
                supplementary[measure]
            )

            method = "Supplementary source/view calculation"

            reconstructed_count += 1

        else:

            target = "UNMAPPED"
            divisor = 1
            actual = None
            method = "Unresolved"

        if (
            "percentage" in measure.lower()
            or measure == "Average procurement cycle days"
        ):

            tolerance = TOLERANCE

        else:

            tolerance = Decimal("0")

        difference = (
            abs(expected - actual)
            if actual is not None
            else None
        )

        passed = (
            difference is not None
            and difference <= tolerance
        )

        BENCHMARK_RESULTS.append({
            "Run_ID": RUN_ID,
            "Original_Measure": measure,
            "Original_Value": str(expected),
            "Mapped_Benchmark": target,
            "Validation_Method": method,
            "Unit_Divisor": divisor,
            "Reconciled_Value": (
                str(actual)
                if actual is not None
                else ""
            ),
            "Absolute_Difference": (
                str(difference)
                if difference is not None
                else ""
            ),
            "Tolerance": str(tolerance),
            "Status": "PASS" if passed else "FAIL",
        })

        control(
            f"Benchmark traceability: {measure}",
            passed,
            f"Expected={expected}; Actual={actual}"
        )

    METRICS.update({
        "Original_Benchmarks": len(original),
        "Independent_Benchmarks": len(independent),
        "Direct_Benchmark_Mappings": direct_count,
        "Supplementary_Benchmark_Reconstructions":
            reconstructed_count,

        "Original_Benchmarks_Reconciled": sum(
            r["Status"] == "PASS"
            for r in BENCHMARK_RESULTS
        ),

        "Original_Benchmarks_Failed": sum(
            r["Status"] == "FAIL"
            for r in BENCHMARK_RESULTS
        ),

        "Independent_Benchmarks_Used_Directly":
            len(used_independent),
    })

    require(
        "All 33 original benchmarks reconciled",
        len(BENCHMARK_RESULTS) == 33
        and all(
            r["Status"] == "PASS"
            for r in BENCHMARK_RESULTS
        )
    )


# ============================================================
# 6. SQLITE DEPENDENCY INSPECTION
# ============================================================


def inspect_dependencies(connection, view_name, objects):

    """
    Inspect direct dependencies using CTE-aware SQL parsing.

    Physical tables and persistent SQL views are included.
    CTE names, derived tables and aliases are excluded.

    SQLite compilation is retained as an additional
    executable SQL validation control.
    """

    import sqlglot

    from sqlglot import exp
    from sqlglot.optimizer.scope import traverse_scope

    row = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'view'
          AND name = ?
        """,
        (view_name,)
    ).fetchone()

    if row is None or not row[0]:

        raise RuntimeError(
            f"SQL definition unavailable: {view_name}"
        )

    definition = row[0]

    parsed = sqlglot.parse_one(
        definition,
        read="sqlite"
    )

    if not isinstance(parsed, exp.Create):

        raise RuntimeError(
            f"Unexpected SQL statement: {view_name}"
        )

    query = parsed.expression

    if query is None:

        raise RuntimeError(
            f"View query unavailable: {view_name}"
        )

    scopes = traverse_scope(query)

    if not scopes:

        raise RuntimeError(
            f"No SQL query scopes identified: {view_name}"
        )

    observations = set()
    unresolved = set()

    for scope in scopes:

        for alias, selected in scope.selected_sources.items():

            node, resolved_source = selected

            # Persistent tables and views are represented
            # as Table expressions. CTEs and derived
            # queries resolve to Scope objects.

            if not isinstance(resolved_source, exp.Table):
                continue

            object_name = resolved_source.name

            if not object_name:
                continue

            lookup = object_name.casefold()

            if lookup not in objects:

                unresolved.add(object_name)

                continue

            dependency = objects[lookup]

            if dependency == view_name:

                raise RuntimeError(
                    f"Self-referencing view: {view_name}"
                )

            observations.add(dependency)

    if unresolved:

        raise RuntimeError(
            f"{view_name}: unresolved SQL objects: "
            f"{sorted(unresolved)}"
        )

    if not observations:

        raise RuntimeError(
            f"No persistent dependencies detected: "
            f"{view_name}"
        )

    # Confirm that SQLite can compile the original view.
    # No data or schema modifications are performed.

    connection.execute(
        f"SELECT * FROM {quote(view_name)} LIMIT 0"
    ).fetchall()

    return observations


def validate_dependencies(connection):

    section("SQL DEPENDENCY TRACEABILITY")

    specifications = read_csv(
        VALIDATION /
        "332_procurement_sql_view_dependencies.csv"
    )

    previous = read_csv(
        VALIDATION /
        "377_procurement_dependency_validation.csv"
    )

    require(
        "40 original dependency records",
        len(specifications) == 40
    )

    require(
        "62 previous dependency observations",
        len(previous) == 62
    )

    require(
        "Previous dependency controls passed",
        all(r["Status"] == "PASS" for r in previous)
    )

    require(
        "Previous dependency report lineage correct",
        all(
            r["Run_ID"] == EXPECTED_INDEPENDENT_RUN
            for r in previous
        )
    )

    planned = {
        (row["View_Name"], row["Dependency"])
        for row in specifications
    }

    previous_unique = {
        (row["View_Name"], row["Dependency"])
        for row in previous
    }

    require(
        "40 unique planned dependencies",
        len(planned) == 40
    )

    require(
        "Previous dependency register contains planned pairs",
        planned.issubset(previous_unique)
    )

    tables = schema_objects(connection, "table")

    views = schema_objects(connection, "view")

    procurement_views = {
        name
        for name in views
        if name.startswith("vw_prc_")
    }

    require(
        "20 procurement views available",
        len(procurement_views) == 20
    )

    require(
        "48 total development views available",
        len(views) == 48
    )

    objects = {
        name.casefold(): name
        for name in set(tables) | set(views)
    }

    actual = set()

    for view_name in sorted(procurement_views):

        dependencies = inspect_dependencies(
            connection,
            view_name,
            objects
        )

        control(
            f"CTE-aware SQL dependency inspection: {view_name}",
            bool(dependencies),
            sorted(dependencies)
        )

        for dependency in sorted(dependencies):

            actual.add((view_name, dependency))

            DEPENDENCY_RESULTS.append({
                "Run_ID": RUN_ID,
                "View_Name": view_name,
                "Dependency": dependency,
                "Dependency_Type": (
                    "VIEW"
                    if dependency in views
                    else "TABLE"
                ),
                "Inspection_Method":
                    "CTE-aware SQLGlot scope analysis and SQLite compilation",

                "Dependency_Exists": True,
            })

    # Construct actual dependency graph.

    graph = defaultdict(set)

    for view_name, dependency in actual:

        graph[view_name].add(dependency)

    def reachable(start, target, visited=None):

        if visited is None:
            visited = set()

        if start in visited:
            return False

        visited.add(start)

        for dependency in graph.get(start, set()):

            if dependency == target:
                return True

            if reachable(
                dependency,
                target,
                visited
            ):
                return True

        return False

    def has_cycle(node, active, completed):

        if node in active:
            return True

        if node in completed:
            return False

        active.add(node)

        for dependency in graph.get(node, set()):

            if dependency in procurement_views:

                if has_cycle(
                    dependency,
                    active,
                    completed
                ):

                    return True

        active.remove(node)

        completed.add(node)

        return False

    cycle_detected = any(
        has_cycle(view, set(), set())
        for view in procurement_views
    )

    require(
        "No circular procurement view dependencies",
        not cycle_detected
    )

    # Compare planned and observed dependencies.
    # A transitive dependency is documented separately;
    # it is not falsely described as a direct match.

    for view_name, dependency in sorted(
        planned | actual
    ):

        pair = (view_name, dependency)

        planned_direct = pair in planned

        actual_direct = pair in actual

        if planned_direct and actual_direct:

            classification = "DIRECT MATCH"

            status = "PASS"

        elif (
            planned_direct
            and reachable(view_name, dependency)
        ):

            classification = (
                "PLANNED DEPENDENCY AVAILABLE TRANSITIVELY"
            )

            status = "REVIEW"

        elif planned_direct:

            classification = (
                "PLANNED DEPENDENCY NOT OBSERVED"
            )

            status = "REVIEW"

        else:

            classification = (
                "ADDITIONAL IMPLEMENTED DEPENDENCY"
            )

            status = "REVIEW"

        DEPENDENCY_COMPARISON.append({
            "Run_ID": RUN_ID,
            "View_Name": view_name,
            "Dependency": dependency,
            "Planned_Direct": planned_direct,
            "Observed_Direct": actual_direct,
            "Classification": classification,
            "Status": status,
        })

        if status == "REVIEW":

            review(
                "Dependency traceability",
                f"{view_name} -> {dependency}",
                classification
            )

    missing = planned - actual

    additional = actual - planned

    exact_equivalence = planned == actual

    METRICS.update({
        "Planned_Dependency_Records": len(planned),

        "Previous_Dependency_Report_Records":
            len(previous),

        "Previous_Unique_Dependency_Pairs":
            len(previous_unique),

        "Previous_Duplicate_Dependency_Observations":
            len(previous) - len(previous_unique),

        "Actual_Direct_Dependencies": len(actual),

        "Direct_Dependency_Matches":
            len(planned & actual),

        "Planned_Dependencies_Not_Directly_Observed":
            len(missing),

        "Additional_Implemented_Dependencies":
            len(additional),

        "Exact_Dependency_Register_Equivalence":
            exact_equivalence,

        "Circular_Dependencies_Detected":
            cycle_detected,
    })

    require(
        "All actual dependency objects exist",
        all(
            dependency in tables or dependency in views
            for _, dependency in actual
        )
    )

    require(
        "All procurement views have observed dependencies",
        {view for view, _ in actual}
        == procurement_views
    )

    control(
        "Dependency comparison register completed",
        len(DEPENDENCY_COMPARISON)
        == len(planned | actual)
    )

    if not exact_equivalence:

        review(
            "Dependency governance",
            "Exact direct dependency equivalence not established",
            "Inspect reconciliation report before promotion."
        )


# ============================================================
# 7. DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def validate_preservation():

    section("DATABASE AND EVIDENCE PRESERVATION")

    for connection in CONNECTIONS.values():

        connection.close()

    CONNECTIONS.clear()

    for name, path in DATABASES.items():

        if name not in HASHES_BEFORE:
            continue

        HASHES_AFTER[name] = sha256(path)

        unchanged = (
            HASHES_BEFORE[name]
            == HASHES_AFTER[name]
        )

        PRESERVATION.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "SHA256_Before": HASHES_BEFORE[name],
            "SHA256_After": HASHES_AFTER[name],
            "Unchanged": unchanged,
        })

        control(
            f"{name}: database unchanged",
            unchanged
        )

        control(
            f"{name}: no SQLite sidecars after execution",
            not sidecars(path)
        )

    for filename, before in INPUT_HASHES.items():

        path = VALIDATION / filename

        control(
            f"Previous evidence unchanged: {filename}",
            path.is_file()
            and sha256(path) == before
        )


# ============================================================
# 8. BUSINESS GOVERNANCE
# ============================================================

def document_governance():

    section("BUSINESS GOVERNANCE")

    review(
        "Business approval",
        "Procurement KPI definitions remain provisional"
    )

    review(
        "Reporting currency",
        "Enterprise reporting currency remains unconfirmed"
    )

    review(
        "Financial integration",
        "Procurement-to-ledger integration remains unapproved"
    )

    review(
        "Previous independent validation",
        "18 previous review exceptions remain applicable",
        "Supplementary validation does not automatically "
        "close previous governance exceptions."
    )


# ============================================================
# 9. EVIDENCE GENERATION
# ============================================================

def generate_reports():

    global TECHNICAL_PASSED

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    critical = sum(
        row["Severity"] == "CRITICAL"
        for row in EXCEPTIONS
    )

    reviews = sum(
        row["Severity"] == "REVIEW"
        for row in EXCEPTIONS
    )

    all_unchanged = (
        len(PRESERVATION) == 4
        and all(
            row["Unchanged"]
            for row in PRESERVATION
        )
    )

    benchmark_complete = (
        len(BENCHMARK_RESULTS) == 33
        and all(
            row["Status"] == "PASS"
            for row in BENCHMARK_RESULTS
        )
    )

    dependency_complete = (
        METRICS.get(
            "Exact_Dependency_Register_Equivalence",
            False
        )
    )

    TECHNICAL_PASSED = (
        failed == 0
        and critical == 0
        and all_unchanged
        and benchmark_complete
        and len(DEPENDENCY_RESULTS) > 0
        and not METRICS.get(
            "Circular_Dependencies_Detected",
            True
        )
    )

    ready_for_promotion = (
        TECHNICAL_PASSED
        and dependency_complete
    )

    reports = [

        (
            "prerequisites",
            PREREQUISITES,
            [
                "Run_ID", "File", "SHA256", "Status"
            ]
        ),

        (
            "benchmarks",
            BENCHMARK_RESULTS,
            [
                "Run_ID",
                "Original_Measure",
                "Original_Value",
                "Mapped_Benchmark",
                "Validation_Method",
                "Unit_Divisor",
                "Reconciled_Value",
                "Absolute_Difference",
                "Tolerance",
                "Status",
            ]
        ),

        (
            "dependencies",
            DEPENDENCY_RESULTS,
            [
                "Run_ID",
                "View_Name",
                "Dependency",
                "Dependency_Type",
                "Inspection_Method",
                "Dependency_Exists",
            ]
        ),

        (
            "dependency_comparison",
            DEPENDENCY_COMPARISON,
            [
                "Run_ID",
                "View_Name",
                "Dependency",
                "Planned_Direct",
                "Observed_Direct",
                "Classification",
                "Status",
            ]
        ),

        (
            "preservation",
            PRESERVATION,
            [
                "Run_ID",
                "Database",
                "SHA256_Before",
                "SHA256_After",
                "Unchanged",
            ]
        ),

        (
            "controls",
            CONTROLS,
            [
                "Run_ID",
                "Control",
                "Status",
                "Details",
            ]
        ),

        (
            "exceptions",
            EXCEPTIONS,
            [
                "Run_ID",
                "Severity",
                "Category",
                "Description",
                "Details",
            ]
        ),
    ]

    for key, rows, fields in reports:

        write_csv(
            ARCHIVE / OUTPUTS[key],
            rows,
            fields
        )

    if ready_for_promotion:

        status = (
            "PASSED - COMPLETE TECHNICAL TRACEABILITY"
        )

    elif TECHNICAL_PASSED:

        status = (
            "PASSED - BENCHMARK TRACEABILITY; "
            "DEPENDENCY REVIEW REQUIRED"
        )

    else:

        status = "FAILED - VALIDATION REQUIREMENTS NOT MET"

    elapsed = round(
        time.perf_counter() - START_TIME,
        2
    )

    summary = [
        "=" * 78,
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
        "SUPPLEMENTARY PROCUREMENT TRACEABILITY VALIDATION",
        "STAGE 4.7.4.3.2C2",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Status: {status}",
        "",
        "TRACEABILITY METRICS",
        "-" * 78,
    ]

    for key, value in METRICS.items():

        summary.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    summary.extend([
        "",
        "FINAL VALIDATION STATUS",
        "-" * 78,
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {len(CONTROLS) - failed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {critical}",
        f"Review Exceptions: {reviews}",
        f"All Databases Unchanged: {all_unchanged}",
        f"Original Benchmark Traceability Completed: "
        f"{benchmark_complete}",
        f"Exact Dependency Equivalence Confirmed: "
        f"{dependency_complete}",
        f"Technical Validation Passed: {TECHNICAL_PASSED}",
        f"Ready For Controlled Production Promotion: "
        f"{ready_for_promotion}",
        "Production Promotion Performed: False",
        "Business Metric Approval Completed: False",
        "Procurement KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        f"Execution Time Seconds: {elapsed}",
        f"Run Archive: {ARCHIVE}",
        "=" * 78,
    ])

    summary_text = "\n".join(summary)

    (ARCHIVE / OUTPUTS["summary"]).write_text(
        summary_text,
        encoding="utf-8"
    )

    report_hashes = {
        OUTPUTS[key]: sha256(ARCHIVE / OUTPUTS[key])
        for key in [
            "prerequisites",
            "benchmarks",
            "dependencies",
            "dependency_comparison",
            "preservation",
            "controls",
            "exceptions",
            "summary",
        ]
    }

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage": "4.7.4.3.2C2",

        "Script":
            "26C2_procurement_traceability_validation.py",

        "Version": "1.1",

        "Run_ID": RUN_ID,

        "Previous_Independent_Validation_Run_ID":
            EXPECTED_INDEPENDENT_RUN,

        "Status": status,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed": failed,

        "Critical_Exceptions": critical,

        "Review_Exceptions": reviews,

        "Technical_Validation_Passed":
            TECHNICAL_PASSED,

        "Original_Benchmark_Traceability_Completed":
            benchmark_complete,

        "Exact_Dependency_Register_Equivalence_Confirmed":
            dependency_complete,

        "Ready_For_Controlled_Production_Promotion":
            ready_for_promotion,

        "Production_Promotion_Performed": False,

        "Production_Promotion_Authorised": False,

        "Database_Modifications_Performed": False,

        "Business_Metric_Approval_Completed": False,

        "Procurement_KPIs_Certified": 0,

        "Enterprise_Reporting_Currency_Confirmed": False,

        "Financial_Integration_Approved": False,

        "Database_SHA256_Before": HASHES_BEFORE,

        "Database_SHA256_After": HASHES_AFTER,

        "All_Databases_Unchanged": all_unchanged,

        "Input_Evidence_SHA256": INPUT_HASHES,

        "Validation_Report_SHA256": report_hashes,

        "Traceability_Metrics": METRICS,

        "Evidence_Publication_Completed": False,

        "Completion_Date":
            datetime.now().isoformat(timespec="seconds"),
    }

    certificate_path = (
        ARCHIVE / OUTPUTS["certificate"]
    )

    certificate_path.write_text(
        json.dumps(certificate, indent=4),
        encoding="utf-8"
    )

    print("\n" + summary_text)

    return certificate


# ============================================================
# 10. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

def publish_reports(certificate):

    global PUBLICATION_COMPLETED

    section("CONTROLLED EVIDENCE PUBLICATION")

    if not TECHNICAL_PASSED:

        log(
            "Validation failed. Evidence retained in run archive."
        )

        return

    # Never overwrite previous successful reports.

    for filename in OUTPUTS.values():

        if (VALIDATION / filename).exists():

            raise FileExistsError(
                f"Publication destination exists: {filename}"
            )

    created = []

    try:

        for key, filename in OUTPUTS.items():

            if key in ("certificate", "log"):
                continue

            source = ARCHIVE / filename

            destination = VALIDATION / filename

            with destination.open("xb") as file:

                created.append(destination)

                file.write(source.read_bytes())

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Publication checksum mismatch: {filename}"
                )

        certificate[
            "Evidence_Publication_Completed"
        ] = True

        certificate_text = json.dumps(
            certificate,
            indent=4
        )

        (
            ARCHIVE / OUTPUTS["certificate"]
        ).write_text(
            certificate_text,
            encoding="utf-8"
        )

        log("Validation evidence publication completed.")

        log_destination = VALIDATION / OUTPUTS["log"]

        with log_destination.open("xb") as file:

            created.append(log_destination)

            file.write(
                (ARCHIVE / OUTPUTS["log"]).read_bytes()
            )

        # Publish certificate last.

        destination = (
            VALIDATION / OUTPUTS["certificate"]
        )

        with destination.open(
            "x",
            encoding="utf-8"
        ) as file:

            created.append(destination)

            file.write(certificate_text)

        PUBLICATION_COMPLETED = True

    except Exception:

        for path in reversed(created):

            if path.exists():
                path.unlink()

        certificate[
            "Evidence_Publication_Completed"
        ] = False

        (
            ARCHIVE / OUTPUTS["certificate"]
        ).write_text(
            json.dumps(certificate, indent=4),
            encoding="utf-8"
        )

        raise


# ============================================================
# 11. MAIN EXECUTION
# ============================================================

def main():

    section(
        "SUPPLEMENTARY PROCUREMENT TRACEABILITY VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    try:

        validate_prerequisites()

        connection = CONNECTIONS[
            "Procurement Development"
        ]

        validate_benchmarks(connection)

        validate_dependencies(connection)

        document_governance()

    except Exception as error:

        control(
            "Validation execution completed",
            False,
            str(error)
        )

        log(traceback.format_exc())

    finally:

        try:

            validate_preservation()

        except Exception as error:

            control(
                "Database preservation validation completed",
                False,
                str(error)
            )

            log(traceback.format_exc())

    certificate = generate_reports()

    try:

        publish_reports(certificate)

    except Exception as error:

        log(f"PUBLICATION FAILED: {error}")

        log(traceback.format_exc())

        return 1

    print(
        "\nEvidence Publication Completed:",
        PUBLICATION_COMPLETED
    )

    if not TECHNICAL_PASSED:

        return 1

    return 0


if __name__ == "__main__":

    raise SystemExit(main())