"""Trang chủ: giới thiệu web + vài số liệu nổi bật lấy trực tiếp từ dữ liệu hiện có."""
import html

import pandas as pd
import streamlit as st

from src import ui

HERO_CSS = """
<style>
.home-hero { position: relative; overflow: hidden; padding: 1.7rem 1.8rem 1.5rem; border-radius: 20px; border: 1px solid var(--fs-line);
  background: radial-gradient(120% 140% at 100% 0%, color-mix(in srgb, var(--fs-accent) 20%, transparent) 0%, transparent 55%),
              radial-gradient(90% 120% at 0% 100%, color-mix(in srgb, var(--fs-primary) 22%, transparent) 0%, transparent 60%), var(--fs-card); }
.home-kicker { font-weight: 800; letter-spacing: .1em; text-transform: uppercase; font-size: .74rem; color: var(--fs-muted); }
.home-title { font-size: clamp(2.2rem, 5vw, 3.4rem); font-weight: 900; letter-spacing: -.05em; line-height: 1.05; margin: .3rem 0 .7rem; }
.home-title span { background: linear-gradient(90deg, var(--fs-accent), #5ee0b8); -webkit-background-clip: text; background-clip: text; color: transparent; }
.home-lead { font-size: 1.04rem; line-height: 1.65; max-width: 44rem; opacity: .9; }
.home-pill { display: inline-flex; align-items: center; gap: .45rem; margin-top: 1rem; padding: .3rem .85rem; border-radius: 999px; font-size: .8rem; font-weight: 700;
  background: color-mix(in srgb, currentColor 8%, transparent); border: 1px solid var(--fs-line); }
.home-pill::before { content: ""; width: .5rem; height: .5rem; border-radius: 50%; background: var(--fs-accent); box-shadow: 0 0 0 3px color-mix(in srgb, var(--fs-accent) 25%, transparent); }

.home-card-title { font-weight: 800; font-size: 1.02rem; letter-spacing: -.02em; display: flex; align-items: center; gap: .55rem; }
.home-ic { flex: 0 0 auto; width: 2.1rem; height: 2.1rem; border-radius: 10px; display: grid; place-items: center; color: var(--fs-primary);
  background: var(--fs-tint); }
.home-card-text { font-size: .86rem; color: var(--fs-muted); line-height: 1.55; min-height: 5.4em; margin-top: .45rem; }
.home-step { display: flex; gap: .8rem; align-items: flex-start; margin: .65rem 0; line-height: 1.45; }
.home-step b.n { flex: 0 0 auto; width: 1.8rem; height: 1.8rem; border-radius: 50%; display: grid; place-items: center;
  background: linear-gradient(135deg, var(--fs-primary), var(--fs-accent)); color: #fff; font-size: .85rem; }
.home-note { font-size: .8rem; color: var(--fs-muted); line-height: 1.55; margin-top: 1.4rem; }
[class*="st-key-card_home_f_"] { transition: border-color .15s ease, transform .15s ease; }
[class*="st-key-card_home_f_"]:hover { border-color: var(--fs-ring) !important; transform: translateY(-2px); }
</style>
"""

FEATURES = [
    ("rs", "trend", "Xếp hạng RS", "Điểm sức mạnh giá 1–99 cho từng mã và từng ngành, xem theo ngày hoặc theo tuần."),
    ("klgd", "activity", "Lọc KLGD", "Tìm các mã có khối lượng giao dịch co dần (TB10 < TB20 < TB30 < TB50) hoặc nở dần (ngược lại)."),
    ("dongtien", "flow", "Dòng tiền", "Chỉ số tổng hợp có trọng số dòng tiền cho cả thị trường và từng ngành."),
    ("theodoi", "star", "Theo dõi", "Lưu danh sách mã riêng của bạn kèm ghi chú, xem nhanh RS và biểu đồ."),
    ("bctc", "file", "BCTC", "Doanh thu, lợi nhuận, cân đối kế toán và lưu chuyển tiền tệ theo quý."),
    ("tintuc", "news", "Tin tức", "Tin mới từ các nguồn báo, lọc theo chuyên mục và theo mã cổ phiếu."),
    ("vimo", "globe", "Vĩ mô", "Lãi suất Fed, lạm phát, chỉ báo dẫn dắt, kinh tế Việt Nam và dự báo của Fed."),
    ("lienthitruong", "globe", "Liên thị trường", "Trái phiếu, cổ phiếu thế giới và ngành Việt Nam, hàng hóa, tiền tệ: xem chung và từng nhóm."),
    ("sosanh", "activity", "So sánh", "Đặt tối đa 8 chỉ số lên một biểu đồ: chuẩn hóa, tỷ số, chênh lệch và tương quan trượt."),
    ("lich", "calendar", "Lịch kinh tế", "Các sự kiện kinh tế sắp diễn ra trong nước và thế giới."),
    ("giaodich", "game", "Giao dịch giả lập", "Tập giao dịch bằng vốn ảo theo giá mới nhất: đặt lệnh, xem danh mục và so hiệu suất với VNINDEX."),
]

