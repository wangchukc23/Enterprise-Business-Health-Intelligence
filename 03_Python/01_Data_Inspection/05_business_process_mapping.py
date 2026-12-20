
from pathlib import Path
import pandas as pd

# =====================================================
# 1. PROJECT PATHS
# =====================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT / "02_Data" / "Raw"
REFERENCE_DIR = ROOT / "02_Data" / "Reference"

REFERENCE_DIR.mkdir(parents=True, exist_ok=True)

INVENTORY_FILE = REFERENCE_DIR / "01_dataset_inventory.csv"

# =====================================================
# 2. CLASSIFY ALL 82 TABLES
# =====================================================

GROUPS = {
    "Sales, Customer & Service Management": [
        "Customer", "SalesOrder", "SalesOrderLine",
        "SalesInvoice", "SalesInvoiceLine",
        "Shipment", "ShipmentLine",
        "SalesReturn", "SalesReturnLine",
        "CreditMemo", "CreditMemoLine", "CustomerRefund",
        "ServiceBillingLine", "ServiceEngagement",
        "ServiceEngagementAssignment", "ServiceTimeEntry",
        "PromotionProgram", "PriceList", "PriceListLine",
        "PriceOverrideApproval", "SalesCommissionAccrual",
        "SalesCommissionAdjustment", "SalesCommissionPayment",
        "SalesCommissionPaymentLine", "SalesCommissionRate"
    ],

    "Procurement & Accounts Payable": [
        "Supplier", "PurchaseRequisition", "PurchaseOrder",
        "PurchaseOrderLine", "GoodsReceipt", "GoodsReceiptLine",
        "PurchaseInvoice", "PurchaseInvoiceLine",
        "DisbursementPayment"
    ],

    "Manufacturing & Production": [
        "BillOfMaterial", "BillOfMaterialLine",
        "Routing", "RoutingOperation",
        "WorkCenter", "WorkCenterCalendar",
        "WorkOrder", "WorkOrderClose",
        "WorkOrderOperation", "WorkOrderOperationSchedule",
        "ProductionCompletion", "ProductionCompletionLine",
        "MaterialIssue", "MaterialIssueLine", "LaborTimeEntry"
    ],

    "Inventory, Demand & Supply Planning": [
        "Item", "Warehouse", "InventoryPolicy",
        "DemandForecast", "MaterialRequirementPlan",
        "RoughCutCapacityPlan", "SupplyPlanRecommendation"
    ],

    "Finance, Accounting & Corporate Assets": [
        "Account", "Budget", "BudgetLine", "CostCenter",
        "CashReceipt", "CashReceiptApplication",
        "GLEntry", "JournalEntry",
        "FixedAsset", "FixedAssetEvent",
        "DebtAgreement", "DebtScheduleLine"
    ],

    "Human Resources, Time & Payroll": [
        "Employee", "AttendanceException", "EmployeeAbsence",
        "EmployeeShiftAssignment", "EmployeeShiftRoster",
        "OvertimeApproval", "PayrollLiabilityRemittance",
        "PayrollPayment", "PayrollPeriod", "PayrollRegister",
        "PayrollRegisterLine", "ShiftDefinition",
        "TimeClockEntry", "TimeClockPunch"
    ]
}

# =====================================================
# 3. TABLE PURPOSE AND ANALYTICAL USE
# =====================================================

TABLE_PURPOSE = {
    "Sales, Customer & Service Management":
        "Customer acquisition, order processing, billing, "
        "shipping, returns, service delivery and sales performance.",

    "Procurement & Accounts Payable":
        "Supplier management, purchasing, goods receiving, "
        "supplier invoicing and payment processing.",

    "Manufacturing & Production":
        "Production planning, bills of material, routing, "
        "work orders, material consumption and production output.",

    "Inventory, Demand & Supply Planning":
        "Product and warehouse information, inventory policies, "
        "demand forecasts and material and capacity planning.",

    "Finance, Accounting & Corporate Assets":
        "General ledger, accounting, budgeting, cash receipts, "
        "fixed assets and debt management.",

    "Human Resources, Time & Payroll":
        "Employee records, attendance, scheduling, timekeeping, "
        "overtime and payroll processing."
}

KPI_EXAMPLES = {
    "Sales, Customer & Service Management":
        "Order value, invoiced sales, shipment performance, "
        "return rate, customer concentration, commission expense.",

    "Procurement & Accounts Payable":
        "Purchase spend, supplier concentration, purchase-order "
        "cycle time, invoice processing, payment exposure.",

    "Manufacturing & Production":
        "Production volume, labor hours, material consumption, "
        "work-order completion, capacity utilization.",

    "Inventory, Demand & Supply Planning":
        "Forecast accuracy, material requirements, inventory "
        "policy coverage, planned supply and capacity requirements.",

    "Finance, Accounting & Corporate Assets":
        "Revenue, expenses, profit, cash receipts, budget variance, "
        "asset values and debt obligations.",

    "Human Resources, Time & Payroll":
        "Headcount, attendance, overtime, labor hours, payroll "
        "cost and absence patterns."
}

# =====================================================
# 4. CHECK TABLE COVERAGE
# =====================================================

raw_tables = {
    file.stem for file in RAW_DIR.glob("*.csv")
}

mapping = {
    table: group
    for group, tables in GROUPS.items()
    for table in tables
}

duplicate_assignments = [
    table for table in mapping
    if sum(table in tables for tables in GROUPS.values()) > 1
]

unmapped_tables = sorted(raw_tables - set(mapping))
missing_from_raw = sorted(set(mapping) - raw_tables)

