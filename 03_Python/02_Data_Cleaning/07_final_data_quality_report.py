
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.7: Final Enterprise Data Quality Certification
# ============================================================

from pathlib import Path
from datetime import datetime
import hashlib
import pandas as pd


# ============================================================
# 1. PROJECT DIRECTORY CONFIGURATION
# ============================================================

def find_project_root():

    candidates = [
        Path.cwd(),
        *Path(__file__).resolve().parents,
        Path(
            r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
        )
    ]

    for path in candidates:

        required_file = (
            path
            / "02_Data"
            / "Data_Quality_Reports"
            / "83_data_quality_control_results.csv"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

REFERENCE_DIR = (
    ROOT / "02_Data" / "Reference"
)

RAW_DIR = ROOT / "02_Data" / "Raw"

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

DOCUMENTATION_DIR = ROOT / "09_Documentation"

DOCUMENTATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)

REPORT_DATE = datetime.now().strftime("%Y-%m-%d")

print("=" * 70)
print("FINAL ENTERPRISE DATA QUALITY CERTIFICATION")
print("=" * 70)

print("Project root:", ROOT)


# ============================================================
# 2. LOAD VALIDATION EVIDENCE
# ============================================================

def load_report(filename):

    return pd.read_csv(
        QUALITY_DIR / filename,
        keep_default_na=False
    )


raw_manifest = load_report(
    "40_raw_data_integrity_manifest.csv"
)

processed_manifest = load_report(
    "64_processed_dataset_manifest.csv"
)

table_plan = load_report(
    "42_table_cleaning_plan.csv"
)

type_mapping = load_report(
    "58_final_data_type_mapping.csv"
)

primary_keys = load_report(
    "69_final_primary_key_validation.csv"
)

relationships = load_report(
    "70_post_cleaning_relationship_validation.csv"
)

relationship_register = load_report(
    "73_sql_relationship_register.csv"
)

relationship_exceptions = load_report(
    "74_relationship_validation_exceptions.csv"
)

connectivity = load_report(
    "75_enterprise_connectivity_assessment.csv"
)

integrity = load_report(
    "77_source_integrity_reconciliation.csv"
)

table_reconciliation = load_report(
    "78_table_level_reconciliation.csv"
)

column_reconciliation = load_report(
    "79_column_level_reconciliation.csv"
)

transformation_reconciliation = load_report(
    "80_authorised_transformation_reconciliation.csv"
)

numeric_reconciliation = load_report(
    "81_numeric_value_reconciliation.csv"
)

missing_reconciliation = load_report(
    "82_missing_value_reconciliation.csv"
)

controls = load_report(
    "83_data_quality_control_results.csv"
)

exceptions = load_report(
    "84_data_quality_reconciliation_exceptions.csv"
)

business_gaps = pd.read_csv(
    REFERENCE_DIR
    / "12_enterprise_data_gaps.csv",
    keep_default_na=False
)

metric_candidates = pd.read_csv(
    REFERENCE_DIR
    / "37_business_metric_candidates.csv",
    keep_default_na=False
)


def is_true(value):

    return str(value).strip().lower() == "true"


def count_true(series):

    return int(series.map(is_true).sum())


def all_true(series):

    return len(series) > 0 and series.map(is_true).all()


def percentage(numerator, denominator):

    return (
        round(numerator / denominator * 100, 4)
        if denominator else None
    )


# ============================================================
# 3. VALIDATE EVIDENCE COMPLETENESS
# ============================================================

table_reports = {
    "Raw manifest": raw_manifest,
    "Processed manifest": processed_manifest,
    "Table plan": table_plan,
    "Primary keys": primary_keys,
    "Connectivity": connectivity,
    "Integrity": integrity,
    "Table reconciliation": table_reconciliation
}

for name, data in table_reports.items():

    if len(data) != 82:

        raise ValueError(
            f"{name}: expected 82 table records."
        )

    if data["Table_Name"].duplicated().any():

        raise ValueError(
            f"{name}: duplicate table records."
        )

    if set(data["Table_Name"]) != set(
        table_plan["Table_Name"]
    ):

        raise ValueError(
            f"{name}: table names do not reconcile."
        )


column_reports = {
    "Type mapping": type_mapping,
    "Column reconciliation": column_reconciliation,
    "Missing reconciliation": missing_reconciliation
}

expected_column_keys = set(
    type_mapping[["Table_Name", "Column_Name"]]
    .itertuples(index=False, name=None)
)

for name, data in column_reports.items():

    if len(data) != 922:

        raise ValueError(
            f"{name}: expected 922 column records."
        )

    if data.duplicated(
        ["Table_Name", "Column_Name"]
    ).any():

        raise ValueError(
            f"{name}: duplicate column records."
        )

    actual_keys = set(
        data[["Table_Name", "Column_Name"]]
        .itertuples(index=False, name=None)
    )

    if actual_keys != expected_column_keys:

        raise ValueError(
            f"{name}: column names do not reconcile."
        )


expected_report_sizes = {
    "Relationships": (relationships, 110),
    "Relationship register": (
        relationship_register, 201
    ),
    "Transformation reconciliation": (
        transformation_reconciliation, 12
    ),
    "Numeric reconciliation": (
        numeric_reconciliation, 203
    ),
    "Acceptance controls": (controls, 16)
}

