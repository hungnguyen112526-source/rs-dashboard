"""Kiểm thử khung chỉ báo + plugin mẫu (không cần Streamlit/Redis). Chạy: python -m pytest tests -q"""
import os
import sys
import textwrap

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rs_app"))

from src import indicators as I  # noqa: E402


@pytest.fixture
def ohlcv():
    idx = pd.date_range("2025-01-01", periods=300, freq="B")
    rng = np.random.default_rng(7)
    c = pd.Series(100 + rng.normal(0, 1.2, 300).cumsum(), index=idx)
    return pd.DataFrame({"open": c.shift(1).bfill(), "high": c + 1, "low": c - 1, "close": c,
                         "volume": rng.integers(1_000, 9_000, 300).astype(float)})


@pytest.fixture
def vn(ohlcv):
    return pd.DataFrame({"close": ohlcv["close"] * 12})


def test_builtin_plugins_registered():
    assert {"sma", "ema", "bb", "rsi", "macd", "supertrend", "rs_line"} <= set(I.REGISTRY)
    assert not I.LOAD_ERRORS, I.LOAD_ERRORS


@pytest.mark.parametrize("pid", ["sma", "ema", "bb", "rsi", "macd", "supertrend", "rs_line"])
def test_every_builtin_computes(pid, ohlcv, vn):
    out = I.compute(I.make_plugin_spec(pid, {}), ohlcv, vn)
    assert out.lines and all(isinstance(l.series, pd.Series) and len(l.series) == len(ohlcv) for l in out.lines)
    assert any(l.series.notna().any() for l in out.lines)
    assert not any(np.isinf(l.series.dropna()).any() for l in out.lines)


def test_sma_matches_pandas_and_label(ohlcv):
    out = I.compute(I.make_plugin_spec("sma", {"period": 10}), ohlcv)
    pd.testing.assert_series_equal(out.lines[0].series, ohlcv["close"].rolling(10).mean(), check_names=False)
    assert out.label == "SMA (10)" and out.placement == "overlay"


def test_params_are_clamped_and_unknown_dropped(ohlcv):
    spec = I.make_plugin_spec("sma", {"period": 99999, "evil": "x"})
    assert spec["params"] == {"period": 500}
    assert I.make_plugin_spec("sma", {"period": "abc"})["params"] == {"period": 20}


def test_rsi_range_and_levels(ohlcv):
    out = I.compute(I.make_plugin_spec("rsi", {}), ohlcv)
    assert out.lines[0].series.dropna().between(0, 100).all() and out.lines[0].levels == (30, 70)


def test_macd_has_hist_and_validates_params(ohlcv):
    out = I.compute(I.make_plugin_spec("macd", {}), ohlcv)
    assert [l.kind for l in out.lines] == ["line", "line", "hist"]
    with pytest.raises(I.IndicatorError):
        I.compute(I.make_plugin_spec("macd", {"fast": 50, "slow": 20}), ohlcv)     # nhanh >= chậm


def test_supertrend_segments_do_not_overlap(ohlcv):
    out = I.compute(I.make_plugin_spec("supertrend", {}), ohlcv)
    up, dn = out.lines[0].series, out.lines[1].series
    assert not (up.notna() & dn.notna()).any() and up.notna().any() and dn.notna().any()


def test_rs_line_needs_vnindex(ohlcv, vn):
    with pytest.raises(I.IndicatorError):
        I.compute(I.make_plugin_spec("rs_line", {}), ohlcv, None)
    out = I.compute(I.make_plugin_spec("rs_line", {"base": 100}), ohlcv, vn)
    assert out.lines[0].series.dropna().iloc[0] == pytest.approx(100)


def test_vnindex_alignment_handles_time_of_day(ohlcv):
    d = ohlcv.copy()
    d.index = d.index + pd.Timedelta(hours=7)            # dữ liệu thật có giờ 07:00
    vn7 = pd.DataFrame({"close": ohlcv["close"] * 10})  # VN-Index không có giờ
    out = I.compute(I.make_formula_spec("RS", "close / vnindex", "#2962FF", "pane"), d, vn7)
    assert out.lines[0].series.round(6).eq(0.1).all()


def test_formula_spec_and_errors(ohlcv):
    out = I.compute(I.make_formula_spec("Lệch MA", "close - SMA(close,20)", "#ff0000", "overlay"), ohlcv)
    assert out.placement == "overlay" and out.lines[0].color == "#ff0000"
    with pytest.raises(I.IndicatorError):
        I.make_formula_spec("x", "__import__('os')", "#ff0000", "pane")
    with pytest.raises(I.IndicatorError):
        I.compute(I.make_formula_spec("x", "close / vnindex", "#ff0000", "pane"), ohlcv, None)


def test_bad_color_falls_back(ohlcv):
    s = I.make_formula_spec("x", "close", "red; evil", "pane")
    assert s["color"] == I.PALETTE[0]


def test_disabled_and_missing_plugin(ohlcv):
    with pytest.raises(I.IndicatorError):
        I.compute(I.make_plugin_spec("sma", {}), ohlcv, disabled={"sma"})
    with pytest.raises(I.IndicatorError):
        I.compute({"kind": "plugin", "plugin": "khong_co"}, ohlcv)


def test_sanitize_drops_garbage_and_caps():
    raw = [{"kind": "formula", "name": "a", "expr": "close", "color": "#112233", "placement": "pane"}] * 12
    raw += ["junk", {"kind": "formula", "expr": "evil.__class__"}, {"kind": "zzz"}, None]
    out = I.sanitize(raw)
    assert len(out) == I.MAX_USER_INDICATORS and len({s["id"] for s in out}) == len(out)
    assert I.sanitize("not a list") == []


def test_broken_plugin_is_skipped_and_good_one_loads(tmp_path):
    (tmp_path / "c_bad.py").write_text("raise RuntimeError('boom')\n")
    (tmp_path / "a_good.py").write_text(textwrap.dedent("""
        from src.indicators import indicator
        @indicator("tmp_good", "Tạm", placement="pane")
        def f(df, vn):
            return df["close"] * 2
    """))
    (tmp_path / "b_dup.py").write_text(textwrap.dedent("""
        from src.indicators import indicator
        @indicator("tmp_good", "Trùng")
        def g(df, vn):
            return df["close"]
    """))
    try:
        I.load_plugins(tmp_path, reset=False)
        assert "tmp_good" in I.REGISTRY and I.REGISTRY["tmp_good"].name == "Tạm"
        assert any("c_bad.py" in e for e in I.LOAD_ERRORS) and any("b_dup.py" in e for e in I.LOAD_ERRORS)
    finally:
        I.REGISTRY.pop("tmp_good", None)
        I.LOAD_ERRORS[:] = [e for e in I.LOAD_ERRORS if not e.startswith(("c_bad.py", "b_dup.py"))]


def test_plugin_crash_becomes_friendly_error(ohlcv):
    def boom(df, vn):
        raise KeyError("x")
    I.REGISTRY["tmp_boom"] = I.IndicatorDef("tmp_boom", "Boom", boom)
    try:
        with pytest.raises(I.IndicatorError) as e:
            I.compute({"kind": "plugin", "plugin": "tmp_boom"}, ohlcv)
        assert "Boom" in str(e.value)
    finally:
        I.REGISTRY.pop("tmp_boom", None)
