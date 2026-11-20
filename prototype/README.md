# A Comparative Performance Analysis of Long Short-Term Memory and Random Forest Models for API Traffic Anomaly Detection in Microservice Environments

Researcher: Carol Naddunga. This repository implements a dataset inspector and a
matched-target, three-model pilot on reconstructed LO2v2 request completions.
The pilot endpoint is an observed HTTP failure. 

The planned comparison is RF-Current versus RF-History versus LSTM, using the
same prediction targets. It tests the value of history and sequence modelling,
without assuming LSTM wins. Error-producing requests are not necessarily attacks.

## Controlled HTTP collection

Run `python3 scripts/collect_security_smoke.py` from the project folder. It uses
Python's standard library to start authentication, order and gateway HTTP servers
on separate loopback ports, collect fictional shopping interactions, and stop the
servers. The three servers currently share one Python process.

Each execution creates a new timestamped folder under `data/controlled/` with
`requests.csv`, `outcomes.csv`, `labels.csv` and `audit.json`. The audit verifies
unique request identifiers, complete joins, response expectations and ownership
labels. Existing output folders are never overwritten. A failed run may leave a
folder without an audit; only a completed audit with status `passed` identifies a
verified collection. Keep collected data out of Git.

The initial six-run collection contains 156 requests, 36 attempted cross-account
reads and 12 benign missing-order errors. All attempted cross-account reads were
blocked. These are controlled smoke-test observations. Method, normalized route
and service do not expose ownership, and the randomized action sequence supplies
no designed temporal signal. Feature design and meaningful behavioural scenarios
remain necessary before model evaluation. Never use the response status, actor,
owner or scenario ledger as an automatic shortcut to the security label.

## Setup in VS Code
Open this folder in VS Code. Use Python 3.11 or newer:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-experiment.txt
python -m pytest -q
```
Select `.venv/bin/python` as the VS Code interpreter.
For inspector-only use, install `requirements.txt`. The pilot also needs PyTorch and scikit-learn.

## Inspect a dataset
Run from this project folder:

```sh
python -m src.data.inspect /absolute/path/sample.csv
python -m src.data.inspect /absolute/path/sample.parquet --label verified_label
python -m src.data.inspect /absolute/path/metadata.json --sample-rows 0
```
Output is JSON on stdout; errors go to stderr with exit code 2.
Use `> results/inspection.json` to save a report. Samples show up to three rows
by default; use `--sample-rows 0` to omit their values.

CSV and Parquet tables report columns, loaded dtypes, missing values, sample rows
and name-based candidate fields. Class counts appear only with `--label`.
CSV columns are deliberately loaded as strings to preserve IDs such as `001`
and values such as `NA`; empty fields count as missing. Dtypes describe loaded
values, not inferred semantic types. Parquet retains its stored types.
JSON arrays of objects are treated as records. A JSON object is metadata:
only top-level keys/types are reported; nested arrays are not assumed to be rows.
The inspector reads the entire file into memory. Use an independently prepared
small sample for very large datasets. It does not parse raw LO2v2 `.log` files.

Tests generate tiny SYNTHETIC fixtures in temporary folders. They are software
checks, not research data, training samples or evidence of detection performance.

## Reproduce the real-data pilot

From this directory, with the environment active:

```sh
python scripts/sample_lo2.py
python -m src.data.lo2
python -m src.experiments.compare
```

The downloader requests bounded byte ranges for seven run/test log prefixes and
matching task definitions from the pinned LO2v2 Zenodo record. Raw data remains
local in `data/raw/lo2pilot`. The manifest records member names, offsets and hashes.
The parser produces `data/processed/lo2_events.csv` plus counts of exclusions.
`results/lo2_pilot/` contains target IDs, test predictions, metrics, a plot and
the protocol. `requirements-experiment-tested.txt` pins the tested environment.

Read `docs/dataset_roles.md` and `docs/lo2_pilot_report.md` before interpreting
model rankings. The target is failure in recorded client/user HTTP operations.
These concurrent completion logs do not establish a per-user session or a
pre-arrival deployment guarantee. The primary cybersecurity dataset remains open.

For the separate attack-tagged current-request benchmark:

```sh
python scripts/atrdf_supplement.py /path/to/dataset_4_train.json /path/to/dataset_1_train.json
```

The optional `--input` argument to the comparison runner requires a previously
audited table with the same column contract and LO2-style sortable run IDs.
It must not be pointed at unrelated sources or pooled labels.
