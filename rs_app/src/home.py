"""Trang chủ: giới thiệu web + độ rộng sức mạnh RS + lưới tính năng Bento cân đối."""
import html

import pandas as pd
import streamlit as st

from src import ui

HERO_CSS = """
<style>
.home-hero {
  position: relative; overflow: hidden; padding: 1.65rem 1.85rem 1.45rem; border-radius: 18px;
  border: 1px solid var(--fs-line); margin-bottom: .95rem;
  background:
    radial-gradient(circle at 1px 1px, var(--fs-line) 1px, transparent 0) 0 0 / 24px 24px,
    radial-gradient(90% 130% at 100% 0%, var(--fs-accent-tint) 0%, transparent 56%),
    radial-gradient(80% 110% at 0% 100%, var(--fs-tint) 0%, transparent 62%),
    var(--fs-card);
  box-shadow: var(--fs-card-shadow);
}
.home-hero-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; margin-bottom: .55rem; }
.home-kicker { font-weight: 700; letter-spacing: .06em; text-transform: uppercase; font-size: .74rem; color: var(--fs-accent); }
.home-pill {
  display: inline-flex; align-items: center; gap: .45rem; padding: .24rem .75rem; border-radius: 999px;
  font-family: var(--font-mono); font-size: .74rem; font-weight: 600;
  background: var(--fs-subtle); border: 1px solid var(--fs-line); color: var(--fs-text);
  font-variant-numeric: tabular-nums;
}
.home-pill::before {
  content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--fs-accent);
  box-shadow: 0 0 0 3px var(--fs-accent-tint);
}
.home-title {
  font-size: clamp(1.85rem, 3.4vw, 2.5rem); font-weight: 800; letter-spacing: -.035em; line-height: 1.14;
  margin: 0 0 .5rem; color: var(--fs-text); text-wrap: balance;
}
.home-title span { color: var(--fs-accent); }
.home-lead { font-size: .95rem; line-height: 1.62; max-width: 54rem; color: var(--fs-muted); margin: 0; }

/* Thanh phân bổ độ rộng RS toàn thị trường */
.rs-breadth {
  padding: .85rem 1.1rem; border-radius: 14px; border: 1px solid var(--fs-line);
  background: var(--fs-card); box-shadow: var(--fs-card-shadow); margin: .75rem 0 .3rem;
}
.rs-breadth-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .5rem; margin-bottom: .5rem; }
.rs-breadth-title { font-size: .76rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--fs-muted); }
.rs-breadth-leg { display: flex; flex-wrap: wrap; gap: .9rem; font-size: .78rem; color: var(--fs-muted); font-variant-numeric: tabular-nums; }
.rs-breadth-leg b { font-family: var(--font-mono); color: var(--fs-text); font-weight: 700; }
.rs-dot { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: .35rem; vertical-align: middle; }
.rs-bar { display: flex; height: 9px; border-radius: 999px; overflow: hidden; background: var(--fs-subtle); gap: 2px; }
.rs-seg-hi { background: #26A69A; }
.rs-seg-mid { background: #3B82F6; opacity: .75; }
.rs-seg-lo { background: #EF5350; opacity: .85; }

.home-feat-cat { font-size: .68rem; font-weight: 700; letter-spacing: .055em; text-transform: uppercase; color: var(--fs-accent); margin-bottom: .35rem; }
.home-card-title { font-weight: 700; font-size: .98rem; letter-spacing: -.015em; display: flex; align-items: center; gap: .55rem; color: var(--fs-text); }
.home-ic {
  flex: 0 0 auto; width: 2.05rem; height: 2.05rem; border-radius: 9px; display: grid; place-items: center;
  color: var(--fs-primary); background: var(--fs-tint); border: 1px solid var(--fs-line);
}
.home-card-text { font-size: .83rem; color: var(--fs-muted); line-height: 1.55; min-height: 4.1em; margin: .45rem 0 .35rem; }
.home-box-title { font-size: .96rem; font-weight: 700; color: var(--fs-text); margin: 0 0 .55rem; }
.home-step { display: flex; gap: .75rem; align-items: flex-start; margin: .55rem 0; font-size: .86rem; line-height: 1.48; color: var(--fs-muted); }
.home-step b { color: var(--fs-text); font-weight: 600; }
.home-step span.n {
  flex: 0 0 auto; width: 1.6rem; height: 1.6rem; border-radius: 7px; display: grid; place-items: center;
  font-family: var(--font-mono); background: var(--fs-tint); color: var(--fs-primary); font-weight: 700; font-size: .78rem; border: 1px solid var(--fs-line);
}
.home-note {
  font-size: .78rem; color: var(--fs-muted); line-height: 1.55; margin-top: 1.2rem; padding: .75rem 1rem;
  border-radius: 12px; background: var(--fs-subtle); border: 1px solid var(--fs-line);
}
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


def render(user: dict, as_of: str, vnindex: pd.DataFrame, scores: pd.DataFrame, ind: pd.DataFrame, n_tickers: int,
           pages: dict) -> None:
    """pages: {url_path: st.Page} để tạo nút chuyển trang."""
    st.html(HERO_CSS)
    name = user.get("fullname") or user.get("username", "")
    n_ind = len(ind) if ind is not None else 0
    st.html(f"""
    <div class="home-hero">
      <div class="home-hero-top">
        <div class="home-kicker">Xin chào, {html.escape(str(name))}</div>
        <div class="home-pill">{html.escape(as_of)} · {n_tickers} MÃ · {n_ind} NGÀNH</div>
      </div>
      <div class="home-title">Fin<span>Sight</span> Analytics Terminal</div>
      <p class="home-lead">Hệ thống phân tích sức mạnh giá tương đối (RS) và dòng tiền cổ phiếu Việt Nam — nhận diện nhanh nhóm ngành dẫn dắt,
      sàng lọc cổ phiếu vượt trội, đối chiếu báo cáo tài chính, vĩ mô liên thị trường và hỏi đáp trực tiếp cùng trợ lý AI.</p>
    </div>""")

    # ---- Lối tắt thao tác nhanh (Quick Actions) ----
    qa_items = [("rs", "Mở bảng xếp hạng RS", ":material/trending_up:"),
                ("klgd", "Sàng lọc khối lượng", ":material/stacked_bar_chart:"),
                ("lienthitruong", "Bức tranh liên thị trường", ":material/hub:"),
                ("theodoi", "Danh mục theo dõi", ":material/star:")]
    qa_cols = st.columns(len(qa_items), gap="small")
    for col, (p_key, p_lbl, p_ic) in zip(qa_cols, qa_items):
        pg = pages.get(p_key)
        if pg is not None:
            with col.container(border=True, key=f"card_qa_{p_key}"):
                st.page_link(pg, label=p_lbl, icon=p_ic, width="stretch")

    # ---- Số liệu nổi bật & Độ rộng RS toàn thị trường ----
    if scores is not None and not scores.empty and ind is not None and not ind.empty:
        vn = _vnindex_card(vnindex)
        top = ind.iloc[0]
        tone = "up" if (vn[1] or "").startswith("+") else ("dn" if (vn[1] or "").startswith("-") else "")
        total_s = max(len(scores), 1)
        n90 = int((scores["RS"] >= 90).sum())
        n_hi = int((scores["RS"] >= 80).sum())
        n_lo = int((scores["RS"] < 40).sum())
        n_mid = len(scores) - n_hi - n_lo
        p_hi, p_mid, p_lo = n_hi / total_s * 100, n_mid / total_s * 100, n_lo / total_s * 100

        ui.kpi_row([
            ("VN-Index", vn[0], (vn[1] or "—") + " phiên gần nhất", tone),
            ("Mã đủ chuẩn RS", f"{len(scores):,}", "Lịch sử ≥ 120 phiên", ""),
            ("Ngành dẫn dắt", str(top["industry"]), f"RS ngành {int(top['RS_nganh'])}", "ac"),
            ("Cổ phiếu RS ≥ 90", f"{n90}", f"Top {n90 / total_s:.0%} toàn thị trường", "ac"),
        ], tag="hm")

        st.html(
            f'<div class="rs-breadth">'
            f'<div class="rs-breadth-head">'
            f'<span class="rs-breadth-title">Phân bổ sức mạnh giá (RS) toàn thị trường</span>'
            f'<div class="rs-breadth-leg">'
            f'<span><i class="rs-dot rs-seg-hi"></i>Mạnh (RS ≥ 80): <b>{n_hi}</b> ({p_hi:.0f}%)</span>'
            f'<span><i class="rs-dot rs-seg-mid"></i>Trung tính (40–79): <b>{n_mid}</b> ({p_mid:.0f}%)</span>'
            f'<span><i class="rs-dot rs-seg-lo"></i>Suy yếu (&lt; 40): <b>{n_lo}</b> ({p_lo:.0f}%)</span>'
            f'</div></div>'
            f'<div class="rs-bar">'
            f'<div class="rs-seg-hi" style="width:{p_hi:.1f}%"></div>'
            f'<div class="rs-seg-mid" style="width:{p_mid:.1f}%"></div>'
            f'<div class="rs-seg-lo" style="width:{p_lo:.1f}%"></div>'
            f'</div></div>'
        )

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
            st.dataframe(v, hide_index=True, width="stretch",
                         column_config={"Mã": ui.CODE_COLUMN, "RS": ui.RS_COLUMN})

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
        <div class="home-step"><span class="n">01</span><div><b>Chọn ngành &amp; mã dẫn dắt</b> — Ưu tiên nhóm ngành có RS cao và cổ phiếu RS ≥ 80.</div></div>
        <div class="home-step"><span class="n">02</span><div><b>Kiểm tra KLGD &amp; dòng tiền</b> — Tìm vùng tích luỹ cạn cung hoặc phiên tiền vào.</div></div>
        <div class="home-step"><span class="n">03</span><div><b>Đối chiếu BCTC &amp; vĩ mô</b> — Đánh giá nền tảng lợi nhuận và bối cảnh lãi suất, tỷ giá.</div></div>
        <div class="home-step"><span class="n">04</span><div><b>Tra cứu nhanh bằng AI</b> — Bấm nút <b>Hỏi AI</b> góc dưới phải để tổng hợp số liệu tức thì.</div></div>""")

    st.html('<div class="home-note"><b>Lưu ý miễn trừ trách nhiệm:</b> Mọi dữ liệu và phân tích trên FinSight chỉ phục vụ mục đích tra cứu '
            'và sàng lọc thông tin, không phải khuyến nghị mua/bán chứng khoán. Dữ liệu tổng hợp tự động có thể trễ hoặc sai số; '
            'vui lòng kiểm chứng trước khi ra quyết định đầu tư.</div>')
