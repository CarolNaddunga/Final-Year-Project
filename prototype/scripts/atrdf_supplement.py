"""Independent RF-Current attack benchmark. Not used for RF-History vs LSTM."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score


def records(path):
    decoder = json.JSONDecoder()
    buffer = ""
    eof = False
    with path.open() as source:
        while True:
            buffer = buffer.lstrip(" \n\r\t[,")
            if buffer.startswith("]"):
                return
            try:
                row, end = decoder.raw_decode(buffer)
            except json.JSONDecodeError:
                if eof:
                    raise ValueError("Incomplete JSON array")
                chunk = source.read(1024 * 1024)
                eof = not chunk
                buffer += chunk
                continue
            yield row
            buffer = buffer[end:]


def load_sample(path):
    features = []
    labels = []
    keys = []
    for row in records(path):
        req = row["request"]
        method = req.get("method", "").upper()
        uri = req.get("url", "") or ""
        parsed = urlsplit(uri)
        body = (
            json.dumps(req.get("body"), sort_keys=True)
            if not isinstance(req.get("body"), str)
            else req["body"]
        )
        content = parsed.path + "?" + parsed.query + " " + body
        # Exclude host, response, dates, scenario metadata and Attack_Tag from features.
        features.append(
            [int(method == m) for m in ("GET", "POST", "PUT", "DELETE", "PATCH")]
            + [len(parsed.path), len(parsed.query), len(body)]
            + [content.count(c) for c in ("'", '"', "<", ">", "%", "/", "..", ";", "=")]
        )
        labels.append(int(bool(req.get("Attack_Tag"))))
        keys.append(hashlib.sha256((method + " " + content).encode()).digest())
    return np.array(features), np.array(labels), keys


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Use prepared practice CSVs by default, or supply both original JSON files.")
    parser.add_argument("train", nargs="?", type=Path)
    parser.add_argument("test", nargs="?", type=Path)
    args = parser.parse_args()
    if bool(args.train) != bool(args.test):
        parser.error("Supply both JSON files or omit both to use the practice CSVs.")
    excluded = None
    if args.train is None:
        args.train = root / "data/practice/atrdf_train.csv"
        args.test = root / "data/practice/atrdf_holdout.csv"
        print("Reading practice CSVs and training RF-Current...", flush=True)
        train = pd.read_csv(args.train)
        test = pd.read_csv(args.test)
        y = train.pop("is_attack").to_numpy()
        ty = test.pop("is_attack").to_numpy()
        x = train.to_numpy()
        tx = test[train.columns].to_numpy()
    else:
        x, y, keys = load_sample(args.train)
        tx, ty, testkeys = load_sample(args.test)
        known = set(keys)
        mask = np.array([k not in known for k in testkeys])
        tx, ty = tx[mask], ty[mask]
        excluded = int((~mask).sum())
    result = {
        "task": "ATRDF individual-request attack tag; dataset 4 train -> dataset 1 holdout",
        "train_file": args.train.name,
        "test_file": args.test.name,
        "training_records": len(x),
        "training_attacks": int(y.sum()),
        "heldout_records": len(ty),
        "heldout_attacks": int(ty.sum()),
        "overlapping_test_records_excluded": excluded,
        "overlap_filter_stage": "CSV export" if excluded is None else "JSON load",
        "feature_spec": "method flags, URL/body lengths, punctuation counts",
        "warning": "Different files may represent different traffic domains. No sequential performance inference.",
    }
    if len(np.unique(ty)) != 2:
        result["status"] = (
            "Ineligible for a two-class held-out metric after deduplication"
        )
    else:
        model = RandomForestClassifier(
            n_estimators=64, min_samples_leaf=3, max_depth=10, n_jobs=1, random_state=17
        ).fit(x, y)
        pred = model.predict(tx)
        result.update(
            status="completed",
            confusion_matrix=confusion_matrix(ty, pred).tolist(),
            precision=precision_score(ty, pred, zero_division=0),
            recall=recall_score(ty, pred),
            f1=f1_score(ty, pred),
        )
    output = root / "results/atrdf_supplement"
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    main()