for name, (data, expected) in (
    expected_report_sizes.items()
):

    if len(data) != expected:

        raise ValueError(
            f"{name}: expected {expected} records."
        )


expected_control_ids = {
    f"DQ{i:03d}" for i in range(1, 17)
}

if set(controls["Control_ID"]) != expected_control_ids:

    raise ValueError(
        "Acceptance control identifiers do not reconcile."
    )


relationship_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

for data in [relationships, relationship_register]:

    if data.duplicated(relationship_columns).any():

        raise ValueError(
            "Duplicate relationship records detected."
        )


selected_register = relationship_register[
    relationship_register["Previous_Status"].isin(
        ["Existing approved", "Conditional"]
    )
]

if set(
    selected_register[relationship_columns]
    .itertuples(index=False, name=None)
) != set(
    relationships[relationship_columns]
    .itertuples(index=False, name=None)
):

    raise ValueError(
        "Selected relationship evidence does not reconcile."
    )

print("Validation evidence completeness verified.")


# ============================================================
# 4. REVERIFY SOURCE FILE INTEGRITY
# ============================================================

def calculate_sha256(file_path):

    digest = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()


raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate raw table: {file.stem}"
        )

    raw_files[file.stem] = file


processed_files = {
    file.stem: file
    for file in PROCESSED_DIR.glob("*.csv")
}

if not (
    set(raw_files)
    == set(processed_files)
    == set(table_plan["Table_Name"])
):

    raise ValueError(
        "Raw and processed datasets do not reconcile."
    )


raw_hashes = raw_manifest.set_index(
    "Table_Name"
)["SHA256"].to_dict()

processed_hashes = processed_manifest.set_index(
    "Table_Name"
)["Processed_SHA256"].to_dict()

raw_integrity_count = 0
processed_integrity_count = 0

print("\nReverifying dataset fingerprints...\n")

for table in sorted(raw_files):

    raw_passed = (
        calculate_sha256(raw_files[table])
        == raw_hashes[table]
    )

    processed_passed = (
        calculate_sha256(processed_files[table])
        == processed_hashes[table]
    )

    raw_integrity_count += int(raw_passed)

    processed_integrity_count += int(processed_passed)

    print(
        f"{table}: "
        f"{'PASS' if raw_passed and processed_passed else 'FAIL'}"
    )


# ============================================================
# 5. CONSOLIDATE ENTERPRISE QUALITY METRICS
# ============================================================

total_tables = len(table_reconciliation)

total_records = int(
    table_reconciliation[
        "Processed_Record_Count"
    ].sum()
)

total_columns = int(
    table_reconciliation[
        "Processed_Column_Count"
    ].sum()
)

total_cells = int(
    table_reconciliation["Cells_Assessed"].sum()
)

total_missing = int(
    missing_reconciliation[
        "Processed_Missing_Count"
    ].sum()
)

total_raw_missing = int(
    missing_reconciliation[
        "Raw_Missing_Count"
    ].sum()
)

total_changes = int(
    column_reconciliation[
        "Actual_Changed_Cells"
    ].sum()
)

identifier_changes = int(
    column_reconciliation[
        "Expected_Identifier_Changes"
    ].sum()
)

date_changes = int(
    column_reconciliation[
        "Expected_Date_Changes"
    ].sum()
)

unexpected_changes = int(
    column_reconciliation[
        "Unexpected_Changed_Cells"
    ].sum()
)

unchanged_cells = total_cells - total_changes

valid_primary_keys = int(
    (
        primary_keys[
            "Exact_Primary_Key_Valid"
        ].map(is_true)

        & primary_keys[
            "Normalised_Primary_Key_Valid"
        ].map(is_true)
    ).sum()
)

numeric_preserved = count_true(
    numeric_reconciliation[
        "Exact_Numeric_Text_Preserved"
    ]
)

tables_passed = count_true(
    table_reconciliation[
        "Table_Reconciliation_Passed"
    ]
)

columns_reconciled = count_true(
    column_reconciliation[
        "Expected_Values_Reconciled"
    ]
)

missing_positions_preserved = count_true(
    missing_reconciliation[
        "Missing_Positions_Preserved"
    ]
)

logs_reconciled = count_true(
    column_reconciliation[
        "Transformation_Log_Reconciled"
    ]
)

controls_passed = int(
    controls["Validation_Status"].eq("Passed").sum()
)

controls_failed = len(controls) - controls_passed

empty_columns = int(
    missing_reconciliation.merge(
        column_reconciliation[
            [
                "Table_Name",
                "Column_Name",
                "Total_Cells_Assessed"
            ]
        ],
        on=["Table_Name", "Column_Name"],
        validate="one_to_one"
    ).eval(
        "Processed_Missing_Count == Total_Cells_Assessed"
    ).sum()
)

undetermined_attributes = int(
    type_mapping["Original_Inferred_Type"]
    .eq("Undetermined").sum()
)

existing = relationships[
    relationships["Previous_Status"]
    == "Existing approved"
]

conditional = relationships[
    relationships["Previous_Status"]
    == "Conditional"
]

pending = relationship_register[
    relationship_register["Previous_Status"]
    == "Pending"
]

existing_passed = count_true(
    existing["Technical_Candidate"]
)

conditional_passed = count_true(
    conditional["Technical_Candidate"]
)

technical_relationships = count_true(
    relationships["Technical_Candidate"]
)

