# ===========================================================================
# ENTERPRISE BUSINESS HEALTH INTELLIGENCE
# SCRIPT 35 - MANUFACTURING ANALYTICAL DATASET GENERATION
# Version: 1.2
# Standard library only. All database access is read-only.
# ===========================================================================

import csv, json, hashlib, sqlite3, math, time, traceback
from pathlib import Path
from datetime import datetime
from collections import Counter
from itertools import zip_longest


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

VERSION = "1.2"

ROOT = Path(r"D:\Academic\Project\Enterprise_Business_Health_Intelligence")

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
DEV = DB / "Development"
VAL = SQL / "Validation"

RUN = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

CERT_RUN = "20261212_044752_065561"
AGG_RUN = "20261212_043240_410797"

ARCH = ROOT / "03_Processed_Data" / "Manufacturing" / "Runs" / RUN

DATA = ARCH / "Datasets"
DOCS = ARCH / "Documentation"
REPORTS = ARCH / "Validation"

DATABASES = {
    "Production": DB / "enterprise_business_health.db",
    "Finance Development": DEV / "enterprise_business_health_dev.db",
    "Sales Development": DEV / "enterprise_business_health_sales_dev.db",
    "Procurement Development": DEV / "enterprise_business_health_procurement_dev.db",
    "Manufacturing Development": DEV / "enterprise_business_health_manufacturing_dev.db",
}

EXPECTED_HASHES = {
    'Production': 'DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2',
    'Finance Development': '794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0',
    'Sales Development': 'A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264',
    'Procurement Development': 'E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11',
    'Manufacturing Development': 'DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2'
}

REPORT_HASHES = {
    '638_manufacturing_historical_evidence.csv': '9E08AC6DF1B811B86AE0379EB07282FC5E4786F5C18D5E302D0BF7477F49957D',
    '639_manufacturing_supplementary_reconciliation.csv': '401571C07EA160E0562DC4420BFA958F77C7F4F39C12CE7A0472C5580BF70C88',
    '640_manufacturing_supplementary_exceptions.csv': 'E8D79517FFF159250B4CCA609212A498C7B8C015E24B1F47CC259725D60B5A65',
    '641_manufacturing_aggregation_coverage.csv': '1B498C54BA66CC113BE4BCADEB3948417139D58653B2F68EA8AD9CA50FBD54FB',
    '642_manufacturing_certified_view_inventory.csv': '4305C173475300E2D2253FBADC818AF076C9F6E3CE55AE2F4D787964E1429AAE',
    '643_manufacturing_consolidated_controls.csv': '0D99B71F6195A886B978EE523D934BF8747743560B1BB9923F22065C490A59E5'
}

SUMMARY_HASH = 'AC4D59C8B05F46592A7F1287E8C1E05F4C2173B3864FB016A54BB889CCCCC405'

CERT_HASH = 'BC9AB88BE7CBB0562243AB47D5A35CA8BAC56F9372736C0FC677A63FACC42873'

GRAIN_HASH = '9F1BC6E6F1B5A44EC883F55236841086A52F8D634FBC0BEF4136C3AEF38EBDB6'


# ===========================================================================
# 2. MANUFACTURING DATASET REGISTRY
# ===========================================================================

REGISTRY = {
    'vw_mfg_work_center': (5, 8, ['WorkCenterID']),
    'vw_mfg_bom_header': (83, 7, ['BOMID']),
    'vw_mfg_bom_component': (300, 12, ['BOMLineID']),
    'vw_mfg_routing': (83, 6, ['RoutingID']),
    'vw_mfg_routing_operation': (310, 11, ['RoutingOperationID']),
    'vw_mfg_work_order': (13668, 16, ['WorkOrderID']),
    'vw_mfg_completion_header': (17352, 7, ['ProductionCompletionID']),
    'vw_mfg_completion_line': (17352, 14, ['ProductionCompletionLineID']),
    'vw_mfg_production_attainment': (13668, 9, ['WorkOrderID']),
    'vw_mfg_schedule_performance': (13668, 12, ['WorkOrderID']),
    'vw_mfg_labor_entry': (68859, 17, ['LaborTimeEntryID']),
    'vw_mfg_labor_order': (13023, 9, ['WorkOrderID']),
    'vw_mfg_operation': (50969, 15, ['WorkOrderOperationID']),
    'vw_mfg_operation_schedule': (52004, 8, ['WorkOrderOperationScheduleID']),
    'vw_mfg_daily_capacity': (5900, 11, ['WorkCenterID', 'CalendarDate']),
    'vw_mfg_material_issue_header': (19240, 7, ['MaterialIssueID']),
    'vw_mfg_material_issue_line': (70126, 14, ['MaterialIssueLineID']),
    'vw_mfg_material_component': (47854, 8, ['WorkOrderID', 'ItemID', 'BOMLineID']),
    'vw_mfg_work_order_close': (12998, 10, ['WorkOrderCloseID']),
    'vw_mfg_standard_cost': (13668, 12, ['WorkOrderID']),
    'vw_mfg_cost_variance': (12998, 15, ['WorkOrderCloseID']),
    'vw_mfg_item_performance': (83, 12, ['ItemID']),
    'vw_mfg_monthly_performance': (36, 17, ['CalendarYear', 'CalendarMonth']),
    'vw_mfg_work_center_performance': (5, 16, ['WorkCenterID'])
}

