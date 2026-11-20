"""Study only completed Client/User REST calls verified against archived Locust code."""

import ast
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

# Let pandas import the standard-library inspect module on direct execution.
if __name__ == "__main__" and not __package__:
    script_dir = Path(__file__).resolve().parent
    sys.path[:] = [entry for entry in sys.path if Path(entry).resolve() != script_dir]

import pandas as pd

LINE = re.compile(r"^\[([^]]+)\] \S+/(INFO|ERROR|WARNING)/root: (\w+)\s+(?:-\s*)?(.*)")
ACTUAL_STATUS = re.compile(
    r"(?:unexpected status code:\s*|,\s*code\s+)([1-5]\d\d)\b", re.I
)


def request_map(files):
    """Accept only single-call functions and a logged equality-checked status branch."""
    mapping = {}
    for file in files:
        tree = ast.parse(file.read_text())
        for fn in (
            node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
        ):
            calls = [
                c
                for c in ast.walk(fn)
                if isinstance(c, ast.Call)
                and ast.unparse(c.func).startswith("self.client.")
            ]
            if len(calls) != 1:
                continue
            call = calls[0]
            path = ast.unparse(call.args[0])
            base = re.search(r"/oauth2/(client|user|password)(/)?", path)
            if not base:
                continue
            # Collapse all entity IDs, including deliberately invalid ones.
            route = "/oauth2/" + base[1] + ("/{id}" if base[2] else "")
            for cond in (x for x in ast.walk(fn) if isinstance(x, ast.If)):
                match = re.fullmatch(
                    r"r.status_code == (\d{3})", ast.unparse(cond.test)
                )
                if not match:
                    continue
                for branch in cond.body:
                    if not isinstance(branch, ast.Expr) or not isinstance(
                        branch.value, ast.Call
                    ):
                        continue
                    kind = ast.unparse(branch.value.func)
                    if kind in ("logging.info", "logging.error"):
                        mapping[fn.name] = (
                            ast.unparse(call.func).split(".")[-1].upper(),
                            route,
                            kind.split(".")[-1].upper(),
                            int(match[1]),
                        )
    return mapping


def reconstruct(raw, output):
    metadata = json.loads((raw / "manifest.json").read_text())
    sources = sorted(raw.glob("locust_*.py"))
    mapping = request_map(sources)
    if not mapping:
        raise ValueError("Archived task code is required for label reconstruction")
    rows, audits = [], []
    for record in metadata:
        file = raw / record["file"]
        if hashlib.sha256(file.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Hash mismatch: {file.name}")
        run, test = file.stem.split("--", 1)
        counts = Counter()
        matched = []
        for lineno, line in enumerate(file.read_text().splitlines(), 1):
            counts["all_lines"] += 1
            message = LINE.match(line)
            if not message or message[3] not in mapping:
                continue
            method, route, level, verified = mapping[message[3]]
            counts["mapped_messages"] += 1
            if message[2] == level:
                status = verified
            elif message[2] == "WARNING" and (
                found := ACTUAL_STATUS.search(message[4])
            ):
                status = int(found[1])
            else:
                status = None
            timestamp = datetime.strptime(message[1], "%Y-%m-%d %H:%M:%S,%f")
            matched.append((timestamp, lineno, method, route, status))
        times = Counter(item[0] for item in matched)
        if any(b[0] < a[0] for a, b in zip(matched, matched[1:])):
            raise ValueError("Log time reversed; investigate before evaluation")
        segment = 0
        for timestamp, lineno, method, route, status in matched:
            if times[timestamp] > 1 or status is None:
                counts["ambiguous_time_or_status"] += 1
                segment += 1
                continue
            rows.append(
                dict(
                    event_id=f"{run}:{test}:{lineno}",
                    run=run,
                    stream=f"{run}:{test}:{segment}",
                    time=timestamp.isoformat(),
                    method=method,
                    route=route,
                    label=int(status >= 400),
                )
            )
            counts["retained"] += 1
            counts["failures"] += int(status >= 400)
        audits.append({"run": run, "test": test, **counts})
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output / "lo2_events.csv", index=False)
    (output / "lo2_audit.json").write_text(
        json.dumps(
            {
                "target": "observed HTTP 4xx/5xx",
                "source_sha256": {
                    f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sources
                },
                "mapped_functions": len(mapping),
                "files": audits,
            },
            indent=2,
        )
    )
    return audits


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Rebuild data/processed/lo2_events.csv from raw LO2 logs. To inspect an existing CSV, run python3 src/data/inspect.py CSV_PATH --label label.")
    parser.parse_args()
    for row in reconstruct(Path("data/raw/lo2pilot"), Path("data/processed")):
        print(row)
