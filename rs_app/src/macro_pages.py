"""Trang "Liên thị trường" (Tổng quan · Trái phiếu · Cổ phiếu · Hàng hóa · Tiền tệ) và trang "So sánh".

Dùng lại các thẻ có sẵn trong pages_extra (trái phiếu, chỉ số thế giới, VN-Index) và thêm các thẻ mới.
Chuyển mục bằng st.segmented_control (chỉ vẽ mục đang xem) thay vì st.tabs: biểu đồ nằm trong tab ẩn dễ bị đo sai chiều rộng.
"""
from __future__ import annotations

import zlib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import auth, macro_catalog as C, macro_compare as M, pages_extra as PX, ui

COLORS = PX.WORLD_COLORS
NA = "–"
PERF_COLS = ["1 ngày", "1 tuần", "1 tháng", "YTD", "1 năm"]


# ----------------------------------------------------------------------------
# Tiện ích
# ----------------------------------------------------------------------------
def _perf_table(cat: C.Catalog, keys: list, height: int | None = None, show_group: bool = True) -> None:
    rows = []
    for k in keys:
        m = cat.meta.get(k)
        if m is None:
            continue
        p = M.perf(cat.get(k), m.kind, m.freq)
        if not p:
            continue
        rows.append({"Chỉ số": m.label, **({"Nhóm": m.cat} if show_group else {}), "Khu vực/loại": m.sub,
                     "Giá trị": p["Giá trị"], **{c: p[c] for c in PERF_COLS}, "Đơn vị Δ": p["Đơn vị Δ"],
                     "Đến ngày": p["Đến ngày"]})
    if not rows:
        ui.empty_state("inbox", "Chưa có dữ liệu cho nhóm này", "")
        return
    tbl = pd.DataFrame(rows)
    sty = tbl.style.format({"Giá trị": "{:,.2f}", **{c: "{:+.2f}" for c in PERF_COLS}}, na_rep=NA)
    sty = (sty.map if hasattr(sty, "map") else sty.applymap)(PX._pct_color, subset=PERF_COLS)
    st.dataframe(sty, hide_index=True, width="stretch", height=height or min(42 + 35 * len(tbl), 700))
    st.caption("Δ tính theo % với giá/chỉ số, và theo điểm % với lợi suất/lãi suất (xem cột Đơn vị Δ). "
               "'1 ngày' chỉ có với chuỗi theo ngày; trái phiếu cập nhật theo tuần.")


def _rebased_chart(cat: C.Catalog, keys: list, rng: str, title: str, height: int = 460) -> None:
    series = {k: cat.get(k) for k in keys}
    freqs = {k: cat.meta[k].freq for k in keys}
    end = max((s.index[-1] for s in series.values() if len(s)), default=None)
    if end is None:
        st.info("Chọn ít nhất một chỉ số.")
        return
    df = M.align(series, freqs, M.range_start(end, rng), end)
    nd, warns = M.transform(df, M.MODE_NORM)
    for w in warns:
        st.caption(w)
    if nd.empty:
        ui.empty_state("inbox", "Không đủ dữ liệu trong khoảng đã chọn", "")
        return
    lines = [ui.tv_line(nd[k].dropna(), COLORS[i % len(COLORS)], cat.label(k), 1.8,
                        levels=(100,) if i == 0 else ()) for i, k in enumerate(nd.columns)]
    ui.tv_chart(f"{title} (mốc 100 tại {nd.index[0]:%d/%m/%Y})", [{"weight": 1, "series": lines}], height=height)


def _candle_detail(cat: C.Catalog, macro: dict, keys: list, ukey: str) -> None:
    """Nến 1 chỉ số (macro_data.json có đủ OHLC cho tiền tệ/hàng hoá)."""
    macro_keys = [k for k in keys if k.startswith("macro:")]
    if not macro_keys:
        return
    pick = st.selectbox("Xem nến chi tiết", macro_keys, format_func=cat.label, key=f"{ukey}_candle_pick")
    entry = ((macro or {}).get("series") or {}).get(pick.split(":", 1)[1])
    if not entry:
        return
    d, ohlc = PX._series_df(entry)
    if d.empty:
        return
    start = M.range_start(d.index.max(), st.session_state.get(f"{ukey}_rng") or "1N")
    if start is not None:
        d = d[d.index >= start]
    if ohlc:
        ui.tv_chart(cat.label(pick), [{"weight": 1, "series": [ui.tv_candles(d)]}], height=440)
    else:
        ui.tv_chart(cat.label(pick), [{"weight": 1, "series": [ui.tv_line(d["close"], PX.BLUE, cat.label(pick), 2)]}], height=440)
    if entry.get("description"):
        st.caption(entry["description"])