NULL = r"\N"

RATE = (
    "vw_mfg_standard_cost",
    "StandardCostPerUnitMinor"
)

CONTROLS, EVIDENCE, INVENTORY, DICTIONARY = [], [], [], []
RECON, EXCEPTIONS, RELATIONSHIPS = [], [], []


# ===========================================================================
# 3. UTILITY FUNCTIONS
# ===========================================================================

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(
            f, 'sha256'
        ).hexdigest().upper()


def q(s):
    return '"' + s.replace('"', '""') + '"'


def check(name, expected, actual, fatal=True):

    ok = expected == actual

    CONTROLS.append(dict(
        Control=name,
        Expected=expected,
        Actual=actual,
        Status='PASS' if ok else 'FAIL'
    ))

    if fatal and not ok:
        raise RuntimeError(
            f'{name}: expected {expected!r}; actual {actual!r}'
        )

    return ok


def read_json(p):
    return json.loads(
        p.read_text(encoding='utf-8-sig')
    )


def read_csv(p):
    with p.open(
        encoding='utf-8-sig',
        newline=''
    ) as f:
        return list(csv.DictReader(f))


def write_json(p, obj):
    p.write_text(
        json.dumps(obj, indent=2),
        encoding='utf-8'
    )


def write_csv(p, rows, fields=None):

    fields = fields or list(dict.fromkeys(
        k for r in rows for k in r
    )) or ['Status']

    with p.open(
        'w',
        encoding='utf-8-sig',
        newline=''
    ) as f:

        w = csv.DictWriter(
            f,
            fieldnames=fields
        )

        w.writeheader()
        w.writerows(rows)


def db_hashes():

    for name, p in DATABASES.items():

        for suffix in ('-wal', '-journal'):

            check(
                name + ' no ' + suffix,
                False,
                Path(str(p) + suffix).exists()
            )

    return {
        name: sha(p)
        for name, p in DATABASES.items()
    }


def verify(p, expected):

    actual = sha(p)

    check(
        'SHA256 ' + p.name,
        expected,
        actual
    )

    EVIDENCE.append(dict(
        Filename=p.name,
        Expected_SHA256=expected,
        Actual_SHA256=actual,
        Status='PASS'
    ))


# ===========================================================================
# 4. HISTORICAL CERTIFICATION PREREQUISITES
# ===========================================================================

