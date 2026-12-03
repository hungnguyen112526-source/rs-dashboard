"""FinSight (Streamlit) — điểm vào. Chạy: streamlit run app.py"""
import html
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import auth, engine, home, macro_catalog, macro_pages, pages_extra, ui  # noqa: E402
try:
    from src import ai_chat, ai_tools  # noqa: E402
except ImportError:      # thiếu file AI thì app vẫn chạy bình thường, chỉ không có khung chat
    ai_chat = ai_tools = None
try:
    from src import watch  # noqa: E402
except ImportError:      # thiếu rs_app/src/watch.py thì chỉ trang Theo dõi báo lỗi, không sập cả app
    watch = None
try:
    from src import paper, paper_engine  # noqa: E402
except ImportError:      # thiếu file giao dịch giả lập thì chỉ trang Giao dịch giả lập báo lỗi, không sập cả app
    paper = paper_engine = None

ASSETS = next((d for d in (ROOT / "assets", ROOT.parent / "assets") if d.is_dir()), ROOT / "assets")
_CLEAN = ASSETS / "logo-clean.png"
_FAVICON = _CLEAN if _CLEAN.is_file() else ASSETS / "favicon-192.png"
_LOGO = _ICON = _CLEAN if _CLEAN.is_file() else ASSETS / "logo-mark.png"
# thiếu file ảnh thì dùng emoji / bỏ logo sidebar, không để app sập
st.set_page_config(page_title="FinSight", page_icon=str(_FAVICON) if _FAVICON.is_file() else "📈",
                   layout="wide", initial_sidebar_state="auto")
if _LOGO.is_file():
    st.logo(str(_LOGO), size="medium", icon_image=str(_ICON) if _ICON.is_file() else None)
ui.apply_css()

auth.ensure_admin()
auth.init_session()
if not st.session_state.get("authenticated"):
    ui.render_auth_portal()
    st.stop()

user = st.session_state["user"]
is_admin = user.get("role") == "admin"

# ---- Dữ liệu ----
def _find_data() -> Path | None:
    for base in (ROOT, ROOT.parent):
        p = base / "gia_lich_su_rs.csv"
        if p.exists():
            return p
    return None


@st.cache_data(ttl=600, show_spinner="Đang nạp dữ liệu giá...")
def load_all(path_str: str, mtime: float):
    df = engine.load_prices(path_str)
    stocks, vnindex = engine.split_index(df)
    return stocks, vnindex


data_path = _find_data()
if data_path is None:
    st.error("Không tìm thấy gia_lich_su_rs.csv (đặt cạnh app.py hoặc ở thư mục gốc của repo).")
    st.stop()
MTIME = data_path.stat().st_mtime
stocks, vnindex = load_all(str(data_path), MTIME)
as_of = f"{stocks['date'].max():%d/%m/%Y}"
ui.set_chart_context(vnindex)   # chỉ báo dùng được biến vnindex ở mọi biểu đồ giá

# ---- Sidebar: thương hiệu (trên), menu thu gọn theo nhóm, mốc dữ liệu & thẻ người dùng tích hợp nút Thoát ----
with st.sidebar:
    ui.render_sidebar_brand()
    nav_slot = st.container(key="side_nav")     # menu mục lục: được vẽ ở cuối file (cần có `sections` trước)

    st.html(f'<div class="side-status"><span class="side-dot"></span>'
            f'<span>Dữ liệu đến <b>{html.escape(as_of)}</b> · {stocks["ticker"].nunique()} mã</span></div>')

    with st.container(key="side_foot"):
        _src = pages_extra.load_json("price_source_log.json")     # do fetch_data.py ghi (nguồn giá của từng mã)
        if isinstance(_src, dict) and _src.get("counts"):
            _c = _src["counts"]
            with st.expander("Nguồn cấp dữ liệu giá"):
                st.caption(f"TradingView: **{_c.get('tv', 0)}** · vnstock: **{_c.get('vnstock', 0)}**"
                           + (" · TradingView đang tắt" if _src.get("tv_disabled") else "")
                           + (f"\n\nCập nhật: {_src['updated_at']}" if _src.get("updated_at") else ""))
                if is_admin:
                    _fb = {t: v for t, v in (_src.get("tickers") or {}).items() if v.get("source") != "tv"}
                    if _fb or _src.get("tv_disabled"):
                        if _src.get("tv_disabled_reason"):
                            st.caption(f"Lý do TV tắt: {_src['tv_disabled_reason']}")
                        for t, v in list(_fb.items())[:60]:
                            st.caption(f"**{t}** · {v.get('source')} · {v.get('note', '')}")

    _disp = str(user.get("fullname") or user["username"])
    with st.container(key="side_user"):
        u_col, out_col = st.columns([4.2, 1], vertical_alignment="center", gap="xxsmall")
        u_col.html(f'<div class="side-id"><div class="side-av">{html.escape(_disp[:1].upper())}</div>'
                   f'<div><div class="side-name">{html.escape(_disp)}</div>'
                   f'<span class="side-role">{"Quản trị" if is_admin else "Thành viên"}</span></div></div>')
        if out_col.button("", icon=":material/logout:", help="Đăng xuất", type="tertiary", key="logout_btn"):
            auth.logout()