exact_join_passed = count_true(
    relationships["Exact_Validation_Passed"]
)

sql_eligible = count_true(
    relationship_register[
        "Eligible_For_Proposed_SQL_Model"
    ]
)

approved_participation = count_true(
    connectivity["Participates_In_Approved_Model"]
)

technical_participation = count_true(
    connectivity["Participates_In_Technical_Model"]
)

technical_components = (
    connectivity["Technical_Component_ID"].nunique()
)

cycle_members = count_true(
    connectivity["Technical_Model_Cycle_Member"]
)

validated_metrics = count_true(
    metric_candidates["Metric_Validated"]
)


# ============================================================
# 6. GENERATE ENTERPRISE DATA QUALITY SCORECARD
# ============================================================

scorecard_records = []


def add_scorecard(
    dimension,
    metric,
    actual,
    target,
    passed,
    interpretation
):

    scorecard_records.append({
        "Quality_Dimension": dimension,
        "Metric": metric,
        "Actual_Value": actual,
        "Target_Value": target,
        "Status": "Passed" if passed else "Failed",
        "Interpretation": interpretation
    })


add_scorecard(
    "Integrity",
    "Raw files verified",
    raw_integrity_count,
    82,
    raw_integrity_count == 82,
    "Original source fingerprints preserved"
)

add_scorecard(
    "Integrity",
    "Processed files verified",
    processed_integrity_count,
    82,
    processed_integrity_count == 82,
    "Final processed fingerprints preserved"
)

add_scorecard(
    "Completeness",
    "Tables preserved",
    total_tables,
    82,
    total_tables == 82,
    "All enterprise tables retained"
)

add_scorecard(
    "Completeness",
    "Records preserved",
    total_records,
    2270230,
    total_records == 2270230,
    "No source record loss"
)

add_scorecard(
    "Completeness",
    "Columns preserved",
    total_columns,
    922,
    total_columns == 922,
    "All source attributes retained"
)

add_scorecard(
    "Reconciliation",
    "Cells assessed",
    total_cells,
    28842985,
    total_cells == 28842985,
    "Complete cell-level reconciliation coverage"
)

add_scorecard(
    "Reconciliation",
    "Tables passing reconciliation",
    tables_passed,
    82,
    tables_passed == 82,
    "Table-level quality requirements satisfied"
)

add_scorecard(
    "Reconciliation",
    "Columns reconciled",
    columns_reconciled,
    922,
    columns_reconciled == 922,
    "Expected source values reconciled"
)

add_scorecard(
    "Uniqueness",
    "Valid primary-key candidates",
    valid_primary_keys,
    82,
    valid_primary_keys == 82,
    "Primary-key completeness and uniqueness"
)

add_scorecard(
    "Transformation",
    "Authorised identifier changes",
    identifier_changes,
    1119239,
    identifier_changes == 1119239,
    "Controlled identifier standardisation"
)

add_scorecard(
    "Transformation",
    "Unexpected cell changes",
    unexpected_changes,
    0,
    unexpected_changes == 0,
    "No unauthorised modifications detected"
)

add_scorecard(
    "Transformation",
    "Column transformation logs reconciled",
    logs_reconciled,
    922,
    logs_reconciled == 922,
    "Transformation auditability"
)

add_scorecard(
    "Financial precision",
    "Numeric columns preserved",
    numeric_preserved,
    203,
    numeric_preserved == 203,
    "Exact numeric source representation retained"
)

add_scorecard(
    "Missing-value integrity",
    "Missing cells preserved",
    total_missing,
    1050272,
    total_missing == total_raw_missing == 1050272,
    "No unauthorised imputation"
)

add_scorecard(
    "Missing-value integrity",
    "Columns preserving missing positions",
    missing_positions_preserved,
    922,
    missing_positions_preserved == 922,
    "Missing-value positions preserved"
)

add_scorecard(
    "Referential integrity",
    "Existing relationships validated",
    existing_passed,
    98,
    existing_passed == 98,
    "Existing proposed relationships revalidated"
)

add_scorecard(
    "Referential integrity",
    "Conditional relationships validated",
    conditional_passed,
    12,
    conditional_passed == 12,
    "Technical validation only"
)

add_scorecard(
    "Referential integrity",
    "Exact join validations",
    exact_join_passed,
    110,
    exact_join_passed == 110,
    "Exact populated-string matching"
)

add_scorecard(
    "Governance",
    "Acceptance controls passed",
    controls_passed,
    16,
    controls_passed == 16,
    "Project-defined control compliance"
)

add_scorecard(
    "Governance",
    "Reconciliation exceptions",
    len(exceptions),
    0,
    exceptions.empty,
    "No unresolved reconciliation failures"
)

scorecard_df = pd.DataFrame(scorecard_records)


# ============================================================
# 7. GENERATE DEPARTMENTAL DATA QUALITY PROFILES
# ============================================================

department_records = []