def prerequisites():

    sp = VAL / (
        CERT_RUN
        + '_644_manufacturing_consolidated_summary.json'
    )

    cp = VAL / (
        CERT_RUN
        + '_645_manufacturing_technical_certificate.json'
    )

    verify(sp, SUMMARY_HASH)
    verify(cp, CERT_HASH)

    s, c = read_json(sp), read_json(cp)

    check(
        'Summary hash in certificate',
        SUMMARY_HASH,
        c['Summary_SHA256']
    )

    check(
        'Certificate matches summary',
        True,
        all(c.get(k) == v for k, v in s.items())
    )

    expected = dict(
        Run_ID=CERT_RUN,
        Script='34D',
        Script_Version='1.1',
        Previous_Aggregation_Run_ID=AGG_RUN,
        Manufacturing_Views_Inspected=24,
        Manufacturing_Rows_Inspected=444252,
        Manufacturing_Columns_Inspected=273,
        Manufacturing_Cells_Inspected=5401444,
        Supplementary_Fields_Assessed=37,
        Supplementary_Values_Assessed=432862,
        Supplementary_Differences=0,
        Aggregation_Fields_Documented=94,
        Aggregation_Fields_Covered=94,
        Outstanding_Aggregation_Fields=0,
        Controls_Assessed=331,
        Controls_Passed=331,
        Controls_Failed=0,
        Database_SHA256_Before=EXPECTED_HASHES,
        Database_SHA256_After=EXPECTED_HASHES,
        All_Databases_Unchanged=True,
        Source_Data_Modifications=0,
        Production_SQL_Definitions_Modified=False,
        Monetary_Precision_Certified=True,
        Full_Aggregation_Coverage_Certified=True,
        Technical_Validation_Passed=True,
        Ready_For_Script_35=True,
        Currency_Confirmed=False,
        Financial_Integration_Approved=False,
        Business_Approval_Completed=False,
        Business_KPIs_Certified=0,
        Execution_Error=None,
        Business_Certification='NOT APPROVED',
        Report_SHA256=REPORT_HASHES
    )

    for k, v in expected.items():

        check(
            '34D ' + k,
            v,
            c[k]
        )

    for name, h in REPORT_HASHES.items():

        verify(
            VAL / (CERT_RUN + '_' + name),
            h
        )

    gp = VAL / (
        AGG_RUN
        + '_634_manufacturing_analytical_grain_validation.csv'
    )

    a = read_json(
        VAL / (
            AGG_RUN
            + '_637_manufacturing_aggregation_summary.json'
        )
    )

    check(
        '34C run',
        AGG_RUN,
        a['Run_ID']
    )

    check(
        '34C database hashes',
        EXPECTED_HASHES,
        a['Database_SHA256_After']
    )

    check(
        '34C grain manifest',
        GRAIN_HASH,
        a['Report_SHA256'][
            '634_manufacturing_analytical_grain_validation.csv'
        ]
    )

    verify(gp, GRAIN_HASH)

    grains = read_csv(gp)

    check(
        'Grain count',
        24,
        len(grains)
    )

    check(
        'Grain registry',
        REGISTRY,
        {
            r['View']: (
                int(r['Rows']),
                int(r['Columns']),
                r['Analytical_Key'].split('|')
            )
            for r in grains
        }
    )

    for r in grains:

        check(
            r['View'] + ' grain status',
            'PASS',
            r['Status']
        )

        check(
            r['View'] + ' historical duplicates',
            0,
            int(r['Duplicate_Keys'])
        )


# ===========================================================================
# 5. DATA TYPES AND LOSSLESS SERIALIZATION
# ===========================================================================

def kind(v):

    if v is None:
        return 'NULL'

    if type(v) is int:
        return 'INTEGER'

    if type(v) is float:
        return 'REAL'

    if type(v) is str:
        return 'TEXT'

    raise TypeError(
        f'Unsupported SQLite type {type(v)}'
    )


def encode(v):

    t = kind(v)

    if t == 'NULL':
        return NULL

    if t == 'TEXT':
        return v.replace('\\', '\\\\')

    if t == 'REAL' and not math.isfinite(v):
        raise ValueError('Nonfinite number')

    return repr(v)


def decode(s, t):

    if s == NULL:
        return None

    if t == 'INTEGER':
        return int(s)

    if t == 'REAL':
        return float(s)

    if t == 'TEXT':
        return s.replace('\\\\', '\\')

    raise ValueError(
        'Unexpected null representation'
    )


# ===========================================================================
# 6. CORRECTED MONETARY VALIDATION - VERSION 1.2
# ===========================================================================

def classify(view, col, types, keys):

    # IMPORTANT:
    # The specific calculated monetary rate must be
    # tested BEFORE the generic Minor rule.

    if (view, col) == RATE:

        check(
            view + '.' + col
            + ' monetary rate numeric storage',
            True,
            types <= {'INTEGER', 'REAL'}
        )

        return (
            'Decimal Number',
            'Calculated monetary rate in minor units per unit'
        )

    if col.endswith('Minor'):

        check(
            view + '.' + col
            + ' monetary integer storage',
            True,
            types <= {'INTEGER'}
        )

        return (
            'Whole Number',
            'Monetary minor units'
        )

    dtype = (
        'Whole Number'
        if types == {'INTEGER'}

        else 'Decimal Number'
        if types and types <= {'INTEGER', 'REAL'}

        else 'Text'
        if types == {'TEXT'}

        else 'Nullable / inspect'
        if not types

        else 'Mixed / review'
    )

    role = (
        'Analytical key'
        if col in keys

        else 'Identifier'
        if col.endswith('ID')

        else 'Percentage'
        if col.endswith('Pct')

        else 'Date field'
        if col.endswith('Date')

        else 'Analytical attribute'
    )

    return dtype, role


def query(view, keys):

    return (
        'SELECT * FROM '
        + q(view)
        + ' ORDER BY '
        + ', '.join(map(q, keys))
    )


def schema(conn, view):

    return conn.execute(
        'PRAGMA table_info(' + q(view) + ')'
    ).fetchall()


