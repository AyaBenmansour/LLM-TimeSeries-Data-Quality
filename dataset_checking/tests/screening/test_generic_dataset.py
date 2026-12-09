"""A dataset added later (not one of the nine built-in ones) works end to end with no Python:
new-dataset -> generic reader -> screening; plus discovery of datasets and the 'no data' skip."""
from __future__ import annotations

import shutil

import numpy as np
import pandas as pd

from conftest import CONFIGS, CONTEXTS, EVENTS
from fyp_checker.newdataset import create, rehash
from fyp_checker.pipeline import dataset_keys, has_data, run_all, run_dataset


def _setup(tmp_path):
    cfg, ctx = tmp_path / "screening", tmp_path / "contexts"
    shutil.copytree(CONFIGS, cfg)
    shutil.copytree(CONTEXTS, ctx)
    data = tmp_path / "data"
    (data / "demo" / "data").mkdir(parents=True)
    t = pd.date_range("2024-01-01", periods=6 * 24 * 30, freq="10min")
    rng = np.random.default_rng(1)
    temp = 20 + 5 * np.sin(np.arange(len(t)) / 144 * 2 * np.pi) + rng.normal(0, .3, len(t))
    press = 3 + rng.normal(0, .05, len(t))
    temp[3000:3144] = temp[3000]          # one frozen day
    press[3500] = 30                      # one spike
    df = pd.DataFrame({"Date": t.strftime("%d/%m/%Y"), "Time": t.strftime("%H:%M:%S"),
                       "temperature": np.char.replace(temp.round(3).astype(str), ".", ","),
                       "pressure": np.char.replace(press.round(4).astype(str), ".", ",")})
    df.loc[100:110, "pressure"] = "?"
    df = df.drop(range(2000, 2012))       # two-hour gap
    df.to_csv(data / "demo" / "data" / "demo.csv", sep=";", index=False)
    return cfg, ctx, data


def test_new_dataset_end_to_end(tmp_path):
    cfg, ctx, data = _setup(tmp_path)
    info = create("demo", "demo/data/demo.csv", data_root=data, configs=cfg, contexts=ctx,
                  missing_markers=["?"], log=lambda *a: None)
    assert info["time_columns"] == ["Date", "Time"] and info["sep"] == ";" and info["decimal"] == ","
    assert info["cadence_s"] == 600
    assert "demo" in dataset_keys(cfg) and has_data("demo", cfg, data)
    out = tmp_path / "out"
    res = run_dataset("demo", contexts=ctx, configs=cfg, events=EVENTS, data_root=data, output=out,
                      log=lambda *a: None)
    assert res["full"]["status"] == "complete"
    flags = pd.read_csv(out / "demo" / "full" / "candidate_flags.csv")
    rules = set(flags["rule"])
    assert {"recording_gap", "long_exact_constant", "isolated_spike", "missing_value_marker"} <= rules


def test_folder_name_may_differ_and_edited_context_needs_rehash(tmp_path):
    cfg, ctx, data = _setup(tmp_path)
    create("demo", "demo/data/demo.csv", data_root=data, configs=cfg, contexts=ctx, log=lambda *a: None)
    (data / "demo").rename(data / "Demo Folder")            # different folder name, same file
    p = ctx / "demo" / "demo_context.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace("unit: null", "unit: degC", 1), encoding="utf-8")
    try:
        run_dataset("demo", contexts=ctx, configs=cfg, events=EVENTS, data_root=data,
                    output=tmp_path / "out", log=lambda *a: None)
        raise AssertionError("an edited context must be refused until rehash-context is run")
    except ValueError as e:
        assert "SHA-256" in str(e)
    rehash("demo", ctx, log=lambda *a: None)
    res = run_dataset("demo", contexts=ctx, configs=cfg, events=EVENTS, data_root=data,
                      output=tmp_path / "out", log=lambda *a: None)
    assert res["full"]["status"] == "complete"


def test_run_all_skips_datasets_without_data(tmp_path):
    cfg, ctx, data = _setup(tmp_path)
    res = run_all(contexts=ctx, configs=cfg, events=EVENTS, data_root=data, output=tmp_path / "out",
                  log=lambda *a: None)
    assert all(v["_dataset"]["status"] == "no_data" for v in res.values())
    assert set(res) == set(dataset_keys(cfg))
