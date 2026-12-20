
"""
Enterprise Business Health Intelligence
Script 42 Correction Utility

Purpose:
    Generate corrected Script 42 Version 1.1
    while preserving the original certification logic.

Database modifications: None
Source data modifications: None
"""

from pathlib import Path
import ast
import hashlib
import re


ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL_DIR = ROOT / "04_SQL" / "ETL"

SOURCE = ETL_DIR / (
    "42_hr_numerical_aggregation_certification.py"
)

TARGET = ETL_DIR / (
    "42_hr_numerical_aggregation_certification_v1_1.py"
)


PROMOTION_REPORT_HASHES = {
    "827_hr_promotion_evidence.csv":
        "CE2281C525D4CABD1C6D7DF206D06CBB71BBD4C6AB5C35A771B773A25E542C13",

    "828_hr_promotion_schema_continuity.csv":
        "3BCB73CED1A2A1CDA7F38DD41605917BE6F11EB7C2C8AEB744EAA093118940BA",

    "829_hr_promotion_content_continuity.csv":
        "4F9E3AEB9B55F44C70133EF37AF9E1A48CF61AB7FD776FDFB4D3E45A1A809FB8",

    "830_hr_promoted_view_inventory.csv":
        "0A5A27ADC14AE3F530A8626D4FF2EAEFD5B9B499B19989457B2469BDBF3ACA2D",

    "831_hr_promotion_database_preservation.csv":
        "1FC18790451E58CF56397A9FFC8404B4EA89B97FE0F2BBAC2540380F748D4B94",

    "832_hr_promotion_integrity.csv":
        "2EE969674F65B10AE3460B937A60EA1AEAA50D9410EAF5E70B9AFE54CBCE48CB",

    "833_hr_promotion_events.csv":
        "215E07CB30671B2E31B37CE65B59F648BDA2FA322FC4CF08C7A529D7E3A12E4A",

    "834_hr_promotion_controls.csv":
        "23202E94EBBC3BBA565DDE5E08DF079E7258F23694F6ECA77CFF6A391D1D4170"
}


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def replace_once(text, pattern, replacement):

    result, count = re.subn(
        pattern,
        lambda match: replacement,
        text,
        flags=re.MULTILINE | re.DOTALL
    )

    if count != 1:

        raise RuntimeError(
            f"Expected one replacement, found {count}: "
            f"{pattern}"
        )

    return result


