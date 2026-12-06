"""Shared helpers for credit-risk scripts (period handling, IO paths)."""
import argparse, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
P = ROOT / "data/processed"


def setup():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", required=True, help="YYYY-MM = month of distribution date")
    a = ap.parse_args()
    out = ROOT / "findings" / a.period / "credit-risk" / "tables"
    out.mkdir(parents=True, exist_ok=True)
    return a.period, out


def load(name):
    return pd.read_csv(P / name)


def upto(df, period, col="distribution_date"):
    """Rows with distribution month <= period."""
    return df[df[col].str[:7] <= period].copy()


def positions():
    return pd.read_csv(ROOT / "data/static/positions.csv")


def save(df, out, name):
    df.to_csv(out / name, index=False)
    print("wrote", out / name, df.shape)