# ===========================================================================
# 7. MANUFACTURING DATASET EXPORT
# ===========================================================================

def export(conn, view, spec):

    nr, nc, keys = spec

    sch = schema(conn, view)

    cols = [
        r[1]
        for r in sch
    ]

    check(
        view + ' columns',
        nc,
        len(cols)
    )

    check(
        view + ' keys exist',
        True,
        all(k in cols for k in keys)
    )

    pos = [
        cols.index(k)
        for k in keys
    ]

    profiles = [
        Counter()
        for _ in cols
    ]

    seen = set()

    count = empty = 0

    path = DATA / (view + '.csv')

    with path.open(
        'w',
        encoding='utf-8-sig',
        newline=''
    ) as f:

        w = csv.writer(f)

        w.writerow(cols)

        for row in conn.execute(
            query(view, keys)
        ):

            key = tuple(
                row[i]
                for i in pos
            )

            if None in key or key in seen:

                raise RuntimeError(
                    f'{view}: invalid analytical key {key}'
                )

            seen.add(key)

            count += 1

            for i, v in enumerate(row):

                profiles[i][kind(v)] += 1

                empty += int(v == '')

            w.writerow([
                encode(v)
                for v in row
            ])

    check(
        view + ' rows',
        nr,
        count
    )

    check(
        view + ' unique keys',
        nr,
        len(seen)
    )

    category = (
        'Master Data'
        if view in list(REGISTRY)[:5]

        else 'Production'
        if view in list(REGISTRY)[5:10]

        else 'Labor'
        if view in list(REGISTRY)[10:12]

        else 'Operations and Capacity'
        if view in list(REGISTRY)[12:15]

        else 'Material Management'
        if view in list(REGISTRY)[15:18]

        else 'Manufacturing Cost'
        if view in list(REGISTRY)[18:21]

        else 'Performance Summary'
    )

    # Generate column-level data dictionary.

    for i, col in enumerate(cols):

        p = profiles[i]

        types = set(p) - {'NULL'}

        dtype, role = classify(
            view,
            col,
            types,
            keys
        )

        DICTIONARY.append(dict(

            Dataset=view,

            Category=category,

            Column_Position=i + 1,

            Column_Name=col,

            Declared_SQL_Type=sch[i][2],

            Observed_Storage_Types='|'.join(
                sorted(types)
            ),

            Recommended_Import_Type=dtype,

            Semantic_Role=role,

            Analytical_Key=col in keys,

            Rows=count,

            Null_Count=p['NULL'],

            Integer_Count=p['INTEGER'],

            Real_Count=p['REAL'],

            Text_Count=p['TEXT'],

            Currency_Confirmed=False,

            Business_KPI_Approved=False
        ))

    # Generate dataset inventory.

    INVENTORY.append(dict(

        Dataset=view,

        Category=category,

        Source_SQL_View=view,

        Filename=path.name,

        Analytical_Key='|'.join(keys),

        Rows=count,

        Columns=nc,

        Cells=count * nc,

        Unique_Keys=len(seen),

        Duplicate_Keys=0,

        Null_Cells=sum(
            p['NULL']
            for p in profiles
        ),

        Empty_Text_Cells=empty,

        File_Size_Bytes=path.stat().st_size,

        SHA256=sha(path),

        Technical_Source_Certified=True,

        Business_Approved=False
    ))

    print(
        f'  {view}: {count:,} rows; {nc} columns',
        flush=True
    )


# ===========================================================================
# 8. INDEPENDENT EXPORT RECONCILIATION
# ===========================================================================

