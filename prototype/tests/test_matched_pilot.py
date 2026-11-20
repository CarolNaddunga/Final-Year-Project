"""Synthetic fixtures exercise leakage boundaries only."""

import numpy as np
import pandas as pd
import pytest
from src.experiments.compare import build_windows, history_features


def sample():
    return pd.DataFrame(
        [
            dict(
                event_id=f"{r}:{t}",
                stream=r,
                run=r,
                time=f"00:{t:02}",
                method="GET",
                route="new-test-only" if i >= 4 else "/items",
                label=t % 2,
            )
            for i in range(6)
            for r in [f"run{i}"]
            for t in range(12)
        ]
    )


def test_same_targets_train_only_features_and_run_boundaries():
    windows, splits, names = build_windows(sample())
    assert windows[2].ids == windows[8].ids
    assert all(int(x.split(":")[1]) >= 8 for x in windows[4].ids)
    assert "route_new-test-only" not in names
    assert splits["run5"] == "test" and splits["run3"] == "validation"
    assert np.array_equal(windows[2].sequences, windows[8].sequences[:, -3:])
    altered = sample()
    altered["label"] = 1 - altered.label
    assert np.array_equal(build_windows(altered)[0][4].sequences, windows[4].sequences)


def test_disallow_cross_run_streams():
    f = sample()
    f["stream"] = "one"
    with pytest.raises(ValueError, match="crosses"):
        build_windows(f)


def test_order_features_preserve_prior_events_and_target():
    x = np.arange(12, dtype="float32").reshape(1, 4, 3)
    s = history_features(x)[0]
    np.testing.assert_array_equal(s[:3], x[0, -1])
    np.testing.assert_array_equal(s[-9:], x[0, :-1].ravel())
