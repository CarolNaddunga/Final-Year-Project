"""Grouped, matched-target RF/LSTM pilot for a single validated endpoint and dataset."""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.preprocessing import OneHotEncoder
import torch
from torch import nn

LENGTHS = (2, 4, 8)
SEEDS = (17, 31, 47)


@dataclass
class Samples:
    ids: list
    sequences: np.ndarray
    y: np.ndarray
    groups: np.ndarray


def build_windows(frame, lengths=LENGTHS):
    if frame.event_id.duplicated().any() or not set(frame.label.unique()) <= {0, 1}:
        raise ValueError("Expected unique events and explicit binary outcomes")
    if frame.groupby("stream").run.nunique().max() != 1:
        raise ValueError("A stream crosses run boundaries")
    # LO2 run identifiers embed start times; chronological split by whole runs.
    runs = sorted(frame.run.unique())
    if len(runs) < 6:
        raise ValueError("Use at least six independent runs for this pilot")
    split = {
        r: ("test" if r in runs[-2:] else "validation" if r == runs[-3] else "train")
        for r in runs
    }
    encoder = OneHotEncoder(
        handle_unknown="ignore", sparse_output=False, dtype=np.float32
    )
    features = ["method", "route"]
    encoder.fit(frame.loc[frame.run.map(split) == "train", features])
    outputs = {n: [] for n in lengths}
    for _, stream in frame.groupby("stream", sort=False):
        stream = stream.sort_values("time")
        if stream.time.duplicated().any():
            raise ValueError("Ambiguous order inside stream")
        vectors = encoder.transform(stream[features])
        labels = stream.label.to_numpy()
        ids = stream.event_id.tolist()
        run = stream.run.iloc[0]
        for target in range(max(lengths), len(stream)):
            for n in lengths:
                outputs[n].append(
                    (
                        ids[target],
                        vectors[target - n : target + 1],
                        labels[target],
                        split[run],
                    )
                )
    samples = {}
    for n, rows in outputs.items():
        if not rows:
            raise ValueError("No eligible histories")
        ids, seq, y, g = zip(*rows)
        samples[n] = Samples(list(ids), np.stack(seq), np.array(y), np.array(g))
    return samples, split, encoder.get_feature_names_out().tolist()


def history_features(x):
    prior = x[:, :-1, :]
    # Supply an order-aware RF baseline: counts, transitions, most recent event,
    # and each lag. Both models can access the same raw historical vectors.
    transitions = np.abs(np.diff(prior, axis=1)).sum(axis=1)
    return np.column_stack(
        (x[:, -1], prior.sum(axis=1), transitions, prior.reshape(len(x), -1))
    )


class SequenceModel(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.lstm = nn.LSTM(width, 16, batch_first=True)
        self.output = nn.Linear(16, 1)

    def forward(self, x):
        states, _ = self.lstm(x)
        return self.output(states[:, -1]).squeeze(1)


def train_lstm(x, y, learning_rate, seed):
    torch.manual_seed(seed)
    model = SequenceModel(x.shape[2])
    optim = torch.optim.Adam(model.parameters(), lr=learning_rate)
    x = torch.from_numpy(x)
    y = torch.from_numpy(y.astype("float32"))
    for _ in range(10):
        for batch in torch.randperm(len(y)).split(128):
            optim.zero_grad()
            loss = nn.functional.binary_cross_entropy_with_logits(
                model(x[batch]), y[batch]
            )
            loss.backward()
            optim.step()
    model.eval()

    @torch.inference_mode()
    def predict(batch):
        return model(torch.from_numpy(batch)).sigmoid().numpy()

    return predict


def run_model(model_name, samples, seed):
    x = samples.sequences
    if model_name == "RF-Current":
        x = x[:, -1]
    if model_name == "RF-History":
        x = history_features(x)
    train, val, test = [
        samples.groups == part for part in ("train", "validation", "test")
    ]
    for mask in (train, val, test):
        if len(np.unique(samples.y[mask])) != 2:
            raise ValueError("Both classes required in each split")
    start = perf_counter()
    best = None
    for setting in ((0.003, 0.01) if model_name == "LSTM" else (4, 10)):
        if model_name == "LSTM":
            predict = train_lstm(x[train], samples.y[train], setting, seed)
        else:
            rf = RandomForestClassifier(
                n_estimators=64,
                max_depth=setting,
                min_samples_leaf=3,
                random_state=seed,
                n_jobs=1,
            )
            rf.fit(x[train], samples.y[train])
            predict = lambda batch, m=rf: m.predict_proba(batch)[:, 1]
        scores = predict(x[val])
        quality = average_precision_score(samples.y[val], scores)
        if best is None or quality > best[0]:
            best = (quality, setting, predict, scores)
    _, setting, predict, scores = best
    thresholds = np.linspace(0.05, 0.95, 19)
    threshold = max(
        thresholds, key=lambda t: f1_score(samples.y[val], scores >= t, zero_division=0)
    )
    elapsed = perf_counter() - start
    test_x = np.ascontiguousarray(x[test])
    timings = []
    # Same batches and CPU thread count; exclude offline feature construction.
    for rep in range(4):
        start = perf_counter()
        prob = np.concatenate(
            [predict(test_x[i : i + 128]) for i in range(0, len(test_x), 128)]
        )
        if rep:
            timings.append((perf_counter() - start) * 1000 / len(test_x))
    predicted = prob >= threshold
    truth = samples.y[test]
    tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[0, 1]).ravel()
    return (
        dict(
            model=model_name,
            seed=seed,
            validation_setting=setting,
            threshold=threshold,
            precision=precision_score(truth, predicted, zero_division=0),
            recall=recall_score(truth, predicted),
            f1=f1_score(truth, predicted),
            fpr=fp / (fp + tn),
            average_precision=average_precision_score(truth, prob),
            tn=int(tn),
            fp=int(fp),
            fn=int(fn),
            tp=int(tp),
            selection_seconds=elapsed,
            inference_ms_per_request=float(np.median(timings)),
        ),
        prob,
        predicted,
    )