for department, group in table_reconciliation.groupby(
    "Business_Process"
):

    department_tables = set(group["Table_Name"])

    department_columns = column_reconciliation[
        column_reconciliation["Table_Name"].isin(
            department_tables
        )
    ]

    department_primary_keys = primary_keys[
        primary_keys["Table_Name"].isin(
            department_tables
        )
    ]

    department_numeric = numeric_reconciliation[
        numeric_reconciliation["Table_Name"].isin(
            department_tables
        )
    ]

    # Relationships are attributed to the child table's
    # department to avoid double-counting.

    department_relationships = relationships[
        relationships["Child_Table"].isin(
            department_tables
        )
    ]

    department_pending = pending[
        pending["Child_Table"].isin(
            department_tables
        )
    ]

    cells = int(group["Cells_Assessed"].sum())

    missing = int(
        group["Processed_Missing_Cells"].sum()
    )

    changed = int(
        group["Actual_Changed_Cells"].sum()
    )

    unexpected = int(
        group["Unexpected_Changed_Cells"].sum()
    )

    department_records.append({

        "Business_Process": department,

        "Tables": len(group),

        "Records": int(
            group["Processed_Record_Count"].sum()
        ),

        "Columns": int(
            group["Processed_Column_Count"].sum()
        ),

        "Total_Cells": cells,

        "Missing_Cells": missing,

        "Missing_Percentage":
            percentage(missing, cells),

        "Populated_Percentage":
            percentage(cells - missing, cells),

        "Authorised_Identifier_Changes": int(
            department_columns[
                "Expected_Identifier_Changes"
            ].sum()
        ),

        "Actual_Changed_Cells": changed,

        "Unexpected_Changed_Cells": unexpected,

        "Valid_Primary_Keys": int(
            (
                department_primary_keys[
                    "Exact_Primary_Key_Valid"
                ].map(is_true)

                & department_primary_keys[
                    "Normalised_Primary_Key_Valid"
                ].map(is_true)
            ).sum()
        ),

        "Numeric_Columns": len(department_numeric),

        "Numeric_Columns_Preserved": count_true(
            department_numeric[
                "Exact_Numeric_Text_Preserved"
            ]
        ),

        "Technically_Validated_Relationships":
            count_true(
                department_relationships[
                    "Technical_Candidate"
                ]
            ),

        "Pending_Relationships":
            len(department_pending),

        "Tables_Passing_Reconciliation":
            count_true(
                group["Table_Reconciliation_Passed"]
            ),

        "Reconciliation_Pass_Percentage":
            percentage(
                count_true(
                    group[
                        "Table_Reconciliation_Passed"
                    ]
                ),
                len(group)
            )
    })


department_df = pd.DataFrame(
    department_records
).sort_values("Business_Process")

department_totals_reconciled = (
    len(department_df) == 6
    and department_df["Tables"].sum() == total_tables
    and department_df["Records"].sum() == total_records
    and department_df["Columns"].sum() == total_columns
    and department_df["Total_Cells"].sum() == total_cells
    and department_df["Missing_Cells"].sum() == total_missing
    and department_df[
        "Authorised_Identifier_Changes"
    ].sum() == identifier_changes
    and department_df[
        "Technically_Validated_Relationships"
    ].sum() == technical_relationships
    and department_df[
        "Pending_Relationships"
    ].sum() == len(pending)
)


# ============================================================
# 8. GENERATE TRANSFORMATION AUDIT SUMMARY
# ============================================================

audit_df = pd.DataFrame([

    {
        "Transformation": "Identifier standardisation",
        "Affected_Columns": len(
            transformation_reconciliation
        ),
        "Changed_Cells": identifier_changes,
        "Authorisation": "Controlled approved rules",
        "Validation_Status": (
            "Reconciled"
            if all_true(
                transformation_reconciliation[
                    "Expected_Values_Reconciled"
                ]
            )
            else "Review required"
        )
    },

    {
        "Transformation": "ISO date conversion",
        "Affected_Columns": int(
            column_reconciliation[
                "Expected_Date_Changes"
            ].gt(0).sum()
        ),
        "Changed_Cells": date_changes,
        "Authorisation": "Verified temporal rules",
        "Validation_Status": (
            "Reconciled"
            if all_true(
                table_reconciliation[
                    "Temporal_Values_Reconciled"
                ]
            )
            else "Review required"
        )
    },

    {
        "Transformation": "Unchanged source values",
        "Affected_Columns": int(
            column_reconciliation[
                "Actual_Changed_Cells"
            ].eq(0).sum()
        ),
        "Changed_Cells": 0,
        "Authorisation": "Preservation policy",
        "Validation_Status": (
            "Reconciled"
            if columns_reconciled == 922
            else "Review required"
        )
    },

    {
        "Transformation": "Unexpected modifications",
        "Affected_Columns": int(
            column_reconciliation[
                "Unexpected_Changed_Cells"
            ].gt(0).sum()
        ),
        "Changed_Cells": unexpected_changes,
        "Authorisation": "Not permitted",
        "Validation_Status": (
            "None detected"
            if unexpected_changes == 0
            else "Review required"
        )
    }

])


# ============================================================
# 9. GENERATE DATA QUALITY RISK REGISTER
# ============================================================