@st.cache_data(ttl=600)
def cached_quotes(path_str: str, mtime: float):
    s, _ = load_all(path_str, mtime)
    return paper_engine.quote_table(s)


@st.cache_data(ttl=600)
def cached_rs(path_str: str, mtime: float, frame: str):
    s, _ = load_all(path_str, mtime)
    scores = engine.compute_rs(s, frame)
    return scores, engine.industry_rs(scores)


@st.cache_data(ttl=600)
def cached_vol(path_str: str, mtime: float, hour_bucket: str, direction: str = "down"):
    s, _ = load_all(path_str, mtime)
    scores, _ = cached_rs(path_str, mtime, "day")
    rs_map = dict(zip(scores["ticker"], scores["RS"])) if not scores.empty else {}
    return engine.volume_screen(s, rs_map, direction=direction)


@st.cache_data(ttl=600)
def cached_hits(path_str: str, mtime: float, start: str, end: str, weekly: bool, hour_bucket: str,
                direction: str = "down"):
    s, _ = load_all(path_str, mtime)
    scores, _ = cached_rs(path_str, mtime, "day")
    rs_map = dict(zip(scores["ticker"], scores["RS"])) if not scores.empty else {}
    return engine.volume_hits(s, rs_map, start, end, weekly, direction=direction)


# ---- Biểu đồ trong cửa sổ nổi ----
def show_chart(ticker: str, key: str):
    tfk = f"{key}_tf"
    frame = st.session_state.get(tfk) or "Ngày"

    def _tf():      # khung Ngày/Tuần nằm cùng hàng với nút "Các chỉ báo"
        st.segmented_control("Khung biểu đồ", ["Ngày", "Tuần"], default="Ngày", key=tfk, label_visibility="collapsed")

    ohlcv = engine.ohlcv_for(stocks, ticker, "week" if frame == "Tuần" else "day")
    if ohlcv.empty:
        ui.empty_state("inbox", "Không có dữ liệu giá cho mã này", "")
        return
    ui.price_chart(ohlcv, f"{ticker} — {frame}", key=f"{key}_{frame}", in_dialog=True, lead=_tf)   # show_chart chỉ chạy trong st.dialog


def open_chart(frame_df: pd.DataFrame, ticker: str, key: str):
    row = frame_df[frame_df["Mã"] == ticker]
    pills_data = []      # (chữ, class phụ) hiện thành các nhãn nhỏ ở đầu cửa sổ biểu đồ
    if not row.empty:
        r = row.iloc[0]
        if "RS" in r and pd.notna(r["RS"]):
            pills_data.append((f"RS {int(r['RS'])}", " rs"))
        if pd.notna(r.get("Ngành")):
            pills_data.append((str(r["Ngành"]), ""))
        if "GTGD TB20 (tỷ)" in r and pd.notna(r["GTGD TB20 (tỷ)"]):
            pills_data.append((f"GTGD TB20 {r['GTGD TB20 (tỷ)']:,.1f} tỷ", " mut"))

    @st.dialog(f"{ticker}", width="large")
    def _dlg():
        h1, h2 = st.columns([3, 1.3], vertical_alignment="center")
        pills = "".join(f'<span class="dlg-pill{c}">{html.escape(t)}</span>' for t, c in pills_data)
        h1.html(f'<div class="dlg-pills">{pills}</div>')
        if watch:
            with h2:
                watch.toggle(ticker, user["username"], key)
        show_chart(ticker, key)

    _dlg()


