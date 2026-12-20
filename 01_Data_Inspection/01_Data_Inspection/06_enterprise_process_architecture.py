
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 2.6: Enterprise Process-Flow Architecture
# ============================================================

from pathlib import Path
import pandas as pd

# ------------------------------------------------------------
# 1. Project directories
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = PROJECT_ROOT / "02_Data" / "Reference"

REFERENCE_DIR.mkdir(parents=True, exist_ok=True)

mapping = pd.read_csv(
    REFERENCE_DIR / "10_table_process_mapping.csv"
)

relationships = pd.read_csv(
    REFERENCE_DIR / "08_verified_relationship_candidates.csv"
)

available_tables = set(mapping["Table_Name"])

# ------------------------------------------------------------
# 2. Define conceptual enterprise process flows
# ------------------------------------------------------------

process_flows = {
    "Order-to-Cash": [
        ("Customer", "Customer identification"),
        ("SalesOrder", "Order creation"),
        ("SalesOrderLine", "Order details"),
        ("Shipment", "Order fulfilment"),
        ("SalesInvoice", "Customer invoicing"),
        ("CashReceipt", "Payment collection"),
        ("CashReceiptApplication", "Payment allocation"),
        ("GLEntry", "Financial recording")
    ],

    "Procure-to-Pay": [
        ("Supplier", "Supplier identification"),
        ("PurchaseRequisition", "Purchase request"),
        ("PurchaseOrder", "Purchase authorization"),
        ("PurchaseOrderLine", "Purchase details"),
        ("GoodsReceipt", "Goods received"),
        ("PurchaseInvoice", "Supplier invoicing"),
        ("DisbursementPayment", "Supplier payment"),
        ("GLEntry", "Financial recording")
    ],

    "Plan-to-Produce": [
        ("BillOfMaterial", "Material specification"),
        ("Routing", "Production routing"),
        ("WorkOrder", "Production authorization"),
        ("WorkOrderOperation", "Production operations"),
        ("MaterialIssue", "Material consumption"),
        ("LaborTimeEntry", "Labour consumption"),
        ("ProductionCompletion", "Production completion"),
        ("WorkOrderClose", "Production closure")
    ],

    "Forecast-to-Fulfil": [
        ("DemandForecast", "Demand forecasting"),
        ("InventoryPolicy", "Inventory planning"),
        ("MaterialRequirementPlan", "Material planning"),
        ("RoughCutCapacityPlan", "Capacity planning"),
        ("SupplyPlanRecommendation", "Supply recommendations")
    ],

    "Hire-to-Retire": [
        ("Employee", "Employee master records"),
        ("EmployeeShiftAssignment", "Shift assignment"),
        ("EmployeeShiftRoster", "Workforce scheduling"),
        ("TimeClockEntry", "Attendance recording"),
        ("OvertimeApproval", "Overtime authorization"),
        ("PayrollRegister", "Payroll processing"),
        ("PayrollPayment", "Employee payment")
    ],

    "Record-to-Report": [
        ("Account", "Chart of accounts"),
        ("CostCenter", "Cost allocation structure"),
        ("JournalEntry", "Accounting transactions"),
        ("GLEntry", "General ledger recording")
    ]
}

flow_records = []

for process, stages in process_flows.items():

    for sequence, (table, purpose) in enumerate(
        stages, start=1
    ):

        flow_records.append({
            "Enterprise_Process": process,
            "Conceptual_Sequence": sequence,
            "Table_Name": table,
            "Process_Activity": purpose,
            "Table_Available": table in available_tables,
            "Validation_Status": "Conceptual - Requires Validation"
        })

flow_df = pd.DataFrame(flow_records)

# ------------------------------------------------------------
# 3. Cross-department dependencies
# ------------------------------------------------------------

