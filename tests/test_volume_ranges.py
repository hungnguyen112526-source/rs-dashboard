"""Kiểm thử chỉ báo Volume Ranges (plugin) + các kiểu đường mới của khung chỉ báo (cột đơn sắc, area, nhãn giá trị cuối)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rs_app"))

from src import indicators as I  # noqa: E402

def _fn():
    return I.REGISTRY["volume_ranges"].fn


def _mod():
    """Plugin được nạp động (không nằm trong sys.modules): lấy hàm phụ từ không gian tên của chính hàm chỉ báo."""
    import types
    return types.SimpleNamespace(**{k: v for k, v in _fn().__globals__.items() if k in ("moving_average", "classify")})


def _df(vols):
    idx = pd.date_range("2025-01-01", periods=len(vols), freq="B")
    c = pd.Series(np.linspace(10, 20, len(vols)), index=idx)
    return pd.DataFrame({"open": c, "high": c + 1, "low": c - 1, "close": c, "volume": np.asarray(vols, float)}, index=idx)


def test_plugin_registered_without_errors():
    assert "volume_ranges" in I.REGISTRY
    assert not I.LOAD_ERRORS, I.LOAD_ERRORS
    d = I.REGISTRY["volume_ranges"]
    assert d.category == "Khối lượng" and d.placement == "volume"


def test_sma_thresholds_and_colors_at_boundaries():
    m = _mod()
    # SMA(4): 3 nến đầu chưa đủ; nến 4 có MA = 100; MA của nến 5 = (100+100+100+x)/4...
    v = pd.Series([100, 100, 100, 100, 49.9, 50.0, 149.9, 150.0, 299.9, 300.0], dtype=float)
    ma = pd.Series(100.0, index=v.index).where(v.index >= 3)         # MA cố định = 100 để kiểm ranh giới
    code = m.classify(v, ma, 0.5, 1.5, 3.0)
    # 3 nến đầu: MA NaN -> -1;  100 -> TB;  49.9 -> thấp;  50 -> TB (>= 0,5×);  149.9 -> TB;  150 -> cao (>= 1,5×);  299.9 -> cao;  300 -> cực đại
    assert code.tolist() == [-1, -1, -1, 1, 0, 1, 1, 2, 2, 3]


def test_missing_volume_is_unclassified():
    m = _mod()
    v = pd.Series([100.0, np.nan, 100.0])
    assert m.classify(v, pd.Series(100.0, index=v.index), .5, 1.5, 3).tolist() == [1, -1, 1]


def test_moving_averages_match_hand_calculation():
    m = _mod()
    v = pd.Series([1.0, 2, 3, 4, 5, 6])
    assert m.moving_average(v, 3, "SMA").tolist()[2:] == [2.0, 3.0, 4.0, 5.0]
    wma = m.moving_average(v, 3, "WMA")
    assert wma.iloc[2] == pytest.approx((1 * 1 + 2 * 2 + 3 * 3) / 6) and wma.iloc[:2].isna().all()
    rma = m.moving_average(v, 3, "RMA")                     # hạt giống = SMA(3) = 2 tại nến thứ 3, rồi (x + 2·prev)/3
    assert rma.iloc[2] == pytest.approx(2.0) and rma.iloc[3] == pytest.approx((4 + 2 * 2.0) / 3)
    ema = m.moving_average(v, 3, "EMA")                     # hệ số 0,5, hạt giống = giá trị đầu; chỉ hiện từ nến thứ 3
    assert ema.iloc[:2].isna().all() and ema.iloc[2] == pytest.approx(0.5 * 3 + 0.5 * (0.5 * 2 + 0.5 * 1.0))


def test_compute_outputs_expected_lines_and_kinds():
    rng = np.random.default_rng(3)
    df = _df(rng.integers(1_000, 9_000, 120))
    out = I.compute(I.make_plugin_spec("volume_ranges", {}), df, None)
    assert out.label == "Volume Ranges (30)" and out.placement == "volume"
    names = [l.name for l in out.lines]
    assert names[:2] == ["Ngưỡng cực đại", "Ngưỡng cao"]        # vùng tô vẽ trước để nằm dưới cột
    kinds = {l.name: l.kind for l in out.lines}
    assert kinds["Ngưỡng cực đại"] == kinds["Ngưỡng cao"] == "area"
    assert kinds["KL cao"] == kinds["KL đột biến"] == "hist_c" and kinds["Ngưỡng thấp"] == "line"
    assert {l.name for l in out.lines if l.label} >= {"Ngưỡng cực đại", "Ngưỡng cao", "Ngưỡng tham chiếu", "Ngưỡng thấp"}
    col = {l.name: l.color for l in out.lines}
    assert col["KL rất thấp"].lower() == "#f23645" and col["KL đột biến"].lower() == "#2196f3"


def test_bars_partition_all_volume_exactly_once():
    rng = np.random.default_rng(5)
    df = _df(rng.integers(100, 100_000, 200))
    out = {l.name: l.series for l in I.compute(I.make_plugin_spec("volume_ranges", {"length": 20}), df, None).lines}
    bars = pd.concat([out[k] for k in ("KL rất thấp", "KL trung bình", "KL cao", "KL đột biến", "KL chưa đủ MA")], axis=1)
    assert (bars.notna().sum(axis=1) == 1).all()             # mỗi nến thuộc đúng một nhóm màu
    assert np.allclose(bars.sum(axis=1), df["volume"])       # tổng các nhóm = khối lượng gốc
    assert out["KL chưa đủ MA"].notna().sum() == 19          # n-1 nến đầu chưa có MA
    assert out["Ngưỡng cực đại"].iloc[25] == pytest.approx(3.0 * out["Ngưỡng tham chiếu"].iloc[25])
    assert out["Ngưỡng thấp"].iloc[25] == pytest.approx(0.5 * out["Ngưỡng tham chiếu"].iloc[25])


def test_misordered_thresholds_are_clamped():
    df = _df(np.full(60, 1000.0))
    out = {l.name: l.series for l in I.compute(
        I.make_plugin_spec("volume_ranges", {"low": 2.0, "high": 1.0, "ext": 0.5}), df, None).lines}
    last = lambda k: out[k].iloc[-1]                          # noqa: E731
    assert last("Ngưỡng thấp") <= last("Ngưỡng cao") <= last("Ngưỡng cực đại")


def test_zero_and_all_nan_volume_do_not_crash():
    df = _df(np.zeros(50))
    I.compute(I.make_plugin_spec("volume_ranges", {}), df, None)          # MA = 0: mọi nến 'cực đại' hay 'thấp' đều không lỗi
    df2 = _df(np.full(50, np.nan))
    with pytest.raises(I.IndicatorError):
        I.compute(I.make_plugin_spec("volume_ranges", {}), df2, None)