def table_with_select(frame_df: pd.DataFrame, key: str, display=None, column_config=None):
    """Bảng + cửa sổ nổi biểu đồ. Chọn mã: tick ô vuông đầu dòng HOẶC dùng ô chọn mã.
    Chỉ mở cửa sổ khi lựa chọn THAY ĐỔI (tránh bật lại mỗi lần gõ bộ lọc); có nút mở lại."""
    ss = st.session_state
    kt, kb, ka = f"{key}_t", f"{key}_b", f"{key}_a"
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    pick_box = c1.selectbox("Chọn mã để xem biểu đồ nến", frame_df["Mã"].tolist(), index=None,
                            placeholder="Gõ hoặc chọn mã...", key=f"{key}_pick",
                            help="Hoặc tick ô vuông ở đầu dòng (cột ngoài cùng bên trái) để mở biểu đồ. Bấm vào chữ trong ô thì chưa chọn dòng.")
    reopen = bool(ss.get(ka)) and c2.button(f"Mở lại biểu đồ {ss.get(ka)}", icon=":material/candlestick_chart:", key=f"{key}_reopen", width="stretch")
    event = st.dataframe(display if display is not None else frame_df, width="stretch", hide_index=True,
                         key=key, on_select="rerun", selection_mode="single-row", column_config=column_config,
                         **tbl_dims(len(frame_df)))

    rows = event.selection.rows
    cur_t = frame_df.iloc[rows[0]]["Mã"] if rows else None
    active = None
    if cur_t != ss.get(kt):
        active = cur_t
    elif pick_box != ss.get(kb):
        active = pick_box
    ss[kt], ss[kb] = cur_t, pick_box
    if active:
        ss[ka] = active
    target = active or (ss.get(ka) if reopen else None)
    if target:
        open_chart(frame_df, target, key)


W = engine.VOL_WINDOWS


def tb_rule(direction: str, full: bool = False) -> str:
    """Chuỗi điều kiện KLGD: giảm dần dùng '<', tăng dần dùng '>' (full=True thêm mốc TB cuối)."""
    op = "<" if direction == "down" else ">"
    n = 4 if full else 3
    return f" {op} ".join(f"TB{w}" for w in W[:n])


# Cỡ bảng: (chiều cao tối đa px, độ cao dòng px). None = tự tính theo số dòng ("Toàn trang").
TBL_SIZES = {"Gọn": (400, None), "Vừa": (640, 40), "Lớn": (900, 46), "Toàn trang": (None, 44)}


def tbl_dims(n_rows: int) -> dict:
    """Tham số height/row_height cho st.dataframe theo cỡ bảng người dùng chọn; bảng ngắn không để khoảng trống."""
    h, rh = TBL_SIZES.get(st.session_state.get("tbl_size") or "Vừa", TBL_SIZES["Vừa"])
    content = (rh or 35) * (n_rows + 1) + 8
    kw = {"height": int(min(h, content) if h else min(content, 5000))}
    if rh:
        kw["row_height"] = rh
    return kw


def frame_filters(with_near: bool = False, key: str = "f"):
    """Thanh lọc 1 hàng đồng bộ chiều cao (khung thời gian · mã gần đạt · cỡ bảng · tìm kiếm)."""
    with st.container(key=f"fbar_{key}"):
        widths = [1.8, 2.8, 1.3, 4.1] if with_near else [1.8, 1.3, 4.5]
        cols = st.columns(widths, vertical_alignment="center")
        frame = cols[0].segmented_control("Khung", ["Ngày", "Tuần"], default="Ngày", key=f"{key}_frame",
                                          label_visibility="collapsed") or "Ngày"
        near = False
        if with_near:
            near = cols[1].toggle("Hiện cả mã gần đạt (3/4 mốc)", key=f"{key}_near",
                                  help=f"{tb_rule('down')} nhưng chưa < TB{W[3]}")
        with cols[-2].popover("Cỡ bảng", icon=":material/tune:", width="stretch"):
            st.segmented_control("Cỡ bảng", list(TBL_SIZES), default="Vừa", key="tbl_size",
                                 help="Phóng to bảng: tăng chiều cao và độ cao dòng để xem được nhiều mã hơn một lúc")
        q = cols[-1].text_input("Tìm kiếm", placeholder="Lọc nhanh theo mã hoặc ngành...", icon=":material/search:",
                                key=f"{key}_q", label_visibility="collapsed").strip().lower()
    return frame, near, q


