# Final-Year-Project

**A Comparative Performance Analysis of Long Short-Term Memory and Random Forest Models for API Traffic Anomaly Detection in Microservice Environments**

Researcher: Carol Naddunga, Uganda Christian University.

## Included work

- `prototype/` — Python RF-Current, RF-History and LSTM experiments, Jupyter notebooks, tests, dataset preparation scripts and aggregate results.
- `simulation/` — interactive shopping-story demonstration and static lightweight browser version.

LO2v2 supports the three-model HTTP-outcome pilot. ATRDF supplies a separate individual-request attack baseline. The browser demonstration uses illustrative logic. The controlled HTTP collector verifies request and label collection; further feature and scenario development is required before security-model evaluation.

## Run the simulation

From the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory simulation/dist
```

Open http://127.0.0.1:8000 in your browser. The experimental interface is at `/lab.html`, and the lightweight version is at `/lite/index.html`.

## Run the prototype

```sh
cd prototype
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-experiment.txt
python -m pytest -q
python scripts/collect_security_smoke.py
```

The collector needs only the Python standard library. It starts three local HTTP services and saves CSVs plus a verification audit under `prototype/data/controlled/`.

## Obtain research data

Research datasets, virtual environments and notebook execution outputs are excluded from this public source snapshot. Download source data under its original terms. See `prototype/README.md` and `prototype/docs/dataset_roles.md` for source links and interpretation limits.

For the LO2v2 notebooks, first run `scripts/sample_lo2.py` and `python -m src.data.lo2` from `prototype/`, then copy `data/processed/lo2_events.csv` to `data/practice/lo2_events.csv` (create the practice folder first).

For ATRDF, obtain the dataset-4 training JSON and dataset-1 labelled JSON from the source repository, then run:

```sh
python scripts/export_practice_csv.py /path/to/dataset_4_train.json /path/to/dataset_1_train.json
```

Notebook users should install Jupyter or the VS Code Jupyter extension and select the prototype environment as their kernel. The manual lab demonstrates a single-seed exercise; saved pilot results use three seeds.

## Verify simulation logic

From `simulation/`, with Node.js installed:

```sh
node tests/simulation.cjs
node tests/story.cjs
```
