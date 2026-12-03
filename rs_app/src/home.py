"""Trang chủ: giới thiệu web + số liệu nổi bật + lưới tính năng cân đối."""
import html

import pandas as pd
import streamlit as st

from src import ui

HERO_CSS = """
<style>
.home-hero {
  position: relative; overflow: hidden; padding: 1.55rem 1.75rem 1.45rem; border-radius: var(--fs-r-xl);
  border: 1px solid var(--fs-line); margin-bottom: 1rem;
  background:
    radial-gradient(95% 130% at 100% 0%, var(--fs-accent-tint) 0%, transparent 58%),
    radial-gradient(80% 110% at 0% 100%, var(--fs-tint) 0%, transparent 62%),
    var(--fs-card);
  box-shadow: var(--fs-card-shadow);
}
.home-hero-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; margin-bottom: .55rem; }
.home-kicker { font-weight: 600; letter-spacing: .06em; text-transform: uppercase; font-size: .74rem; color: var(--fs-muted); }
.home-pill {
  display: inline-flex; align-items: center; gap: .45rem; padding: .24rem .72rem; border-radius: 999px;
  font-size: .76rem; font-weight: 600; background: var(--fs-subtle); border: 1px solid var(--fs-line); color: var(--fs-text);
  font-variant-numeric: tabular-nums;
}
.home-pill::before {
  content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--fs-accent);
  box-shadow: 0 0 0 3px var(--fs-accent-tint);
}
.home-title { font-size: clamp(1.85rem, 3.6vw, 2.55rem); font-weight: 800; letter-spacing: -.035em; line-height: 1.12; margin: 0 0 .5rem; color: var(--fs-text); }
.home-title span { color: var(--fs-accent); }
.home-lead { font-size: .95rem; line-height: 1.62; max-width: 52rem; color: var(--fs-muted); margin: 0; }

.home-feat-cat { font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--fs-accent); margin-bottom: .35rem; }
.home-card-title { font-weight: 700; font-size: .98rem; letter-spacing: -.015em; display: flex; align-items: center; gap: .55rem; color: var(--fs-text); }
.home-ic {
  flex: 0 0 auto; width: 2rem; height: 2rem; border-radius: var(--fs-r-md); display: grid; place-items: center;
  color: var(--fs-primary); background: var(--fs-tint); border: 1px solid var(--fs-line);
}
.home-card-text { font-size: .83rem; color: var(--fs-muted); line-height: 1.55; min-height: 4.1em; margin: .45rem 0 .35rem; }
.home-box-title { font-size: .96rem; font-weight: 700; color: var(--fs-text); margin: 0 0 .55rem; }
.home-step { display: flex; gap: .75rem; align-items: flex-start; margin: .55rem 0; font-size: .86rem; line-height: 1.48; color: var(--fs-muted); }
.home-step b { color: var(--fs-text); font-weight: 600; }
.home-step span.n {
  flex: 0 0 auto; width: 1.6rem; height: 1.6rem; border-radius: var(--fs-r-sm); display: grid; place-items: center;
  background: var(--fs-tint); color: var(--fs-primary); font-weight: 700; font-size: .78rem; border: 1px solid var(--fs-line);
}
.home-note {
  font-size: .78rem; color: var(--fs-muted); line-height: 1.55; margin-top: 1.2rem; padding: .7rem .95rem;
  border-radius: var(--fs-r-md); background: var(--fs-subtle); border: 1px solid var(--fs-line);
}
[class*="st-key-card_home_f_"] { transition: border-color .15s ease, transform .15s ease, box-shadow .15s ease; }
[class*="st-key-card_home_f_"]:hover { border-color: var(--fs-ring) !important; transform: translateY(-2px); }
</style>
"""