dependencies = [
    (
        "Sales", "Inventory",
        "Customer demand drives inventory requirements",
        "Stock shortages and lost sales"
    ),
    (
        "Sales", "Finance",
        "Sales transactions generate revenue and receivables",
        "Revenue decline and cash flow pressure"
    ),
    (
        "Inventory", "Procurement",
        "Material requirements influence purchasing",
        "Stockouts or excessive inventory"
    ),
    (
        "Procurement", "Manufacturing",
        "Purchased materials support production",
        "Production delays and higher costs"
    ),
    (
        "Manufacturing", "Sales",
        "Production availability supports order fulfilment",
        "Delayed deliveries and lost revenue"
    ),
    (
        "Human Resources", "Manufacturing",
        "Workforce availability supports production capacity",
        "Reduced productivity and operational delays"
    ),
    (
        "Human Resources", "Finance",
        "Payroll and overtime generate labour expenses",
        "Higher operating expenses"
    ),
    (
        "Procurement", "Finance",
        "Purchasing generates expenses and payables",
        "Liquidity pressure and payment delays"
    ),
    (
        "Manufacturing", "Finance",
        "Production generates material and labour costs",
        "Reduced profitability"
    ),
    (
        "Inventory", "Finance",
        "Inventory affects working capital",
        "Excess capital tied up in inventory"
    ),
    (
        "Finance", "Enterprise Management",
        "Financial results support strategic decisions",
        "Poor resource allocation"
    ),
    (
        "Enterprise Management", "All Departments",
        "Budgets and strategic priorities guide operations",
        "Misaligned departmental objectives"
    )
]

dependency_df = pd.DataFrame(
    dependencies,
    columns=[
        "Source_Department",
        "Dependent_Department",
        "Business_Dependency",
        "Potential_Business_Risk"
    ]
)

dependency_df["Validation_Status"] = (
    "Conceptual - Requires Evidence"
)

# ------------------------------------------------------------
# 4. Prepare relationship review register
# ------------------------------------------------------------

relationship_review = relationships.copy()

relationship_review["Business_Logic_Status"] = (
    "Pending Review"
)

relationship_review["Cardinality_Status"] = (
    "Pending Validation"
)

relationship_review["Approved_For_SQL_Model"] = False

relationship_review["Review_Notes"] = ""

# ------------------------------------------------------------
# 5. Export results
# ------------------------------------------------------------

flow_df.to_csv(
    REFERENCE_DIR / "13_enterprise_process_flows.csv",
    index=False
)

dependency_df.to_csv(
    REFERENCE_DIR / "14_cross_department_dependencies.csv",
    index=False
)

relationship_review.to_csv(
    REFERENCE_DIR / "15_relationship_review.csv",
    index=False
)

# ------------------------------------------------------------
# 6. Generate summary report
# ------------------------------------------------------------

missing_tables = flow_df.loc[
    ~flow_df["Table_Available"], "Table_Name"
].unique()

summary = f"""
ENTERPRISE PROCESS-FLOW ARCHITECTURE
====================================

Total dataset tables: {len(available_tables)}
Core enterprise processes: {len(process_flows)}
Conceptual process activities: {len(flow_df)}
Unique tables included in process flows: {flow_df['Table_Name'].nunique()}
Unavailable process tables: {len(missing_tables)}
Cross-department dependencies: {len(dependency_df)}
Relationship candidates awaiting review: {len(relationship_review)}

PROCESS COVERAGE
----------------
"""

for process, group in flow_df.groupby("Enterprise_Process"):

    summary += (
        f"{process}: "
        f"{group['Table_Available'].sum()}/{len(group)} "
        f"process tables available\n"
    )

summary += "\nUNAVAILABLE TABLES\n------------------\n"

if len(missing_tables) == 0:
    summary += "None\n"
else:
    for table in missing_tables:
        summary += f"{table}\n"

summary += """
VALIDATION NOTES
----------------
Process sequences represent conceptual business workflows.
Departmental dependencies represent business hypotheses.
Table availability does not confirm a valid SQL relationship.
Relationship cardinality requires further validation.
Hire-to-Retire coverage is limited to workforce and payroll.
The process flows do not represent every available table.

OUTPUT FILES
------------
13_enterprise_process_flows.csv
14_cross_department_dependencies.csv
15_relationship_review.csv
16_enterprise_process_summary.txt

Stage 2.6 architecture generation completed.
"""

(
    REFERENCE_DIR / "16_enterprise_process_summary.txt"
).write_text(summary, encoding="utf-8")

print(summary)