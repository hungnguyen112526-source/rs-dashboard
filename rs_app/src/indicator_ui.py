"""Giao diện chỉ báo kiểu TradingView phía trên biểu đồ giá: nút "ƒx Các chỉ báo", các thẻ chỉ báo đang bật
(bấm tên = cài đặt, 👁 = ẩn/hiện, ✕ = xoá) và hộp thoại thêm chỉ báo (tìm kiếm + danh mục bên trái).
Chỉ báo lưu theo từng người dùng và áp dụng cho mọi biểu đồ giá của người đó."""
from __future__ import annotations

import html
import re

import pandas as pd
import streamlit as st

from . import formula, indicators as I

_CSS = """<style>
[class*="st-key-indbar_"]{align-items:center;flex-wrap:wrap;gap:6px!important;margin-bottom:4px}
[class*="st-key-indadd_"] button{border-radius:var(--fs-r-sm)!important;font-weight:600;padding:2px 11px;min-height:34px;font-size:.82rem}
[class*="st-key-indchip_"]{width:fit-content!important;flex:0 0 auto!important;align-items:center;gap:0!important;border:1px solid var(--fs-line);border-radius:var(--fs-r-sm);
 padding:0 3px 0 10px;background:var(--fs-subtle);min-height:34px}
[class*="st-key-indchip_"] button{padding:0 5px;min-height:28px;border:0;background:transparent;border-radius:var(--fs-r-sm)!important}
[class*="st-key-indchip_"] button:hover{background:var(--fs-tint)}
[class*="st-key-indchip_"].ind-off{opacity:.5}
[class*="st-key-indchip_"].ind-err{border-color:var(--fs-dn)}
[class*="st-key-indname_"] button p{font-size:.8rem;font-weight:600;white-space:nowrap}
[class*="st-key-indname_"] button::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;
 background:var(--ind-c,#888);margin-right:6px}
</style>"""


# ---------------------------------------------------------------- Dữ liệu theo người dùng (cache trong phiên)
def get_specs(username: str | None) -> list[dict]:
    k = f"_ind_specs::{username or '-'}"
    if k not in st.session_state:
        st.session_state[k] = I.load_user(username) if username else []
    return st.session_state[k]


def set_specs(username: str | None, specs: list[dict]) -> None:
    specs = I.sanitize(specs)
    st.session_state[f"_ind_specs::{username or '-'}"] = specs
    if username:
        try:
            I.save_user(username, specs)
        except Exception:  # noqa: BLE001 — lỗi kho lưu trữ không được làm hỏng biểu đồ
            st.toast("Không lưu được chỉ báo vào kho dữ liệu; chỉ có hiệu lực trong phiên này.", icon=":material/warning:")


def _mutate(username, fn) -> None:
    specs = [dict(s) for s in get_specs(username)]
    fn(specs)
    set_specs(username, specs)


def _rerun(in_dialog: bool) -> None:
    """Trong dialog chỉ chạy lại phần dialog (giữ cửa sổ biểu đồ mở); ngoài dialog chạy lại cả trang."""
    if in_dialog:
        st.rerun(scope="fragment")
    st.rerun()


def _remove(username, spec_id: str) -> None:
    _mutate(username, lambda sp: sp.__setitem__(slice(None), [x for x in sp if x["id"] != spec_id]))


def _replace(username, spec_id: str, new: dict) -> None:
    _mutate(username, lambda sp: sp.__setitem__(slice(None), [new if x["id"] == spec_id else x for x in sp]))


def _toggle(username, spec_id: str) -> None:
    def f(sp):
        for x in sp:
            if x["id"] == spec_id:
                x["enabled"] = not x.get("enabled", True)
    _mutate(username, f)


def _chip_color(spec: dict, out: I.Output | None) -> str:
    """Màu chấm trên thẻ chỉ báo. Chỉ báo chỉ vẽ hình (SMC, ZigZag) không có đường nào nên lấy màu tham số đầu tiên."""
    if out and out.lines:
        return out.lines[0].color
    d = I.REGISTRY.get(spec.get("plugin")) if spec.get("kind") == "plugin" else None
    if d:
        params = I.clean_params(d, spec.get("params"))
        for k, p in d.params.items():
            if p.kind == "color":
                return params.get(k) or p.default
    return spec.get("color") or "#888888"