# ----------------------------------------------------------------------------
# Liên thị trường
# ----------------------------------------------------------------------------
OVERVIEW_KEYS = ["bond:US02Y", "bond:US10Y", "bond:US30Y", "bond:DE10Y", "bond:JP10Y", "bond:CN10Y",
                 "vn:VNINDEX", "world:SPX", "world:NDX", "world:NI225", "world:HSI", "world:SHCOMP", "world:KOSPI",
                 "world:DAX", "world:VIX"]


def _tab_overview(cat: C.Catalog) -> None:
    with st.container(border=True, key="card_mkt_overview"):
        ui.section("Bức tranh chung 4 thị trường")
        keys = OVERVIEW_KEYS + cat.keys(C.CAT_COMMODITY) + cat.keys(C.CAT_FX)
        _perf_table(cat, list(dict.fromkeys(keys)))
        st.caption("Muốn đặt các chỉ số cạnh nhau trên một biểu đồ: vào trang **So sánh** trong mục Phân tích vĩ mô.")


def _yield_curve_card(bonds: dict) -> None:
    rows = {}
    for fld, tenor in C.BOND_TENORS:
        for k, v in ((bonds or {}).get(fld) or {}).items():
            d = [r for r in (v.get("data") or []) if r and len(r) >= 2 and r[1] is not None]
            if d:
                rows.setdefault(v.get("label", k), {})[tenor] = (float(d[-1][1]), d[-1][0])
    if not rows:
        return
    with st.container(border=True, key="card_mkt_curve"):
        ui.section("Đường cong lợi suất theo quốc gia")
        st.caption("Điểm dữ liệu mới nhất của từng kỳ hạn. Đường dốc xuống (2Y cao hơn 10Y) thường là tín hiệu đảo ngược đường cong.")
        fig = go.Figure()
        for i, (country, d) in enumerate(rows.items()):
            xs = [t for _, t in C.BOND_TENORS if t in d]
            fig.add_trace(go.Scatter(x=xs, y=[d[t][0] for t in xs], mode="lines+markers", name=country,
                                     line=dict(color=ui.chart_palette()[i % len(ui.chart_palette())], width=2.2),
                                     marker=dict(size=7)))
        ui.plotly_layout(fig, height=340, weekend_gaps=False, margin=dict(l=10, r=10, t=10, b=10),
                         yaxis_title="%", hovermode="x unified", legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch", key="mkt_curve_fig")
        spr = [{"Quốc gia": c, "2Y (%)": d.get("2Y", (None,))[0], "10Y (%)": d.get("10Y", (None,))[0],
                "30Y (%)": d.get("30Y", (None,))[0],
                "10Y − 2Y (điểm %)": (d["10Y"][0] - d["2Y"][0]) if "2Y" in d and "10Y" in d else None}
               for c, d in rows.items()]
        tbl = pd.DataFrame(spr)
        st.dataframe(tbl.style.format({c: "{:.3f}" for c in tbl.columns if c != "Quốc gia"}, na_rep=NA),
                     hide_index=True, width="stretch")


def _tab_bond(cat: C.Catalog, bonds: dict) -> None:
    PX._bond_card(bonds)
    _yield_curve_card(bonds)


def _tab_equity(cat: C.Catalog, world: dict, vnindex: pd.DataFrame) -> None:
    PX._world_card(world, vnindex)
    PX._vnindex_card(vnindex)
    with st.container(border=True, key="card_mkt_industry"):
        ui.section("Ngành Việt Nam (chỉ số tự tính)")
        st.caption("Mỗi ngành là trung bình cộng lợi suất ngày của các mã thuộc ngành (trọng số bằng nhau, gốc 100, "
                   "kẹp ±15%/ngày để loại nến lỗi). Không phải chỉ số ngành chính thức của sàn; thành phần ngành là danh sách mã hiện tại.")
        keys = cat.keys(C.CAT_VN_IND)
        if not keys:
            ui.empty_state("inbox", "Chưa có dữ liệu ngành", "")
            return
        _perf_table(cat, keys, show_group=False)
        st.caption("Muốn so ngành với VN-Index hay với lãi suất/tỷ giá: dùng trang **So sánh**.")


def _tab_group(cat: C.Catalog, macro: dict, cat_name: str, ukey: str, default_pick: list, empty_note: str) -> None:
    keys = cat.keys(cat_name)
    if not keys:
        PX._missing("macro_data.json", "Cập nhật vĩ mô (update_macro)")
        return
    with st.container(border=True, key=f"card_mkt_{ukey}"):
        ui.section(cat_name)
        _perf_table(cat, keys, show_group=False)
        if empty_note:
            st.caption(empty_note)
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        picked = c1.multiselect("So sánh nhanh (mốc 100)", keys, format_func=cat.label, key=f"{ukey}_pick",
                                default=[k for k in default_pick if k in keys] or keys[:3], max_selections=8)
        rng = c2.segmented_control("Khoảng", list(M.RANGES), default="1N", key=f"{ukey}_rng") or "1N"
        if picked:
            _rebased_chart(cat, picked, rng, cat_name, 440)
        else:
            st.info("Chọn ít nhất một chỉ số.")
        _candle_detail(cat, macro, keys, ukey)


def render_markets(cat: C.Catalog, macro: dict, bonds: dict, world: dict, vnindex: pd.DataFrame) -> None:
    ui.page_header("hub", "Liên thị trường", "Trái phiếu, cổ phiếu, hàng hóa và tiền tệ: nhìn chung và đi sâu từng nhóm")
    views = ["Tổng quan", "Trái phiếu", "Cổ phiếu", "Hàng hóa", "Tiền tệ"]
    view = st.segmented_control("Nhóm", views, default="Tổng quan", key="mkt_view", label_visibility="collapsed") or "Tổng quan"
    if view == "Tổng quan":
        _tab_overview(cat)
    elif view == "Trái phiếu":
        _tab_bond(cat, bonds)
    elif view == "Cổ phiếu":
        _tab_equity(cat, world, vnindex)
    elif view == "Hàng hóa":
        n = len(cat.keys(C.CAT_COMMODITY))
        _tab_group(cat, macro, C.CAT_COMMODITY, "mkt_com",
                   ["macro:GOLD_WORLD", "macro:BRENT_OIL", "macro:COPPER"],
                   "Mới có vàng và dầu Brent: chạy workflow **update_macro** để lấy thêm WTI, bạc, đồng, khí tự nhiên, "
                   "cà phê, đường, gạo, đậu tương." if n <= 2 else "")
    else:
        _tab_group(cat, macro, C.CAT_FX, "mkt_fx", ["macro:DXY", "macro:USDVND", "macro:USD/JPY"], "")


# ----------------------------------------------------------------------------
# So sánh
# ----------------------------------------------------------------------------
PREF_NAME = "compare_presets"
MAX_USER_PRESETS = 12
VIEWS = ["Đường giá", "Tỷ số / Chênh lệch", "Tương quan"]


def _user_presets(username: str) -> dict:
    v = auth.get_pref(username, PREF_NAME, {})
    return v if isinstance(v, dict) else {}


def _sig(keys: list) -> str:
    return f"{zlib.crc32('|'.join(keys).encode()):08x}"


def _window(rng: str, end: pd.Timestamp):
    if rng == "Tuỳ chọn":
        return pd.Timestamp(st.session_state.get("cmp_from")), pd.Timestamp(st.session_state.get("cmp_to"))
    return M.range_start(end, rng), end


def render_compare(cat: C.Catalog, username: str) -> None:
    ui.page_header("compare", "So sánh liên thị trường",
                   "Đặt nhiều chỉ số lên cùng một biểu đồ: chuẩn hóa, tỷ số, chênh lệch và tương quan")
    if not cat.meta:
        ui.empty_state("inbox", "Chưa có dữ liệu để so sánh", "")
        return

    # --- bộ dựng sẵn + bộ của người dùng ---
    mine = _user_presets(username)
    allp = {**{f"Gợi ý · {n}": p for n, p in M.PRESETS.items()}, **{f"Của tôi · {n}": p for n, p in mine.items()}}
    st.session_state["_cmp_allp"] = allp
    st.session_state["_cmp_cat_keys"] = list(cat.meta)

    def _apply():
        p = st.session_state["_cmp_allp"].get(st.session_state.get("cmp_preset"))
        if not p:
            return
        valid = set(st.session_state["_cmp_cat_keys"])
        keys = [k for k in cat.resolve(p.get("keys", [])) if k in valid][: M.MAX_SERIES]
        st.session_state["cmp_pick"] = keys
        st.session_state["cmp_mode"] = p.get("mode", M.MODE_NORM)
        st.session_state["cmp_rng"] = p.get("range", "3N")

    def _save():
        name = (st.session_state.get("cmp_save_name") or "").strip()[:40]
        keys = st.session_state.get("cmp_pick") or []
        if not name or not keys:
            return
        cur = _user_presets(username)
        if name not in cur and len(cur) >= MAX_USER_PRESETS:
            st.session_state["_cmp_msg"] = f"Tối đa {MAX_USER_PRESETS} bộ. Hãy xóa bớt một bộ."
            return
        cur[name] = {"keys": keys, "mode": st.session_state.get("cmp_mode", M.MODE_NORM),
                     "range": st.session_state.get("cmp_rng", "3N") if st.session_state.get("cmp_rng") in M.RANGES else "3N"}
        auth.set_pref(username, PREF_NAME, cur)
        st.session_state["_cmp_msg"] = f"Đã lưu bộ '{name}'."

    def _delete():
        sel = st.session_state.get("cmp_preset") or ""
        if sel.startswith("Của tôi · "):
            cur = _user_presets(username)
            cur.pop(sel.split(" · ", 1)[1], None)
            auth.set_pref(username, PREF_NAME, cur)
            st.session_state["cmp_preset"] = None
            st.session_state["_cmp_msg"] = "Đã xóa bộ."

    # khởi tạo / làm sạch trạng thái
    st.session_state.setdefault("cmp_mode", M.MODE_NORM)
    st.session_state.setdefault("cmp_rng", "3N")
    if "cmp_pick" not in st.session_state:
        first = next(iter(M.PRESETS.values()))
        st.session_state["cmp_pick"] = cat.resolve(first["keys"])
    st.session_state["cmp_pick"] = [k for k in st.session_state["cmp_pick"] if k in cat.meta][: M.MAX_SERIES]

    with st.container(border=True, key="card_cmp_controls"):
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        c1.selectbox("Bộ so sánh", list(allp), index=None, placeholder="Chọn bộ gợi ý hoặc bộ của bạn",
                     key="cmp_preset", on_change=_apply)
        with c2.popover("Lưu bộ đang chọn", icon=":material/bookmark:", width="stretch"):
            st.text_input("Tên bộ", key="cmp_save_name", max_chars=40)
            st.button("Lưu", on_click=_save, key="cmp_save_btn")
            if (st.session_state.get("cmp_preset") or "").startswith("Của tôi · "):
                st.button("Xóa bộ đang chọn", on_click=_delete, key="cmp_del_btn", icon=":material/delete:")
        msg = st.session_state.pop("_cmp_msg", None)
        if msg:
            st.caption(msg)

        st.multiselect(f"Chỉ số (tối đa {M.MAX_SERIES}) — gõ để tìm, ví dụ: vàng, DXY, Ngân hàng, FPT", list(cat.meta),
                       format_func=cat.full_label, key="cmp_pick", max_selections=M.MAX_SERIES)
        d1, d2 = st.columns([3, 2])
        d1.segmented_control("Khoảng thời gian", list(M.RANGES) + ["Tuỳ chọn"], key="cmp_rng")
        d2.segmented_control("Cách hiển thị", M.MODES, key="cmp_mode")

    keys = st.session_state["cmp_pick"]
    rng = st.session_state.get("cmp_rng") or "3N"
    mode = st.session_state.get("cmp_mode") or M.MODE_NORM
    if not keys:
        st.info("Chọn ít nhất một chỉ số hoặc một bộ gợi ý ở trên.")
        return

    series = {k: cat.get(k) for k in keys}
    freqs = {k: cat.meta[k].freq for k in keys}
    kinds = {k: cat.meta[k].kind for k in keys}
    end_all = max(s.index[-1] for s in series.values() if len(s))
    if rng == "Tuỳ chọn":
        e1, e2 = st.columns(2)
        e1.date_input("Từ ngày", value=(end_all - pd.DateOffset(years=1)).date(), key="cmp_from")
        e2.date_input("Đến ngày", value=end_all.date(), key="cmp_to")
    start, end = _window(rng, end_all)
    df = M.align(series, freqs, start, end)
    if df.empty or len(df) < 2:
        ui.empty_state("inbox", "Không có đủ dữ liệu chung trong khoảng đã chọn", "Hãy chọn khoảng dài hơn hoặc bớt chỉ số có lịch sử ngắn.")
        return

    st.caption(f"Khoảng so sánh chung: {df.index[0]:%d/%m/%Y} → {df.index[-1]:%d/%m/%Y} ({len(df):,} ngày). "
               f"Nguồn: {', '.join(sorted({cat.meta[k].source for k in keys if cat.meta[k].source}))}. "
               "Ngày bắt đầu là ngày muộn nhất trong các chuỗi để mọi đường cùng một mốc.")
    fw = M.freq_warning(list(freqs.values()))
    if fw:
        st.info(fw)

    view = st.segmented_control("Chế độ xem", VIEWS, default=VIEWS[0], key="cmp_view", label_visibility="collapsed") or VIEWS[0]
    if view == VIEWS[0]:
        _view_price(cat, df, keys, mode)
    elif view == VIEWS[1]:
        _view_ratio(cat, df, keys)
    else:
        _view_corr(cat, df, keys, freqs, kinds)

    with st.container(border=True, key="card_cmp_table"):
        ui.section("Bảng hiệu suất các chỉ số đã chọn")
        _perf_with_window(cat, df, keys)


def _view_price(cat: C.Catalog, df: pd.DataFrame, keys: list, mode: str) -> None:
    tdf, warns = M.transform(df, mode)
    for w in warns:
        st.warning(w)
    if tdf.empty:
        st.info("Không vẽ được với cách hiển thị này.")
        return
    left = set()
    if mode == M.MODE_RAW:
        auto = M.auto_left_axis(tdf)
        sig = _sig(list(tdf.columns))
        left = set(st.multiselect("Chuỗi vẽ theo trục TRÁI (còn lại theo trục phải)", list(tdf.columns), default=auto,
                                  format_func=cat.label, key=f"cmp_left_{sig}"))
        st.caption("Chỉ có 2 trục (trái/phải). Chuỗi khác đơn vị hoặc quá khác bậc độ lớn (ví dụ DXY ~100 và lợi suất ~5%) sẽ bị dẹt nếu dùng chung trục: khi đó hãy chọn Chuẩn hóa 100 hoặc Z-score.")
    lvl = {M.MODE_NORM: (100,), M.MODE_Z: (0,)}.get(mode, ())
    lines = []
    for i, k in enumerate(tdf.columns):
        on_left = k in left
        lines.append(ui.tv_line(tdf[k].dropna(), COLORS[i % len(COLORS)], cat.label(k) + (" (trái)" if on_left else ""),
                                1.8, scale="left" if on_left else "right", dec=3 if cat.meta[k].kind == C.KIND_RATE else 2,
                                levels=lvl if i == 0 else ()))
    title = {M.MODE_NORM: f"Chuẩn hóa (mốc 100 tại {tdf.index[0]:%d/%m/%Y})",
             M.MODE_Z: "Z-score (độ lệch chuẩn so với trung bình của kỳ chọn)", M.MODE_RAW: "Giá trị gốc"}[mode]
    ui.tv_chart(title, [{"weight": 1, "series": lines}], height=520)
    if mode == M.MODE_Z:
        st.caption("Z-score đưa các chuỗi khác đơn vị về cùng thang để so hình dạng và nhịp lên xuống; không cho biết mức tăng giảm thực.")


def _view_ratio(cat: C.Catalog, df: pd.DataFrame, keys: list) -> None:
    if len(keys) < 2:
        st.info("Chọn ít nhất 2 chỉ số để xem tỷ số hoặc chênh lệch.")
        return
    sig = _sig(keys)
    c1, c2, c3 = st.columns([2, 2, 2], vertical_alignment="bottom")
    a = c1.selectbox("A (tử số)", keys, index=0, format_func=cat.label, key=f"cmp_ra_{sig}")
    b = c2.selectbox("B (mẫu số)", keys, index=1, format_func=cat.label, key=f"cmp_rb_{sig}")
    kind = c3.segmented_control("Phép tính", ["Tỷ số A/B", "Chênh lệch A−B"], default="Tỷ số A/B", key=f"cmp_rk_{sig}") or "Tỷ số A/B"
    if a == b:
        st.info("Chọn hai chỉ số khác nhau.")
        return
    is_ratio = kind == "Tỷ số A/B"
    r = M.ratio(df[a], df[b]) if is_ratio else M.spread(df[a], df[b])
    if r.empty or len(r) < 2:
        st.warning("Không tính được: mẫu số ≤ 0 hoặc hai chuỗi không có ngày chung.")
        return
    if not is_ratio and cat.meta[a].kind != cat.meta[b].kind:
        st.warning("Chênh lệch A−B giữa hai chuỗi khác loại (giá và lãi suất) ít có ý nghĩa; nên dùng Tỷ số.")
    if not is_ratio and cat.meta[a].kind == C.KIND_LEVEL and cat.meta[b].kind == C.KIND_LEVEL:
        st.caption("Chênh lệch giữa hai chỉ số giá phụ thuộc đơn vị; thường dùng cho lợi suất (điểm %) hơn là giá.")
    d = M.describe_level(r)
    unit = "" if is_ratio else (" điểm %" if cat.meta[a].kind == C.KIND_RATE else "")
    fmt = (lambda v: f"{v:,.4f}") if is_ratio else (lambda v: f"{v:,.3f}{unit}")
    ui.kpi_row([("Hiện tại", fmt(d["last"]), None), ("Trung bình kỳ", fmt(d["mean"]), None),
                ("Thấp – Cao", f"{fmt(d['min'])} – {fmt(d['max'])}", None),
                ("Phân vị hiện tại", f"{d['pct_rank']:.0f}%", None)])
    ma_n = st.slider("Đường trung bình (số phiên, 0 = tắt)", 0, 200, 50, 10, key=f"cmp_ma_{sig}")
    main = [ui.tv_line(r, COLORS[0], ("A/B" if is_ratio else "A−B"), 2, dec=4 if is_ratio else 3)]
    if ma_n > 1 and len(r) > ma_n:
        main.append(ui.tv_line(r.rolling(ma_n).mean().dropna(), COLORS[3], f"TB {ma_n}", 1.4, style="dashed", dec=4 if is_ratio else 3))
    nd, _ = M.transform(df[[a, b]], M.MODE_NORM)
    panes = [{"weight": 3, "series": main}]
    if not nd.empty:
        panes.append({"weight": 2, "series": [ui.tv_line(nd[k].dropna(), COLORS[(i + 1) % len(COLORS)], cat.label(k), 1.6)
                                              for i, k in enumerate(nd.columns)]})
    ui.tv_chart(f"{cat.label(a)} {'/' if is_ratio else '−'} {cat.label(b)}", panes, height=560)
    st.caption("Tỷ số tăng nghĩa là A mạnh hơn B so với đầu kỳ (hoặc B yếu đi). Phân vị cho biết mức hiện tại cao hơn bao nhiêu % thời gian trong kỳ chọn." if is_ratio
               else "Chênh lệch tăng nghĩa là A tăng nhanh hơn B (tính theo đơn vị gốc).")


def _view_corr(cat: C.Catalog, df: pd.DataFrame, keys: list, freqs: dict, kinds: dict) -> None:
    if len(keys) < 2:
        st.info("Chọn ít nhất 2 chỉ số để xem tương quan.")
        return
    sig = _sig(keys)
    c1, c2, c3, c4 = st.columns([3, 2, 2, 2], vertical_alignment="bottom")
    base = c1.selectbox("Chuỗi gốc", keys, format_func=cat.label, key=f"cmp_cb_{sig}")
    req = c2.segmented_control("Nhịp", ["Ngày", "Tuần"], default="Ngày", key=f"cmp_cf_{sig}") or "Ngày"
    freq, note = M.corr_frequency(list(freqs.values()), req)
    if note:
        st.info(note)
    default_w = {"Ngày": 60, "Tuần": 26, "Tháng": 12}[freq]
    win = c3.number_input(f"Cửa sổ ({freq.lower()})", 5, 500, default_w, 1, key=f"cmp_cw_{freq}_{sig}")
    lead = c4.number_input("Chuỗi khác đi trước (kỳ)", 0, 20, 0, 1, key=f"cmp_cl_{sig}",
                           help="0 = cùng kỳ. Đặt 1 khi muốn xem thị trường Mỹ hôm trước tác động tới Việt Nam hôm sau.")
    ch = M.changes(df, kinds, freq)
    if len(ch.dropna(how="all")) < win + 5:
        st.warning(f"Khoảng thời gian đã chọn quá ngắn cho cửa sổ {win} {freq.lower()}. Hãy chọn khoảng dài hơn hoặc giảm cửa sổ.")
        return
    rc = M.rolling_corr(ch, base, int(win), int(lead))
    if rc.empty:
        st.warning("Không tính được tương quan trượt.")
        return
    lines = [ui.tv_line(rc[k].dropna(), COLORS[(i + 1) % len(COLORS)], cat.label(k), 1.7, dec=2,
                        levels=(0,) if i == 0 else ()) for i, k in enumerate(rc.columns)]
    ui.tv_chart(f"Tương quan trượt {win} {freq.lower()} với {cat.label(base)}", [{"weight": 1, "series": lines}], height=420)
    st.caption("Tương quan tính trên thay đổi theo kỳ (giá: % ; lợi suất/lãi suất: điểm %), không tính trên mức giá. "
               "Gần +1: cùng chiều; gần −1: ngược chiều; quanh 0: gần như không liên quan. Tương quan thay đổi theo thời gian nên đừng coi là quan hệ nhân quả.")

    cm = M.corr_matrix(ch)
    if cm.shape[0] >= 2:
        labels = [cat.label(k) for k in cm.columns]
        fig = go.Figure(go.Heatmap(z=cm.values, x=labels, y=labels, zmin=-1, zmax=1, colorscale="RdBu", reversescale=True,
                                   text=[[f"{v:.2f}" if pd.notna(v) else "" for v in row] for row in cm.values],
                                   texttemplate="%{text}", hovertemplate="%{y} / %{x}: %{z:.2f}<extra></extra>"))
        ui.plotly_layout(fig, height=max(320, 68 * len(labels)), margin=dict(l=10, r=10, t=10, b=10))
        fig.update_yaxes(autorange="reversed")
        st.markdown("**Ma trận tương quan toàn kỳ đã chọn**")
        st.plotly_chart(fig, width="stretch", key=f"cmp_heat_{sig}")


def _perf_with_window(cat: C.Catalog, df: pd.DataFrame, keys: list) -> None:
    vn = cat.get("vn:VNINDEX")
    vn_w = M.window_return(vn[(vn.index >= df.index[0]) & (vn.index <= df.index[-1])], C.KIND_LEVEL) if len(vn) else None
    rows = []
    for k in keys:
        m = cat.meta[k]
        p = M.perf(cat.get(k), m.kind, m.freq)
        if not p:
            continue
        w = M.window_return(df[k], m.kind) if k in df.columns else None
        rows.append({"Chỉ số": m.label, "Giá trị": p["Giá trị"], "Kỳ chọn": w,
                     "So với VN-Index (kỳ chọn)": (w - vn_w) if (w is not None and vn_w is not None and m.kind == C.KIND_LEVEL) else None,
                     **{c: p[c] for c in PERF_COLS}, "Đơn vị Δ": p["Đơn vị Δ"]})
    if not rows:
        return
    tbl = pd.DataFrame(rows)
    pc = ["Kỳ chọn", "So với VN-Index (kỳ chọn)"] + PERF_COLS
    sty = tbl.style.format({"Giá trị": "{:,.2f}", **{c: "{:+.2f}" for c in pc}}, na_rep=NA)
    sty = (sty.map if hasattr(sty, "map") else sty.applymap)(PX._pct_color, subset=pc)
    st.dataframe(sty, hide_index=True, width="stretch")
    st.caption("'Kỳ chọn' là thay đổi trong khoảng so sánh đang xem; '1 ngày … 1 năm' tính từ điểm dữ liệu cuối của từng chuỗi. "
               "Cột 'So với VN-Index' là chênh lệch điểm % so với VN-Index cùng khoảng (chỉ với chỉ số giá).")