def reconcile(conn, item):

    view = item['Dataset']

    keys = REGISTRY[view][2]

    cols = [
        r[1]
        for r in schema(conn, view)
    ]

    path = DATA / item['Filename']

    n = cells = nulls = money = diff = mdiff = 0

    sentinel = object()

    with path.open(
        encoding='utf-8-sig',
        newline=''
    ) as f:

        reader = csv.reader(f)

        check(
            view + ' header',
            cols,
            next(reader)
        )

        for row, out in zip_longest(

            conn.execute(
                query(view, keys)
            ),

            reader,

            fillvalue=sentinel
        ):

            if (
                row is sentinel
                or out is sentinel
                or len(out) != len(cols)
            ):

                raise RuntimeError(
                    view + ' CSV shape mismatch'
                )

            n += 1

            for i, v in enumerate(row):

                cells += 1

                nulls += int(v is None)

                monetary = cols[i].endswith('Minor')

                money += int(monetary)

                try:

                    actual = decode(
                        out[i],
                        kind(v)
                    )

                    ok = (
                        type(actual) is type(v)
                        and actual == v
                        and out[i] == encode(v)
                    )

                except (
                    ValueError,
                    TypeError,
                    OverflowError
                ):

                    ok = False

                if not ok:

                    diff += 1

                    mdiff += int(monetary)

                    if len(EXCEPTIONS) < 10000:

                        EXCEPTIONS.append(dict(

                            Dataset=view,

                            Row_Number=n,

                            Column=cols[i],

                            Expected=repr(v),

                            Actual=out[i]
                        ))

    for label, e, a in [

        ('rows', item['Rows'], n),

        ('cells', item['Cells'], cells),

        ('nulls', item['Null_Cells'], nulls),

        ('differences', 0, diff),

        ('monetary differences', 0, mdiff),

        ('file hash', item['SHA256'], sha(path))

    ]:

        check(
            view + ' reconciliation ' + label,
            e,
            a,
            False
        )

    RECON.append(dict(

        Dataset=view,

        Rows_Reconciled=n,

        Cells_Reconciled=cells,

        Null_Cells_Reconciled=nulls,

        Monetary_Cells_Reconciled=money,

        Monetary_Differences=mdiff,

        Differences=diff,

        Status='PASS'
        if (
            not diff
            and n == item['Rows']
            and cells == item['Cells']
        )
        else 'FAIL'
    ))

    print(
        f'  {view}: {cells:,} cells; {diff} differences',
        flush=True
    )


# ===========================================================================
# 9. OPTIMIZED ANALYTICAL RELATIONSHIP PROFILING
# ===========================================================================

def relationships(conn):

    # Profile key populations once, avoiding repeated
    # correlated view scans.

    columns = {

        v: {
            r[1]
            for r in schema(conn, v)
        }

        for v in REGISTRY
    }

    cache = {}

    def counts(v, k):

        if (v, k) not in cache:

            cache[v, k] = Counter(

                r[0]

                for r in conn.execute(
                    'SELECT '
                    + q(k)
                    + ' FROM '
                    + q(v)
                )
            )

        return cache[v, k]

    for parent, (nr, nc, keys) in REGISTRY.items():

        if len(keys) != 1:
            continue

        k = keys[0]

        p = counts(parent, k)

        for child in REGISTRY:

            if (
                child == parent
                or k not in columns[child]
            ):
                continue

            c = counts(child, k)

            null = c.get(None, 0)

            unmatched = sum(

                n

                for x, n in c.items()

                if x is not None and x not in p
            )

            distinct = len(c) - int(None in c)

            RELATIONSHIPS.append(dict(

                Parent_Dataset=parent,

                Parent_Key=k,

                Child_Dataset=child,

                Child_Key=k,

                Parent_Rows=nr,

                Child_Rows=sum(c.values()),

                Child_Null_Keys=null,

                Child_Unmatched_Keys=unmatched,

                Distinct_Child_Keys=distinct,

                Candidate_Cardinality=(
                    'One-to-One candidate'
                    if distinct == sum(c.values()) - null
                    else 'One-to-Many candidate'
                ),

                Technical_Key_Coverage=(
                    'COMPLETE'
                    if unmatched == 0
                    else 'PARTIAL'
                ),

                Relationship_Approved=False,

                Power_BI_Activation='REQUIRES REVIEW'
            ))

    print(
        '  Candidate relationships:',
        len(RELATIONSHIPS)
    )


# ===========================================================================
# 10. ANALYTICAL GOVERNANCE RULES
# ===========================================================================

RULES = [

    (
        'Analytical grain',
        'Preserve one record per certified key.'
    ),

    (
        'Monetary precision',
        'Recorded amounts remain integers; calculated monetary rates retain original precision.'
    ),

    (
        'Currency',
        'Currency unconfirmed; no currency symbol.'
    ),

    (
        'Financial integration',
        'No ledger integration without approval.'
    ),

    (
        'Capacity',
        'Scheduled load is not actual utilization.'
    ),

    (
        'Material',
        'Recorded issues do not establish actual consumption.'
    ),

    (
        'Variance',
        'No favorable/unfavorable classification without approved signs.'
    ),

    (
        'Ratios',
        'Recalculate ratios from eligible numerator and denominator totals.'
    ),

    (
        'Missing values',
        'Preserve nulls; do not replace with zero.'
    ),

    (
        'Relationships',
        'Review semantics and cardinality before activation.'
    ),

    (
        'Business certification',
        'Technical validation is not business KPI approval.'
    ),

    (
        'Aggregation',
        'Do not double count detail and summary datasets.'
    ),

    (
        'CSV import',
        'Decode exact null token and escaped backslashes before assigning types.'
    ),

    (
        'Quantity',
        'Do not aggregate incompatible units of measure.'
    )
]