def _default_color(spec: dict) -> str:
    if spec.get("color"):
        return spec["color"]
    d = I.REGISTRY.get(spec.get("plugin")) if spec.get("kind") == "plugin" else None
    return (d.colors[0] if d and d.colors else I.PALETTE[0])


# ---------------------------------------------------------------- Hộp thoại thêm chỉ báo
def _fill(key: str, src: str, name: str) -> None:
    st.session_state[f"{key}_expr"] = src
    if not st.session_state.get(f"{key}_fname"):
        st.session_state[f"{key}_fname"] = name


def _formula_preview(expr: str, name: str, placement: str, color: str, ohlcv, vn) -> tuple[bool, str]:
    try:
        spec = I.make_formula_spec(name, expr, color, placement)
        out = I.compute(spec, ohlcv, vn)
    except I.IndicatorError as e:
        return False, str(e)
    last = out.lines[0].series.dropna()
    return True, f"Hợp lệ — giá trị gần nhất: {last.iloc[-1]:,.4g}"


def _add_body(key: str, username: str | None, ohlcv: pd.DataFrame, vn, compact: bool = False) -> None:
    """Nội dung hộp "Chỉ báo". compact=True (trong popover/dialog hẹp): danh mục là ô chọn thay vì cột bên trái."""
    specs = get_specs(username)
    full = len(specs) >= I.MAX_USER_INDICATORS
    if full:
        st.warning(f"Bạn đã dùng đủ {I.MAX_USER_INDICATORS} chỉ báo. Hãy xoá bớt một chỉ báo trước khi thêm.")
    disabled = I.get_disabled_plugins()
    avail = [d for d in I.REGISTRY.values() if d.id not in disabled]
    q = st.text_input("Tìm kiếm", placeholder="Tìm kiếm chỉ báo…", label_visibility="collapsed",
                      icon=":material/search:", key=f"{key}_q").strip().lower()
    cats = ["Tất cả"] + [c for c in I.CATEGORIES if any(d.category == c for d in avail)] + ["ƒx Công thức của tôi"]
    if compact:
        cat = st.selectbox("Danh mục", cats, label_visibility="collapsed", key=f"{key}_cat")
        right = st.container()
    else:
        left, right = st.columns([1, 3], gap="medium")
        with left:
            cat = st.radio("Danh mục", cats, label_visibility="collapsed", key=f"{key}_cat")
    with right:
        if cat.startswith("ƒx"):
            _formula_form(key, username, ohlcv, vn, specs, full, compact)
            return
        items = [d for d in avail if (cat == "Tất cả" or d.category == cat)
                 and (not q or q in d.name.lower() or q in d.desc.lower() or q in d.id)]
        if not items:
            st.info("Không có chỉ báo phù hợp.")
        with st.container(height=300 if compact else 380, border=False):
            for d in items:
                c1, c2 = st.columns([3, 1] if compact else [5, 1], vertical_alignment="center")
                c1.markdown(f"**{html.escape(d.name)}** · <span style='opacity:.6'>{html.escape(d.category)}</span>"
                            f"<br><span style='opacity:.75;font-size:13px'>{html.escape(d.desc)}</span>"
                            + (f"<br><span style='opacity:.55;font-size:12px'>{html.escape(d.credit)}</span>" if d.credit else ""),
                            unsafe_allow_html=True)
                if c2.button("Thêm", key=f"{key}_add_{d.id}", disabled=full, width="stretch"):
                    spec = I.make_plugin_spec(d.id, {}, I.next_color(specs) if len(d.colors) <= 1 else None)
                    _mutate(username, lambda sp: sp.append(spec))
                    _rerun(compact)