if duplicate_assignments:
    raise ValueError(
        f"Tables assigned more than once: {duplicate_assignments}"
    )

if unmapped_tables:
    raise ValueError(
        f"Tables not classified: {unmapped_tables}"
    )

if missing_from_raw:
    raise ValueError(
        f"Mapped tables not found in Raw: {missing_from_raw}"
    )

if len(raw_tables) != 82:
    print(
        f"WARNING: Expected 82 tables, found {len(raw_tables)}."
    )

# =====================================================
# 5. LOAD INVENTORY INFORMATION
# =====================================================

if not INVENTORY_FILE.exists():
    raise FileNotFoundError(
        f"Inventory file not found: {INVENTORY_FILE}"
    )

inventory = pd.read_csv(INVENTORY_FILE)

inventory["Table_Name"] = (
    inventory["Table_Name"].astype(str).str.strip()
)

# =====================================================
# 6. CREATE TABLE-TO-PROCESS INVENTORY
# =====================================================

rows = []

for group, tables in GROUPS.items():

    for table in tables:

        match = inventory[
            inventory["Table_Name"] == table
        ]

        if match.empty:
            raise ValueError(
                f"No inventory information found for {table}"
            )

        record = match.iloc[0]

        rows.append({
            "Table_Name": table,
            "Business_Process": group,
            "Record_Count": record["Record_Count"],
            "Column_Count": record["Column_Count"],
            "Missing_Cells": record["Missing_Cells"],
            "Missing_Percentage": record["Missing_Percentage"],
            "Business_Purpose": TABLE_PURPOSE[group],
            "Potential_Analytical_Use": KPI_EXAMPLES[group]
        })

mapping_df = pd.DataFrame(rows)

mapping_df = mapping_df.sort_values(
    ["Business_Process", "Table_Name"]
)

mapping_df.to_csv(
    REFERENCE_DIR / "10_table_process_mapping.csv",
    index=False
)

# =====================================================
# 7. CREATE BUSINESS COVERAGE ASSESSMENT
# =====================================================

coverage = []

for group, tables in GROUPS.items():

    selected = mapping_df[
        mapping_df["Business_Process"] == group
    ]

    coverage.append({
        "Business_Process": group,
        "Number_of_Tables": len(selected),
        "Total_Records": int(selected["Record_Count"].sum()),
        "Total_Columns": int(selected["Column_Count"].sum()),
        "Missing_Cells": int(selected["Missing_Cells"].sum()),
        "Data_Availability": "Direct structured data available",
        "Coverage_Notes": TABLE_PURPOSE[group],
        "Example_KPIs": KPI_EXAMPLES[group]
    })

coverage_df = pd.DataFrame(coverage)

coverage_df.to_csv(
    REFERENCE_DIR / "11_business_coverage_assessment.csv",
    index=False
)

# =====================================================
# 8. DOCUMENT LIMITATIONS
# =====================================================

limitations = [
    {
        "Business_Area": "IT and Cybersecurity",
        "Coverage": "Not established",
        "Limitation": "No dedicated IT service, system availability, "
                      "cybersecurity incident or access-control tables identified."
    },
    {
        "Business_Area": "Legal and Compliance",
        "Coverage": "Not established",
        "Limitation": "No dedicated legal case, regulatory compliance, "
                      "audit finding or policy violation records identified."
    },
    {
        "Business_Area": "Marketing",
        "Coverage": "Partial",
        "Limitation": "Promotion and pricing information exists, but "
                      "campaign, advertising and marketing attribution data "
                      "have not been established."
    },
    {
        "Business_Area": "Customer Experience",
        "Coverage": "Partial",
        "Limitation": "Customer and return records exist, but customer "
                      "satisfaction, complaints and feedback data have "
                      "not been established."
    },
    {
        "Business_Area": "Employee Wellbeing and Engagement",
        "Coverage": "Partial",
        "Limitation": "Employee, attendance and payroll information exists, "
                      "but engagement, satisfaction and wellbeing survey "
                      "data have not been established."
    },
    {
        "Business_Area": "Environmental Sustainability",
        "Coverage": "Not established",
        "Limitation": "No dedicated emissions, energy consumption, "
                      "waste or environmental monitoring tables identified."
    },
    {
        "Business_Area": "Corporate Governance",
        "Coverage": "Partial",
        "Limitation": "Financial and approval records provide some control "
                      "information, but comprehensive governance records "
                      "have not been established."
    }
]

limitations_df = pd.DataFrame(limitations)

limitations_df.to_csv(
    REFERENCE_DIR / "12_enterprise_data_gaps.csv",
    index=False
)

# =====================================================
# 9. PRINT SUMMARY
# =====================================================

print("\n" + "=" * 65)
print("ENTERPRISE BUSINESS-PROCESS MAPPING COMPLETED")
print("=" * 65)

print(f"\nTotal source tables: {len(raw_tables)}")
print(f"Tables classified: {len(mapping_df)}")
print(f"Business-process groups: {len(GROUPS)}")

print("\nTABLES BY BUSINESS PROCESS:")

for _, row in coverage_df.iterrows():
    print(
        f"{row['Business_Process']}: "
        f"{row['Number_of_Tables']} tables | "
        f"{row['Total_Records']:,} records"
    )

print("\nOUTPUT FILES:")
print("10_table_process_mapping.csv")
print("11_business_coverage_assessment.csv")
print("12_enterprise_data_gaps.csv")

print("\nAll source tables have been classified.")
