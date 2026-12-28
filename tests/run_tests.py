"""Runs every test and ends with one clear line.

Run it from the project folder: uv run python tests/run_tests.py
Each test file runs in its own process at the same time, which saves time.
So a test file must never depend on another one.
"""

import subprocess
import sys
from pathlib import Path

TESTS_FOLDER = Path(__file__).resolve().parent


def start_test_file(test_file):
    return subprocess.Popen(
        # The shared cache folder is off, because the processes would write it together
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test_file)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=TESTS_FOLDER.parent,
    )


def main():
    test_files = sorted(TESTS_FOLDER.glob("test_*.py"))
    running_tests = [(test_file, start_test_file(test_file)) for test_file in test_files]
    # No test files at all is also a failure, not a success
    did_all_pass = bool(running_tests)
    for test_file, process in running_tests:
        output, _ = process.communicate()
        # The console may not know every character in a failure report
        printable_output = output.encode("ascii", "backslashreplace").decode()
        print(f"--- {test_file.name}\n{printable_output}")
        did_all_pass = did_all_pass and process.returncode == 0
    print("ALL TESTS PASSED" if did_all_pass else "SOME TESTS FAILED. Read the lines above.")
    return 0 if did_all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