def _match(df: pd.DataFrame, q: str, ind_col: str) -> pd.DataFrame:
    if not q:
        return df
    name = df[ind_col].fillna("").str.lower()
    if "Mã" in df.columns:
        return df[df["Mã"].str.lower().str.contains(q) | name.str.contains(q)]
    return df[name.str.contains(q)]


# ---------------------------------------------------------------------------
def page_rs():
    ui.page_header("trend", "Xếp hạng sức mạnh giá (RS)", "Điểm 1–99 cho từng mã và ngành: mã nào, ngành nào đang mạnh hơn phần còn lại của thị trường")
    frame_ui, _, q = frame_filters(key="rs")
    frame = "week" if frame_ui == "Tuần" else "day"
    scores, ind = cached_rs(str(data_path), MTIME, frame)
    if scores.empty:
        ui.empty_state("inbox", "Không đủ dữ liệu để tính RS ở khung này", "")
        return

    top = ind.iloc[0]
    ui.kpi_row([
        ("Mã được xếp hạng", f"{len(scores)}", "Mã đủ dữ liệu (≥ 120 phiên) để tính RS"),
        ("Số ngành", f"{len(ind)}", None),
        ("Ngành mạnh nhất", str(top["industry"]), f"RS ngành {int(top['RS_nganh'])}"),
        ("Mã RS ≥ 90", f"{int((scores['RS'] >= 90).sum())}", f"Dữ liệu đến {as_of}"),
    ])

    unit = "tuần" if frame == "week" else "phiên"
    size = engine.WEEKLY_BLOCK_SIZE if frame == "week" else engine.BLOCK_SIZE
    with st.container(border=True, key="card_rs_table"):
        st.caption("Điểm thô = 0.4×%Δ(khối gần nhất) + 0.3×%Δ(khối kế) + 0.2×%Δ(khối kế nữa) + 0.1×%Δ(khối xa nhất). "
                   "RS = thứ hạng quy đổi thang 1–99.")
        tab_stock, tab_ind = st.tabs(["Cổ phiếu", "Ngành"])
        with tab_stock:
            view = scores.rename(columns={"ticker": "Mã", "industry": "Ngành", "raw_score": "Điểm thô"}).copy()
            for i in range(1, 5):
                view = view.rename(columns={f"pct_block{i}": f"Khối {i} ({size} {unit}) %"})
            view = _match(view, q, "Ngành")
            view = view[["Mã", "Ngành"] + [c for c in view.columns if c.startswith("Khối")] + ["Điểm thô", "RS"]]
            view = view.reset_index(drop=True)
            st.caption(f"{len(view)} mã")
            if view.empty:
                ui.empty_state("search", "Không có mã nào khớp bộ lọc", "")
            else:
                table_with_select(view, f"rs_tbl_{frame}", display=ui.style_rs(view),
                                  column_config={"Mã": ui.CODE_COLUMN, "RS": ui.RS_COLUMN})
        with tab_ind:
            v = ind.rename(columns={"industry": "Ngành", "raw_score": "Điểm thô ngành",
                                    "RS_nganh": "RS ngành", "so_ma": "Số mã"})
            v = _match(v, q, "Ngành").reset_index(drop=True)
            st.dataframe(v.style.apply(ui._zebra, axis=None).format({"Điểm thô ngành": "{:.2f}"}),
                         width="stretch", hide_index=True, **tbl_dims(len(v)),
                         column_config={"RS ngành": st.column_config.ProgressColumn("RS ngành", min_value=1,
                                                                                    max_value=99, format="%d")})


