"""Kiểm thử chỉ báo mới (Giai đoạn 1–3): kiểu tham số, màu từng đường, vùng tô, hình vẽ, SMC, ZigZag."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rs_app"))

from src import indicators as I  # noqa: E402


@pytest.fixture
def ohlcv():
    idx = pd.date_range("2022-01-03", periods=900, freq="B")
    rng = np.random.default_rng(11)
    c = pd.Series(100 + rng.normal(0, 1.5, 900).cumsum() + 8 * np.sin(np.arange(900) / 40), index=idx).clip(lower=5)
    o = c.shift(1).bfill()
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + rng.uniform(0.1, 1.2, 900),
                         "low": np.minimum(o, c) - rng.uniform(0.1, 1.2, 900), "close": c,
                         "volume": rng.integers(1_000, 9_000, 900).astype(float)})


@pytest.fixture
def vn(ohlcv):
    return pd.DataFrame({"close": ohlcv["close"] * 12})


NEW = ["wma", "hma", "ma_triple", "adx", "ichimoku", "psar", "mansfield", "stoch", "stochrsi", "cci", "willr", "roc",
       "obv", "cmf", "mfi", "adline", "vwap", "atr", "keltner", "donchian", "bbpb"]


def test_no_load_errors_and_all_new_registered():
    assert not I.LOAD_ERRORS, I.LOAD_ERRORS
    assert set(NEW) | {"smc", "zigzag"} <= set(I.REGISTRY)


@pytest.mark.parametrize("pid", NEW)
def test_new_indicators_compute(pid, ohlcv, vn):
    out = I.compute(I.make_plugin_spec(pid, {}), ohlcv, vn)
    assert out.lines and any(l.series.notna().sum() > 50 for l in out.lines)
    assert not any(np.isinf(l.series.dropna()).any() for l in out.lines)


def test_formulas_match_pandas(ohlcv, vn):
    c, h, l = ohlcv["close"], ohlcv["high"], ohlcv["low"]
    w = np.arange(1, 21)
    wma = I.compute(I.make_plugin_spec("wma", {"period": 20}), ohlcv, vn).lines[0].series
    assert wma.iloc[-1] == pytest.approx(np.dot(c.iloc[-20:], w) / w.sum())
    k = ((c - l.rolling(14).min()) / (h.rolling(14).max() - l.rolling(14).min()) * 100).rolling(3).mean()
    st = I.compute(I.make_plugin_spec("stoch", {}), ohlcv, vn).lines[0].series
    assert np.allclose(st.dropna(), k.dropna())
    obv = I.compute(I.make_plugin_spec("obv", {}), ohlcv, vn).lines[0].series
    assert obv.iloc[-1] == pytest.approx((np.sign(c.diff().fillna(0)) * ohlcv["volume"]).sum())
    pb = I.compute(I.make_plugin_spec("bbpb", {}), ohlcv, vn).lines[0].series
    m, sd = c.rolling(20).mean(), c.rolling(20).std()
    assert pb.iloc[-1] == pytest.approx((c.iloc[-1] - (m - 2 * sd).iloc[-1]) / (4 * sd.iloc[-1]))
    rng_ = (h - l).rolling(1).mean()
    assert rng_.notna().all()


def test_bounded_oscillators(ohlcv, vn):
    for pid in ("stoch", "willr", "mfi", "stochrsi"):
        for ln in I.compute(I.make_plugin_spec(pid, {}), ohlcv, vn).lines:
            s = ln.series.dropna()
            assert s.min() >= -100.001 and s.max() <= 100.001, pid


def test_psar_sides(ohlcv, vn):
    out = I.compute(I.make_plugin_spec("psar", {}), ohlcv, vn)
    up, dn = out.lines[0].series, out.lines[1].series
    assert (up.notna() & dn.notna()).sum() == 0                 # mỗi nến chỉ nằm một phía
    assert (up.dropna() <= ohlcv["high"].reindex(up.dropna().index) + 1e-9).all()
    assert [l.style for l in out.lines] == ["dots", "dots"]


def test_bollinger_per_line_colors_and_fill(ohlcv, vn):
    spec = I.make_plugin_spec("bb", {})
    out = I.compute(spec, ohlcv, vn)
    cols = [l.color for l in out.lines]
    assert cols[0] == cols[2] != cols[1]                        # hai biên cùng màu, đường giữa khác
    assert out.fills and out.fills[0]["a"] == "Trên" and out.fills[0]["b"] == "Dưới"
    spec["styles"] = {"0": {"color": "#112233", "width": 3, "style": "dashed"}, "2": {"color": "#445566"}}
    out = I.compute(spec, ohlcv, vn)
    assert out.lines[0].color == "#112233" and out.lines[0].width == 3 and out.lines[0].style == "dashed"
    assert out.lines[2].color == "#445566" and out.lines[1].color == cols[1]
    assert out.fills[0]["color"].startswith("rgba(17,34,51")    # nền tô theo màu biên trên mới


def test_legacy_color_only_for_single_line(ohlcv, vn):
    sp = I.make_plugin_spec("sma", {}, "#abcdef")
    assert I.compute(sp, ohlcv, vn).lines[0].color == "#abcdef"
    bb = I.make_plugin_spec("bb", {}, "#abcdef")
    assert "#abcdef" not in [l.color for l in I.compute(bb, ohlcv, vn).lines]


def test_clean_styles_rejects_garbage():
    s = I.clean_styles({"0": {"color": "red", "width": 99, "style": "zigzag"}, "x": {"color": "#fff000"},
                        "1": {"color": "#00ff00", "width": 0.1, "style": "dots"}, "2": "no"})
    assert s == {"0": {"width": 5.0}, "1": {"color": "#00ff00", "width": 0.5, "style": "dots"}}


def test_sanitize_keeps_styles(ohlcv):
    sp = I.make_plugin_spec("bb", {})
    sp["styles"] = {"0": {"color": "#112233"}, "9": {"color": "#zzzzzz"}}
    out = I.sanitize([sp])
    assert out[0]["styles"] == {"0": {"color": "#112233"}}


def test_param_kinds_clean():
    assert I.Bool(True).clean("false") is False and I.Bool(False).clean(1) is True
    c = I.Choice("a", ("a", "b"))
    assert c.clean("b") == "b" and c.clean("zzz") == "a"
    k = I.Color("#112233")
    assert k.clean("#abcdef") == "#abcdef" and k.clean("javascript:1") == "#112233"
    n = I.Num(10, 2, 20, 1)
    assert n.clean(99) == 20 and n.clean("x") == 10


def test_ichimoku_cloud_fill_and_shift(ohlcv, vn):
    out = I.compute(I.make_plugin_spec("ichimoku", {}), ohlcv, vn)
    f = out.fills[0]
    assert f["up"] and f["down"]
    by = {l.name: l.series for l in out.lines}
    assert by["Senkou A"].iloc[:26 + 25].isna().all()           # mây dịch 26 phiên nên đầu chuỗi trống
    assert by["Chikou"].iloc[-26:].isna().all()                 # đường trễ dịch ngược 26 phiên


# ------------------------------------------------------------------ ZigZag
def test_zigzag_alternates_and_respects_deviation(ohlcv):
    zigzag_pivots = I.REGISTRY["smc"].fn.__globals__["zigzag_pivots"]       # plugin được nạp động, không import trực tiếp
    piv = zigzag_pivots(ohlcv, 5.0, 10, project=False)
    assert len(piv) > 5
    types = [p[2] for p in piv]
    assert all(a != b for a, b in zip(types, types[1:]))          # xen kẽ đỉnh/đáy
    for a, b in zip(piv, piv[1:]):
        assert abs(b[1] - a[1]) / a[1] * 100 >= 5.0 - 1e-9
    for i, p, t in piv:                                            # mỗi pivot là cực trị trong cửa sổ 2*depth+1
        w = ohlcv.iloc[max(0, i - 10): i + 11]
        assert p == (w["high"].max() if t == "H" else w["low"].min())


def test_zigzag_output_segments(ohlcv, vn):
    out = I.compute(I.make_plugin_spec("zigzag", {"deviation": 4}), ohlcv, vn)
    assert out.lines == [] and len(out.shapes["segments"]) >= 5
    s = out.shapes["segments"][0]
    assert s["t1"] < s["t2"] and s["style"] == "solid"


# ------------------------------------------------------------------ SMC
def test_smc_structure_levels_are_real_pivots(ohlcv, vn):
    out = I.compute(I.make_plugin_spec("smc", {"lookback": 900}), ohlcv, vn)
    sh = out.shapes
    assert sh["segments"] and sh["labels"] and sh["boxes"]
    levels = set(np.round(ohlcv["high"], 4)) | set(np.round(ohlcv["low"], 4))
    tags = [x for x in sh["labels"] if x["text"] in ("BOS", "CHoCH")]
    assert tags
    for s in sh["segments"]:
        if s["style"] in ("solid", "dashed") and s["ext"] == 0:    # nét cấu trúc: giá phải trùng một đỉnh/đáy thật
            assert round(s["p1"], 4) in levels and s["p1"] == s["p2"]
            assert s["t1"] <= s["t2"]
    assert {x["text"] for x in tags} <= {"BOS", "CHoCH"}


def test_smc_bullish_break_closes_above_level(ohlcv, vn):
    out = I.compute(I.make_plugin_spec("smc", {"lookback": 900, "show_internal": False, "int_ob": False, "eq": False, "show_hl": False}),
                    ohlcv, vn)
    close = ohlcv["close"]
    bull = I.REGISTRY["smc"].params["bull_color"].default
    n = 0
    for s in out.shapes["segments"]:
        t2 = pd.Timestamp(s["t2"])
        if s["color"] == bull:                                     # nét tăng: nến cuối của nét phải đóng cửa trên mức
            assert close.loc[t2] > s["p1"] and close.shift(1).loc[t2] <= s["p1"]
            n += 1
        else:
            assert close.loc[t2] < s["p1"] and close.shift(1).loc[t2] >= s["p1"]
    assert n > 0


def test_smc_options_toggle_shapes(ohlcv, vn):
    base = {"lookback": 900, "show_internal": False, "show_swing": False, "show_hl": False, "int_ob": False, "eq": False}
    out = I.compute(I.make_plugin_spec("smc", {**base, "premium": True}), ohlcv, vn)
    assert {x["text"] for x in out.shapes["labels"]} >= {"Premium", "Equilibrium", "Discount"}
    assert len(out.shapes["boxes"]) == 3
    out = I.compute(I.make_plugin_spec("smc", {**base, "fvg": True}), ohlcv, vn)
    assert out.shapes["boxes"] and all(b["ext"] == 1 for b in out.shapes["boxes"])
    out = I.compute(I.make_plugin_spec("smc", {**base, "lvl_d": True, "lvl_w": True, "lvl_m": True}), ohlcv, vn)
    assert {x["text"] for x in out.shapes["labels"]} == {"PDH", "PDL", "PWH", "PWL", "PMH", "PML"}
    with pytest.raises(I.IndicatorError):                            # tắt hết thì không còn gì để vẽ
        I.compute(I.make_plugin_spec("smc", base), ohlcv, vn)


def test_smc_present_mode_keeps_latest_only(ohlcv, vn):
    hist = I.compute(I.make_plugin_spec("smc", {"lookback": 900}), ohlcv, vn).shapes
    pres = I.compute(I.make_plugin_spec("smc", {"lookback": 900, "mode": "Hiện tại"}), ohlcv, vn).shapes
    assert 0 < len(pres["segments"]) < len(hist["segments"]) / 3


def test_smc_lookback_limits_shapes(ohlcv, vn):
    full = I.compute(I.make_plugin_spec("smc", {"lookback": 900}), ohlcv, vn).shapes["segments"]
    short = I.compute(I.make_plugin_spec("smc", {"lookback": 100}), ohlcv, vn).shapes["segments"]
    cut = ohlcv.index[-100]
    assert len(short) < len(full)
    assert all(pd.Timestamp(s["t1"]) >= cut for s in short if s["ext"] == 0 and s["style"] in ("solid", "dashed"))


def test_smc_is_fast_and_deterministic(ohlcv, vn):
    import time
    big = pd.concat([ohlcv] * 5).reset_index(drop=True)
    big.index = pd.date_range("2005-01-03", periods=len(big), freq="B")
    t0 = time.time()
    a = I.compute(I.make_plugin_spec("smc", {}), big, vn.reindex(big.index).ffill().bfill() if False else None)
    assert time.time() - t0 < 5
    b = I.compute(I.make_plugin_spec("smc", {}), big, None)
    assert a.shapes == b.shapes


def test_shapes_are_json_safe_and_capped(ohlcv, vn):
    import json
    out = I.compute(I.make_plugin_spec("smc", {"lookback": 900, "swing_ob": True, "fvg": True, "show_swings": True,
                                               "premium": True, "lvl_d": True}), ohlcv, vn)
    json.dumps(out.shapes)
    for k in out.shapes:
        assert len(out.shapes[k]) <= I.MAX_SHAPES


def test_plugin_result_validation(tmp_path, ohlcv, vn):
    (tmp_path / "bad.py").write_text(
        "from src.indicators import indicator, Result\n"
        "@indicator('bad_shape', 'Bad')\n"
        "def f(df, vn):\n    return Result(segments=[{'t1': 'x', 'p1': float('nan'), 'p2': 1}])\n", encoding="utf-8")
    I.load_plugins(tmp_path)
    try:
        with pytest.raises(I.IndicatorError):                          # hình sai bị loại hết -> không còn gì để vẽ
            I.compute(I.make_plugin_spec("bad_shape", {}), ohlcv, vn)
    finally:
        I.load_plugins()