def _formula_form(key, username, ohlcv, vn, specs, full, in_dialog: bool = False) -> None:
    st.caption("Gõ công thức từ các biến và hàm có sẵn. Công thức chạy trên máy chủ theo bộ phân tích riêng, không chạy được code Python.")
    expr = st.text_input("Công thức", placeholder="vd: SMA(close,20) - SMA(close,50)", key=f"{key}_expr", max_chars=I.formula.MAX_LEN)
    name = st.text_input("Tên hiển thị", placeholder="vd: Chênh lệch MA", key=f"{key}_fname", max_chars=40)
    c1, c2 = st.columns([1, 2])
    color = c1.color_picker("Màu", value=I.next_color(specs), key=f"{key}_fcolor")
    place = c2.radio("Vị trí", ["Khung riêng", "Chồng lên giá"], horizontal=True, key=f"{key}_fplace",
                     help="Chỉ chọn 'Chồng lên giá' khi kết quả cùng thang giá (vd: MA). RSI, ROC, tỷ số... nên để khung riêng.")
    placement = "overlay" if place == "Chồng lên giá" else "pane"
    ok = False
    if expr.strip():
        ok, msg = _formula_preview(expr, name, placement, color, ohlcv, vn)
        (st.success if ok else st.error)(msg, icon=":material/check_circle:" if ok else ":material/error:")
    if st.button("Thêm vào biểu đồ", type="primary", disabled=full or not ok, key=f"{key}_fadd"):
        spec = I.make_formula_spec(name, expr, color, placement)
        _mutate(username, lambda sp: sp.append(spec))
        _rerun(in_dialog)
    with st.expander("Biến, hàm và ví dụ"):
        st.markdown("**Biến:** `open  high  low  close  volume  vnindex`  \n**Phép tính:** `+ - * /` và so sánh `< <= > >= == !=` (kết quả 1 hoặc 0)")
        st.markdown("**Hàm:**\n" + "\n".join(f"- `{v[2].split(':')[0]}` — {v[2].split(': ', 1)[1]}" for v in formula.FUNCS.values()))
        st.caption("Bấm một ví dụ để điền vào ô công thức:")
        for i, (src, label) in enumerate(formula.EXAMPLES):
            st.button(f"{src}   ·   {label}", key=f"{key}_ex{i}", on_click=_fill, args=(key, src, label), width="stretch")


# ---------------------------------------------------------------- Hộp thoại cài đặt một chỉ báo
def _edit_body(key: str, username: str | None, spec_id: str, ohlcv: pd.DataFrame, vn, in_dialog: bool = False) -> None:
    specs = get_specs(username)
    spec = next((s for s in specs if s["id"] == spec_id), None)
    if spec is None:
        st.info("Chỉ báo này không còn nữa.")
        return
    k = f"{key}_e{spec_id}"
    new = dict(spec)
    if spec["kind"] == "formula":
        new["name"] = st.text_input("Tên hiển thị", spec["name"], key=f"{k}_n", max_chars=40)
        new["expr"] = st.text_input("Công thức", spec["expr"], key=f"{k}_x", max_chars=formula.MAX_LEN)
        place = st.radio("Vị trí", ["Khung riêng", "Chồng lên giá"], index=1 if spec.get("placement") == "overlay" else 0,
                         horizontal=True, key=f"{k}_p")
        new["placement"] = "overlay" if place == "Chồng lên giá" else "pane"
    else:
        d = I.REGISTRY.get(spec.get("plugin"))
        st.markdown(f"**{html.escape(spec.get('name', ''))}**", unsafe_allow_html=True)
        if d is None:
            st.warning("Plugin này không còn tồn tại; bạn có thể xoá nó.")
        else:
            st.caption(d.desc)
            if d.credit:
                st.caption(d.credit)
            new["params"] = I.clean_params(d, _param_widgets(k, d, spec.get("params") or {}))
    # ---- Tính thử để biết chỉ báo có những đường nào, rồi cho chỉnh màu/độ dày/kiểu từng đường
    ok, msg, out0 = True, "", None
    try:
        probe = I.make_formula_spec(new["name"], new["expr"], _default_color(spec), new["placement"], spec_id) \
            | {"enabled": spec.get("enabled", True), "styles": spec.get("styles", {})} if new["kind"] == "formula" else new
        out0 = I.compute(probe, ohlcv, vn, I.get_disabled_plugins())
        new = probe
    except I.IndicatorError as e:
        ok, msg = False, str(e)
    if out0 is not None:
        styles = _line_style_rows(k, out0)
        new["styles"] = I.clean_styles(styles)
        first = new["styles"].get("0", {}).get("color")
        new["color"] = first or new.get("color") or _default_color(spec)
    if not ok:
        st.error(msg, icon=":material/error:")
    b1, b2 = st.columns(2)
    if b1.button("Lưu", type="primary", disabled=not ok, width="stretch", key=f"{k}_s"):
        _replace(username, spec_id, new)
        _rerun(in_dialog)
    if b2.button("Xoá", width="stretch", key=f"{k}_d"):
        _remove(username, spec_id)
        _rerun(in_dialog)