# ---------------------------------------------------------------------------
def page_vol():
    now = datetime.now(engine.VN_TZ)
    ui.page_header("activity", "Lọc khối lượng giao dịch", "Sàng lọc cổ phiếu theo xu hướng khối lượng trung bình TB10 · TB20 · TB30 · TB50")
    dir_ui = st.segmented_control("Xu hướng khối lượng", ["Giảm dần", "Tăng dần"], default="Giảm dần",
                                  key="vol_dir", help="Giảm dần: khối lượng co hẹp (tích luỹ/đi ngang). "
                                  "Tăng dần: khối lượng nở ra (dòng tiền đang vào).") or "Giảm dần"
    direction = "up" if dir_ui == "Tăng dần" else "down"
    word = "tăng dần" if direction == "up" else "giảm dần"
    TB_RULE = tb_rule(direction)
    TB_FULL = tb_rule(direction, full=True)
    op = ">" if direction == "up" else "<"
    day_df, week_df, last_d, last_w = cached_vol(str(data_path), MTIME, f"{now:%Y-%m-%d}-{now.hour >= 15}", direction)

    def _n(df, n):
        return int((df["Số mốc đạt"] == n).sum()) if len(df) else 0

    ui.kpi_row([
        ("Mã đủ 4 mốc · Ngày", f"{_n(day_df, 4)}", f"Tính đến {last_d}" if last_d else None),
        ("Mã đủ 4 mốc · Tuần", f"{_n(week_df, 4)}", f"Tính đến {last_w}" if last_w else None),
        ("Mã gần đạt (3/4) · Ngày", f"{_n(day_df, 3)}", f"{TB_RULE} nhưng chưa {op} TB{W[3]}"),
        ("Dữ liệu đến", as_of, None),
    ])

    if direction == "up":
        meaning = ("tìm cổ phiếu có lượng khớp lệnh đang nở ra dần (khối lượng gần đây lớn hơn mức trung bình dài hơn, "
                   "thường gặp khi dòng tiền bắt đầu vào)")
        pct_note = "số càng dương thì khối lượng gần đây càng vượt mức trung bình dài hạn"
    else:
        meaning = "tìm cổ phiếu có lượng khớp lệnh đang co hẹp dần (thường gặp khi tích luỹ/đi ngang)"
        pct_note = "số càng âm thì khối lượng càng cạn"
    with st.expander("Bộ lọc này làm gì? Cách đọc kết quả", icon=":material/menu_book:"):
        st.markdown(
            f"- **Ý nghĩa:** {meaning}. Đây là công cụ sàng lọc, **không phải tín hiệu mua/bán**.\n"
            f"- **Điều kiện:** KLGD trung bình {TB_FULL.replace('TB', '')} (phiên với khung Ngày, tuần với khung Tuần; "
            "KLGD tuần = tổng các phiên trong tuần kết thúc thứ Sáu).\n"
            f"- **Số mốc đạt:** 4/4 = đạt đủ (mặc định hiển thị); 3/4 = mới đạt {TB_RULE.replace(' ', '')}, chưa {op} TB{W[3]}.\n"
            f"- **{engine.PCT_COL}:** {pct_note}.\n"
            "- **GTGD TB20 (tỷ):** giá trị giao dịch TB 20 phiên, chỉ để tham khảo thanh khoản — không dùng để lọc.\n"
            "- **Khoảng thời gian:** bảng liệt kê mọi mã từng đủ điều kiện ở ít nhất một phiên/tuần trong khoảng bạn chọn.\n"
            "- Phiên/tuần đang diễn ra không được tính."
        )

    frame_ui, _, q = frame_filters(key="vol")
    is_week = frame_ui == "Tuần"
    unit = "tuần" if is_week else "phiên"
    last = last_w if is_week else last_d
    with st.container(border=True, key="card_vol_table"):
        end_d = datetime.strptime(last, "%d/%m/%Y").date() if last else datetime.now(engine.VN_TZ).date()
        back = 90 if is_week else 30
        st.caption(f"Chọn khoảng thời gian: trả về các mã **từng** đủ điều kiện ({TB_FULL}) ở ít nhất một {unit} trong khoảng.")
        rng = st.date_input("Khoảng thời gian", value=(end_d - timedelta(days=back), end_d),
                            min_value=stocks["date"].min().date(), max_value=end_d, format="DD/MM/YYYY",
                            key=f"vol_rng_{'w' if is_week else 'd'}")
        if not (isinstance(rng, (tuple, list)) and len(rng) == 2):
            st.info("Chọn đủ ngày bắt đầu và ngày kết thúc.")
            return
        data = cached_hits(str(data_path), MTIME, str(rng[0]), str(rng[1]), is_week, f"{now:%Y-%m-%d}-{now.hour >= 15}", direction)
        if len(data):
            data = _match(data, q, "Ngành").reset_index(drop=True)
        if data.empty:
            st.info(f"Không có mã nào từng có khối lượng {word} trong khoảng này.")
            return
        st.caption(f"{len(data)} mã")
        pct = engine.PCT_COL + " (lần cuối)"
        table_with_select(data, f"vol_tbl_{'w' if is_week else 'd'}",
                          display=data.style.apply(ui._zebra, axis=None).format({pct: "{:.1f}%"}, na_rep="–"),
                          column_config={"Mã": ui.CODE_COLUMN, "RS": ui.RS_COLUMN})