FEATURES = [
    ("rs", "trend", "Kỹ thuật", "Xếp hạng RS", "Điểm sức mạnh giá 1–99 cho từng mã và từng ngành, xem theo khung ngày hoặc tuần."),
    ("dongtien", "flow", "Kỹ thuật", "Chỉ số dòng tiền", "Dòng tiền tổng hợp có trọng số thanh khoản cho toàn thị trường, từng ngành và tập đoàn."),
    ("klgd", "activity", "Kỹ thuật", "Lọc KLGD", "Sàng lọc cổ phiếu có khối lượng co hẹp tích luỹ hoặc bung nở dòng tiền theo 4 mốc TB."),
    ("vimo", "globe", "Vĩ mô", "Kinh tế vĩ mô", "Lãi suất điều hành, lạm phát, chỉ báo dẫn dắt kinh tế Mỹ – Việt Nam và dự báo FOMC."),
    ("lienthitruong", "hub", "Vĩ mô", "Liên thị trường", "Bức tranh chung trái phiếu chính phủ, chứng khoán thế giới, hàng hóa và tỷ giá."),
    ("sosanh", "compare", "Vĩ mô", "So sánh chuỗi", "Đặt tối đa 8 chỉ số lên cùng biểu đồ: chuẩn hóa gốc 100, Z-score, tỷ số và tương quan trượt."),
    ("lich", "calendar", "Vĩ mô", "Lịch kinh tế", "Lịch công bố dữ liệu kinh tế quan trọng trong nước và quốc tế theo giờ Việt Nam."),
    ("tintuc", "news", "Thông tin", "Tin tức tổng hợp", "Điểm tin tài chính – doanh nghiệp tự động gắn nhãn mã cổ phiếu và lọc theo chuyên mục."),
    ("bctc", "file", "Thông tin", "Báo cáo tài chính", "Kết quả kinh doanh, bảng cân đối, lưu chuyển tiền tệ và chỉ số tài chính theo quý."),
    ("theodoi", "star", "Cá nhân", "Danh sách theo dõi", "Lưu danh mục quan tâm kèm ghi chú cá nhân, đối chiếu nhanh điểm RS, KLGD và BCTC."),
    ("giaodich", "game", "Cá nhân", "Giao dịch giả lập", "Thực hành đặt lệnh mua/bán T+2 với vốn ảo sát phí, thuế và giá khớp thị trường."),
]

# Ba hàng lấp đầy 100% cột (3 + 4 + 4 = 11 trang), không để cột trống lệch bố cục
ROWS = [
    ["rs", "dongtien", "klgd"],
    ["vimo", "lienthitruong", "sosanh", "lich"],
    ["tintuc", "bctc", "theodoi", "giaodich"],
]


def _vnindex_card(vnindex: pd.DataFrame) -> tuple[str, str | None]:
    """(giá trị, mức thay đổi so với phiên trước)"""
    if vnindex is None or vnindex.empty:
        return "—", None
    c = vnindex.sort_values("date")["close"].reset_index(drop=True)
    if len(c) < 2:
        return f"{c.iloc[-1]:,.2f}", None
    return f"{c.iloc[-1]:,.2f}", f"{(c.iloc[-1] / c.iloc[-2] - 1) * 100:+.2f}%"


def _movers(stocks: "pd.DataFrame | None", min_gtgd: float = 3.0):
    """(bảng mã: ticker, close, pct, gtgd, industry; ngày; ngày trước) cho phiên gần nhất. gtgd = tỷ đồng/phiên."""
    if stocks is None or stocks.empty:
        return None
    last = stocks["date"].max()
    recent = stocks[stocks["date"] >= last - pd.Timedelta(days=14)]
    dates = sorted(recent["date"].unique())
    if len(dates) < 2:
        return None
    d1, d0 = dates[-1], dates[-2]
    a = recent[recent["date"] == d1].drop_duplicates("ticker").set_index("ticker")
    b = recent[recent["date"] == d0].drop_duplicates("ticker").set_index("ticker")
    j = a.join(b[["close"]], rsuffix="_p", how="inner")
    j = j[(j["close_p"] > 0) & (j["close"] > 0)]
    j["pct"] = (j["close"] / j["close_p"] - 1) * 100
    j["gtgd"] = j["close"] * 1000.0 * j["volume"].astype(float) / 1e9
    j = j[j["gtgd"] >= min_gtgd].reset_index()
    return j[["ticker", "close", "pct", "gtgd", "industry"]], d1, d0