risk_records = [

    {
        "Risk_ID": "R001",
        "Risk_Category": "Relationship governance",
        "Risk_Description":
            "Recovered relationships require business review",
        "Affected_Quantity": conditional_passed,
        "Unit": "Relationships",
        "Priority": "High",
        "Potential_Impact":
            "Incorrect cross-table business interpretation",
        "Mitigation":
            "Review business semantics before enforcement",
        "Resolution_Stage": "Stage 4",
        "Status": "Open"
    },

    {
        "Risk_ID": "R002",
        "Risk_Category": "Referential integrity",
        "Risk_Description":
            "Previously unresolved relationship candidates",
        "Affected_Quantity": len(pending),
        "Unit": "Relationships",
        "Priority": "High",
        "Potential_Impact":
            "Unsupported joins or incomplete integration",
        "Mitigation":
            "Exclude from automatic enforcement",
        "Resolution_Stage": "Stage 4",
        "Status": "Controlled - review outstanding"
    },

    {
        "Risk_ID": "R003",
        "Risk_Category": "Data completeness",
        "Risk_Description":
            "Missing source values retained",
        "Affected_Quantity": total_missing,
        "Unit": "Cells",
        "Priority": "Medium",
        "Potential_Impact":
            "Potential bias or incomplete KPI calculations",
        "Mitigation":
            "Apply metric-specific missing-value policies",
        "Resolution_Stage": "Stages 5 and 6",
        "Status": "Open"
    },

    {
        "Risk_ID": "R004",
        "Risk_Category": "Attribute availability",
        "Risk_Description":
            "Entirely empty source columns",
        "Affected_Quantity": empty_columns,
        "Unit": "Columns",
        "Priority": "Medium",
        "Potential_Impact":
            "Unavailable analytical attributes",
        "Mitigation":
            "Exclude unsuitable attributes from calculations",
        "Resolution_Stage": "Stage 5",
        "Status": "Open"
    },

    {
        "Risk_ID": "R005",
        "Risk_Category": "Metadata quality",
        "Risk_Description":
            "Undetermined attribute definitions",
        "Affected_Quantity": undetermined_attributes,
        "Unit": "Columns",
        "Priority": "Medium",
        "Potential_Impact":
            "Incorrect interpretation of attributes",
        "Mitigation":
            "Retain source text until definitions are reviewed",
        "Resolution_Stage": "Stage 4",
        "Status": "Open"
    },

    {
        "Risk_ID": "R006",
        "Risk_Category": "Database compatibility",
        "Risk_Description":
            "SQL data types and constraints remain untested",
        "Affected_Quantity": total_columns,
        "Unit": "Column mappings",
        "Priority": "High",
        "Potential_Impact":
            "Precision loss or incorrect database loading",
        "Mitigation":
            "Test database types, collation and null handling",
        "Resolution_Stage": "Stage 4",
        "Status": "Open"
    },

    {
        "Risk_ID": "R007",
        "Risk_Category": "Enterprise integration",
        "Risk_Description":
            "Technical model contains separate components",
        "Affected_Quantity": technical_components,
        "Unit": "Connected components",
        "Priority": "Medium",
        "Potential_Impact":
            "Limited direct integration across processes",
        "Mitigation":
            "Review component composition and valid join paths",
        "Resolution_Stage": "Stage 4",
        "Status": "Open"
    },

    {
        "Risk_ID": "R008",
        "Risk_Category": "Analytical validity",
        "Risk_Description":
            "Candidate business metrics not yet validated",
        "Affected_Quantity":
            len(metric_candidates) - validated_metrics,
        "Unit": "Candidate metrics",
        "Priority": "High",
        "Potential_Impact":
            "Misleading business performance assessments",
        "Mitigation":
            "Validate formulas, business grain and source fields",
        "Resolution_Stage": "Stage 6",
        "Status": "Open"
    },

    {
        "Risk_ID": "R009",
        "Risk_Category": "Business coverage",
        "Risk_Description":
            "Enterprise data coverage limitations",
        "Affected_Quantity": len(business_gaps),
        "Unit": "Documented coverage records",
        "Priority": "High",
        "Potential_Impact":
            "Incomplete assessment of overall business health",
        "Mitigation":
            "Report unsupported areas as not assessable",
        "Resolution_Stage": "Stages 5 to 10",
        "Status": "Open"
    },

    {
        "Risk_ID": "R010",
        "Risk_Category": "External validity",
        "Risk_Description":
            "Educational dataset rather than verified live company data",
        "Affected_Quantity": 1,
        "Unit": "Dataset",
        "Priority": "Medium",
        "Potential_Impact":
            "Findings cannot be generalised to an actual company",
        "Mitigation":
            "Disclose dataset provenance in all reports",
        "Resolution_Stage": "All subsequent stages",
        "Status": "Accepted limitation"
    }

]

risk_df = pd.DataFrame(risk_records)


# ============================================================
# 10. GENERATE SQL READINESS ASSESSMENT
# ============================================================

readiness_records = []


def add_readiness(
    requirement,
    evidence,
    status,
    next_action
):

    readiness_records.append({
        "Readiness_Requirement": requirement,
        "Evidence": evidence,
        "Status": status,
        "Next_Action": next_action
    })


add_readiness(
    "Processed datasets available",
    f"{processed_integrity_count}/82 verified",
    "Ready" if processed_integrity_count == 82
    else "Blocked",
    "Load verified processed datasets"
)

add_readiness(
    "Primary-key candidates",
    f"{valid_primary_keys}/82 valid",
    "Ready" if valid_primary_keys == 82
    else "Blocked",
    "Implement and test primary-key constraints"
)

add_readiness(
    "Column data-type mapping",
    f"{len(type_mapping)}/922 mappings",
    "Ready for testing",
    "Adapt mappings to selected database engine"
)