# ---------------------------------------------------------------------------
# Các trang còn lại (logic nằm trong src/pages_extra.py)
# ---------------------------------------------------------------------------
def page_news():
    pages_extra.render_news(pages_extra.load_json("news_data.json"), user["username"])


def page_flow():
    pages_extra.render_flow(stocks, vnindex, str(data_path), MTIME)


def page_fin():
    ind_map = stocks.drop_duplicates("ticker").set_index("ticker")["industry"].to_dict()
    pages_extra.render_fin(pages_extra.load_json("financials_data.json"), ind_map)


def page_macro():
    pages_extra.render_macro(pages_extra.load_json("macro_data.json"),
                             pages_extra.load_json("bond_yields.json"), vnindex,
                             pages_extra.load_json("world_indices.json"), econ_only=True)


@st.cache_data(ttl=600, show_spinner="Đang dựng danh mục chỉ số...")
def cached_catalog(path_str: str, mtime: float, stamp: str, _stocks, _vnindex, _macro, _bonds, _world):
    return macro_catalog.build_catalog(_macro, _bonds, _world, _vnindex, _stocks)


def _catalog():
    macro, bonds, world = (pages_extra.load_json(n) for n in ("macro_data.json", "bond_yields.json", "world_indices.json"))
    stamp = "|".join(str((d or {}).get("updated_at", "")) for d in (macro, bonds, world))
    return cached_catalog(str(data_path), MTIME, stamp, stocks, vnindex, macro or {}, bonds or {}, world or {}), macro, bonds, world


def page_markets():
    cat, macro, bonds, world = _catalog()
    macro_pages.render_markets(cat, macro or {}, bonds or {}, world or {}, vnindex)


def page_compare():
    cat, *_ = _catalog()
    macro_pages.render_compare(cat, user["username"])


def page_calendar():
    pages_extra.render_calendar(pages_extra.load_json("calendar_data.json"))


def page_watch():
    if watch is None:
        st.error("Thiếu file `rs_app/src/watch.py` trên GitHub. Hãy up file này vào thư mục `rs_app/src/` rồi Reboot app.")
        return
    now = datetime.now(engine.VN_TZ)
    day_df, _, _, _ = cached_vol(str(data_path), MTIME, f"{now:%Y-%m-%d}-{now.hour >= 15}")
    scores, _ = cached_rs(str(data_path), MTIME, "day")
    watch.render(stocks, user["username"], scores, day_df, pages_extra.load_json("financials_data.json"))


def page_paper():
    if paper is None:
        st.error("Thiếu file `paper.py`, `paper_engine.py` hoặc `paper_store.py` trong `rs_app/src/` trên GitHub. "
                 "Hãy up đủ 3 file này rồi Reboot app.")
        return
    scores, _ = cached_rs(str(data_path), MTIME, "day")
    paper.render(stocks, vnindex, user["username"], scores, cached_quotes(str(data_path), MTIME))


def page_admin():
    ui.render_admin_page()


def page_home():
    scores, ind = cached_rs(str(data_path), MTIME, "day")
    home.render(user, as_of, vnindex, scores, ind, stocks["ticker"].nunique(), PAGE_BY_PATH, stocks)


