"""Export exactly the ATRDF features used by the RF benchmark, excluding test overlaps."""
import argparse
from pathlib import Path
import pandas as pd
from atrdf_supplement import load_sample

columns = ["is_get", "is_post", "is_put", "is_delete", "is_patch", "path_length",
           "query_length", "body_length", "single_quotes", "double_quotes", "lt",
           "gt", "percent", "slashes", "double_dots", "semicolons", "equals"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    sources = root.parent.parent / "work"
    parser.add_argument("train", type=Path, nargs="?")
    parser.add_argument("holdout", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.train is None) != (args.holdout is None):
        parser.error("Supply both source JSON files or omit both.")
    if args.train is None:
        args.train = sources / "atrdf_4/dataset_4_train.json"
        args.holdout = sources / "atrdf_sample/dataset_1_train.json"
    for path in (args.train, args.holdout):
        if not path.is_file():
            parser.error(f"Missing {path}. Supply the training and holdout JSON paths.")
    print("Exporting ATRDF practice CSVs...", flush=True)
    out = root / "data/practice"
    out.mkdir(parents=True, exist_ok=True)
    known = set()
    for role, path in (("train", args.train), ("holdout", args.holdout)):
        features, labels, keys = load_sample(path)
        frame = pd.DataFrame(features, columns=columns)
        frame["is_attack"] = labels
        if role == "train":
            known.update(keys)
        else:
            frame = frame.loc[[key not in known for key in keys]]
        dest = out / f"atrdf_{role}.csv"
        frame.to_csv(dest, index=False)
        print(dest, len(frame), int(frame.is_attack.sum()))
