# Dataset roles for Carol's comparison

Compare models **within each dataset and label definition**. Pooling samples across unrelated targets can let a classifier identify the data source instead of learning abnormal behaviour. ALPHA remains excluded.

| Source | What the source supports in this project | Treatment |
|---|---|---|
| [LO2v2](https://zenodo.org/records/18937117) | Controlled OAuth2 microservice test runs. Actual responses in a source-verified subset of client/user API completion logs. | Use for an exploratory three-model HTTP failure pilot. This measures whether selected requests return 4xx/5xx, not intent or security attacks. |
| [ATRDF](https://github.com/ArielCyber/Cisco_Ariel_Uni_API_security_challenge) | Individual HTTP request attack tags. Dataset 4 yielded 154,583 extracted session identifiers, of which 147,883 appeared once. File ordering and request Date headers are insufficient evidence for chronological sessions. | Separate single-request RF security benchmark, with datasets 4 and 1 kept apart. Never concatenate files into invented sessions. Source reuse terms need confirmation before distributing its raw data. |
| [RS-Anomic](https://github.com/ms-anomaly/rs-anomic) | Time-sampled service telemetry under operational faults. | Different unit and target; exclude from request-level security comparison. |
| [SOC-MLD](https://zenodo.org/records/23116148) | HTTP gateway events plus other telemetry. Sessions are source-IP time buckets, scripted labels can be matched by time or inferred from payloads. | Exclude from the primary comparison pending independent request labels and API/microservice provenance. |
| [LO2v1](https://zenodo.org/records/14938118) | Related OAuth2 benchmark with coarser test organization and documented initialization leakage. | Do not use as independent validation of LO2v2 without a request-label audit and overlap assessment. |

Permitted transformations include normalizing endpoint IDs, extracting actual observed status from verified logging branches, grouping by independent run/test, rejecting ambiguous timestamps, train-only encoding, and generating historical features. Source records and manifests remain local. No synthetic dates, sessions, labels or interpolated traffic are used to rescue unsuitable files.
