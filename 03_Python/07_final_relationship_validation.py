
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 2.7: Final Relationship and Cardinality Validation
# ============================================================

from pathlib import Path
from functools import lru_cache
from collections import defaultdict

import pandas as pd


# ============================================================
# 1. PROJECT DIRECTORY CONFIGURATION
# ============================================================

def find_project_root():

    possible_paths = [
        Path.cwd(),
        *Path(__file__).resolve().parents,
        Path(
            r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
        )
    ]

    for path in possible_paths:

        reference_file = (
            path
            / "02_Data"
            / "Reference"
            / "15_relationship_review.csv"
        )

        if reference_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located. "
        "Check the project folder and reference files."
    )


PROJECT_ROOT = find_project_root()

RAW_DIR = PROJECT_ROOT / "02_Data" / "Raw"
REFERENCE_DIR = PROJECT_ROOT / "02_Data" / "Reference"

REFERENCE_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE RELATIONSHIP VALIDATION")
print("=" * 65)

print("Project root:", PROJECT_ROOT)
print("Raw directory:", RAW_DIR)
print("Reference directory:", REFERENCE_DIR)


# ============================================================
# 2. LOAD RELATIONSHIP REGISTER
# ============================================================

relationship_file = (
    REFERENCE_DIR / "15_relationship_review.csv"
)

relationships = pd.read_csv(relationship_file)

required_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key_Candidate"
]

missing_columns = [
    column
    for column in required_columns
    if column not in relationships.columns
]

if missing_columns:
    raise ValueError(
        f"Missing relationship columns: {missing_columns}"
    )

relationships = relationships.drop_duplicates(
    subset=required_columns
).reset_index(drop=True)


# ============================================================
# 3. DISCOVER ORIGINAL DATASET TABLES
# ============================================================

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:
        raise ValueError(
            f"Duplicate raw table filename: {file.stem}"
        )

    raw_files[file.stem] = file

if not raw_files:
    raise FileNotFoundError(
        f"No CSV files found in {RAW_DIR}"
    )

print("\nRaw tables discovered:", len(raw_files))
print("Relationships to evaluate:", len(relationships))

if len(raw_files) != 82:
    print("WARNING: Expected 82 original tables.")


# ============================================================
# 4. KEY COLUMN LOADING FUNCTION
# ============================================================

@lru_cache(maxsize=32)
def load_key(table, column):

    if table not in raw_files:

        raise FileNotFoundError(
            f"Table not found: {table}"
        )

    file_path = raw_files[table]

    try:

        data = pd.read_csv(
            file_path,
            usecols=[column],
            dtype="string",
            keep_default_na=False,
            encoding="utf-8-sig"
        )

    except UnicodeDecodeError:

        data = pd.read_csv(
            file_path,
            usecols=[column],
            dtype="string",
            keep_default_na=False,
            encoding="cp1252"
        )

    values = data[column].str.strip()

    return values.replace("", pd.NA)


# ============================================================
# 5. CORE BUSINESS RELATIONSHIP RULES
# ============================================================

# Format:
# (Parent table, Child table, Foreign key)
#
# These rules represent proposed business relationships.
# A rule is approved only when data validation also passes.