add_readiness(
    "Existing proposed relationships",
    f"{sql_eligible} eligible relationships",
    "Ready for testing" if sql_eligible == 98
    else "Review required",
    "Review and test foreign-key constraints"
)

add_readiness(
    "Recovered relationships",
    f"{conditional_passed} technically validated",
    "Review required",
    "Confirm business semantics"
)

add_readiness(
    "Pending relationships",
    f"{len(pending)} documented",
    "Controlled exclusion",
    "Do not enforce automatically"
)

add_readiness(
    "Exact join compatibility",
    f"{exact_join_passed}/110 passed",
    "Ready for testing" if exact_join_passed == 110
    else "Review required",
    "Validate actual SQL join behaviour"
)

add_readiness(
    "Financial precision",
    f"{numeric_preserved}/203 columns preserved",
    "Ready for testing",
    "Verify exact decimal storage"
)

add_readiness(
    "Directed relationship cycles",
    f"{cycle_members} technical cycle members",
    "Ready" if cycle_members == 0
    else "Review required",
    "Assess SQL dependencies and BI filter paths"
)

add_readiness(
    "Enterprise connectivity",
    f"{technical_components} connected components",
    "Review required",
    "Investigate valid cross-process integration"
)

add_readiness(
    "Missing-value handling",
    f"{total_missing:,} missing cells preserved",
    "Ready for testing",
    "Define explicit SQL NULL conversion rules"
)

add_readiness(
    "Data quality acceptance controls",
    f"{controls_passed}/16 passed",
    "Ready" if controls_passed == 16
    else "Blocked",
    "Retain acceptance control evidence"
)

readiness_df = pd.DataFrame(readiness_records)


# ============================================================
# 11. DETERMINE FINAL CERTIFICATION STATUS
# ============================================================

scorecard_passed = (
    scorecard_df["Status"].eq("Passed").all()
)

transformation_evidence_valid = (
    total_changes == identifier_changes + date_changes

    and identifier_changes == 1119239

    and date_changes == 0

    and unexpected_changes == 0

    and all_true(
        transformation_reconciliation[
            "Expected_Values_Reconciled"
        ]
    )

    and all_true(
        transformation_reconciliation[
            "Transformation_Log_Reconciled"
        ]
    )
)

pending_keys = set(
    pending[relationship_columns]
    .itertuples(index=False, name=None)
)

documented_pending = relationship_exceptions[
    relationship_exceptions["Issue_Type"]
    == "Previously unresolved relationship"
]

documented_pending_keys = set(
    documented_pending[relationship_columns]
    .itertuples(index=False, name=None)
)

relationship_evidence_valid = (
    len(existing) == 98

    and len(conditional) == 12

    and len(pending) == 91

    and existing_passed == 98

    and conditional_passed == 12

    and technical_relationships == 110

    and sql_eligible == 98

    and pending_keys == documented_pending_keys

    and not relationship_register[
        "Enforce_SQL_Constraint_Immediately"
    ].map(is_true).any()

    and cycle_members == 0
)

certification_passed = bool(
    scorecard_passed

    and department_totals_reconciled

    and transformation_evidence_valid

    and relationship_evidence_valid

    and controls_failed == 0

    and exceptions.empty

    and empty_columns == 5

    and not readiness_df[
        "Status"
    ].eq("Blocked").any()
)

certification_status = (
    "PASSED - INTERNAL PROJECT QUALITY CERTIFICATION"
    if certification_passed
    else "NOT PASSED - FURTHER REVIEW REQUIRED"
)

sql_readiness_status = (
    "READY TO BEGIN SQL IMPLEMENTATION WITH CONDITIONS"
    if certification_passed
    else "NOT READY - QUALITY REVIEW REQUIRED"
)


# ============================================================
# 12. EXPORT CERTIFICATION REPORTS
# ============================================================

outputs = {

    "86_enterprise_data_quality_scorecard.csv":
        scorecard_df,

    "87_departmental_data_quality_profile.csv":
        department_df,

    "88_transformation_audit_summary.csv":
        audit_df,

    "89_data_quality_risk_register.csv":
        risk_df,

    "90_sql_readiness_assessment.csv":
        readiness_df
}