# ---- Điều hướng ở thanh bên trái ----
_P = {
    "trangchu": st.Page(page_home, title="Trang chủ", icon=":material/home:", url_path="trangchu", default=True),
    "rs": st.Page(page_rs, title="Xếp hạng RS", icon=":material/trending_up:", url_path="rs"),
    "dongtien": st.Page(page_flow, title="Dòng tiền", icon=":material/bar_chart:", url_path="dongtien"),
    "klgd": st.Page(page_vol, title="Lọc KLGD", icon=":material/stacked_bar_chart:", url_path="klgd"),
    "vimo": st.Page(page_macro, title="Vĩ mô", icon=":material/public:", url_path="vimo"),
    "lienthitruong": st.Page(page_markets, title="Liên thị trường", icon=":material/hub:", url_path="lienthitruong"),
    "sosanh": st.Page(page_compare, title="So sánh", icon=":material/compare_arrows:", url_path="sosanh"),
    "lich": st.Page(page_calendar, title="Lịch kinh tế", icon=":material/calendar_month:", url_path="lich"),
    "tintuc": st.Page(page_news, title="Tin tức", icon=":material/newspaper:", url_path="tintuc"),
    "bctc": st.Page(page_fin, title="BCTC", icon=":material/description:", url_path="bctc"),
    "theodoi": st.Page(page_watch, title="Theo dõi", icon=":material/star:", url_path="theodoi"),
    "giaodich": st.Page(page_paper, title="Giao dịch giả lập", icon=":material/sports_esports:", url_path="giaodich"),
}
# Menu bên trái chia thành các mục lớn; mỗi mục chứa các trang con. Khoá "" = trang đứng riêng, không có tiêu đề mục.
# Đổi tên/sắp xếp mục ở đây (url_path của từng trang giữ nguyên nên link cũ không hỏng).
sections = {
    "": [_P["trangchu"]],
    "Phân tích kỹ thuật": [_P["rs"], _P["dongtien"], _P["klgd"]],
    "Phân tích vĩ mô": [_P["vimo"], _P["lienthitruong"], _P["sosanh"], _P["lich"]],
    "Tin tức & BCTC": [_P["tintuc"], _P["bctc"]],
    "Cá nhân & thực hành": [_P["theodoi"], _P["giaodich"]],
}
if is_admin:
    sections["Quản trị"] = [st.Page(page_admin, title="Quản trị hệ thống", icon=":material/shield_person:", url_path="admin")]
PAGE_BY_PATH = {p.url_path: p for group in sections.values() for p in group}
SECTION_ICONS = {
    "Phân tích kỹ thuật": ":material/candlestick_chart:",
    "Phân tích vĩ mô": ":material/public:",
    "Tin tức & BCTC": ":material/newspaper:",
    "Cá nhân & thực hành": ":material/bookmarks:",
}


def render_nav(groups: dict, container, current) -> None:
    """Menu mục lục tự vẽ (st.navigation chỉ dùng để định tuyến, position="hidden").
    Mục nhiều trang: khối bấm để thu gọn/mở ra, tự mở mục đang xem. Mục chỉ có 1 trang: bấm thẳng, không lặp tên."""
    cur = getattr(current, "url_path", None)
    with container:
        for name, group in groups.items():
            if name and len(group) > 1:
                label = f"{SECTION_ICONS.get(name, '')} {name}".strip()
                with st.expander(label, expanded=any(pg.url_path == cur for pg in group)):
                    for pg in group:
                        st.page_link(pg, label=pg.title, icon=pg.icon, width="stretch")
            else:
                for pg in group:
                    with st.container(key=f"nav_top_{pg.url_path}"):
                        st.page_link(pg, label=pg.title, icon=pg.icon, width="stretch")


current_page = st.navigation(sections, position="hidden")
render_nav(sections, nav_slot, current_page)
current_page.run()


# ---- Khung chat AI nổi (bật/tắt bằng nút 💬 góc dưới phải) ----
def _ai_volume(direction: str = "down"):
    now = datetime.now(engine.VN_TZ)
    return cached_vol(str(data_path), MTIME, f"{now:%Y-%m-%d}-{now.hour >= 15}", direction)


if ai_chat is not None:
    ai_chat.render(
        ai_tools.AIData(
            stocks=stocks, vnindex=vnindex,
            scores_fn=lambda frame: cached_rs(str(data_path), MTIME, frame)[0],
            industry_fn=lambda frame: cached_rs(str(data_path), MTIME, frame)[1],
            volume_fn=_ai_volume,
            json_fn=pages_extra.load_json,
            as_of=as_of),
        username=user["username"], page=getattr(current_page, "title", "") or "")