business_rules = {

    # --------------------------------------------------------
    # SALES AND CUSTOMER MANAGEMENT
    # --------------------------------------------------------

    ("Customer", "SalesOrder", "CustomerID"),
    ("Customer", "SalesInvoice", "CustomerID"),
    ("Customer", "CashReceipt", "CustomerID"),

    ("SalesOrder", "SalesOrderLine", "SalesOrderID"),
    ("SalesOrder", "SalesInvoice", "SalesOrderID"),
    ("SalesOrder", "Shipment", "SalesOrderID"),

    ("SalesOrderLine", "SalesInvoiceLine", "SalesOrderLineID"),
    ("SalesOrderLine", "ShipmentLine", "SalesOrderLineID"),

    ("SalesInvoice", "SalesInvoiceLine", "SalesInvoiceID"),
    ("SalesInvoice", "CashReceiptApplication", "SalesInvoiceID"),

    ("Shipment", "ShipmentLine", "ShipmentID"),

    ("SalesReturn", "SalesReturnLine", "SalesReturnID"),

    ("CreditMemo", "CreditMemoLine", "CreditMemoID"),

    ("CashReceipt", "CashReceiptApplication", "CashReceiptID"),

    ("Item", "SalesOrderLine", "ItemID"),
    ("Item", "SalesInvoiceLine", "ItemID"),
    ("Item", "ShipmentLine", "ItemID"),
    ("Item", "SalesReturnLine", "ItemID"),

    ("PriceList", "PriceListLine", "PriceListID"),
    ("Item", "PriceListLine", "ItemID"),

    (
        "SalesCommissionPayment",
        "SalesCommissionPaymentLine",
        "SalesCommissionPaymentID"
    ),

    # --------------------------------------------------------
    # PROCUREMENT AND ACCOUNTS PAYABLE
    # --------------------------------------------------------

    ("Supplier", "PurchaseOrder", "SupplierID"),
    ("Supplier", "PurchaseInvoice", "SupplierID"),
    ("Supplier", "DisbursementPayment", "SupplierID"),

    ("PurchaseOrder", "PurchaseOrderLine", "PurchaseOrderID"),
    ("PurchaseOrder", "GoodsReceipt", "PurchaseOrderID"),
    ("PurchaseOrder", "PurchaseInvoice", "PurchaseOrderID"),

    ("PurchaseOrderLine", "GoodsReceiptLine", "POLineID"),
    ("PurchaseOrderLine", "PurchaseInvoiceLine", "POLineID"),

    ("GoodsReceipt", "GoodsReceiptLine", "GoodsReceiptID"),

    ("PurchaseInvoice", "PurchaseInvoiceLine", "PurchaseInvoiceID"),

    (
        "PurchaseInvoice",
        "DisbursementPayment",
        "PurchaseInvoiceID"
    ),

    ("Item", "PurchaseOrderLine", "ItemID"),
    ("Item", "GoodsReceiptLine", "ItemID"),
    ("Item", "PurchaseInvoiceLine", "ItemID"),

    # --------------------------------------------------------
    # MANUFACTURING AND PRODUCTION
    # --------------------------------------------------------

    ("BillOfMaterial", "BillOfMaterialLine", "BOMID"),
    ("BillOfMaterial", "WorkOrder", "BOMID"),

    ("Routing", "RoutingOperation", "RoutingID"),
    ("Routing", "WorkOrder", "RoutingID"),

    ("WorkCenter", "RoutingOperation", "WorkCenterID"),
    ("WorkCenter", "WorkCenterCalendar", "WorkCenterID"),
    ("WorkCenter", "WorkOrderOperation", "WorkCenterID"),

    ("WorkOrder", "WorkOrderOperation", "WorkOrderID"),
    ("WorkOrder", "MaterialIssue", "WorkOrderID"),
    ("WorkOrder", "ProductionCompletion", "WorkOrderID"),
    ("WorkOrder", "WorkOrderClose", "WorkOrderID"),
    ("WorkOrder", "LaborTimeEntry", "WorkOrderID"),

    (
        "WorkOrderOperation",
        "WorkOrderOperationSchedule",
        "WorkOrderOperationID"
    ),

    ("MaterialIssue", "MaterialIssueLine", "MaterialIssueID"),

    (
        "ProductionCompletion",
        "ProductionCompletionLine",
        "ProductionCompletionID"
    ),

    ("Item", "WorkOrder", "ItemID"),
    ("Item", "MaterialIssueLine", "ItemID"),
    ("Item", "ProductionCompletionLine", "ItemID"),

    # --------------------------------------------------------
    # HUMAN RESOURCES AND PAYROLL
    # --------------------------------------------------------

    ("Employee", "EmployeeAbsence", "EmployeeID"),
    ("Employee", "AttendanceException", "EmployeeID"),
    ("Employee", "EmployeeShiftAssignment", "EmployeeID"),
    ("Employee", "EmployeeShiftRoster", "EmployeeID"),
    ("Employee", "TimeClockEntry", "EmployeeID"),
    ("Employee", "TimeClockPunch", "EmployeeID"),
    ("Employee", "OvertimeApproval", "EmployeeID"),
    ("Employee", "LaborTimeEntry", "EmployeeID"),
    ("Employee", "PayrollRegister", "EmployeeID"),
    ("Employee", "PayrollPayment", "EmployeeID"),

    ("PayrollPeriod", "PayrollRegister", "PayrollPeriodID"),
    ("PayrollPeriod", "PayrollPayment", "PayrollPeriodID"),

    (
        "PayrollRegister",
        "PayrollRegisterLine",
        "PayrollRegisterID"
    ),

    (
        "PayrollRegister",
        "PayrollPayment",
        "PayrollRegisterID"
    ),

    ("ShiftDefinition", "EmployeeShiftAssignment", "ShiftID"),
    ("ShiftDefinition", "EmployeeShiftRoster", "ShiftID"),

    # --------------------------------------------------------
    # FINANCE AND ACCOUNTING
    # --------------------------------------------------------

    ("Account", "GLEntry", "AccountID"),
    ("Account", "BudgetLine", "AccountID"),

    ("CostCenter", "GLEntry", "CostCenterID"),
    ("CostCenter", "BudgetLine", "CostCenterID"),

    ("Budget", "BudgetLine", "BudgetID"),

    ("JournalEntry", "GLEntry", "JournalEntryID"),

    ("FixedAsset", "FixedAssetEvent", "FixedAssetID"),

    ("DebtAgreement", "DebtScheduleLine", "DebtAgreementID"),

    # --------------------------------------------------------
    # INVENTORY AND SUPPLY PLANNING
    # --------------------------------------------------------

    ("Item", "DemandForecast", "ItemID"),
    ("Item", "InventoryPolicy", "ItemID"),
    ("Item", "MaterialRequirementPlan", "ItemID"),
    ("Item", "SupplyPlanRecommendation", "ItemID"),

    ("Warehouse", "DemandForecast", "WarehouseID"),
    ("Warehouse", "InventoryPolicy", "WarehouseID"),
    ("Warehouse", "MaterialRequirementPlan", "WarehouseID"),
    ("Warehouse", "SupplyPlanRecommendation", "WarehouseID"),

    ("WorkCenter", "RoughCutCapacityPlan", "WorkCenterID"),

    # --------------------------------------------------------
    # SERVICE MANAGEMENT
    # --------------------------------------------------------

    ("Customer", "ServiceEngagement", "CustomerID"),

    (
        "ServiceEngagement",
        "ServiceBillingLine",
        "ServiceEngagementID"
    ),

    (
        "ServiceEngagement",
        "ServiceEngagementAssignment",
        "ServiceEngagementID"
    ),

    (
        "ServiceEngagement",
        "ServiceTimeEntry",
        "ServiceEngagementID"
    ),

    ("Employee", "ServiceEngagementAssignment", "EmployeeID"),
    ("Employee", "ServiceTimeEntry", "EmployeeID")
}


