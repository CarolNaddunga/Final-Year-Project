# Carol Naddunga — matched-request pilot

8 November 2026

## Decision and scope

LO2v2 supports a first offline comparison on a defined endpoint: identifying selected API completions that return HTTP 4xx or 5xx. Attack detection and operational failure detection are different research targets. This pilot does not validate LO2v2 as an attack-labelled corpus. Results should be reported as exploratory.

## Data and labels

Seven convenience-sampled prefixes (about 8–11 seconds each) from distinct Locust runs in the [LO2v2 release](https://zenodo.org/records/18937117). One mixed test per run. Client and user tasks were selected because their archived source maps one HTTP call to a method, normalized endpoint, and a branch that explicitly checks the actual response status. Warnings are usable only where the actual HTTP code can be parsed. A task tagged correct can return 500. The folder name and the intended task status never supply the class.

The samples contain 20,535 log lines. The parser matched 7,785 task messages and retained 7,719 outcomes, including 1,103 failures. It removed ambiguous mapped messages and broke windows there. It does not estimate how many unlogged, duplicate, or unrecognized real requests existed. Raw prefixes, SHA-256 digests and the archived extraction sources remain available locally.

The histories describe an ordered subset of completions across concurrent users, within one run and test. They are neither per-user sessions nor complete gateway traffic. Times order records only. No target status, preceding labels, result messages, function names, scenario identifiers, timing values or response content enter any model. Features are request method and normalized route. The pilot cannot prove that each historical completion was available at the target request’s arrival. It is an offline completion-order benchmark, not a verified deployment-timing claim.

## Comparison protocol

The first four runs by start time train the models (3,616 targets, 515 failures). The fifth supplies validation (1,100 targets, 173 failures). The two latest supply the held-out test (2,692 targets, 373 failures). These 7,408 targets each have at least eight retained prior records. Every window length and model uses these exact IDs. Windows cannot cross a run, test, ambiguous timestamp or unknown outcome. The encoding is fitted on training runs only.

RF-Current sees only the target method and route. RF-History adds counts, feature changes and ordered lags from the preceding 2, 4 or 8 requests. The LSTM receives the corresponding ordered vectors followed by the target. RF-Current is fitted once per seed and repeated as a reference. Each model is offered two validation candidates per seed. Selection uses average precision and validation F1 selects a threshold. Three seeds (17, 31, 47), 64-tree forests, a 16-unit LSTM and 10 LSTM epochs. Equal candidate counts do not imply equal compute budgets or optimal tuning.

## Measured held-out results

Numbers are means across three seeds. Std describes training-seed variability on the same two test runs, not uncertainty across organizations.

| Prior requests | Model | Precision | Recall | F1 ± seed SD | FPR | Average precision | Selection time (s) | Batch ms/request |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | LSTM | 0.924 | 0.803 | 0.857 ± 0.010 | 0.011 | 0.896 | 0.97 | 0.0034 |
| 2 | RF-Current | 1.000 | 0.764 | 0.866 ± 0.000 | 0.000 | 0.870 | 0.25 | 0.0367 |
| 2 | RF-History | 1.000 | 0.764 | 0.866 ± 0.000 | 0.000 | 0.896 | 0.40 | 0.0427 |
| 4 | LSTM | 0.915 | 0.807 | 0.854 ± 0.017 | 0.014 | 0.896 | 1.27 | 0.0045 |
| 4 | RF-Current | 1.000 | 0.764 | 0.866 ± 0.000 | 0.000 | 0.870 | 0.25 | 0.0367 |
| 4 | RF-History | 1.000 | 0.764 | 0.866 ± 0.000 | 0.000 | 0.898 | 0.51 | 0.0406 |
| 8 | LSTM | 0.986 | 0.772 | 0.866 ± 0.001 | 0.002 | 0.896 | 2.03 | 0.0066 |
| 8 | RF-Current | 1.000 | 0.764 | 0.866 ± 0.000 | 0.000 | 0.870 | 0.25 | 0.0367 |
| 8 | RF-History | 0.991 | 0.767 | 0.864 ± 0.001 | 0.001 | 0.893 | 0.58 | 0.0473 |

At four prior requests RF-History has higher average precision than RF-Current but the same mean thresholded F1. LSTM has higher recall and more false alarms. At eight requests all three mean F1 values are within 0.002. Method and route alone carry a strong signal in these scripts. This evidence does not establish a model winner. Timing includes candidate training/selection and separate batch-128 inference on CPU, excluding feature preparation and network time. It does not measure live latency.

Keep the held-out results fixed. Broader validation needs additional untouched runs across complete workloads, more varied scenarios and a trustworthy ingress/session identifier where the research question requires it. The scripted tasks and short startup prefixes limit transfer. A history-order experiment is deferred because changing a request workflow may change the outcome label.

## Independent ATRDF request-only check

The [ATRDF release](https://github.com/ArielCyber/Cisco_Ariel_Uni_API_security_challenge) provides a separate security task. A single RF trained on 182,767 dataset-4 requests (39,336 labelled attacks). From dataset 1, 1,135 records with previously seen method/path/query/body fingerprints were excluded; the remaining 3,147 included 1,158 attacks. F1 = 0.837, precision = 0.901 and recall = 0.781. This is a dataset-to-dataset, current-request-only baseline using simple payload features; files may represent different distributions. Do not compare its F1 with the LO2v2 values or use it as evidence for a history model.

## Reproduction

See README.md for commands. `metrics.csv` contains confusion matrices for every seed; `predictions.csv` and `targets.csv` allow paired checks. `by_run.csv` shows variation across the two held-out runs. `protocol.json`, the data manifests and pinned requirements identify the experiment. All 27 prediction sets were checked to contain identical held-out labels/IDs and to reproduce the reported F1 values.