_STYLE_LABELS = {"Liền": "solid", "Đứt": "dashed", "Chấm nhỏ": "dotted", "Chấm tròn": "dots"}


def _param_widgets(k: str, d: I.IndicatorDef, cur: dict) -> dict:
    """Vẽ ô nhập cho từng tham số của plugin theo loại (số, bật/tắt, chọn, màu), gom theo nhóm."""
    params, groups = {}, {}
    for pk, p in d.params.items():
        groups.setdefault(p.group, []).append((pk, p))
    for gi, (gname, items) in enumerate(groups.items()):
        box = st.expander(gname, expanded=(gi == 0)) if gname else st.container()
        with box:
            cols = st.columns(min(3, len(items)))
            for i, (pk, p) in enumerate(items):
                c, label, wk = cols[i % len(cols)], p.label or pk, f"{k}_{pk}"
                v = cur.get(pk, p.default)
                if p.kind == "bool":
                    params[pk] = c.toggle(label, bool(v), key=wk)
                elif p.kind == "choice":
                    opts = list(p.options)
                    params[pk] = c.selectbox(label, opts, index=opts.index(v) if v in opts else opts.index(p.default), key=wk)
                elif p.kind == "color":
                    params[pk] = c.color_picker(label, v if I._COLOR_RE.match(str(v or "")) else p.default, key=wk)
                elif p.is_int:
                    params[pk] = c.number_input(label, int(p.min), int(p.max), int(v), int(p.step), key=wk)
                else:
                    params[pk] = c.number_input(label, float(p.min), float(p.max), float(v), float(p.step), key=wk)
    return params


def _line_style_rows(k: str, out: I.Output) -> dict:
    """Mỗi đường một hàng: màu · độ dày · kiểu nét (đường dạng cột chỉ chỉnh màu)."""
    if not out.lines:
        st.caption("Chỉ báo này vẽ hình trên biểu đồ; chỉnh màu ở các tham số phía trên.")
        return {}
    st.caption("Màu và kiểu nét từng đường")
    styles = {}
    for i, ln in enumerate(out.lines):
        c0, c1, c2, c3 = st.columns([2.2, 1, 1.2, 1.6], vertical_alignment="center")
        c0.markdown(f"<span style='font-size:13px'>{html.escape(ln.name)}</span>", unsafe_allow_html=True)
        color = c1.color_picker(ln.name, ln.color, key=f"{k}_lc{i}", label_visibility="collapsed")
        e = {"color": color}
        if ln.kind not in ("hist", "hist_c"):
            e["width"] = c2.number_input("Độ dày", 0.5, 5.0, float(min(max(round(ln.width * 2) / 2, 0.5), 5.0)), 0.5,
                                         key=f"{k}_lw{i}", label_visibility="collapsed", help="Độ dày nét")
            labels = list(_STYLE_LABELS)
            cur = next((n for n, v in _STYLE_LABELS.items() if v == ln.style), "Liền")
            e["style"] = _STYLE_LABELS[c3.selectbox("Kiểu nét", labels, index=labels.index(cur), key=f"{k}_ls{i}",
                                                      label_visibility="collapsed")]
        styles[str(i)] = e
    return styles


@st.dialog("Chỉ báo", width="large")
def _add_dialog(key, username, ohlcv, vn) -> None:
    _add_body(key, username, ohlcv, vn)


@st.dialog("Cài đặt chỉ báo", width="medium")
def _edit_dialog(key, username, spec_id, ohlcv, vn) -> None:
    _edit_body(key, username, spec_id, ohlcv, vn)