# ============================================================
# 6. VALIDATE RELATIONSHIPS
# ============================================================

results = []

print("\nStarting relationship validation...\n")

for number, row in relationships.iterrows():

    parent_table = row["Parent_Table"]
    parent_key = row["Parent_Key"]

    child_table = row["Child_Table"]
    foreign_key = row["Foreign_Key_Candidate"]

    result = {

        "Parent_Table": parent_table,
        "Parent_Key": parent_key,
        "Child_Table": child_table,
        "Foreign_Key": foreign_key,

        "Parent_Key_Valid": False,
        "Approved_For_SQL_Model": False,
        "Circular_Dependency_Flag": False
    }

    try:

        parent = load_key(
            parent_table,
            parent_key
        )

        child = load_key(
            child_table,
            foreign_key
        )

        parent_nonblank = parent.dropna()
        child_nonblank = child.dropna()

        parent_rows = len(parent)
        child_rows = len(child)

        parent_nulls = int(
            parent.isna().sum()
        )

        parent_duplicates = int(
            parent_nonblank.duplicated().sum()
        )

        child_nulls = int(
            child.isna().sum()
        )

        child_duplicates = int(
            child_nonblank.duplicated().sum()
        )

        parent_valid = (

            parent_rows > 0

            and parent_nulls == 0

            and parent_duplicates == 0
        )

        # Referential integrity

        parent_values = set(parent_nonblank)

        matched_mask = child_nonblank.isin(
            parent_values
        )

        matched_rows = int(
            matched_mask.sum()
        )

        unmatched_rows = int(
            (~matched_mask).sum()
        )

        child_nonblank_count = len(
            child_nonblank
        )

        match_rate = (

            matched_rows
            / child_nonblank_count
            * 100

            if child_nonblank_count > 0

            else None
        )

        # Observed cardinality

        if not parent_valid:

            cardinality = "Invalid parent key"

        elif child_nonblank_count == 0:

            cardinality = "Undetermined"

        elif child_duplicates == 0:

            cardinality = "Observed one-to-one"

        else:

            cardinality = "Observed one-to-many"

        # Business logic

        business_rule = (
            parent_table,
            child_table,
            foreign_key
        )

        business_approved = (

            business_rule in business_rules

            and parent_key == foreign_key
        )

        # Relationship approval decision

        if not parent_valid:

            status = "Rejected - invalid parent key"

        elif child_nonblank_count == 0:

            status = "Review - empty foreign key"

        elif unmatched_rows > 0:

            status = "Review - unmatched foreign keys"

        elif not business_approved:

            status = "Review - business logic pending"

        else:

            status = "Approved"

        # Examples of orphan foreign keys

        orphan_examples = (

            child_nonblank[~matched_mask]

            .drop_duplicates()

            .head(5)

            .tolist()
        )

        # Store validation results

        result.update({

            "Parent_Row_Count":
                parent_rows,

            "Parent_Null_Count":
                parent_nulls,

            "Parent_Duplicate_Count":
                parent_duplicates,

            "Parent_Key_Valid":
                parent_valid,

            "Child_Row_Count":
                child_rows,

            "Child_Null_Count":
                child_nulls,

            "Child_Nonblank_Count":
                child_nonblank_count,

            "Child_Distinct_Count":
                child_nonblank.nunique(),

            "Child_Duplicate_Key_Count":
                child_duplicates,

            "Matched_Rows":
                matched_rows,

            "Unmatched_Rows":
                unmatched_rows,

            "Match_Rate_Percentage":
                round(match_rate, 4)
                if match_rate is not None
                else None,

            "Observed_Cardinality":
                cardinality,

            "Business_Logic_Status":
                "Core business rule"
                if business_approved
                else "Requires semantic review",

            "Validation_Status":
                status,

            "Approved_For_SQL_Model":
                status == "Approved",

            "Orphan_Key_Examples":
                " | ".join(map(str, orphan_examples)),

            "Review_Notes":
                "Observed cardinality requires "
                "business-specific interpretation."
        })

    except Exception as error:

        result.update({

            "Validation_Status":
                "Error",

            "Business_Logic_Status":
                "Not evaluated",

            "Observed_Cardinality":
                "Undetermined",

            "Review_Notes":
                str(error)
        })

    results.append(result)

    print(

        f"[{number + 1}/{len(relationships)}] "

        f"{parent_table} -> {child_table}: "

        f"{result['Validation_Status']}"
    )