def _spark_map(stocks: "pd.DataFrame | None", tickers, n: int = 30) -> dict:
    if stocks is None or not len(tickers):
        return {}
    sub = stocks[stocks["ticker"].isin(list(tickers))].sort_values("date")
    return {t: g["close"].astype(float).tail(n).tolist() for t, g in sub.groupby("ticker")}


def _vn_spark(vnindex: pd.DataFrame, n: int = 60):
    if vnindex is None or vnindex.empty:
        return None
    return vnindex.sort_values("date")["close"].astype(float).tail(n).tolist()


def render(user: dict, as_of: str, vnindex: pd.DataFrame, scores: pd.DataFrame, ind: pd.DataFrame, n_tickers: int,
           pages: dict, stocks: "pd.DataFrame | None" = None) -> None:
    """pages: {url_path: st.Page} để tạo nút chuyển trang."""
    st.html(HERO_CSS)
    name = user.get("fullname") or user.get("username", "")
    n_ind = len(ind) if ind is not None else 0
    st.html(f"""
    <div class="home-hero">
      <div class="home-hero-top">
        <div class="home-kicker">Xin chào, {html.escape(str(name))}</div>
        <div class="home-pill">Dữ liệu đến {html.escape(as_of)} · {n_tickers} mã · {n_ind} ngành</div>
      </div>
      <div class="home-title">Fin<span>Sight</span> Terminal</div>
      <p class="home-lead">Hệ thống phân tích sức mạnh giá tương đối (RS) và dòng tiền cổ phiếu Việt Nam — nhìn nhanh ngành dẫn dắt,
      lọc cổ phiếu mạnh hơn thị trường, đối chiếu báo cáo tài chính, vĩ mô liên thị trường và hỏi đáp trực tiếp cùng trợ lý AI.</p>
    </div>""")

    # ---- Số liệu nổi bật (lấy từ dữ liệu thật) ----
    if scores is not None and not scores.empty and ind is not None and not ind.empty:
        vn = _vnindex_card(vnindex)
        top = ind.iloc[0]
        tone = "up" if (vn[1] or "").startswith("+") else ("dn" if (vn[1] or "").startswith("-") else "")
        n90 = int((scores["RS"] >= 90).sum())
        mv = _movers(stocks, min_gtgd=0.0)
        if mv is not None:
            _all, d1, _d0 = mv
            n_up, n_dn = int((_all["pct"] > 0).sum()), int((_all["pct"] < 0).sum())
            breadth = (f"{n_up:,} tăng · {n_dn:,} giảm", f"{n_up / max(n_up + n_dn, 1):.0%} mã tăng", "up" if n_up >= n_dn else "dn")
        else:
            breadth = (f"{len(scores):,}", "Mã đủ chuẩn RS (≥ 120 phiên)", "")
        ui.kpi_row([
            ("VN-Index", vn[0], (vn[1] or "—") + " phiên gần nhất", tone, _vn_spark(vnindex)),
            ("Độ rộng thị trường", breadth[0], breadth[1], breadth[2]),
            ("Ngành dẫn dắt", str(top["industry"]), f"RS ngành {int(top['RS_nganh'])}", "ac"),
            ("Cổ phiếu RS ≥ 90", f"{n90}", f"Top {n90 / max(len(scores), 1):.0%} toàn thị trường", "ac"),
        ], tag="hm")

        # ---- Bức tranh thị trường: phân bố RS + heatmap ngành ----
        ui.section("Bức tranh thị trường")
        lc, rc = st.columns([2, 3], gap="medium")
        with lc.container(border=True, key="card_home_dist"):
            st.markdown("**Phân bố sức mạnh RS** · *Khung ngày*")
            rs = scores["RS"]
            st.html(ui.dist_bar([
                ("RS ≥ 80", int((rs >= 80).sum()), "var(--fs-up)"),
                ("50–79", int(((rs >= 50) & (rs < 80)).sum()), "color-mix(in srgb, var(--fs-up) 45%, var(--fs-line-strong))"),
                ("30–49", int(((rs >= 30) & (rs < 50)).sum()), "color-mix(in srgb, var(--fs-dn) 45%, var(--fs-line-strong))"),
                ("< 30", int((rs < 30).sum()), "var(--fs-dn)"),
            ]))
            if mv is not None:
                st.markdown(f"**Biến động phiên {pd.Timestamp(d1):%d/%m}** · *so với phiên trước*")
                st.html(ui.dist_bar([
                    ("Tăng", n_up, "var(--fs-up)"),
                    ("Đứng giá", len(_all) - n_up - n_dn, "var(--fs-line-strong)"),
                    ("Giảm", n_dn, "var(--fs-dn)"),
                ]))
        with rc.container(border=True, key="card_home_heat"):
            st.markdown("**Bản đồ nhiệt ngành** · *RS ngành, khung ngày*")
            hv = ind.head(24).rename(columns={"RS_nganh": "v"})
            if "so_ma" in hv.columns:
                hv["sub"] = hv["so_ma"].map(lambda n: f" · {int(n)} mã")
            st.html(ui.heat_tiles(hv.to_dict("records"), "v", "industry", "sub" if "sub" in hv.columns else None))

        # ---- Tâm điểm: ngành, RS, tăng/giảm mạnh ----
        ui.section("Tâm điểm thị trường hôm nay")
        c1, c2 = st.columns(2, gap="medium")
        with c1.container(border=True, key="card_home_ind"):
            st.markdown("**Top 5 ngành mạnh nhất** · *Khung ngày*")
            v = ind.head(5).rename(columns={"industry": "Ngành", "RS_nganh": "RS ngành", "so_ma": "Số mã"})
            cols_keep = [c for c in ("Ngành", "Số mã", "RS ngành") if c in v.columns]
            st.dataframe(v[cols_keep], hide_index=True, width="stretch",
                         column_config={"RS ngành": st.column_config.ProgressColumn("RS ngành", min_value=1, max_value=99, format="%d")})
        with c2.container(border=True, key="card_home_stk"):
            st.markdown("**Top 5 cổ phiếu dẫn đầu RS** · *Khung ngày*")
            v = scores.head(5).rename(columns={"ticker": "Mã", "industry": "Ngành"})[["Mã", "Ngành", "RS"]]
            sp = _spark_map(stocks, v["Mã"].tolist())
            cfg = {"Mã": ui.CODE_COLUMN, "RS": ui.RS_COLUMN}
            if sp:
                v["30 phiên"] = v["Mã"].map(lambda t: sp.get(t, []))
                cfg["30 phiên"] = st.column_config.LineChartColumn("30 phiên")
            st.dataframe(v, hide_index=True, width="stretch", column_config=cfg)

        if mv is not None:
            liq = _movers(stocks, min_gtgd=5.0)
            if liq is not None and not liq[0].empty:
                tbl = liq[0]
                g1, g2 = st.columns(2, gap="medium")
                for col, key, title, frame in (
                    (g1, "card_home_gain", "Tăng mạnh nhất phiên", tbl.nlargest(5, "pct")),
                    (g2, "card_home_lose", "Giảm mạnh nhất phiên", tbl.nsmallest(5, "pct")),
                ):
                    with col.container(border=True, key=key):
                        st.markdown(f"**{title}** · *GTGD ≥ 5 tỷ*")
                        sp = _spark_map(stocks, frame["ticker"].tolist())
                        out = pd.DataFrame({"Mã": frame["ticker"].values, "Giá (nghìn)": frame["close"].values,
                                            "%": frame["pct"].values, "GTGD (tỷ)": frame["gtgd"].values,
                                            "30 phiên": [sp.get(t, []) for t in frame["ticker"]]})
                        up_dir = key == "card_home_gain"
                        st.dataframe(ui._cellmap(out.style, ui._fg_sign, ["%"]), hide_index=True, width="stretch", column_config={
                            "Mã": ui.CODE_COLUMN,
                            "Giá (nghìn)": st.column_config.NumberColumn(format="%.2f"),
                            "%": st.column_config.NumberColumn("% phiên", format="%+.2f%%"),
                            "GTGD (tỷ)": st.column_config.NumberColumn(format="%.1f"),
                            "30 phiên": st.column_config.LineChartColumn("30 phiên", color="green" if up_dir else "red"),
                        })
    else:
        with st.container(border=True, key="card_home_empty"):
            ui.empty_state("inbox", "Chưa có dữ liệu để hiển thị", "Dữ liệu giá đang được cập nhật hoặc chưa đủ lịch sử (≥ 120 phiên). Thử tải lại trang sau ít phút.")

    # ---- Danh mục công cụ phân tích (Bento Grid 3 hàng lấp đầy cột) ----
    ui.section("Không gian phân tích")
    by_path = {f[0]: f for f in FEATURES}
    for row_paths in ROWS:
        cols = st.columns(len(row_paths), gap="medium")
        for col, path in zip(cols, row_paths):
            _, icon, cat_badge, title, text = by_path[path]
            with col.container(border=True, key=f"card_home_f_{path}"):
                st.html(
                    f'<div class="home-feat-cat">{html.escape(cat_badge)}</div>'
                    f'<div class="home-card-title"><span class="home-ic fs-ic">{ui.icon_svg(icon)}</span>{html.escape(title)}</div>'
                    f'<div class="home-card-text">{html.escape(text)}</div>'
                )
                page = pages.get(path)
                if page is not None:
                    st.page_link(page, label="Mở công cụ", icon=":material/arrow_forward:", width="stretch")

    # ---- Phương pháp RS & Quy trình sử dụng ----
    ui.section("Phương pháp & Quy trình")
    left, right = st.columns([3, 2], gap="medium")
    with left.container(border=True, key="card_home_rs"):
        st.html('<div class="home-box-title">Chỉ số RS (Relative Strength) được tính thế nào?</div>')
        st.markdown(
            "**RS (1–99)** đo sức mạnh tăng giá tương đối của một cổ phiếu so với toàn bộ thị trường. "
            "Ví dụ **RS = 92** nghĩa là cổ phiếu đó đang có hiệu suất giá vượt trội hơn 92% số mã trên sàn.\n\n"
            "- **Công thức trọng số:** Lấy biến động giá của 4 chu kỳ liên tiếp (mỗi chu kỳ 30 phiên cho khung Ngày, "
            "hoặc 20 tuần cho khung Tuần) nhân trọng số **40% · 30% · 20% · 10%** (ưu tiên giai đoạn gần nhất).\n"
            "- **Xếp hạng ngành:** Điểm thô trung bình của các mã trong cùng nhóm ngành, quy đổi sang thang phân vị 1–99."
        )
    with right.container(border=True, key="card_home_how"):
        st.html("""
        <div class="home-box-title">Quy trình lọc cổ phiếu 4 bước</div>
        <div class="home-step"><span class="n">1</span><div><b>Chọn ngành &amp; mã dẫn dắt</b> — Ưu tiên nhóm ngành có RS cao và cổ phiếu RS ≥ 80.</div></div>
        <div class="home-step"><span class="n">2</span><div><b>Kiểm tra KLGD &amp; dòng tiền</b> — Tìm vùng tích luỹ cạn cung hoặc phiên tiền vào.</div></div>
        <div class="home-step"><span class="n">3</span><div><b>Đối chiếu BCTC &amp; vĩ mô</b> — Đánh giá nền tảng lợi nhuận và bối cảnh lãi suất, tỷ giá.</div></div>
        <div class="home-step"><span class="n">4</span><div><b>Tra cứu nhanh bằng AI</b> — Bấm nút <b>Hỏi AI</b> góc dưới phải để tổng hợp số liệu tức thì.</div></div>""")

    st.html('<div class="home-note"><b>Lưu ý miễn trừ trách nhiệm:</b> Mọi dữ liệu và phân tích trên FinSight chỉ phục vụ mục đích tra cứu '
            'và sàng lọc thông tin, không phải khuyến nghị mua/bán chứng khoán. Dữ liệu tổng hợp tự động có thể trễ hoặc sai số; '
            'vui lòng kiểm chứng trước khi ra quyết định đầu tư.</div>')
