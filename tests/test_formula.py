"""Kiểm thử bộ đánh giá công thức chỉ báo (không cần Streamlit/Redis). Chạy: python -m pytest tests -q"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rs_app"))

from src import formula as F  # noqa: E402


@pytest.fixture
def env():
    idx = pd.date_range("2026-01-01", periods=120, freq="B")
    rng = np.random.default_rng(1)
    close = pd.Series(100 + rng.normal(0, 1, 120).cumsum(), index=idx)
    return {"open": close.shift(1).bfill(), "high": close + 1, "low": close - 1, "close": close,
            "volume": pd.Series(rng.integers(1_000, 9_000, 120).astype(float), index=idx),
            "vnindex": close * 10}


def test_basic_math_matches_pandas(env):
    r = F.eval_formula("SMA(close,20) - SMA(close,50)", env)
    exp = env["close"].rolling(20).mean() - env["close"].rolling(50).mean()
    pd.testing.assert_series_equal(r, exp, check_names=False)


def test_case_insensitive_and_spaces(env):
    a = F.eval_formula("sma( CLOSE , 5 )", env)
    b = F.eval_formula("SMA(close,5)", env)
    pd.testing.assert_series_equal(a, b)


def test_rsi_in_range_and_ratio(env):
    r = F.eval_formula("RSI(close,14)", env).dropna()
    assert len(r) > 0 and r.between(0, 100).all()
    assert F.eval_formula("close / vnindex", env).round(6).eq(0.1).all()


def test_compare_gives_zero_one(env):
    r = F.eval_formula("close > SMA(close,10)", env)
    assert set(r.dropna().unique()) <= {0.0, 1.0}


def test_scalar_result_broadcasts(env):
    r = F.eval_formula("5", env)
    assert len(r) == 120 and (r == 5).all()


def test_division_by_zero_becomes_nan(env):
    env["volume"] = env["volume"] * 0
    with pytest.raises(F.FormulaError):
        F.eval_formula("close / volume", env)            # toàn bộ là inf -> NaN -> rỗng


@pytest.mark.parametrize("src", [
    "__import__('os').system('id')",
    "close.__class__",
    "close[0]",
    "(lambda: 1)()",
    "[1,2,3]",
    "'abc'",
    "True",
    "close ** 2",
    "close % 2",
    "1 < 2 < 3",
    "close if 1 else 2",
    "SMA(close, period=5)",
    "SMA(close, close)",
    "SMA(close, 2.5)",
    "SMA(close, -3)",
    "SMA(close, 0)",
    "SMA(close, 501)",
    "SMA(close)",
    "ABS(close, 2)",
    "unknownfunc(close)",
    "clse",
    "1e999",
    "10000000000 * close",
    "SMA(*[close,5])",
    "",
    "   ",
    "(((",
    "close +",
    "a" * 301,
    "x = 1",
    "not close",
])
def test_rejects_unsafe_or_invalid(src, env):
    with pytest.raises(F.FormulaError):
        F.eval_formula(src, env)


def test_too_many_nodes_and_too_deep(env):
    with pytest.raises(F.FormulaError):
        F.eval_formula("+".join(["close"] * 50), env)       # > 80 nút
    deep = "close"
    for _ in range(10):
        deep = f"ABS({deep})"
    with pytest.raises(F.FormulaError):
        F.eval_formula(deep, env)


def test_error_messages_are_vietnamese_with_hint(env):
    with pytest.raises(F.FormulaError) as e:
        F.eval_formula("clse - 1", env)
    assert "close" in str(e.value)
    with pytest.raises(F.FormulaError) as e:
        F.eval_formula("SMAA(close, 5)", env)
    assert "SMA" in str(e.value)


def test_missing_vnindex_reports_cleanly(env):
    env.pop("vnindex")
    with pytest.raises(F.FormulaError) as e:
        F.eval_formula("close / vnindex", env)
    assert "vnindex" in str(e.value)
    assert F.uses_vnindex("close / vnindex") and not F.uses_vnindex("close")


def test_validate_without_data():
    F.validate("RSI(close,14)")
    with pytest.raises(F.FormulaError):
        F.validate("open.x")


def test_examples_are_all_valid(env):
    for src, _ in F.EXAMPLES:
        assert F.eval_formula(src, env).notna().any(), src