# Các mục lớn của menu (giữ khớp với `sections` trong app.py): (tên mục, [mã trang trong FEATURES])
SECTIONS = [
    ("Phân tích kỹ thuật", ["rs", "dongtien", "klgd"]),
    ("Phân tích vĩ mô", ["vimo", "lienthitruong", "sosanh", "lich"]),
    ("Tin tức & BCTC", ["tintuc", "bctc"]),
    ("Cá nhân & thực hành", ["theodoi", "giaodich"]),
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
    st.html(f"""
    <div class="home-hero">
      <div class="home-kicker">Xin chào, {html.escape(str(name))}</div>
      <div class="home-title">Fin<span>Sight</span></div>
      <div class="home-lead">Bảng xếp hạng sức mạnh giá (RS) của cổ phiếu Việt Nam: nhìn một bảng là biết mã nào, ngành nào đang mạnh hơn
      thị trường — rồi đào sâu bằng khối lượng, dòng tiền, báo cáo tài chính, tin tức, vĩ mô và trợ lý AI.</div>
      <div class="home-pill">Dữ liệu giá đến {as_of} · {n_tickers} mã · {len(ind) if ind is not None else 0} ngành</div>
    </div>""")

    # ---- Số liệu nổi bật (lấy từ dữ liệu thật) ----
    if scores is not None and not scores.empty and ind is not None and not ind.empty:
        vn = _vnindex_card(vnindex)
        top = ind.iloc[0]
        cols = st.columns(4)
        tone = "up" if (vn[1] or "").startswith("+") else ("dn" if (vn[1] or "").startswith("-") else "")
        n90 = int((scores["RS"] >= 90).sum())
        kpis = [
            ("VN-Index", vn[0], False, (vn[1] or "—") + " so với phiên trước", tone),
            ("Mã được xếp hạng", f"{len(scores)}", False, "đủ ≥ 120 phiên để tính RS", ""),
            ("Ngành mạnh nhất", html.escape(str(top["industry"])), True, f"RS ngành {int(top['RS_nganh'])}", "ac"),
            ("Mã RS ≥ 90", f"{n90}", False, f"{n90 / max(len(scores), 1):.0%} số mã xếp hạng", "ac"),
        ]
        for i, (col, (label, value, small, note, t)) in enumerate(zip(cols, kpis)):
            with col.container(border=True, key=f"card_kpi_{i}_home"):
                st.html(f'<div class="home-kpi"><div class="home-kpi-label">{label}</div>'
                        f'<div class="home-kpi-value{" sm" if small else ""}">{value}</div>'
                        f'<div class="home-chip {t}">{note}</div></div>')

        ui.section("Nổi bật hôm nay")
        c1, c2 = st.columns(2)
        with c1.container(border=True, key="card_home_ind"):
            st.markdown("**5 ngành mạnh nhất** (RS ngành, khung ngày)")
            v = ind.head(5).rename(columns={"industry": "Ngành", "RS_nganh": "RS ngành"})[["Ngành", "RS ngành"]]
            st.dataframe(v, hide_index=True, width="stretch",
                         column_config={"RS ngành": st.column_config.ProgressColumn("RS ngành", min_value=1, max_value=99, format="%d")})
        with c2.container(border=True, key="card_home_stk"):
            st.markdown("**5 cổ phiếu RS cao nhất** (khung ngày)")
            v = scores.head(5).rename(columns={"ticker": "Mã", "industry": "Ngành"})[["Mã", "Ngành", "RS"]]
            st.dataframe(v, hide_index=True, width="stretch",
                         column_config={"RS": st.column_config.ProgressColumn("RS", min_value=1, max_value=99, format="%d")})

    # ---- Web có những gì ----
    ui.section("Web có những gì")
    by_path = {f[0]: f for f in FEATURES}
    for section_name, paths in SECTIONS:
        st.markdown(f"**{section_name}**")
        cols = st.columns(4)
        for col, (path, icon, title, text) in zip(cols, [by_path[p] for p in paths]):
            with col.container(border=True, key=f"card_home_f_{path}"):
                st.html(f'<div class="home-card-title"><span class="home-ic fs-ic">{ui.icon_svg(icon)}</span>{title}</div><div class="home-card-text">{text}</div>')
                page = pages.get(path)
                if page is not None:
                    st.page_link(page, label="Mở trang", icon=":material/arrow_forward:", width="stretch")

    # ---- RS là gì + cách dùng ----
    left, right = st.columns([3, 2])
    with left.container(border=True, key="card_home_rs"):
        st.markdown("##### RS là gì?")
        st.markdown(
            "**RS (Relative Strength)** là điểm từ **1 đến 99** cho biết cổ phiếu tăng giá mạnh hay yếu so với các mã còn lại. "
            "RS 90 nghĩa là mã đó đang tốt hơn khoảng 90% số mã khác.\n\n"
            "Cách tính: lấy mức tăng giá của 4 khối thời gian gần nhất (mỗi khối 30 phiên với khung ngày, 20 tuần với khung tuần), "
            "cộng lại với trọng số **0,4 · 0,3 · 0,2 · 0,1** (khối gần nhất nặng nhất), rồi xếp hạng toàn thị trường. "
            "Điểm của ngành là trung bình điểm các mã trong ngành, cũng được xếp hạng 1–99.")
    with right.container(border=True, key="card_home_how"):
        st.markdown("##### Dùng thế nào?")
        st.html("""
        <div class="home-step"><b class="n">1</b><div><b>Xem RS</b><br>Tìm ngành và mã có điểm cao.</div></div>
        <div class="home-step"><b class="n">2</b><div><b>Lọc KLGD, xem dòng tiền</b><br>Kiểm tra lượng mua bán và tiền đang vào đâu.</div></div>
        <div class="home-step"><b class="n">3</b><div><b>Đối chiếu BCTC, tin tức</b><br>Xem doanh nghiệp phía sau con số.</div></div>
        <div class="home-step"><b class="n">4</b><div><b>Hỏi AI</b><br>Bấm nút 💬 góc dưới phải để hỏi bằng tiếng Việt.</div></div>""")

    st.html('<div class="home-note">Thông tin trên web chỉ để tham khảo, không phải khuyến nghị mua hay bán. Dữ liệu lấy từ nguồn bên ngoài '
            'nên có thể chậm hoặc sai sót; trợ lý AI cũng có thể nhầm — hãy đối chiếu với bảng số liệu trước khi quyết định.</div>')
