"""Run the pre-collection tests without letting one source block all the others.

Shared and public-safety tests must pass, or nothing is collected. A test file
that covers a single source only removes that source from this collection: it is
written to INTERNSHIPS_SKIP_SOURCES (GITHUB_ENV) and to the skipped_sources output.

--future-days N runs every test with the clock N days ahead (time-machine), to
find fixture dates that will soon expire. It only reports; it never skips.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

BLOCKING = [
    "tests/test_profile.py", "tests/test_export.py", "tests/test_notify.py", "tests/test_connectors.py",
    "tests/test_internships_refresh_window.py", "tests/test_open_offers.py",
]
# Test file -> the source names (as in jobs._opportunity_source_tasks) it covers.
PER_SOURCE: dict[str, list[str]] = {}


def pytest(files: list[str], *extra: str, env: dict | None = None) -> bool:
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *extra, *files]
    return subprocess.run(command, env=env).returncode == 0


def gate(run=pytest) -> list[str] | None:
    """Return the sources to skip, or None when a blocking test failed."""
    if not run(BLOCKING):
        return None
    skipped = []
    for path, sources in PER_SOURCE.items():
        if not run([path]):
            skipped += sources
    return skipped


def publish(skipped: list[str]) -> None:
    for name in skipped:
        print(f"::warning::{name}: its tests fail; skipped from this collection, other sources continue")
    value = json.dumps(skipped, ensure_ascii=True)
    for variable, line in (("GITHUB_ENV", f"INTERNSHIPS_SKIP_SOURCES={value}"),
                           ("GITHUB_OUTPUT", f"skipped_sources={value}")):
        if os.getenv(variable):
            with open(os.environ[variable], "a", encoding="utf-8") as handle:
                handle.write(line + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--future-days", type=int)
    args = parser.parse_args()
    if args.future_days:
        env = {**os.environ, "FUTURE_CLOCK_DAYS": str(args.future_days),
               "PYTHONPATH": os.pathsep.join(filter(None, ["scripts", os.environ.get("PYTHONPATH")]))}
        return 0 if pytest(BLOCKING + list(PER_SOURCE), "-p", "pytest_future_clock", env=env) else 1
    skipped = gate()
    if skipped is None:
        print("::error::A shared or public-safety test failed; nothing is collected")
        return 1
    publish(skipped)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