for filename, data in outputs.items():

    data.to_csv(
        QUALITY_DIR / filename,
        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 13. GENERATE FINAL CERTIFICATION SUMMARY
# ============================================================

summary = f"""
FINAL ENTERPRISE DATA QUALITY CERTIFICATION
============================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence
Dataset: Charles River Home Furnishings
Report date: {REPORT_DATE}
Certification type: Internal project assessment

SOURCE INTEGRITY
----------------
Raw files verified: {raw_integrity_count}
Processed files verified: {processed_integrity_count}

ENTERPRISE DATASET PROFILE
--------------------------
Tables: {total_tables}
Departments: {len(department_df)}
Records: {total_records:,}
Columns: {total_columns}
Total cells: {total_cells:,}

TRANSFORMATION AUDIT
--------------------
Authorised identifier changes: {identifier_changes:,}
Additional date changes: {date_changes:,}
Actual changed cells: {total_changes:,}
Unchanged cells: {unchanged_cells:,}
Unexpected cell changes: {unexpected_changes:,}

Unchanged cell percentage:
{percentage(unchanged_cells, total_cells):.4f}%

Authorised transformation percentage:
{percentage(identifier_changes + date_changes, total_cells):.4f}%

DATA COMPLETENESS
-----------------
Missing cells: {total_missing:,}

Missing-value percentage:
{percentage(total_missing, total_cells):.4f}%

Entirely empty columns: {empty_columns}
Undetermined attributes: {undetermined_attributes}

DATA QUALITY PERFORMANCE
------------------------
Tables passing reconciliation: {tables_passed}/82
Columns reconciled: {columns_reconciled}/922
Valid primary-key candidates: {valid_primary_keys}/82
Numeric columns preserved: {numeric_preserved}/203
Missing-value positions preserved: {missing_positions_preserved}/922
Transformation logs reconciled: {logs_reconciled}/922

RELATIONSHIP READINESS
----------------------
Original relationship candidates: {len(relationship_register)}
Technically validated relationships: {technical_relationships}
Existing proposed SQL relationships: {sql_eligible}
Recovered relationships requiring review: {conditional_passed}
Pending relationships: {len(pending)}
Exact join validations passed: {exact_join_passed}
Approved model participating tables: {approved_participation}
Technical model participating tables: {technical_participation}
Technical connected components: {technical_components}
Technical cycle members: {cycle_members}

ACCEPTANCE CONTROLS
-------------------
Controls assessed: {len(controls)}
Controls passed: {controls_passed}
Controls failed: {controls_failed}

Control compliance percentage:
{percentage(controls_passed, len(controls)):.2f}%

GOVERNANCE AND RISK
-------------------
Data quality scorecard metrics: {len(scorecard_df)}
Scorecard metrics passed:
{int(scorecard_df["Status"].eq("Passed").sum())}

Departmental profiles generated: {len(department_df)}
Departmental totals reconciled: {department_totals_reconciled}

Documented risk records: {len(risk_df)}
Reconciliation exceptions: {len(exceptions)}

Candidate business metrics: {len(metric_candidates)}
Validated business metrics: {validated_metrics}

FINAL VALIDATION
----------------
Transformation evidence valid:
{transformation_evidence_valid}

Relationship evidence valid:
{relationship_evidence_valid}

Certification passed:
{certification_passed}

CERTIFICATION DECISION
-----------------------
{certification_status}

SQL READINESS DECISION
-----------------------
{sql_readiness_status}

IMPORTANT LIMITATIONS
---------------------
1. This is an internal project quality assessment,
   not independent external certification.

2. Technical relationship validation does not
   establish official business semantics.

3. SQL data types, decimal precision, collation,
   NULL handling and constraints require testing.

4. Missing source values have been retained.

5. Business metric formulas remain unvalidated.

6. Dataset coverage does not establish the health
   of every possible business function.

7. The educational dataset must not be represented
   as verified live company records.

8. Source datasets were not modified by this script.

OUTPUT FILES
------------
86_enterprise_data_quality_scorecard.csv
87_departmental_data_quality_profile.csv
88_transformation_audit_summary.csv
89_data_quality_risk_register.csv
90_sql_readiness_assessment.csv
91_final_data_quality_certification.txt
09_Documentation/Data_Quality_Report.md
"""

summary += (
    "\nStage 3.7 completed successfully.\n"
    if certification_passed
    else "\nStage 3.7 requires further review.\n"
)

summary_path = (
    QUALITY_DIR
    / "91_final_data_quality_certification.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)


# ============================================================
# 14. MARKDOWN TABLE GENERATOR
# ============================================================

def markdown_table(data):

    def clean(value):

        return (
            str(value)
            .replace("|", r"\|")
            .replace("\n", " ")
        )

    headers = [
        clean(column)
        for column in data.columns
    ]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(
            ["---"] * len(headers)
        ) + " |"
    ]

    for row in data.itertuples(
        index=False,
        name=None
    ):

        lines.append(
            "| "
            + " | ".join(clean(value) for value in row)
            + " |"
        )

    return "\n".join(lines)


department_display = department_df[[
    "Business_Process",
    "Tables",
    "Records",
    "Columns",
    "Missing_Percentage",
    "Valid_Primary_Keys",
    "Reconciliation_Pass_Percentage"
]].copy()

department_display["Records"] = (
    department_display["Records"]
    .map(lambda value: f"{value:,}")
)

department_display["Missing_Percentage"] = (
    department_display["Missing_Percentage"]
    .map(lambda value: f"{value:.2f}%")
)

department_display[
    "Reconciliation_Pass_Percentage"
] = department_display[
    "Reconciliation_Pass_Percentage"
].map(lambda value: f"{value:.2f}%")

department_display.columns = [
    "Business Department",
    "Tables",
    "Records",
    "Columns",
    "Missing Values",
    "Valid Primary Keys",
    "Reconciliation Pass Rate"
]


# ============================================================
# 15. GENERATE PROFESSIONAL GITHUB DOCUMENTATION
# ============================================================

markdown_report = f"""
# Enterprise Data Quality Assessment and Certification

**Project:** Enterprise Business Health Intelligence  
**Dataset:** Charles River Home Furnishings  
**Report Date:** {REPORT_DATE}  
**Assessment Type:** Internal Project Quality Assurance  

## 1. Executive Summary

This report presents the results of the enterprise data
assessment, cleaning, standardisation, relationship validation
and independent reconciliation process undertaken for the
Enterprise Business Health Intelligence project.

The assessment covered {total_tables} enterprise tables,
{total_records:,} records, {total_columns} attributes and
{total_cells:,} individual data cells across six business
departments.

The project reconciled {identifier_changes:,} authorised
identifier changes and detected {unexpected_changes:,}
unexpected cell modifications. A total of {controls_passed}
of 16 project-defined data quality acceptance controls passed.

**Certification decision:** {certification_status}

**SQL readiness:** {sql_readiness_status}

## 2. Assessment Objectives

- Preserve the integrity of original source datasets.
- Establish reliable enterprise primary-key candidates.
- Identify and technically validate relational dependencies.
- Standardise inconsistent identifiers using controlled rules.
- Preserve financial and numerical source representations.
- Prevent unauthorised imputation and record removal.
- Establish a traceable and reproducible transformation history.
- Prepare validated datasets for SQL implementation.

## 3. Dataset Scope

| Metric | Result |
|---|---:|
| Enterprise tables | {total_tables} |
| Business departments | {len(department_df)} |
| Source records | {total_records:,} |
| Source columns | {total_columns} |
| Total cells assessed | {total_cells:,} |
| Missing cells | {total_missing:,} |
| Missing-value percentage | {percentage(total_missing, total_cells):.4f}% |

The dataset is an educational enterprise dataset. Findings
must not be represented as verified operating results of
an actual company.

## 4. Methodology

The data quality assessment was implemented in Python using
a structured, reproducible workflow.

The methodology included source profiling, SHA-256 file
fingerprinting, primary-key assessment, relationship discovery,
controlled identifier standardisation, data-type validation,
missing-value assessment and independent cell-level
reconciliation.

Raw source files were preserved separately from intermediate
and final processed datasets.

## 5. Enterprise Data Quality Scorecard

{markdown_table(scorecard_df)}

## 6. Departmental Data Quality Profiles

{markdown_table(department_display)}

Missing-value percentages describe observed source completeness.
They do not independently establish departmental business
performance or overall business health.

## 7. Transformation Audit

{markdown_table(audit_df)}

The transformation process retained
{percentage(unchanged_cells, total_cells):.2f}% of source
cells without modification.

Authorised transformations accounted for
{percentage(identifier_changes + date_changes, total_cells):.2f}%
of assessed cells.

No additional transformation is required solely to increase
the number of cleaned attributes.

## 8. Relationship Validation

| Relationship Category | Count |
|---|---:|
| Original candidates | {len(relationship_register)} |
| Technically validated | {technical_relationships} |
| Existing proposed SQL relationships | {sql_eligible} |
| Recovered relationships requiring business review | {conditional_passed} |
| Pending relationships | {len(pending)} |
| Exact join validations passed | {exact_join_passed} |
| Technical model participating tables | {technical_participation} |
| Technical connected components | {technical_components} |

Technical validation establishes observed key compatibility.
It does not establish official business definitions,
permanent cardinality constraints or database-engine
compatibility.

## 9. Data Quality Acceptance Controls

{markdown_table(controls[[
    "Control_ID",
    "Quality_Dimension",
    "Validation_Status",
    "Evidence"
]])}

## 10. Data Quality Risk Register

{markdown_table(risk_df[[
    "Risk_ID",
    "Risk_Category",
    "Risk_Description",
    "Priority",
    "Mitigation",
    "Status"
]])}

Risk priorities are preliminary project assessments rather
than independently measured probabilities or financial impacts.

## 11. SQL Implementation Readiness

{markdown_table(readiness_df)}

The readiness decision authorises progression to database
development and testing. It does not establish production
database readiness.

## 12. Business Coverage Limitations

The available dataset supports analysis of sales, finance,
procurement, manufacturing, inventory planning and workforce
processes.

However, comprehensive coverage of all enterprise functions
has not been established. Unsupported business functions
must be reported as not assessable rather than assigned
artificial performance scores.

The original coverage assessment is available in:

`02_Data/Reference/12_enterprise_data_gaps.csv`

## 13. Reproducibility and Audit Trail

The assessment was implemented through seven Python scripts:

1. `01_cleaning_strategy.py`
2. `02_identifier_standardisation.py`
3. `03_data_type_and_missing_values.py`
4. `04_enterprise_data_transformation.py`
5. `05_post_cleaning_validation.py`
6. `06_data_quality_reconciliation.py`
7. `07_final_data_quality_report.py`

Scripts are stored in:

`03_Python/02_Data_Cleaning/`

Detailed validation evidence is stored in:

`02_Data/Data_Quality_Reports/`

## 14. Conclusion

The enterprise data preparation process has been evaluated
against the project's defined technical acceptance criteria.

The final assessment records {controls_passed} passed
acceptance controls, {len(exceptions)} reconciliation
exceptions and {unexpected_changes} unexpected cell changes.

**Final decision:** {certification_status}

**Next-stage readiness:** {sql_readiness_status}

Outstanding relationship semantics, database compatibility,
business metric definitions and data coverage limitations
must be addressed during subsequent project stages.
"""

documentation_path = (
    DOCUMENTATION_DIR
    / "Data_Quality_Report.md"
)

documentation_path.write_text(
    markdown_report.strip() + "\n",
    encoding="utf-8"
)

print("\n" + summary)

print("Certification report:", summary_path)

print("GitHub documentation:", documentation_path)

print("\n" + "=" * 70)
print(certification_status)
print(sql_readiness_status)
print("=" * 70)