validation = pd.DataFrame(results)


# ============================================================
# 7. IDENTIFY CIRCULAR DEPENDENCIES
# ============================================================

graph = defaultdict(set)

approved_initial = validation[
    validation["Approved_For_SQL_Model"]
]

for _, row in approved_initial.iterrows():

    graph[row["Parent_Table"]].add(
        row["Child_Table"]
    )


def has_path(start, target, visited=None):

    if visited is None:
        visited = set()

    if start == target:
        return True

    if start in visited:
        return False

    visited.add(start)

    for node in graph.get(start, set()):

        if has_path(node, target, visited):
            return True

    return False


for index, row in approved_initial.iterrows():

    circular = has_path(

        row["Child_Table"],

        row["Parent_Table"]
    )

    validation.loc[
        index,
        "Circular_Dependency_Flag"
    ] = circular


# ============================================================
# 8. SEPARATE APPROVED RELATIONSHIPS AND EXCEPTIONS
# ============================================================

approved = validation[

    validation["Approved_For_SQL_Model"]

].copy()

exceptions = validation[

    ~validation["Approved_For_SQL_Model"]

].copy()

cycle_count = int(

    approved["Circular_Dependency_Flag"].sum()
)


# ============================================================
# 9. CREATE CARDINALITY ASSESSMENT
# ============================================================