def main():

    print("=" * 75)
    print("SCRIPT 42 CORRECTION UTILITY")
    print("=" * 75)

    if not SOURCE.is_file():

        raise FileNotFoundError(
            f"Original script not found: {SOURCE}"
        )

    if TARGET.exists():

        raise FileExistsError(
            f"Corrected script already exists: {TARGET}"
        )

    original_hash = sha256_file(SOURCE)

    source = SOURCE.read_text(
        encoding="utf-8-sig"
    )

    ast.parse(source)

    print("Original syntax validation: PASS")

    # --------------------------------------------------------
    # 1. Validate replacement fingerprints
    # --------------------------------------------------------

    for filename, fingerprint in (
        PROMOTION_REPORT_HASHES.items()
    ):

        if not re.fullmatch(
            r"[A-F0-9]{64}",
            fingerprint
        ):

            raise RuntimeError(
                f"Invalid fingerprint: {filename}"
            )

    print("Fingerprint format validation: PASS")

    # --------------------------------------------------------
    # 2. Update script version
    # --------------------------------------------------------

    corrected = replace_once(
        source,
        r'^VERSION\s*=\s*"1\.0"\s*$',
        'VERSION = "1.1"\n'
    )

    corrected = corrected.replace(
        "Version: 1.0",
        "Version: 1.1",
        1
    )

    print("Version updated: PASS")

    # --------------------------------------------------------
    # 3. Replace promotion fingerprint registry
    # --------------------------------------------------------

    registry_lines = [
        "PROMOTION_REPORT_HASHES = {"
    ]

    for filename, fingerprint in (
        PROMOTION_REPORT_HASHES.items()
    ):

        registry_lines.append(
            f'    "{filename}":'
        )

        registry_lines.append(
            f'        "{fingerprint}",'
        )

    registry_lines.append("}")

    registry = "\n".join(registry_lines)

    corrected = replace_once(
        corrected,
        r"^PROMOTION_REPORT_HASHES\s*=\s*\{.*?^\}",
        registry
    )

    print("Promotion fingerprint registry corrected: PASS")

    # --------------------------------------------------------
    # 4. Move initial database protection ahead of
    #    historical evidence verification
    # --------------------------------------------------------

    database_call = "    verify_databases_before()"
    promotion_call = "    verify_previous_promotion()"

    database_pattern = (
        r"(?m)^    verify_databases_before\(\)[ \t]*$"
    )

    promotion_pattern = (
        r"(?m)^    verify_previous_promotion\(\)[ \t]*$"
    )

    if len(re.findall(database_pattern, corrected)) != 1:

        raise RuntimeError(
            "Unexpected database verification call count."
        )

    if len(re.findall(promotion_pattern, corrected)) != 1:

        raise RuntimeError(
            "Unexpected promotion verification call count."
        )

    corrected = re.sub(
        database_pattern,
        "",
        corrected,
        count=1
    )

    corrected = re.sub(
        promotion_pattern,
        lambda match: (
            database_call
            + "\n\n"
            + promotion_call
        ),
        corrected,
        count=1
    )

    print("Database protection execution order corrected: PASS")

    # --------------------------------------------------------
    # 5. Validate corrected Python syntax
    # --------------------------------------------------------

    tree = ast.parse(corrected)

    compile(
        corrected,
        str(TARGET),
        "exec"
    )

    print("Corrected syntax validation: PASS")

    # --------------------------------------------------------
    # 6. Verify certification functions preserved
    # --------------------------------------------------------

    original_tree = ast.parse(source)

    original_functions = {
        node.name: ast.dump(node)
        for node in original_tree.body
        if isinstance(node, ast.FunctionDef)
    }

    corrected_functions = {
        node.name: ast.dump(node)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

    if original_functions != corrected_functions:

        raise RuntimeError(
            "Original certification functions were modified."
        )

    print("Original certification functions preserved: PASS")

    # --------------------------------------------------------
    # 7. Verify numerical tolerances preserved
    # --------------------------------------------------------

    def read_assignment(parsed_tree, name):

        for node in parsed_tree.body:

            if isinstance(node, ast.Assign):

                for target in node.targets:

                    if (
                        isinstance(target, ast.Name)
                        and target.id == name
                    ):

                        return ast.literal_eval(node.value)

        raise RuntimeError(
            f"Configuration not found: {name}"
        )

    for name in ("ABS_TOL", "REL_TOL"):

        before = read_assignment(
            original_tree,
            name
        )

        after = read_assignment(
            tree,
            name
        )

        if before != after:

            raise RuntimeError(
                f"Numerical tolerance changed: {name}"
            )

    print("Numerical tolerances preserved: PASS")

    # --------------------------------------------------------
    # 8. Verify corrected registry
    # --------------------------------------------------------

    actual_registry = read_assignment(
        tree,
        "PROMOTION_REPORT_HASHES"
    )

    if actual_registry != PROMOTION_REPORT_HASHES:

        raise RuntimeError(
            "Corrected fingerprint registry does not match."
        )

    print("Corrected registry verification: PASS")

    # --------------------------------------------------------
    # 9. Publish corrected standalone script
    # --------------------------------------------------------

    with TARGET.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as stream:

        stream.write(corrected)

    corrected_hash = sha256_file(TARGET)

    original_unchanged = (
        sha256_file(SOURCE) == original_hash
    )

    if not original_unchanged:

        raise RuntimeError(
            "Original script fingerprint changed."
        )

    print()
    print("=" * 75)
    print("SCRIPT 42 CORRECTION COMPLETED")
    print("=" * 75)

    print(f"Original script: {SOURCE}")
    print(f"Corrected script: {TARGET}")
    print(f"Original SHA256: {original_hash}")
    print(f"Corrected SHA256: {corrected_hash}")

    print(
        "Original lines:",
        len(source.splitlines())
    )

    print(
        "Corrected lines:",
        len(corrected.splitlines())
    )

    print(
        "Certification functions preserved:",
        len(original_functions)
    )

    print("Original script unchanged: True")
    print("Numerical tolerances unchanged: True")
    print("Syntax validation passed: True")
    print("Database modifications: 0")
    print("Source data modifications: 0")
    print("Ready to execute Script 42 Version 1.1: True")

    print("=" * 75)


if __name__ == "__main__":

    main()
