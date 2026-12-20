
"""Script 46 v1.0: read-only payroll numerical certification.
Standard library only. No employee-level evidence exported.
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, localcontext
from collections import defaultdict
import csv, json, hashlib, sqlite3, time, math, re, os

ROOT = Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence')
DB = ROOT/'04_SQL'/'Database'
B = DB/'Backups'
P = DB/'enterprise_business_health.db'
A = B/'Payroll_Production_Promotion_Runs'/'20261213_081948_283143'
D = B/'Payroll_SQL_Development_Runs'/'20261213_052601_926870'
C = B/'Payroll_SQL_Design_Review_Runs'/'20261213_064246_607109'

RUN = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
OUT = B/'Payroll_Numerical_Certification_Runs'/RUN
LOCK = B/'46_payroll_certification.lock'

LIMIT = 2**63-1
csv.field_size_limit(64*1024*1024)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest().upper()


def read(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def js(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def q(s):
    return '"' + s.replace('"', '""') + '"'


def strict(values):
    v = list(values)
    return sum(v) if v and None not in v else None


def scaled(v, scale):

    if v is None:
        return None

    with localcontext() as ctx:

        ctx.prec = 80
        d = Decimal(str(v)) * scale

        if (
            not d.is_finite()
            or d != d.to_integral_value()
            or abs(d) > LIMIT
        ):
            raise ValueError('Invalid exact scaled source value')

        return int(d)


MAP = {
    'PayrollRegister': (
        'register',
        'PayrollRegisterID',
        {}
    ),
    'PayrollRegisterLine': (
        'register_line',
        'PayrollRegisterLineID',
        {
            'Amount': 'RecordedAmount_S100',
            'Rate': 'RecordedRate_S100'
        }
    ),
    'PayrollLiabilityRemittance': (
        'liability_remittance',
        'PayrollLiabilityRemittanceID',
        {'Amount': 'RecordedRemittance_S100'}
    ),
    'SalesCommissionRate': (
        'commission_rate',
        'SalesCommissionRateID',
        {}
    ),
    'SalesCommissionAccrual': (
        'commission_accrual',
        'SalesCommissionAccrualID',
        {}
    ),
    'SalesCommissionAdjustment': (
        'commission_adjustment',
        'SalesCommissionAdjustmentID',
        {}
    ),
    'SalesCommissionPayment': (
        'commission_payment',
        'SalesCommissionPaymentID',
        {}
    ),
    'SalesCommissionPaymentLine': (
        'commission_payment_line',
        'SalesCommissionPaymentLineID',
        {'Amount': 'RecordedAmount_S100'}
    )
}

M = [
    'GrossPay_S100',
    'EmployeeWithholdings_S100',
    'NetPay_S100',
    'EmployerPayrollTax_S100',
    'EmployerBenefits_S100'
]

E = 'DerivedEmployerCost_S100'


def main():

    start = time.monotonic()

    OUT.mkdir(parents=True, exist_ok=False)

    controls = []
    profiles = []
    comparisons = []
    inventory = []
    preservation = []

    evidence = {}
    before = {}

    conn = None
    fd = None
    error = None

    def check(name, expected, actual):

        ok = expected == actual

        row = {
            'Control': name,
            'Expected': str(expected),
            'Actual': str(actual),
            'Status': 'PASS' if ok else 'FAIL'
        }

        controls.append(row)

        with (OUT/'controls.jsonl').open(
            'a', encoding='utf-8'
        ) as f:
            f.write(json.dumps(row) + '\n')

        if not ok:
            raise RuntimeError('Control failed: ' + name)

    def phase(msg):

        print(
            f'[{time.monotonic()-start:.1f}s] {msg}',
            flush=True
        )

    def auth(path, expected):

        check('Evidence ' + path.name, expected, sha(path))
        evidence[path] = expected

    def sidecars(path):

        check(
            'No sidecars ' + path.name,
            [],
            [
                x for x in ('-journal', '-wal', '-shm')
                if Path(str(path) + x).exists()
            ]
        )

    def rows(name):

        return [
            dict(r)
            for r in conn.execute(
                'SELECT * FROM ' + q('vw_payroll_' + name)
            )
        ]

    def compare(name, actual, expected, keys, fields):

        a = {
            tuple(r[k] for k in keys): r
            for r in actual
        }

        check(
            name + ' unique actual grain',
            len(actual),
            len(a)
        )

        check(
            name + ' key coverage',
            True,
            a.keys() == expected.keys()
        )

        n = 0
        diff = 0

        for key, r in a.items():

            for field in fields:

                x = expected[key][field]
                y = r[field]

                n += 1

                diff += not (
                    x == y
                    and (x is None or type(x) == type(y))
                )

        comparisons.append({
            'View': name,
            'Rows': len(a),
            'Fields': len(fields),
            'Cells': n,
            'Differences': diff
        })

        check(name + ' exact comparisons', 0, diff)

    try:

        # =====================================================
        # PHASE 1: HISTORICAL EVIDENCE AUTHENTICATION
        # =====================================================

        fd = os.open(
            LOCK,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY
        )

        os.write(fd, str(os.getpid()).encode())

        phase('1. Authenticate historical evidence')

        sp = A/'994_payroll_production_promotion_summary.json'

        auth(
            sp,
            '3D655AF7F9F5BBBF70427E6366D518FF8EF059D3026A86B5065A47D86AFBC9B8'
        )

        s = js(sp)

        for k, v in {
            'Run_ID': '20261213_081948_283143',
            'Controls_Passed': 1403,
            'Controls_Failed': 0,
            'Production_Transaction_Committed': True,
            'Postcommit_Verification_Passed': True,
            'Ready_For_Script_46': True,
            'Source_Row_Differences': 0,
            'Execution_Error': None
        }.items():

            check(k, v, s[k])

        for name, h in s['Report_SHA256'].items():

            auth(A/name, h)

        hist = read(A/'992_payroll_promotion_controls.csv')

        check('Historical controls', 1403, len(hist))

        check(
            'Historical failures',
            0,
            sum(r['Status'] != 'PASS' for r in hist)
        )

        auth(
            D/'942_payroll_development_precision.csv',
            '77955FBAF3AF06426BA32846CB61F12FF834DC09082A8967AA78F23CFF8AFCC4'
        )

        auth(
            D/'944_payroll_development_grains.csv',
            '4BEA60989E2830B01B28DEFF41219BF2C29733E50900667B83FE2C5FC470A8D9'
        )

        auth(
            C/'973_payroll_remediated_sql_definitions.sql',
            'B3FDCE7B89671D5E56C14A9A161E2F39D3507D62E105068E262707ABAEB55703'
        )

        # =====================================================
        # PHASE 2: DATABASE PROTECTION
        # =====================================================

        phase('2. Protect databases')

        registry = {
            P: s['Production_After_SHA256'],

            A/'enterprise_business_health_before_payroll.db':
                s['Production_Backup_SHA256'],

            C/'enterprise_business_health_payroll_remediated.db':
                s['Remediation_Candidate_SHA256']
        }

        names = {
            'Finance': '',
            'Sales': '_sales',
            'Procurement': '_procurement',
            'Manufacturing': '_manufacturing',
            'Inventory': '_inventory',
            'HR': '_hr',
            'Payroll': '_payroll'
        }

        for r in read(
            A/'990_payroll_promotion_database_preservation.csv'
        ):

            for label, suffix in names.items():

                if (
                    r['Database'] == label + ' Development'
                    and r['Phase'] == 'Postcommit'
                ):

                    path = (
                        DB/'Development'/
                        ('enterprise_business_health'
                         + suffix + '_dev.db')
                    )

                    registry[path] = r['After_SHA256']

        check('Protected database count', 10, len(registry))

        for path, h in registry.items():

            sidecars(path)

            before[path] = sha(path)

            check(
                'Baseline ' + path.name,
                h,
                before[path]
            )

        # =====================================================
        # PHASE 3: DATABASE INTEGRITY AND VIEW INVENTORY
        # =====================================================

        phase('3. Integrity and view inventory')

        conn = sqlite3.connect(
            P.as_uri() + '?mode=ro',
            uri=True
        )

        conn.row_factory = sqlite3.Row

        conn.execute('PRAGMA query_only=ON')
        conn.execute('BEGIN')

        check(
            'Integrity',
            ['ok'],
            [
                r[0]
                for r in conn.execute('PRAGMA integrity_check')
            ]
        )

        check(
            'Foreign keys',
            0,
            len(list(conn.execute('PRAGMA foreign_key_check')))
        )

        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        ]

        check('Tables', 85, len(tables))

        check(
            'Source rows',
            2270350,
            sum(
                conn.execute(
                    'SELECT COUNT(*) FROM ' + q(t)
                ).fetchone()[0]
                for t in tables
            )
        )

        views = dict(
            conn.execute(
                "SELECT name,sql FROM sqlite_master "
                "WHERE type='view'"
            )
        )

        check('Enterprise views', 148, len(views))

        definitions = re.split(
            r'(?=CREATE VIEW ")',
            (
                C/'973_payroll_remediated_sql_definitions.sql'
            ).read_text(encoding='utf-8-sig')
        )

        norm = lambda x: ' '.join(
            x.strip().rstrip(';').split()
        )

        defs = {
            re.match(r'CREATE VIEW "([^"]+)"', x)[1]: x
            for x in definitions
            if x.strip()
        }

        check('Payroll SQL registry', 26, len(defs))

        check(
            'Payroll view set',
            True,
            set(defs) == {
                v for v in views
                if v.startswith('vw_payroll_')
            }
        )

        for name, sql in defs.items():

            check(
                'SQL definition ' + name,
                True,
                norm(sql) == norm(views[name])
            )

        grains = {
            r['View']: r['Grain'].split('|')
            for r in read(
                D/'944_payroll_development_grains.csv'
            )
        }

        for h in read(
            A/'986_payroll_promotion_payroll_regression.csv'
        ):

            name = h['View']

            phase('Profile ' + name)

            cur = conn.execute(
                'SELECT * FROM ' + q(name)
            )

            cols = [x[0] for x in cur.description]

            seen = set()

            n = 0
            nulls = 0
            bad = 0

            amounts = defaultdict(int)

            for row in cur:

                n += 1

                key = tuple(
                    row[k] for k in grains[name]
                )

                bad += (
                    None in key or key in seen
                )

                seen.add(key)

                for col, v in zip(cols, row):

                    nulls += v is None

                    if (
                        isinstance(v, float)
                        and not math.isfinite(v)
                    ):
                        raise ValueError(
                            'Nonfinite view value'
                        )

                    if (
                        col.endswith(('_S100', '_S1000'))
                        and v is not None
                        and col not in (
                            'UnroundedHoursRate_S100',
                            'DiagnosticDifference_S100'
                        )
                    ):

                        if type(v) != int:

                            raise ValueError(
                                'Noninteger scaled value in '
                                + name + '.' + col
                            )

                        amounts[col] += abs(v)

            check(
                name + ' inventory',
                (
                    int(h['Rows']),
                    int(h['Columns']),
                    int(h['Production_NULLs']),
                    0
                ),
                (n, len(cols), nulls, bad)
            )

            check(
                name + ' scaled absolute bounds',
                True,
                all(
                    v <= LIMIT
                    for v in amounts.values()
                )
            )

            inventory.append({
                'View': name,
                'Rows': n,
                'Columns': len(cols),
                'Cells': n * len(cols),
                'NULLs': nulls
            })

        check(
            'Total inventory',
            (26, 278, 471887, 5237139, 467537),
            (
                len(inventory),
                sum(r['Columns'] for r in inventory),
                sum(r['Rows'] for r in inventory),
                sum(r['Cells'] for r in inventory),
                sum(r['NULLs'] for r in inventory)
            )
        )

        # =====================================================
        # PHASE 4: EXACT SOURCE NUMERICAL CONVERSION
        # =====================================================

        phase('4. Exact source conversion and view reconciliation')

        fields = read(
            D/'942_payroll_development_precision.csv'
        )

        check('Registered fields', 19, len(fields))

        source = {}
        bound = 0

        for t, (view, key, aliases) in MAP.items():

            fs = [
                r for r in fields
                if r['Table'] == t
            ]

            raw = list(
                conn.execute(
                    'SELECT '
                    + ','.join(
                        q(x)
                        for x in (
                            [key]
                            + [r['Column'] for r in fs]
                        )
                    )
                    + ' FROM ' + q(t)
                )
            )

            target = {
                r[key]: r
                for r in rows(view)
            }

            source[t] = {}

            check(
                t + ' grain',
                True,
                (
                    len(raw)
                    == len(target)
                    == len({r[0] for r in raw})
                    and {r[0] for r in raw}
                    == target.keys()
                )
            )

            for f in fs:

                col = f['Column']
                scale = int(f['Scale'])

                alias = aliases.get(
                    col,
                    col + '_S' + str(scale)
                )

                vals = [
                    scaled(r[col], scale)
                    for r in raw
                ]

                diffs = sum(
                    type(target[r[key]][alias]) != type(v)
                    or target[r[key]][alias] != v
                    for r, v in zip(raw, vals)
                )

                absolute = sum(
                    abs(v)
                    for v in vals
                    if v is not None
                )

                nulls = vals.count(None)

                check(
                    t + '.' + col,
                    (
                        int(f['Positions']),
                        int(f['Nulls']),
                        int(f['Absolute_Integer_Sum']),
                        0
                    ),
                    (
                        len(vals),
                        nulls,
                        absolute,
                        diffs
                    )
                )

                bound += absolute if scale == 100 else 0

                profiles.append({
                    'Table': t,
                    'Column': col,
                    'Scale': scale,
                    'Positions': len(vals),
                    'NULLs': nulls,
                    'AbsoluteSum': absolute,
                    'Differences': diffs
                })

                for r, v in zip(raw, vals):

                    source[t].setdefault(
                        r[key], {}
                    )[alias] = v

        check(
            'Conservative monetary expression bound',
            True,
            bound * 16 <= LIMIT
        )

        # =====================================================
        # PHASE 5: ACCOUNTING AND AGGREGATION RECONCILIATION
        # =====================================================

        phase('5. Independent accounting and grouped totals')

        regs = rows('register')
        lines = rows('register_line')

        byreg = defaultdict(list)

        for l in lines:

            byreg[l['PayrollRegisterID']].append(l)

        gross = {}
        employer = {}
        line_expected = {}

        zero = 0

        liability = defaultdict(list)

        for r in regs:

            k = r['PayrollRegisterID']

            g, w, n, t, b = [
                r[x] for x in M
            ]

            ls = byreg[k]

            def category(types):

                return strict(
                    l['RecordedAmount_S100']
                    for l in ls
                    if l['LineType'] in types
                )

            earnings = category({
                'Regular Earnings',
                'Overtime Earnings',
                'Salary Earnings'
            })

            eb = category({
                'Benefits Deduction'
            })

            et = category({
                'Employee Tax Withholding'
            })

            lb = category({
                'Employer Benefits'
            })

            lt = category({
                'Employer Payroll Tax'
            })

            supported = (
                earnings is None

                and not any(
                    l['LineType'] in {
                        'Regular Earnings',
                        'Overtime Earnings',
                        'Salary Earnings'
                    }
                    for l in ls
                )

                and all(
                    l['RecordedAmount_S100'] is not None
                    and l['LineType'] in {
                        'Benefits Deduction',
                        'Employee Tax Withholding',
                        'Employer Benefits',
                        'Employer Payroll Tax'
                    }
                    for l in ls
                )

                and g == 0

                and None not in (eb, et, lb, lt)

                and (
                    lb, lt, eb + et, g - w
                ) == (
                    b, t, w, n
                )
            )

            zero += supported

            a = 0 if supported else earnings

            if None in (a, eb, et, lb, lt):

                raise ValueError(
                    'Missing accounting component'
                )

            if (
                g - w - n,
                a - g,
                eb + et - w,
                lb - b,
                lt - t,
                a - eb - et - n,
                a + lt + lb - g - t - b
            ) != (0,) * 7:

                raise ValueError(
                    'Accounting identity failed'
                )

            gross[(k,)] = {
                'CalculatedNetPay_S100': g - w,
                'Difference_S100': g - w - n
            }

            employer[(k,)] = {
                E: g + t + b
            }

            line_expected[(k,)] = {
                'ObservedEarnings_S100': earnings,
                'AnalyticalEarnings_S100': a,
                'SupportedZeroEarningsFlag': int(supported),
                'EmployeeBenefits_S100': eb,
                'EmployeeTax_S100': et,
                'LineEmployerBenefits_S100': lb,
                'LineEmployerTax_S100': lt,
                'LineDeductions_S100': eb + et,

                **{
                    x: 0
                    for x in (
                        'GrossDifference_S100',
                        'DeductionDifference_S100',
                        'EmployerBenefitsDifference_S100',
                        'EmployerTaxDifference_S100',
                        'LineNetDifference_S100',
                        'EmployerCostDifference_S100'
                    )
                }
            }

            for typ, val in [
                ('Employee Tax Withholding', et),
                ('Employer Payroll Tax', lt),
                ('Benefits and Other Deductions', eb + lb)
            ]:

                liability[
                    (r['PayrollPeriodID'], typ)
                ].append(val)

        check('Supported zero earnings', 64, zero)

        compare(
            'gross_net',
            rows('gross_net_reconciliation'),
            gross,
            ['PayrollRegisterID'],
            list(next(iter(gross.values())))
        )

        compare(
            'employer_cost',
            rows('employer_cost'),
            employer,
            ['PayrollRegisterID'],
            [E]
        )

        compare(
            'line_reconciliation',
            rows('line_reconciliation'),
            line_expected,
            ['PayrollRegisterID'],
            list(next(iter(line_expected.values())))
        )

        # -----------------------------------------------------
        # INDEPENDENT GROUPED PAYROLL SUMMARIES
        # -----------------------------------------------------

        def group_summary(groups):

            return {
                k: {
                    'RegisterCount': len(rs),

                    'RecordedEmployeeCount': len({
                        r['EmployeeID']
                        for r in rs
                        if r['EmployeeID'] is not None
                    }),

                    **{
                        f: strict(r[f] for r in rs)
                        for f in M
                    },

                    E: strict(
                        r[M[0]] + r[M[3]] + r[M[4]]
                        for r in rs
                    )
                }

                for k, rs in groups.items()
            }

        period = defaultdict(list)
        cost = defaultdict(list)
        month = defaultdict(list)

        for r in regs:

            period[
                (r['PayrollPeriodID'],)
            ].append(r)

            cost[
                (
                    r['PayrollPeriodID'],
                    r['HistoricalCostCenterID']
                )
            ].append(r)

            for basis, col in [
                ('PERIOD_START', 'StartMonth'),
                ('PERIOD_END', 'EndMonth'),
                ('SCHEDULED_PAY_DATE', 'ScheduledPayMonth')
            ]:

                month[
                    (basis, r[col])
                ].append(r)

        for p in rows('period'):

            period.setdefault(
                (p['PayrollPeriodID'],),
                []
            )

        for name, groups, keys in [
            (
                'period_summary',
                period,
                ['PayrollPeriodID']
            ),
            (
                'cost_center_summary',
                cost,
                [
                    'PayrollPeriodID',
                    'HistoricalCostCenterID'
                ]
            ),
            (
                'monthly_summary',
                month,
                [
                    'ReportingBasis',
                    'ReportingMonth'
                ]
            )
        ]:

            compare(
                name,
                rows(name),
                group_summary(groups),
                keys,
                [
                    'RegisterCount',
                    'RecordedEmployeeCount'
                ] + M + [E]
            )

        # -----------------------------------------------------
        # PAYROLL LINE TYPE AGGREGATION
        # -----------------------------------------------------

        ltgroups = defaultdict(list)

        for l in lines:

            ltgroups[
                (
                    l['PayrollPeriodID'],
                    l['LineType']
                )
            ].append(l)

        le = {
            k: {
                'LineCount': len(rs),

                'RegisterCount': len({
                    r['PayrollRegisterID']
                    for r in rs
                }),

                'ValidAmountCount': sum(
                    r['RecordedAmount_S100'] is not None
                    for r in rs
                ),

                'RecordedAmount_S100': strict(
                    r['RecordedAmount_S100']
                    for r in rs
                )
            }

            for k, rs in ltgroups.items()
        }

        compare(
            'line_type_summary',
            rows('line_type_summary'),
            le,
            ['PayrollPeriodID', 'LineType'],
            list(next(iter(le.values())))
        )

        # -----------------------------------------------------
        # LIABILITY AND REMITTANCE RECONCILIATION
        # -----------------------------------------------------

        rem = defaultdict(list)

        for r in rows('liability_remittance'):

            rem[
                (
                    r['PayrollPeriodID'],
                    r['LiabilityType']
                )
            ].append(
                r['RecordedRemittance_S100']
            )

        rexp = {
            k: {
                'RemittanceRecordCount': len(v),
                'RecordedRemittance_S100': strict(v)
            }
            for k, v in rem.items()
        }

        compare(
            'liability_summary',
            rows('liability_summary'),
            rexp,
            ['PayrollPeriodID', 'LiabilityType'],
            [
                'RemittanceRecordCount',
                'RecordedRemittance_S100'
            ]
        )

        check(
            'Liability key coverage',
            True,
            rem.keys() == liability.keys()
        )

        lexp = {
            k: {
                'ExpectedAmount_S100': strict(v),

                'RecordedRemittance_S100':
                    strict(rem[k]),

                'RemittanceRecordCount':
                    len(rem[k]),

                'Difference_S100':
                    strict(v) - strict(rem[k])
            }

            for k, v in liability.items()
        }

        check(
            'Liability differences',
            0,
            sum(
                r['Difference_S100'] != 0
                for r in lexp.values()
            )
        )

        compare(
            'liability_reconciliation',
            rows('liability_reconciliation'),
            lexp,
            ['PayrollPeriodID', 'LiabilityType'],
            list(next(iter(lexp.values())))
        )

        # =====================================================
        # PHASE 6: COMMISSION AND PAYMENT DIAGNOSTICS
        # =====================================================

        phase('6. Commission and payment diagnostics')

        cp = defaultdict(list)

        for l in rows('commission_payment_line'):

            typ = l['SourceDocumentType']

            table = {
                'SalesCommissionAccrual':
                    'SalesCommissionAccrual',

                'SalesCommissionAdjustment':
                    'SalesCommissionAdjustment'
            }[typ]

            field = (
                'CommissionAmount_S100'
                if typ == 'SalesCommissionAccrual'
                else 'CommissionAdjustmentAmount_S100'
            )

            val = (
                source[table][l['SourceDocumentID']][field]
                * (
                    1
                    if typ == 'SalesCommissionAccrual'
                    else -1
                )
            )

            if (
                val != l['ExpectedSourceAmount_S100']

                or val != l['RecordedAmount_S100']

                or any(
                    l[f] != 1
                    for f in (
                        'TypedSourceMatchFlag',
                        'SourceLineAgreementFlag',
                        'SourceEmployeeAgreementFlag',
                        'PaymentEmployeeAgreementFlag'
                    )
                )
            ):

                raise ValueError(
                    'Commission typed source mismatch'
                )

            cp[
                l['SalesCommissionPaymentID']
            ].append(val)

        ce = {}

        for r in rows('commission_payment'):

            k = r['SalesCommissionPaymentID']

            total = strict(cp[k])

            net = r['NetPaymentAmount_S100']

            hd = (
                r['GrossAccrualAmount_S100']
                - r['AdjustmentAmount_S100']
                - net
            )

            ld = total - net

            if hd or ld:

                raise ValueError(
                    'Commission reconciliation difference'
                )

            ce[(k,)] = {
                'PaymentLineCount': len(cp[k]),
                'PaymentLineAmount_S100': total,
                'SourceExceptionCount': 0,
                'HeaderDifference_S100': hd,
                'LineDifference_S100': ld
            }

        compare(
            'commission_reconciliation',
            rows('commission_reconciliation'),
            ce,
            ['SalesCommissionPaymentID'],
            list(next(iter(ce.values())))
        )

        for name in (
            'payment',
            'payment_reconciliation'
        ):

            check(
                name + ' actual amount unavailable',
                0,
                sum(
                    r['ActualPaymentAmount_S100'] is not None
                    for r in rows(name)
                )
            )

        # =====================================================
        # PHASE 7: FINAL DATABASE PRESERVATION
        # =====================================================

        phase('7. Final preservation checks')

    except Exception as exc:

        error = f'{type(exc).__name__}: {exc}'

        print(error, flush=True)

    finally:

        if conn is not None:

            conn.close()

        try:

            for path, h in before.items():

                actual = sha(path)

                preservation.append({
                    'Database': str(path),
                    'Before': h,
                    'After': actual,
                    'Unchanged': actual == h
                })

                check(
                    'Preservation ' + path.name,
                    h,
                    actual
                )

                sidecars(path)

            for path, h in evidence.items():

                check(
                    'Evidence preserved ' + path.name,
                    h,
                    sha(path)
                )

        except Exception as exc:

            error = (
                (error + '; ' if error else '')
                + str(exc)
            )

        if fd is not None:

            os.close(fd)

            LOCK.unlink()

    # =========================================================
    # FINAL ACCEPTANCE DECISION
    # =========================================================

    passed = (
        error is None
        and len(before) == 10
        and len(profiles) == 19
        and len(inventory) == 26
        and len(comparisons) == 10
        and all(
            r['Status'] == 'PASS'
            for r in controls
        )
    )

    # =========================================================
    # GENERATE VALIDATION REPORTS
    # =========================================================

    reports = {
        '995_payroll_numerical_controls.json':
            controls,

        '996_payroll_numeric_fields.json':
            profiles,

        '997_payroll_aggregation_reconciliation.json':
            comparisons,

        '998_payroll_numerical_inventory.json':
            inventory,

        '999_payroll_numerical_preservation.json':
            preservation
    }

    for name, data in reports.items():

        (OUT/name).write_text(
            json.dumps(data, indent=2),
            encoding='utf-8'
        )

    # =========================================================
    # FINAL CERTIFICATION SUMMARY
    # =========================================================

    summary = {

        'Run_ID': RUN,

        'Script': '46',

        'Version': '1.0',

        'Controls_Assessed':
            len(controls),

        'Controls_Passed':
            sum(
                r['Status'] == 'PASS'
                for r in controls
            ),

        'Controls_Failed':
            sum(
                r['Status'] != 'PASS'
                for r in controls
            ),

        'Registered_Fields_Validated':
            len(profiles),

        'Views_Profiled':
            len(inventory),

        'Independent_Reconciliation_Views':
            len(comparisons),

        'Independent_Reconciliation_Cells':
            sum(
                r['Cells']
                for r in comparisons
            ),

        'All_Databases_Unchanged':
            (
                len(preservation) == 10
                and all(
                    r['Unchanged']
                    for r in preservation
                )
            ),

        'Registered_Monetary_Precision_Certified':
            passed,

        'Registered_Aggregation_Certified':
            passed,

        'Currency_Confirmed':
            False,

        'Monetary_Unit_Confirmed':
            False,

        'Actual_Payment_Amount_Certified':
            False,

        'Payroll_To_Finance_Reconciled':
            False,

        'Payroll_Rounding_Policy_Approved':
            False,

        'Overtime_Policy_Approved':
            False,

        'Commission_Payroll_Overlap_Resolved':
            False,

        'Historical_Commission_Algorithm_Confirmed':
            False,

        'Historical_Payroll_Completeness_Confirmed':
            False,

        'Monthly_Accounting_Basis_Approved':
            False,

        'Statutory_Payroll_Compliance_Certified':
            False,

        'Operating_System_Permissions_Verified':
            False,

        'Business_KPIs_Certified':
            0,

        'Business_Approval_Completed':
            False,

        'Public_Release_Approved':
            False,

        'Ready_For_Script_47':
            passed,

        'Execution_Error':
            error,

        'Execution_Time_Seconds':
            round(time.monotonic() - start, 2),

        'Archive':
            str(OUT),

        'Report_SHA256': {
            name: sha(OUT/name)
            for name in reports
        }
    }

    path = (
        OUT/
        '1000_payroll_numerical_certification_summary.json'
    )

    path.write_text(
        json.dumps(summary, indent=2),
        encoding='utf-8'
    )

    print(json.dumps(summary, indent=2))

    print('Summary SHA256:', sha(path))

    return 0 if passed else 1


if __name__ == '__main__':

    raise SystemExit(main())