def governance():

    write_csv(

        DOCS / 'manufacturing_governance_rules.csv',

        [

            dict(

                Rule_ID=f'MFG-{i:03}',

                Area=a,

                Requirement=b
            )

            for i, (a, b) in enumerate(
                RULES,
                1
            )
        ]
    )

    (DOCS / 'README.md').write_text(

        r'''# Manufacturing analytical datasets

UTF-8 BOM, comma delimiter, header row. Exact token \N represents SQL NULL; empty text is distinct. Literal backslashes in text are doubled. Decode nulls before unescaping text. Integers and finite floating-point values retain their original numeric representations. CSV does not independently encode SQLite storage types; consult the data dictionary and review mixed-type fields.

Python: disable automatic missing-value and type inference before decoding. Power BI and Excel: import using Power Query, disable automatic relationships, decode nulls and text escapes before assigning types. Preserve identifiers as appropriate. Do not open CSV directly in Excel where automatic formula/date interpretation is possible.

Recorded monetary amounts: Whole Number. StandardCostPerUnitMinor: Decimal Number. Never sum per-unit rates; recompute from eligible cost and completed quantity with compatible units. Currency is unconfirmed. No financial integration or business KPI approval. Scheduled load is not actual utilization. Material issues are not actual consumption. Variance signs require approval. Relationships are candidates only. Do not double count detail and summary views.

Script 36 must independently certify this export package.
''',

        encoding='utf-8'
    )

    return len(RULES)


# ===========================================================================
# 11. FINAL VALIDATION AND REPORT GENERATION
# ===========================================================================