cardinality_columns = [

    "Parent_Table",

    "Parent_Key",

    "Child_Table",

    "Foreign_Key",

    "Parent_Key_Valid",

    "Child_Row_Count",

    "Child_Nonblank_Count",

    "Child_Distinct_Count",

    "Child_Duplicate_Key_Count",

    "Observed_Cardinality",

    "Circular_Dependency_Flag",

    "Approved_For_SQL_Model"
]

cardinality = validation.reindex(

    columns=cardinality_columns
)


# ============================================================
# 10. ASSESS TABLE CONNECTIVITY
# ============================================================

approved_tables = set(

    approved["Parent_Table"]

).union(

    approved["Child_Table"]
)

unconnected_tables = sorted(

    set(raw_files) - approved_tables
)

approval_rate = (

    len(approved) / len(validation) * 100

    if len(validation) > 0

    else 0
)

error_count = int(

    validation["Validation_Status"]

    .eq("Error")

    .sum()
)


# ============================================================
# 11. EXPORT VALIDATION RESULTS
# ============================================================

validation.to_csv(

    REFERENCE_DIR
    / "17_final_relationship_validation.csv",

    index=False
)

approved.to_csv(

    REFERENCE_DIR
    / "18_approved_relationships.csv",

    index=False
)

exceptions.to_csv(

    REFERENCE_DIR
    / "19_relationship_exceptions.csv",

    index=False
)

cardinality.to_csv(

    REFERENCE_DIR
    / "20_cardinality_assessment.csv",

    index=False
)


# ============================================================
# 12. GENERATE FINAL SUMMARY
# ============================================================

summary = f"""
FINAL ENTERPRISE RELATIONSHIP VALIDATION
=========================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

Raw tables discovered: {len(raw_files)}

RELATIONSHIP VALIDATION
-----------------------
Relationship candidates evaluated: {len(validation)}
Approved relationships: {len(approved)}
Relationships requiring review or rejected: {len(exceptions)}
Approval rate: {approval_rate:.2f}%
Validation errors: {error_count}
Relationships flagged for circular dependencies: {cycle_count}

TABLE CONNECTIVITY
------------------
Tables participating in approved relationships: {len(approved_tables)}
Tables without approved relationships: {len(unconnected_tables)}

VALIDATION STATUS
-----------------
"""

summary += (

    validation["Validation_Status"]

    .value_counts()

    .to_string()
)

summary += """

OBSERVED CARDINALITY
--------------------
"""

summary += (

    validation["Observed_Cardinality"]

    .value_counts()

    .to_string()
)

summary += """

TABLES WITHOUT APPROVED RELATIONSHIPS
-------------------------------------
"""

summary += (

    "\n".join(unconnected_tables)

    if unconnected_tables

    else "None"
)

summary += """

VALIDATION NOTES
----------------
1. Parent keys must be unique and nonblank.

2. All populated foreign keys must match
   valid parent keys for automatic approval.

3. Relationships must satisfy proposed
   core business rules.

4. Unapproved relationships are not
   necessarily invalid relationships.

5. Observed cardinality does not establish
   permanent database constraints.

6. Blank foreign keys require
   business-specific investigation.

7. Circular dependencies require
   additional data-model review.

8. SQL relationship approval does not
   automatically establish suitability
   for active Power BI relationships.

9. Additional relationships may exist
   outside the original candidate register.

10. Relationships with different parent
    and foreign-key names require manual
    semantic review.

OUTPUT FILES
------------
17_final_relationship_validation.csv
18_approved_relationships.csv
19_relationship_exceptions.csv
20_cardinality_assessment.csv
21_final_relationship_summary.txt

Stage 2.7 initial validation completed.
"""

summary_path = (

    REFERENCE_DIR
    / "21_final_relationship_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("\nAll validation outputs saved to:")
print(REFERENCE_DIR)

load_key.cache_clear()

print("\nRelationship validation finished.")
