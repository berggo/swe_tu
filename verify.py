import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform
import re
import sqlite3
import sys
import tempfile
import trace
import unittest

ROOT = Path(__file__).resolve().parent


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []

    def stopTest(self, test):
        super().stopTest(test)
        match = re.search(r"test_(T\d+)_", test.id())
        self.cases.append({
            "id": match.group(1) if match else test.id(),
            "method": test.id(),
            "actual": getattr(test, "observation", None),
        })


def run_suite(quiet=False):
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    runner = unittest.TextTestRunner(
        stream=io.StringIO() if quiet else sys.stderr, resultclass=RecordedResult,
        verbosity=0 if quiet else 1,
    )
    return runner.run(suite)


def measure_coverage():
    tracer = trace.Trace(count=1, trace=0, ignoredirs=[sys.base_prefix, str(ROOT / "tests")])
    result = tracer.runfunc(run_suite, True)
    counts = tracer.results().counts
    modules = {}
    with tempfile.TemporaryDirectory() as temp:
        for source in sorted((ROOT / "src").glob("*.py")):
            selected = {(str(source), 0): 0}
            selected.update({k: v for k, v in counts.items() if k[0] == str(source)})
            out = Path(temp) / source.stem
            trace.CoverageResults(counts=selected).write_results(show_missing=True, coverdir=str(out))
            listing = next(out.glob("*.cover")).read_text(encoding="utf-8").splitlines()
            hit = sum(bool(re.match(r"^\s*\d+: ", line)) for line in listing)
            missed = [i for i, line in enumerate(listing, 1) if line.startswith(">>>>>> ")]
            modules[source.name] = {"hit": hit, "total": hit + len(missed), "missed": missed}
    return modules, result.wasSuccessful()


def main():
    parser = argparse.ArgumentParser(description="Run the registered test cases, measure line coverage and check release gates.")
    parser.add_argument("--output", type=Path, help="Also write the verification record to a JSON file.")
    options = parser.parse_args()
    with (ROOT / "docs/test-cases.csv").open(encoding="utf-8", newline="") as file:
        registered = [row["id"] for row in csv.DictReader(file)]

    coverage, instrumented_ok = measure_coverage()
    result = run_suite()
    failed = {t.id() for t, _ in result.errors + result.failures}
    skipped = {t.id() for t, _ in result.skipped}
    for row in result.cases:
        row["status"] = "FAIL" if row["method"] in failed else "SKIP" if row["method"] in skipped else "PASS"
    cases = sorted(result.cases, key=lambda r: r["id"])
    hit = sum(m["hit"] for m in coverage.values())
    total = sum(m["total"] for m in coverage.values())
    pct = 100 * hit / total
    registered_ok = sorted(registered) == [r["id"] for r in cases] and len(set(registered)) == len(registered)
    ok = instrumented_ok and result.wasSuccessful() and not skipped and registered_ok and pct >= 85
    report = {
        "measured_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                        "system": platform.system(), "architecture": platform.machine(),
                        "kernel": platform.release()},
        "suite_passed": ok, "case_register_matches": registered_ok, "instrumented_passed": instrumented_ok, "cases": cases,
        "coverage": {"method": "CPython trace, executable Python lines in src, in-process main thread",
                     "hit": hit, "total": total, "percent": round(pct, 2), "modules": coverage},
    }
    print(f"{len(cases)} cases | coverage {hit}/{total} ({pct:.2f}%) | {'PASS' if ok else 'FAIL'}")
    if not registered_ok:
        print("The test IDs differ from docs/test-cases.csv.", file=sys.stderr)
    if options.output:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
