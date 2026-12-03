"""Kiểm thử danh mục chuỗi và logic trang So sánh (không cần Streamlit). Chạy: python -m pytest tests -q"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rs_app"))

from src import macro_catalog as C  # noqa: E402
from src import macro_compare as M  # noqa: E402


def _days(n, start="2024-01-01"):
    return pd.bdate_range(start, periods=n)


@pytest.fixture
def stocks():
    rows = []
    for t, ind, drift in [("AAA", "Ngân hàng", 0.01), ("BBB", "Ngân hàng", 0.0), ("CCC", "Thép", -0.01)]:
        px = 100.0
        for d in _days(60):
            px *= 1 + drift
            rows.append({"date": d, "ticker": t, "close": px, "industry": ind})
    return pd.DataFrame(rows)


def test_industry_index_equal_weight(stocks):
    ind = C.build_industry_indices(stocks)
    assert set(ind) == {"Ngân hàng", "Thép", "__ALL__"}
    bank = ind["Ngân hàng"]
    assert bank.iloc[0] == 100
    # ngày đầu tiên không có lợi suất (NaN) nên không tính; sau 59 ngày trung bình +1% và 0% -> ~ +0,5%/ngày
    assert bank.iloc[-1] == pytest.approx(100 * 1.005 ** 59, rel=1e-3)
    assert ind["Thép"].iloc[-1] < 100


def test_industry_index_clips_bad_tick():
    d = _days(10)
    px = [100, 100, 100, 1000, 100, 100, 100, 100, 100, 100]
    df = pd.DataFrame({"date": d, "ticker": "X", "close": px, "industry": "I"})
    s = C.build_industry_indices(df)["I"]
    assert s.max() < 120          # nến lỗi +900% bị kẹp ở +15%


def test_catalog_classification_and_dedup():
    macro = {"series": {
        "DXY": {"label": "DXY", "group": "Tỷ giá & Dollar", "freq": "daily", "values": [["2024-01-02", 1, 2, 1, 1.5], ["2024-01-03", 1, 2, 1, 1.6]]},
        "GOLD_WORLD": {"label": "Vàng", "group": "Hàng hóa", "freq": "daily", "values": [["2024-01-02", 1, 2, 1, 2000], ["2024-01-03", 1, 2, 1, 2010]]},
        "US10Y": {"label": "US10Y FRED", "group": "x", "freq": "daily", "values": [["2024-01-02", 4.0], ["2024-01-03", 4.1]]},
        "CPI_US": {"label": "CPI", "group": "Lạm phát", "freq": "monthly", "values": [["2024-01-01", 3.0], ["2024-02-01", 3.1]]},
    }}
    bonds = {"series_10y": {"US10Y": {"label": "Mỹ", "data": [["2024-01-07", 4.0], ["2024-01-14", 4.2]]}}}
    cat = C.build_catalog(macro=macro, bonds=bonds)
    assert cat.meta["macro:DXY"].cat == C.CAT_FX
    assert cat.meta["macro:GOLD_WORLD"].cat == C.CAT_COMMODITY
    assert "macro:US10Y" not in cat.meta                      # bỏ bản FRED, giữ bản TradingView
    assert cat.meta["bond:US10Y"].kind == C.KIND_RATE and cat.meta["bond:US10Y"].freq == "W"
    assert cat.meta["macro:CPI_US"].cat == C.CAT_MACRO and cat.meta["macro:CPI_US"].freq == "M"
    assert cat.get("macro:DXY").iloc[-1] == 1.6               # lấy cột close của nến OHLC


def test_catalog_resolve_pattern(stocks):
    cat = C.build_catalog(stocks=stocks)
    assert cat.resolve(["ind:Ngân*", "ind:khong-co", "stk:AAA", "stk:AAA"]) == ["ind:Ngân hàng", "stk:AAA"]
    assert len(cat.get("stk:AAA")) == 60


def test_align_keeps_daily_calendar_and_limits_ffill():
    d = _days(30)
    daily = pd.Series(np.arange(30, dtype=float) + 1, index=d)
    weekly = pd.Series([10.0, 11.0, 12.0, 13.0, 14.0, 15.0], index=pd.date_range("2024-01-05", periods=6, freq="W-FRI"))
    df = M.align({"a": daily, "w": weekly}, {"a": "D", "w": "W"})
    assert list(df.index) == list(d[d >= pd.Timestamp("2024-01-05")])     # bắt đầu ở ngày bắt đầu chung muộn nhất
    assert df["w"].notna().all()
    # chuỗi tuần chỉ được kéo dài tối đa FFILL_LIMIT["W"] ngày; đoạn sau điểm cuối cùng bị cắt
    long = pd.Series(np.arange(60, dtype=float) + 1, index=_days(60))
    df2 = M.align({"a": long, "w": weekly}, {"a": "D", "w": "W"})
    assert df2["w"].isna().iloc[-1]


def test_align_all_weekly_no_daily_series():
    w1 = pd.Series([1.0, 2.0, 3.0], index=pd.date_range("2024-01-07", periods=3, freq="W"))
    w2 = pd.Series([4.0, 5.0, 6.0], index=pd.date_range("2024-01-07", periods=3, freq="W"))
    df = M.align({"a": w1, "b": w2}, {"a": "W", "b": "W"})
    assert list(df.columns) == ["a", "b"] and len(df) == 3 and df.notna().all().all()


def test_align_end_and_start_window():
    s = pd.Series(np.arange(100, dtype=float) + 1, index=_days(100))
    df = M.align({"a": s}, {"a": "D"}, start=s.index[50], end=s.index[80])
    assert df.index[0] == s.index[50] and df.index[-1] == s.index[80]


def test_transform_modes():
    d = _days(5)
    df = pd.DataFrame({"a": [10.0, 11, 12, 13, 14], "neg": [-1.0, 0, 1, 2, 3]}, index=d)
    n, w = M.transform(df, M.MODE_NORM)
    assert n["a"].iloc[0] == 100 and n["a"].iloc[-1] == 140
    assert "neg" not in n.columns and any("neg" in x for x in w)
    z, _ = M.transform(df, M.MODE_Z)
    assert z["a"].mean() == pytest.approx(0, abs=1e-9) and z["a"].std() == pytest.approx(1)
    raw, _ = M.transform(df, M.MODE_RAW)
    pd.testing.assert_frame_equal(raw, df)
    const = pd.DataFrame({"c": [5.0] * 5}, index=d)
    z2, w2 = M.transform(const, M.MODE_Z)
    assert z2.empty and w2


def test_auto_left_axis():
    d = _days(5)
    df = pd.DataFrame({"vn": [1200.0] * 5, "spx": [5000.0] * 5, "yld": [4.0] * 5}, index=d)
    assert M.auto_left_axis(df) == ["vn", "spx"]


def test_ratio_spread_and_describe():
    d = _days(4)
    a = pd.Series([10.0, 20, 30, 40], index=d)
    b = pd.Series([5.0, 5, 0, 10], index=d)
    r = M.ratio(a, b)
    assert list(r.index) == [d[0], d[1], d[3]]       # mẫu = 0 bị loại
    assert M.spread(a, b).iloc[-1] == 30
    desc = M.describe_level(pd.Series([1.0, 2.0, 3.0, 4.0]))
    assert desc["last"] == 4 and desc["pct_rank"] == 100


def test_corr_frequency_and_changes():
    assert M.corr_frequency(["D", "D"], "Ngày") == ("Ngày", None)
    assert M.corr_frequency(["D", "W"], "Ngày")[0] == "Tuần"
    assert M.corr_frequency(["D", "M"], "Ngày")[0] == "Tháng"
    d = _days(10)
    df = pd.DataFrame({"px": np.linspace(100, 110, 10), "y": np.linspace(4, 4.9, 10)}, index=d)
    ch = M.changes(df, {"px": C.KIND_LEVEL, "y": C.KIND_RATE}, "Ngày")
    assert ch["y"].iloc[1] == pytest.approx(0.1)               # lãi suất: thay đổi tuyệt đối
    assert ch["px"].iloc[1] == pytest.approx(10 / 9 / 100, rel=1e-3)


def test_rolling_corr_lead():
    rng = np.random.default_rng(0)
    d = _days(200)
    x = pd.Series(rng.normal(size=200), index=d)
    ch = pd.DataFrame({"base": x.shift(1).fillna(0), "other": x})      # other đi trước base 1 kỳ
    c0 = M.rolling_corr(ch, "base", 60, lead=0)["other"].dropna().mean()
    c1 = M.rolling_corr(ch, "base", 60, lead=1)["other"].dropna().mean()
    assert c1 > 0.9 > abs(c0)


def test_perf_level_and_rate():
    d = pd.bdate_range("2023-06-01", "2024-06-03")
    s = pd.Series(np.linspace(100, 150, len(d)), index=d)
    p = M.perf(s, C.KIND_LEVEL, "D")
    assert p["Đơn vị Δ"] == "%" and p["1 năm"] > 0 and p["YTD"] > 0 and p["1 ngày"] > 0
    y = pd.Series(np.linspace(3, 4, len(d)), index=d)
    q = M.perf(y, C.KIND_RATE, "W")
    assert q["Đơn vị Δ"] == "điểm %" and q["1 ngày"] is None and q["1 tháng"] == pytest.approx(
        y.iloc[-1] - y[y.index <= d[-1] - pd.DateOffset(months=1)].iloc[-1])


def test_real_data_catalog_if_present():
    """Chạy trên dữ liệu thật của repo nếu có (bỏ qua khi thiếu file)."""
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    need = ["macro_data.json", "bond_yields.json", "world_indices.json"]
    if not all(os.path.exists(os.path.join(root, n)) for n in need):
        pytest.skip("không có file dữ liệu")
    load = lambda n: json.load(open(os.path.join(root, n), encoding="utf-8"))  # noqa: E731
    cat = C.build_catalog(load("macro_data.json"), load("bond_yields.json"), load("world_indices.json"))
    assert len(cat.keys(C.CAT_BOND)) == 27 and len(cat.keys(C.CAT_EQUITY)) >= 23
    assert "macro:GOLD_WORLD" in cat.meta and "bond:US10Y" in cat.meta
    for k in cat.keys():
        s = cat.get(k)
        assert s.index.is_monotonic_increasing and not s.index.has_duplicates and s.notna().all()
