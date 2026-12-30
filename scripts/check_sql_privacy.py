"""Reject common credential and personal-data literals in repository SQL files."""

import re
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ACCOUNT_TABLE = r'(?:(?:"[^"]+"|\w+)\s*\.\s*)?"?(?:users|pending_registrations|user_profiles)"?'

CHECKS = {
    "literal email address": r"[A-Z0-9.!#$%&'*+/=?^_{`|}~-]+@[A-Z0-9-]+(?:\.[A-Z0-9-]+)+",
    "password hash": r"\$(?:argon2(?:id|i|d)|2[aby]|[156])\$[^\s'\"]+",
    "credential URL": r"\b[A-Z][A-Z0-9+.-]*://[^\s/:]+:[^\s/@]+@",
    "password literal": r"\b(?:IDENTIFIED\s+BY|PASSWORD(?:_HASH)?)\s*(?:=>|=)?\s*'[^']+'",
    "private key or API token": r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-[A-Z0-9_-]{16,}|gh[pousr]_[A-Z0-9]{20,})\b",
    "literal account seed": rf"\bINSERT\s+INTO\s+{ACCOUNT_TABLE}\s*(?:\([^;]+?\)\s*)?VALUES\b",
    "inline account dump": rf"\bCOPY\s+{ACCOUNT_TABLE}\s*(?:\([^;]+?\)\s*)?FROM\s+STDIN\b",
}


def main():
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ":(glob)**/*.sql"],
        cwd=PROJECT_ROOT,
    ).split(b"\0")
    failed = False
    checked = 0
    for name in sorted(set(paths) - {b""}):
        path = PROJECT_ROOT / name.decode("utf-8")
        if not path.is_file():
            continue  # A tracked SQL file can be deleted in the working tree.
        checked += 1
        source = path.read_text(encoding="utf-8-sig")
        for label, pattern in CHECKS.items():
            for match in re.finditer(pattern, source, re.IGNORECASE):
                line = source.count("\n", 0, match.start()) + 1
                print(f"{path.relative_to(PROJECT_ROOT)}:{line}: {label}")
                failed = True
    if not failed:
        print(f"Checked {checked} SQL files for hard-coded credentials and user data.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
