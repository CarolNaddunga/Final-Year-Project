# Synthetic inspector demonstration
This tiny CSV is fabricated software-demo data. Labels are arbitrary, not inferred
from methods or endpoints. It is not LO2v2 or evidence of model performance.

From the project root after setup:

```sh
python -m src.data.inspect examples/synthetic_requests.csv --label synthetic_label
```

Expected: 3 rows, one missing endpoint, class counts normal=2 and abnormal=1.
The inspector reports supplied labels; it does not predict whether requests are abnormal.
Without `--label`, class counts are omitted even when a label-like column exists.
