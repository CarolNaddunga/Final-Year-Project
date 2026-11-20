# Dataset validation gate
Status: NOT PASSED. LO2v2 is a candidate, ALPHA is excluded.

Record evidence and unresolved questions for each item:
- Source, exact release, licence and file provenance.
- Unit of observation: request, log event, span, trace or test.
- Timestamp meaning, timezone, ties and chronological continuity.
- Method, normalized endpoint, service and available request features.
- Session/trace/run grouping; concurrent users and history boundaries.
- Anomaly definition and independently justified label granularity.
- Class distribution, missingness, duplicates and reconstruction coverage.
- Prediction timing and fields actually observable at that time.
- Label-revealing fields, test names, error text and future information.
- Run/group/time split and train-only preprocessing.
- Comparable target events and history for all three models.
- Whether alternative sequence ordering preserves labels.

Approval requires evidence, not merely the presence of matching column names.
If predicting before a response, exclude the target response status and latency.
Completed earlier requests may supply such features. If predicting response failure,
using that same response's status as input would reveal the target.

Next: extract and audit multiple raw LO2v2 tests and runs with matching archived
collection code; do not interpret arbitrary JSON metadata as a request table.