# ---------------------------------------------------------------- Thanh trên biểu đồ
def bar(key: str, username: str | None, ohlcv: pd.DataFrame, vn, in_dialog: bool = False, lead=None) -> list[I.Output]:
    """Vẽ thanh chỉ báo và trả về các Output cần vẽ lên biểu đồ (chỉ các chỉ báo đang bật và tính được).
    in_dialog=True: biểu đồ đang nằm trong st.dialog (Streamlit cấm lồng dialog) nên dùng popover thay cho hộp thoại."""
    st.html(_CSS)
    key = re.sub(r"[^A-Za-z0-9_]", "_", key)          # khoá có dấu tiếng Việt làm hỏng tên class CSS
    specs = get_specs(username)
    disabled = I.get_disabled_plugins()
    outputs: list[I.Output] = []
    errors: list[str] = []
    chip_css = []
    with st.container(horizontal=True, key=f"indbar_{key}", vertical_alignment="center"):
        if lead:
            lead()          # phần tử đứng đầu hàng (vd. chọn khung Ngày/Tuần trong cửa sổ biểu đồ)
        tip = "Thêm chỉ báo (SMA, EMA, RSI, MACD, Bollinger, SuperTrend… hoặc công thức riêng)"
        if in_dialog:
            with st.popover("Các chỉ báo", icon=":material/function:", help=tip):
                _add_body(key, username, ohlcv, vn, compact=True)
        elif st.button("Các chỉ báo", icon=":material/function:", key=f"indadd_{key}", help=tip):
            _add_dialog(key, username, ohlcv, vn)
        for s in specs:
            err, out = None, None
            if s.get("enabled", True):
                try:
                    out = I.compute(s, ohlcv, vn, disabled)
                except I.IndicatorError as e:
                    err = str(e)
            label = out.label if out else (I.REGISTRY[s["plugin"]].name if s["kind"] == "plugin" and s.get("plugin") in I.REGISTRY else s.get("name", "?"))
            if out:
                outputs.append(out)
            if err:
                errors.append(f"{label}: {err}")
            color = _chip_color(s, out)
            ck = f"indchip_{key}_{s['id']}"
            chip_css.append(f".st-key-indname_{key}_{s['id']}{{--ind-c:{color if I._COLOR_RE.match(color) else '#888'}}}"
                            + (f".st-key-{ck}{{opacity:.5}}" if not s.get("enabled", True) else "")
                            + (f".st-key-{ck}{{border-color:var(--fs-dn)}}" if err else ""))
            with st.container(horizontal=True, key=ck, gap="xxsmall", vertical_alignment="center", width="content"):
                if in_dialog:
                    with st.popover("● " + label, help="Cài đặt"):
                        _edit_body(key, username, s["id"], ohlcv, vn, True)
                elif st.button(label, key=f"indname_{key}_{s['id']}", type="tertiary", help="Cài đặt"):
                    _edit_dialog(key, username, s["id"], ohlcv, vn)
                if st.button("", key=f"indeye_{key}_{s['id']}", type="tertiary", help="Ẩn / hiện",
                             icon=":material/visibility:" if s.get("enabled", True) else ":material/visibility_off:"):
                    _toggle(username, s["id"])
                    _rerun(in_dialog)
                if st.button("", key=f"inddel_{key}_{s['id']}", type="tertiary", help="Xoá", icon=":material/close:"):
                    _remove(username, s["id"])
                    _rerun(in_dialog)
    if chip_css:
        st.html("<style>" + "".join(chip_css) + "</style>")
    for e in errors:
        st.caption(f":red[:material/warning: {e}]")
    return outputs


# ---------------------------------------------------------------- Trang Quản trị: bật/tắt plugin
def render_admin_plugins() -> None:
    with st.expander(f"Plugin chỉ báo ({len(I.REGISTRY)})", icon=":material/extension:", expanded=False):
        st.caption("Plugin là file .py trong thư mục `rs_app/plugins/` (xem README trong đó). Tắt một plugin ở đây có hiệu lực ngay, "
                   "không cần deploy lại; chỉ báo của người dùng dùng plugin đã tắt sẽ báo lỗi cho tới khi bật lại.")
        for e in I.LOAD_ERRORS:
            st.error(f"Không nạp được — {e}")
        if not I.REGISTRY:
            st.info("Chưa có plugin nào.")
            return
        off = I.get_disabled_plugins()
        rows = [{"Bật": d.id not in off, "Tên": d.name, "Mã": d.id, "Danh mục": d.category,
                 "Vị trí": {"overlay": "Chồng lên giá", "volume": "Khung khối lượng"}.get(d.placement, "Khung riêng"), "File": d.source} for d in I.REGISTRY.values()]
        edited = st.data_editor(pd.DataFrame(rows), hide_index=True, width="stretch", key="admin_plugins_tbl",
                                disabled=["Tên", "Mã", "Danh mục", "Vị trí", "File"])
        new_off = set(edited.loc[~edited["Bật"], "Mã"])
        if new_off != off and st.button("Lưu thay đổi plugin", type="primary", key="admin_plugins_save"):
            I.set_disabled_plugins(new_off)
            st.success("Đã lưu.")
            st.rerun()
