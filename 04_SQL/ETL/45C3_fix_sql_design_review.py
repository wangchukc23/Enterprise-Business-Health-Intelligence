
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===============================================================
Script: 45C3_fix_sql_design_review.py
Version: 1.0

Purpose:
    Correct SQL definition comparison in Script 45C3.

Correction:
    Token-based SQL normalization for definition comparison.

Protection:
    Original script preserved.
    SQL remediation logic preserved.
    Numerical tolerances preserved.
    Historical evidence preserved.
    No database modifications.
===============================================================
"""

from pathlib import Path
import ast
import hashlib
import re

# =============================================================
# 1. CONFIGURATION
# =============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL = ROOT / "04_SQL" / "ETL"

ORIGINAL = (
    ETL
    / "45C3_payroll_sql_design_review_and_remediation.py"
)

CORRECTED = (
    ETL
    / "45C3_payroll_sql_design_review_and_remediation_v1_1.py"
)

TESTS = []

# =============================================================
# 2. UTILITIES
# =============================================================

def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()

def check(name, condition):
    passed = bool(condition)

    TESTS.append({
        "Test": name,
        "Passed": passed,
    })

    print(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if not passed:
        raise RuntimeError(
            f"Correction validation failed: {name}"
        )

def replace_once(text, old, new):
    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"Expected one replacement; found {count}: "
            f"{old[:100]}"
        )

    return text.replace(old, new, 1)

def function_registry(tree):
    return {
        node.name: ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

def assignment_registry(tree):
    return {
        target.id: ast.dump(
            node.value,
            include_attributes=False,
        )
        for node in tree.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    }

# =============================================================
# 3. CORRECTED SQL NORMALIZATION
# =============================================================

NEW_FUNCTION = r'''
def normalized_sql(sql):
    """
    Produce a SQL token signature for definition comparison.

    Ignore insignificant whitespace and comments while
    preserving identifiers, literals, operators and values.

    This is lexical normalization, not a general SQL
    semantic-equivalence proof.
    """

    pattern = re.compile(
        r"(?P<SPACE>\s+)"
        r"|(?P<LINE_COMMENT>--[^\r\n]*)"
        r"|(?P<BLOCK_COMMENT>/\*[\s\S]*?\*/)"
        r"|(?P<STRING>'(?:''|[^'])*')"
        r'|(?P<QUOTED_IDENTIFIER>"(?:""|[^"])*")'
        r"|(?P<BACKTICK>`(?:``|[^`])*`)"
        r"|(?P<BRACKET>\[[^\]]*\])"
        r"|(?P<NUMBER>"
        r"0[xX][0-9A-Fa-f]+"
        r"|(?:\d+(?:\.\d*)?|\.\d+)"
        r"(?:[eE][+-]?\d+)?"
        r")"
        r"|(?P<WORD>[A-Za-z_\u0080-\uffff]"
        r"[A-Za-z0-9_$\u0080-\uffff]*)"
        r"|(?P<OPERATOR>->>|->|<=|>=|<>|!=|==|\|\||<<|>>)"
        r"|(?P<PUNCTUATION>[(),.;+\-*/%<>=~&|?:@#$])"
    )

    tokens = []
    position = 0

    while position < len(sql):
        if sql.startswith("/*", position):
            if sql.find("*/", position + 2) == -1:
                raise ValueError(
                    "Unterminated SQL block comment"
                )

        match = pattern.match(sql, position)

        if match is None:
            raise ValueError(
                "Unrecognized SQL token at position "
                + str(position)
            )

        kind = match.lastgroup
        value = match.group()

        if kind not in {
            "SPACE",
            "LINE_COMMENT",
            "BLOCK_COMMENT",
        }:
            tokens.append((kind, value))

        position = match.end()

    if tokens and tokens[-1] == (
        "PUNCTUATION", ";"
    ):
        tokens.pop()

    return tuple(tokens)
'''.strip()

# =============================================================
# 4. ORIGINAL SCRIPT AUTHENTICATION
# =============================================================

print("=" * 76)
print("PAYROLL SQL DESIGN REVIEW CORRECTION")
print("=" * 76)

check(
    "Original script exists",
    ORIGINAL.is_file(),
)

check(
    "Corrected script does not already exist",
    not CORRECTED.exists(),
)

original_hash = sha256(ORIGINAL)

original_text = ORIGINAL.read_text(
    encoding="utf-8-sig"
)

original_tree = ast.parse(original_text)

original_functions = function_registry(
    original_tree
)

original_assignments = assignment_registry(
    original_tree
)

# =============================================================
# 5. REPLACE ONLY NORMALIZATION FUNCTION
# =============================================================

targets = [
    node
    for node in original_tree.body
    if isinstance(node, ast.FunctionDef)
    and node.name == "normalized_sql"
]

check(
    "Exactly one normalization function identified",
    len(targets) == 1,
)

target = targets[0]

old_function = ast.get_source_segment(
    original_text,
    target,
)

check(
    "Original normalization function confirmed",
    old_function is not None
    and 'return sql.strip().rstrip(";").strip()'
    in old_function,
)

corrected_text = replace_once(
    original_text,
    old_function,
    NEW_FUNCTION,
)

print("Correction 1: SQL token normalization — PASS")

# =============================================================
# 6. PRESERVE EXECUTABLE SQL DEFINITIONS
# =============================================================

# normalized_sql() previously returned executable SQL text.
# The corrected function returns a token signature instead.
#
# Therefore, retain original SQL text in load_definitions()
# and use token normalization only for comparisons.

old_definition_storage = (
    "definitions[match.group(1)] = normalized_sql(\n"
    "            text[match.start():end]\n"
    "        )"
)

new_definition_storage = (
    "definitions[match.group(1)] = (\n"
    "            text[match.start():end]\n"
    "            .strip().rstrip(\";\").strip()\n"
    "        )"
)

corrected_text = replace_once(
    corrected_text,
    old_definition_storage,
    new_definition_storage,
)

print("Correction 2: Executable SQL preservation — PASS")

# =============================================================
# 7. VERSION IDENTIFICATION
# =============================================================

check(
    "Expected version labels identified",
    corrected_text.count("Version: 1.0") == 2,
)

corrected_text = corrected_text.replace(
    "Version: 1.0",
    "Version: 1.1",
)

corrected_text = replace_once(
    corrected_text,
    '"Script_Version": "1.0"',
    '"Script_Version": "1.1"',
)

print("Correction 3: Version identification — PASS")

# =============================================================
# 8. NORMALIZATION REGRESSION TESTS
# =============================================================

namespace = {
    "re": re,
}

exec(
    compile(
        NEW_FUNCTION,
        "<sql_normalization_test>",
        "exec",
    ),
    namespace,
)

normalize = namespace["normalized_sql"]

# Test 1: Actual reported formatting difference.

check(
    "Reported AS newline SELECT difference",
    normalize(
        'CREATE VIEW "vw_payroll_period" AS\n'
        'SELECT PayrollPeriodID FROM PayrollPeriod'
    )
    ==
    normalize(
        'CREATE VIEW "vw_payroll_period" AS SELECT '
        'PayrollPeriodID FROM PayrollPeriod'
    ),
)

# Test 2: Tabs and line breaks.

check(
    "Tabs and line breaks normalized",
    normalize("SELECT\tA,\nB FROM T")
    ==
    normalize("SELECT A, B FROM T"),
)

# Test 3: Spaces around punctuation.

check(
    "Punctuation spacing normalized",
    normalize("SELECT SUM ( A ) FROM T")
    ==
    normalize("SELECT SUM(A) FROM T"),
)

# Test 4: Trailing semicolon.

check(
    "Trailing semicolon normalized",
    normalize("SELECT A FROM T;")
    ==
    normalize("SELECT A FROM T"),
)

# Test 5: SQL comments.

check(
    "Insignificant SQL comments normalized",
    normalize(
        "SELECT /* diagnostic */ A FROM T -- comment"
    )
    ==
    normalize("SELECT A FROM T"),
)

# Test 6: Literal whitespace remains significant.

check(
    "String literal whitespace preserved",
    normalize("SELECT 'Regular  Earnings'")
    !=
    normalize("SELECT 'Regular Earnings'"),
)

# Test 7: Literal case remains significant.

check(
    "String literal case preserved",
    normalize("SELECT 'Closed'")
    !=
    normalize("SELECT 'closed'"),
)

# Test 8: Numerical changes remain detectable.

check(
    "Numerical changes detected",
    normalize("SELECT Amount * 100 FROM T")
    !=
    normalize("SELECT Amount * 1000 FROM T"),
)

# Test 9: Operator changes remain detectable.

check(
    "Arithmetic operator changes detected",
    normalize("SELECT GrossPay - Tax FROM T")
    !=
    normalize("SELECT GrossPay + Tax FROM T"),
)

# Test 10: Comparison operator changes.

check(
    "Comparison operator changes detected",
    normalize("SELECT A FROM T WHERE A >= 0")
    !=
    normalize("SELECT A FROM T WHERE A > 0"),
)

# Test 11: Source table changes.

check(
    "Source table changes detected",
    normalize("SELECT A FROM PayrollPeriod")
    !=
    normalize("SELECT A FROM PayrollRegister"),
)

# Test 12: NULL handling changes.

check(
    "NULL handling changes detected",
    normalize("SELECT SUM(A) FROM T")
    !=
    normalize("SELECT COALESCE(SUM(A),0) FROM T"),
)

# Test 13: Quoted identifiers.

check(
    "Quoted identifier whitespace preserved",
    normalize('SELECT "Cost Center" FROM T')
    !=
    normalize('SELECT "Cost  Center" FROM T'),
)

# Test 14: Comment-like text inside literals.

check(
    "Comment markers inside literals preserved",
    normalize("SELECT 'A--B'")
    !=
    normalize("SELECT 'A'"),
)

# Test 15: Escaped string literals.

check(
    "Escaped string literals preserved",
    normalize("SELECT 'Employee''s Pay'")
    ==
    normalize("SELECT  'Employee''s Pay'"),
)

# Test 16: Token boundaries.

check(
    "Distinct token boundaries preserved",
    normalize("SELECT AB FROM T")
    !=
    normalize("SELECT A B FROM T"),
)

# Test 17: Multi-character operators.

check(
    "Multi-character operators preserved",
    normalize("SELECT A <> B")
    !=
    normalize("SELECT A < > B"),
)

# Test 18: Percentage precision.

check(
    "Decimal precision changes detected",
    normalize("SELECT 0.001")
    !=
    normalize("SELECT 0.01"),
)

# Test 19: Unterminated SQL rejected.

try:
    normalize("SELECT 'Unterminated")
except ValueError:
    invalid_rejected = True
else:
    invalid_rejected = False

check(
    "Unterminated string rejected",
    invalid_rejected,
)

# Test 20: Unterminated comments rejected.

try:
    normalize("SELECT A /* Unterminated")
except ValueError:
    comment_rejected = True
else:
    comment_rejected = False

check(
    "Unterminated block comment rejected",
    comment_rejected,
)

# =============================================================
# 9. STRUCTURAL SCRIPT PRESERVATION
# =============================================================

corrected_tree = ast.parse(
    corrected_text
)

corrected_functions = function_registry(
    corrected_tree
)

corrected_assignments = assignment_registry(
    corrected_tree
)

check(
    "Function registry unchanged",
    set(original_functions)
    ==
    set(corrected_functions),
)

changed_functions = {
    name
    for name in original_functions
    if original_functions[name]
    != corrected_functions[name]
}

check(
    "Only authorized functions modified",
    changed_functions == {
        "normalized_sql",
        "load_definitions",
        "main",
    },
)

# Verify load_definitions() has no other changes.

expected_load_text = replace_once(
    original_text,
    old_definition_storage,
    new_definition_storage,
)

expected_load_functions = function_registry(
    ast.parse(expected_load_text)
)

check(
    "SQL loading changes limited to text preservation",
    corrected_functions["load_definitions"]
    ==
    expected_load_functions["load_definitions"],
)

# Verify main() changes only version identification.

expected_main_text = original_text.replace(
    "Version: 1.0",
    "Version: 1.1",
).replace(
    '"Script_Version": "1.0"',
    '"Script_Version": "1.1"',
)

expected_main_functions = function_registry(
    ast.parse(expected_main_text)
)

check(
    "Main execution changes limited to version labels",
    corrected_functions["main"]
    ==
    expected_main_functions["main"],
)

# Verify all other functions.

protected_functions = (
    set(original_functions)
    - changed_functions
)

check(
    "All protected functions unchanged",
    all(
        original_functions[name]
        == corrected_functions[name]
        for name in protected_functions
    ),
)

check(
    "All top-level configuration assignments unchanged",
    original_assignments
    ==
    corrected_assignments,
)

# =============================================================
# 10. PROTECTED FUNCTION VERIFICATION
# =============================================================

critical_functions = [
    "verify_history",
    "protect_databases",
    "remediate_definitions",
    "replace_monetary_sums",
    "strict_sum",
    "run_synthetic_tests",
    "investigate_overlap",
    "create_candidate",
    "values_equal",
    "compare_payroll_views",
    "verify_source_tables",
    "verify_non_payroll_views",
    "register_governance",
    "verify_preservation",
]

for name in critical_functions:
    check(
        f"Protected function: {name}",
        original_functions[name]
        ==
        corrected_functions[name],
    )

# =============================================================
# 11. FINAL SYNTAX VALIDATION
# =============================================================

compile(
    corrected_text,
    str(CORRECTED),
    "exec",
)

check(
    "Corrected script syntax valid",
    True,
)

check(
    "Original script unchanged before publication",
    sha256(ORIGINAL) == original_hash,
)

# =============================================================
# 12. PUBLISH CORRECTED SCRIPT
# =============================================================

with CORRECTED.open(
    "x",
    encoding="utf-8",
    newline="\n",
) as handle:
    handle.write(corrected_text)

check(
    "Corrected script published",
    CORRECTED.is_file(),
)

check(
    "Original script unchanged after publication",
    sha256(ORIGINAL) == original_hash,
)

corrected_hash = sha256(CORRECTED)

# =============================================================
# 13. FINAL SUMMARY
# =============================================================

passed = sum(
    row["Passed"]
    for row in TESTS
)

failed = len(TESTS) - passed

print("\n" + "=" * 76)
print("CORRECTION COMPLETION")
print("=" * 76)

print(f"Original script: {ORIGINAL}")
print(f"Corrected script: {CORRECTED}")
print(f"Original SHA256: {original_hash}")
print(f"Corrected SHA256: {corrected_hash}")

print(f"Validation controls assessed: {len(TESTS)}")
print(f"Validation controls passed: {passed}")
print(f"Validation controls failed: {failed}")

print(
    f"Protected functions unchanged: "
    f"{len(protected_functions)}"
)

print(
    f"Protected configuration assignments: "
    f"{len(original_assignments)}"
)

print("Original script unchanged: True")
print("SQL remediation logic unchanged: True")
print("Synthetic acceptance criteria unchanged: True")
print("Snapshot regression requirements unchanged: True")
print("Numerical tolerances unchanged: True")
print("Historical evidence modifications: 0")
print("Database modifications: 0")
print("Corrected script syntax valid: True")

print("=" * 76)
print("CORRECTION COMPLETED SUCCESSFULLY.")
print("READY TO EXECUTE SCRIPT 45C3 VERSION 1.1.")
print("PRODUCTION PROMOTION NOT AUTHORIZED.")
print("=" * 76)