def reports(before, after, error, start, ng):

    rows = sum(
        r['Rows']
        for r in INVENTORY
    )

    cols = sum(
        r['Columns']
        for r in INVENTORY
    )

    cells = sum(
        r['Cells']
        for r in INVENTORY
    )

    rc = sum(
        r['Cells_Reconciled']
        for r in RECON
    )

    diff = sum(
        r['Differences']
        for r in RECON
    )

    mdiff = sum(
        r['Monetary_Differences']
        for r in RECON
    )

    nulls = sum(
        r['Null_Cells']
        for r in INVENTORY
    )

    rn = sum(
        r['Null_Cells_Reconciled']
        for r in RECON
    )

    unchanged = (
        before == after == EXPECTED_HASHES
    )

    # -----------------------------------------------------------------------
    # 11.1 Final acceptance controls
    # -----------------------------------------------------------------------

    for name, e, a in [

        ('datasets', 24, len(INVENTORY)),

        ('rows', 444252, rows),

        ('columns', 273, cols),

        ('cells', 5401444, cells),

        ('reconciled datasets', 24, len(RECON)),

        ('reconciled cells', 5401444, rc),

        ('differences', 0, diff),

        ('monetary differences', 0, mdiff),

        ('nulls', nulls, rn),

        ('dictionary', 273, len(DICTIONARY)),

        ('database preservation', True, unchanged),

        ('governance', 14, ng)

    ]:

        check(
            'Final ' + name,
            e,
            a,
            False
        )

    failed = sum(
        r['Status'] == 'FAIL'
        for r in CONTROLS
    )

    passed = (
        error is None
        and failed == 0
        and unchanged
    )

    # -----------------------------------------------------------------------
    # 11.2 Validation reports
    # -----------------------------------------------------------------------

    for folder, name, records in [

        (
            REPORTS,
            '646_manufacturing_export_evidence.csv',
            EVIDENCE
        ),

        (
            REPORTS,
            '647_manufacturing_dataset_inventory.csv',
            INVENTORY
        ),

        (
            DOCS,
            '648_manufacturing_data_dictionary.csv',
            DICTIONARY
        ),

        (
            REPORTS,
            '649_manufacturing_export_reconciliation.csv',
            RECON
        ),

        (
            REPORTS,
            '650_manufacturing_export_exceptions.csv',
            EXCEPTIONS
        ),

        (
            DOCS,
            '651_manufacturing_relationship_candidates.csv',
            RELATIONSHIPS
        ),

        (
            REPORTS,
            '652_manufacturing_export_controls.csv',
            CONTROLS
        )

    ]:

        write_csv(

            folder / name,

            records,

            [
                'Dataset',
                'Row_Number',
                'Column',
                'Expected',
                'Actual'
            ]

            if name.startswith('650')

            else None
        )

    # -----------------------------------------------------------------------
    # 11.3 SHA-256 package manifest
    # -----------------------------------------------------------------------

    manifest = {

        p.relative_to(ARCH).as_posix(): sha(p)

        for p in sorted(ARCH.rglob('*'))

        if p.is_file()
    }

    mp = (
        REPORTS
        / '653_manufacturing_export_manifest.json'
    )

    write_json(

        mp,

        dict(

            Run_ID=RUN,

            Files=manifest
        )
    )

    # -----------------------------------------------------------------------
    # 11.4 Consolidated execution summary
    # -----------------------------------------------------------------------

    summary = dict(

        Run_ID=RUN,

        Script='35',

        Script_Version=VERSION,

        Previous_Certification_Run_ID=CERT_RUN,

        Previous_Certification_SHA256=CERT_HASH,

        Database_Access='READ ONLY',

        Historical_Evidence_Files_Verified=len(EVIDENCE),

        Datasets_Exported=len(INVENTORY),

        Analytical_Rows_Exported=rows,

        Analytical_Columns_Exported=cols,

        Analytical_Cells_Exported=cells,

        Datasets_Reconciled=len(RECON),

        Export_Cells_Reconciled=rc,

        Export_Differences=diff,

        Monetary_Cells_Reconciled=sum(

            r['Monetary_Cells_Reconciled']

            for r in RECON
        ),

        Monetary_Export_Differences=mdiff,

        Null_Cells_Exported=nulls,

        Null_Cells_Reconciled=rn,

        Data_Dictionary_Fields=len(DICTIONARY),

        Relationship_Candidates_Profiled=len(RELATIONSHIPS),

        Relationships_Approved=0,

        Governance_Rules_Documented=ng,

        Controls_Assessed=len(CONTROLS),

        Controls_Passed=len(CONTROLS) - failed,

        Controls_Failed=failed,

        Database_SHA256_Before=before,

        Database_SHA256_After=after,

        All_Databases_Unchanged=unchanged,

        Source_Data_Modifications=(
            0 if unchanged else None
        ),

        Production_SQL_Definitions_Modified=(
            False if unchanged else None
        ),

        Currency_Confirmed=False,

        Financial_Integration_Approved=False,

        Business_Approval_Completed=False,

        Business_KPIs_Certified=0,

        Export_Validation_Passed=passed,

        Technical_Validation_Passed=passed,

        Final_Manufacturing_Certification=False,

        Ready_For_Script_36=passed,

        Execution_Error=error,

        Execution_Time_Seconds=round(
            time.monotonic() - start,
            2
        ),

        Output_Directory=str(ARCH),

        Manifest_Files=len(manifest),

        Manifest_SHA256=sha(mp)
    )

    sp = (
        REPORTS
        / '654_manufacturing_export_summary.json'
    )

    write_json(
        sp,
        summary
    )

    # -----------------------------------------------------------------------
    # 11.5 Publish validated reports
    # -----------------------------------------------------------------------

    if passed:

        published = []

        marker = ARCH / 'EXPORT_VALIDATED.json'

        try:

            for rel, h in manifest.items():

                if sha(ARCH / rel) != h:

                    raise RuntimeError(
                        'Package hash mismatch ' + rel
                    )

            for p in sorted(ARCH.rglob('*')):

                if (
                    p.is_file()
                    and p.name[:3].isdigit()
                ):

                    dest = VAL / (
                        RUN + '_' + p.name
                    )

                    with dest.open('xb') as f:

                        published.append(dest)

                        f.write(
                            p.read_bytes()
                        )

                    if sha(dest) != sha(p):

                        raise RuntimeError(
                            'Publication hash mismatch '
                            + dest.name
                        )

            write_json(

                marker,

                dict(

                    Run_ID=RUN,

                    Export_Validation_Passed=True,

                    Ready_For_Script_36=True,

                    Final_Certification=False,

                    Summary_SHA256=sha(sp),

                    Manifest_SHA256=sha(mp)
                )
            )

        except Exception as exc:

            for p in published:

                p.unlink(missing_ok=True)

            marker.unlink(missing_ok=True)

            passed = False

            summary.update(

                Export_Validation_Passed=False,

                Technical_Validation_Passed=False,

                Ready_For_Script_36=False,

                Execution_Error=(
                    f'Publication failure: {exc}'
                )
            )

            write_json(
                sp,
                summary
            )

    # -----------------------------------------------------------------------
    # 11.6 Final console summary
    # -----------------------------------------------------------------------

    print(
        '\nMANUFACTURING ANALYTICAL DATASET GENERATION\n'
        + json.dumps(summary, indent=2)
    )

    print(

        'SCRIPT 35 COMPLETED SUCCESSFULLY. Ready for Script 36.'

        if passed

        else 'SCRIPT 35 DID NOT PASS. Do not proceed to Script 36.'
    )

    return passed