def compare(path, output):
    output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    frame = pd.read_csv(path)
    samples, splits, columns = build_windows(frame)
    ref = samples[min(LENGTHS)]
    manifest = pd.DataFrame({"event_id": ref.ids, "split": ref.groups, "label": ref.y})
    manifest.to_csv(output / "targets.csv", index=False)
    records = []
    predictions = []
    for seed in SEEDS:
        baseline = None
        for n in LENGTHS:
            d = samples[n]
            assert d.ids == ref.ids
            for name in ["RF-Current", "RF-History", "LSTM"]:
                if name == "RF-Current" and baseline is not None:
                    row, probs, pred = baseline
                else:
                    row, probs, pred = run_model(name, d, seed)
                if name == "RF-Current":
                    baseline = (row, probs, pred)
                records.append(dict(history=n, **row))
                mask = d.groups == "test"
                predictions.append(
                    pd.DataFrame(
                        dict(
                            event_id=np.array(d.ids)[mask],
                            label=d.y[mask],
                            score=probs,
                            prediction=pred.astype(int),
                            model=name,
                            seed=seed,
                            history=n,
                        )
                    )
                )
        print("Completed seed", seed, flush=True)
    results = pd.DataFrame(records)
    results.to_csv(output / "metrics.csv", index=False)
    pd.concat(predictions).to_csv(output / "predictions.csv", index=False)
    summary = results.groupby(["history", "model"]).agg(
        {
            "f1": ["mean", "std"],
            "precision": "mean",
            "recall": "mean",
            "fpr": "mean",
            "average_precision": "mean",
            "selection_seconds": "mean",
            "inference_ms_per_request": "mean",
        }
    )
    summary.to_csv(output / "summary.csv")
    audit = {
        "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "runs": splits,
        "features": columns,
        "lengths": LENGTHS,
        "seeds": SEEDS,
        "eligible_by_split": manifest.groupby("split")
        .label.agg(["size", "sum"])
        .to_dict("index"),
    }
    (output / "protocol.json").write_text(json.dumps(audit, indent=2))
    print(summary.to_string())
    print(audit["eligible_by_split"])
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    for name, g in results.groupby("model"):
        means = g.groupby("history").mean(numeric_only=True)
        for axis, metric, title in zip(
            axes,
            ["f1", "fpr", "inference_ms_per_request"],
            [
                "F1 on held-out runs",
                "False-positive rate",
                "Batch inference (ms/request)",
            ],
        ):
            axis.plot(means.index, means[metric], marker="o", label=name)
            axis.set_title(title)
            axis.set_xticks(LENGTHS)
            axis.set_xlabel("Prior request count")
            axis.grid(alpha=0.2)
    axes[0].legend(fontsize=8)
    fig.suptitle("LO2v2 pilot · HTTP failure outcomes · three seeds, same targets")
    fig.savefig(output / "comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path, default=Path("data/processed/lo2_events.csv")
    )
    parser.add_argument("--output", type=Path, default=Path("results/lo2_pilot"))
    args = parser.parse_args()
    compare(args.input, args.output)
