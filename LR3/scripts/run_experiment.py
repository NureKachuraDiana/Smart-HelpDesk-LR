"""Reproduce LR3 experiment on independent copies; requires pytest and pytest-cov.

Usage (from repository root): python LR3/scripts/run_experiment.py
Do not merge mutant apps. Each copy gets its own app/ and isolated tmp_path tests.
"""
import os
import subprocess
import sys
import json
import time
import csv
from pathlib import Path

LR3 = Path(__file__).resolve().parents[1]
REPORTS = LR3 / "reports" / "lr3"
SUITES = {
    "T0": ["tests/test_issues.py", "tests/test_comments.py"],
    "T1": ["tests"],
}


def run_variant(name, suite, source):
    root = LR3 if name == "R0" else LR3 / "experiments" / name
    tests = root / "tests"
    selector = SUITES[suite]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root)  # force the desired app package
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "pytest_cov.plugin", *[str(tests / Path(x).name) if x.startswith("tests/test_") else str(tests) for x in selector]]
    started = time.perf_counter()
    result = subprocess.run(cmd, cwd=root, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.perf_counter() - started
    output = result.stdout
    (REPORTS / f"{name.lower()}-{suite.lower()}-pytest.txt").write_text(output, encoding="utf-8")
    return {"version": name, "suite": suite, "exit_code": result.returncode, "duration_seconds": round(elapsed, 3), "command": " ".join(cmd), "last_lines": output.splitlines()[-4:]}


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    output=[]
    for variant in ("R0", "M1", "M2", "M3", "M1-fixed", "M3-fixed"):
        for suite in ("T0", "T1"):
            record=run_variant(variant,suite,None)
            output.append(record)
            print(variant,suite,record["exit_code"],record["last_lines"][-1:])
    (REPORTS / "matrix-run-results.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    with (REPORTS / "matrix-run-results.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["version","suite","exit_code","duration_seconds"])
        writer.writeheader()
        for row in output: writer.writerow({k:row[k] for k in writer.fieldnames})
    return 0

if __name__ == "__main__":
    sys.exit(main())
