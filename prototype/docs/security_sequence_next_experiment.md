# Next request-level security experiment

Prepared 19 November 2026. Status: proposed collection protocol; no new security measurements.

## Dataset decision

The existing LO2v2 experiment remains an HTTP-outcome pilot. ATRDF remains an individual-request security baseline. The local ATRDF audit found mostly singleton session identifiers and insufficient chronological evidence. No public dataset was confirmed suitable for the full comparison in this review. ALPHA remains excluded.

Sources checked:
- https://zenodo.org/records/18937117 — microservice logs and metrics.
- https://github.com/ArielCyber/Cisco_Ariel_Uni_API_security_challenge — attack-labelled API requests; chronology still requires evidence.
- https://github.com/iotresearchunisa/MicroservicesDDoS — TrainTicket attack scenarios, with documented container/resource monitoring metrics. Request-level labels and histories were not established from its documentation. This is a documentation review, not an audit of its raw archives.

Recommended next implementation: collect controlled local HTTP interactions in a small gateway plus authentication and order services. Label this as a researcher-generated controlled testbed dataset in every result. Its generalisation to external applications must be evaluated separately.

## Collection and labels

Record one row per received request with event_id, run_id, session_id, ingress_sequence, ingress_time, method, normalized_route, service, and permitted request-derived features. Record response status and completion time separately for auditing. Keep a separate scenario ledger keyed by event_id containing intended action, expected authorization, object ownership, attack category and label justification. Join the ledger for training labels only.

Start with benign browsing and own-order retrieval, and attempts to retrieve another account's order under an explicit ownership policy. Include benign errors, retries and varied workflows. A failed response alone never supplies a security label. Track malicious intent and successful policy violation separately. Validate ownership and identity against server-side state. Keep scenario names, raw account/object IDs and label fields out of features. Normalize routes consistently for both classes.

Use different accounts and resources across runs, with both classes in each split. Vary workflow templates and request intervals independently of class where possible. Record the source code revision, seeds, scenario parameters, checksums and environment for every collection.

## Comparable prediction inputs

Prediction point: request ingress. Only information available by that instant enters a model. Use histories grouped by recorded session and sorted by gateway ingress sequence. Do not include the target response, future events, or ground-truth policy decisions. If previous-response features are added later, verify completion before target ingress.

RF-Current receives the current request vector. RF-History receives that vector, historical counts/transitions and each ordered lag. LSTM receives the same vectors in sequence. Preserve matched target IDs for history lengths 2, 4 and 8. Fit preprocessing on training data only.

The present compare.py uses LO2-specific column names, run ordering and method/route encoding. A new adapter must explicitly map the new schema and define whole-run splits. Do not silently feed security data through a protocol labelled HTTP failure. Method and normalized route alone may hide ownership violations, so feature design must be assessed against the chosen detection target without supplying the answer itself.

## Evaluation and order control

Use separate whole-run training, validation and held-out test collections. Select hyperparameters and thresholds on validation only. Compare precision, recall, F1, false-positive rate, average precision and computational cost on identical targets. Report per-run results and seed variability. Benchmark feature construction separately from model inference.

Only add shuffled-history controls after checking label validity for the specific target. A representation ablation can reorder historical feature vectors while holding the target fixed, but must be reported as such. It does not establish that an altered real workflow would keep the same outcome. State-dependent workflow labels require additional justification.

## Completion evidence for the next implementation

1. Local HTTP services actually receive requests and emit traceable ingress records.
2. A small smoke collection includes benign and malicious actions, with ledger joins and label audits passing.
3. No target outcome, scenario marker or identity shortcut enters features.
4. All three models evaluate identical target IDs with split-safe histories.
5. Saved predictions reproduce reported metrics.
6. Reports identify the controlled setting and distinguish attempted abuse from successful compromise.