# ===========================================================================
# 12. MAIN EXECUTION
# ===========================================================================

def main():

    start = time.monotonic()

    ARCH.mkdir(
        parents=True,
        exist_ok=False
    )

    for p in (
        DATA,
        DOCS,
        REPORTS
    ):

        p.mkdir()

    before = {}
    after = {}

    error = None

    conn = None

    ng = 0

    print(

        'SCRIPT 35 — MANUFACTURING ANALYTICAL DATASET GENERATION',

        VERSION,

        RUN,

        sep='\n'
    )

    try:

        # -------------------------------------------------------------------
        # Stage 1: Database continuity
        # -------------------------------------------------------------------

        print(
            '[1/9] Database continuity'
        )

        before = db_hashes()

        check(

            'Initial database hashes',

            EXPECTED_HASHES,

            before
        )

        # -------------------------------------------------------------------
        # Stage 2: Historical certification
        # -------------------------------------------------------------------

        print(
            '[2/9] Certification and analytical grains'
        )

        prerequisites()

        # -------------------------------------------------------------------
        # Stage 3: Production database inspection
        # -------------------------------------------------------------------

        print(
            '[3/9] Production database inspection'
        )

        conn = sqlite3.connect(

            DATABASES['Production']
            .resolve()
            .as_uri()
            + '?mode=ro',

            uri=True
        )

        conn.execute(
            'PRAGMA query_only=ON'
        )

        check(

            'Query only',

            1,

            conn.execute(
                'PRAGMA query_only'
            ).fetchone()[0]
        )

        check(

            'SQLite integrity',

            'ok',

            conn.execute(
                'PRAGMA integrity_check'
            ).fetchone()[0]
        )

        views = {

            r[0]

            for r in conn.execute(

                "SELECT name FROM sqlite_master "
                "WHERE type='view'"
            )
        }

        check(

            'Enterprise views',

            72,

            len(views)
        )

        check(

            'Manufacturing views',

            set(REGISTRY),

            {
                v

                for v in views

                if v.startswith('vw_mfg_')
            }
        )

        check(

            'Registry totals',

            (
                444252,
                273,
                5401444
            ),

            (

                sum(
                    x[0]
                    for x in REGISTRY.values()
                ),

                sum(
                    x[1]
                    for x in REGISTRY.values()
                ),

                sum(
                    x[0] * x[1]
                    for x in REGISTRY.values()
                )
            )
        )

        # -------------------------------------------------------------------
        # Stage 4: Export all manufacturing datasets
        # -------------------------------------------------------------------

        print(
            '[4/9] Export'
        )

        for view, spec in REGISTRY.items():

            export(
                conn,
                view,
                spec
            )

        # -------------------------------------------------------------------
        # Stage 5: Independent CSV reconciliation
        # -------------------------------------------------------------------

        print(
            '[5/9] Independent export reconciliation'
        )

        for item in INVENTORY:

            reconcile(
                conn,
                item
            )

        # -------------------------------------------------------------------
        # Stage 6: Analytical relationship profiling
        # -------------------------------------------------------------------

        print(
            '[6/9] Relationship profiling'
        )

        relationships(conn)

        # -------------------------------------------------------------------
        # Stage 7: Governance documentation
        # -------------------------------------------------------------------

        print(
            '[7/9] Governance'
        )

        ng = governance()

    except Exception as exc:

        error = (
            f'{type(exc).__name__}: {exc}'
        )

        traceback.print_exc()

        check(

            'Execution completed',

            True,

            False,

            False
        )

    finally:

        if conn is not None:

            conn.close()

    # -----------------------------------------------------------------------
    # Stage 8: Database preservation
    # -----------------------------------------------------------------------

    print(
        '[8/9] Database preservation'
    )

    try:

        after = db_hashes()

        check(

            'Final database hashes',

            EXPECTED_HASHES,

            after
        )

        check(

            'Database unchanged',

            before,

            after
        )

    except Exception as exc:

        error = error or (
            f'{type(exc).__name__}: {exc}'
        )

        traceback.print_exc()

    # -----------------------------------------------------------------------
    # Stage 9: Reports and publication
    # -----------------------------------------------------------------------

    print(
        '[9/9] Reports and publication'
    )

    return 0 if reports(
        before,
        after,
        error,
        start,
        ng
    ) else 1


# ===========================================================================
# 13. ENTRY POINT
# ===========================================================================

if __name__ == '__main__':

    raise SystemExit(main())


# ===========================================================================
# END OF SCRIPT 35 - VERSION 1.2
# ===========================================================================