"""Run from the project root: python examples/explore_csv.py"""
from pathlib import Path
import pandas as pd

folder = Path(__file__).resolve().parents[1] / "data" / "practice"
train = pd.read_csv(folder / "atrdf_train.csv")
print(train.head())
print("Missing cells:", train.isna().sum().sum())
print("Request counts by attack label:")
print(train["is_attack"].value_counts().sort_index())
print("Median lengths by attack label:")
print(train.groupby("is_attack")[["path_length", "query_length", "body_length"]].median())
print("\nPath length by label (0 = benign, 1 = attack):")
print(train.groupby("is_attack")["path_length"].quantile([0.25, 0.5, 0.75]).unstack())
