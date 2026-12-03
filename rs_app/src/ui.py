"""Giao diện: CSS, cổng đăng nhập/đăng ký, trang quản trị, biểu đồ nến."""
import html as _html
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src import auth

CSS = """
<style>
/* Phong cách: bo tròn lớn, viền mảnh, bóng mềm, nút dạng viên thuốc, điểm nhấn tím→xanh.
   Dùng màu trung tính / currentColor để đúng cả nền sáng lẫn tối (màu chủ đạo lấy từ .streamlit/config.toml). */
.block-container { padding-top: 4.5rem; max-width: 1280px; }
footer, [data-testid="stDeployButton"] { display: none !important; }

h1, h2, h3 { font-weight: 800 !important; letter-spacing: -.03em !important; }
h1 { line-height: 1.15 !important; }

/* Thẻ: st.container(border=True, key="card_...") */
[class*="st-key-card"] {
  border-radius: 14px;
  border: 1px solid color-mix(in srgb, currentColor 11%, transparent) !important;
  background: color-mix(in srgb, currentColor 3.5%, transparent);
  box-shadow: 0 30px 60px -38px rgba(16,34,63,.28);
}
[data-testid="stMetricValue"] { font-weight: 900; letter-spacing: -.03em; }
[data-testid="stMetricLabel"] p { opacity: .7; font-size: .85rem; font-weight: 700; }

/* ===== Hệ nút: 3 mức cùng chiều cao / bo góc / viền khi bàn phím =====
   chính  = nền tím, chữ trắng   (primary)
   phụ    = viền mảnh            (secondary)
   nhẹ    = không viền, hiện nền khi rê chuột (tertiary) */
[data-testid^="stBaseButton-"] {
  border-radius: 10px !important; font-weight: 700; letter-spacing: -.01em; min-height: 40px; padding: .25rem 1.1rem;
  transition: background-color .15s ease, border-color .15s ease, box-shadow .15s ease, transform .15s ease;
}
[data-testid^="stBaseButton-"]:active { transform: scale(.98); }
[data-testid^="stBaseButton-"]:focus-visible { outline: 2px solid var(--fs-ring) !important; outline-offset: 2px; }
[data-testid^="stBaseButton-"]:disabled { opacity: .45; cursor: not-allowed; box-shadow: none !important; }

[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {
  background: transparent; border: 1px solid color-mix(in srgb, currentColor 20%, transparent);
}
[data-testid="stBaseButton-secondary"]:hover:not(:disabled), [data-testid="stBaseButton-secondaryFormSubmit"]:hover:not(:disabled) {
  background: var(--fs-tint); border-color: var(--fs-ring); color: inherit;
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--fs-primary) !important; color: #fff !important; border: 0 !important;
  box-shadow: 0 10px 22px -10px var(--fs-shadow);
}
[data-testid="stBaseButton-primary"]:hover:not(:disabled), [data-testid="stBaseButton-primaryFormSubmit"]:hover:not(:disabled) {
  filter: brightness(1.08); transform: translateY(-1px);
}
[data-testid="stBaseButton-tertiary"] { background: transparent; border: 0; min-height: 36px; padding: .2rem .6rem; }
[data-testid="stBaseButton-tertiary"]:hover:not(:disabled) { background: color-mix(in srgb, currentColor 9%, transparent); color: inherit; }

/* Nút chọn (st.segmented_control: Ngày|Tuần, Gọn|Vừa|Lớn...): một thanh liền, ô đang chọn tô tím đặc */
[data-testid="stButtonGroup"] [role="radiogroup"], [data-testid="stButtonGroup"] [role="group"] {
  display: inline-flex; flex-wrap: nowrap; gap: 2px !important; padding: 3px; border-radius: 12px;
  background: color-mix(in srgb, currentColor 7%, transparent); border: 1px solid color-mix(in srgb, currentColor 8%, transparent);
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {
  border: 0 !important; background: transparent !important; box-shadow: none !important; border-radius: 9px !important;
  min-height: 32px !important; padding: 0 .95rem !important; font-weight: 700; color: inherit !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover:not([data-selected="true"]) {
  background: color-mix(in srgb, currentColor 10%, transparent) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"],
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {
  background: var(--fs-primary) !important; color: #fff !important;
  box-shadow: 0 6px 14px -6px var(--fs-shadow) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] p { color: inherit !important; }
[data-testid="stTextInput"] [data-baseweb="input"] { border-radius: 10px; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div { border-radius: 10px; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
[data-testid="stExpander"] details { border-radius: 12px; }

/* ===== Thanh bên =====
   mục danh sách giữ nguyên; thêm: khoảng thoáng, rê chuột, thanh nhấn tím cho trang đang mở */
[data-testid="stSidebar"] { border-right: 1px solid color-mix(in srgb, currentColor 9%, transparent); }
[data-testid="stSidebarNavItems"] { gap: 2px; }
[data-testid="stSidebarNavLink"] {
  position: relative; border-radius: 10px; font-weight: 600; padding: .38rem .8rem; min-height: 40px;
  transition: background-color .15s ease, transform .15s ease;
}
[data-testid="stSidebarNavLink"]:hover:not([aria-current="page"]) { background: color-mix(in srgb, currentColor 7%, transparent); transform: translateX(2px); }
[data-testid="stSidebarNavLink"][aria-current="page"] { background: var(--fs-tint); font-weight: 800; }
[data-testid="stSidebarNavLink"][aria-current="page"]::before {
  content: ""; position: absolute; left: 0; top: 22%; bottom: 22%; width: 4px; border-radius: 0 4px 4px 0;
  background: var(--fs-accent);
}
/* ===== Dùng chung: tiêu đề trang, thẻ số, tiêu đề mục, thanh bộ lọc, tin tức ===== */
.fs-ic svg { width: 1.2rem; height: 1.2rem; stroke: currentColor; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; display: block; }
.pg-head { display: flex; align-items: center; gap: .85rem; margin: 0 0 1.1rem; }
.pg-ic { flex: 0 0 auto; width: 2.7rem; height: 2.7rem; border-radius: 13px; display: grid; place-items: center; color: var(--fs-primary);
  background: var(--fs-tint); border: 1px solid var(--fs-line); }
.pg-ic svg { width: 1.35rem; height: 1.35rem; }
.pg-title { font-size: 1.65rem; font-weight: 800; letter-spacing: -.03em; line-height: 1.15; }
.pg-sub { font-size: .9rem; color: var(--fs-muted); margin-top: .15rem; line-height: 1.4; }

.home-kpi { display: flex; flex-direction: column; gap: .35rem; min-height: 5.6rem; }
.home-kpi-label { font-size: .74rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--fs-muted); }
.home-kpi-value { font-size: 1.8rem; font-weight: 900; letter-spacing: -.04em; line-height: 1.1; overflow-wrap: anywhere; }
.home-kpi-value.sm { font-size: 1.3rem; line-height: 1.35; }
.home-chip { align-self: flex-start; padding: .08rem .55rem; border-radius: 999px; font-size: .76rem; font-weight: 800; line-height: 1.5;
  background: color-mix(in srgb, currentColor 8%, transparent); color: var(--fs-muted); }
.home-chip.up { background: rgba(34,197,94,.16); color: #22c55e; }
.home-chip.dn { background: rgba(239,68,68,.16); color: #ef4444; }
.home-chip.ac { background: color-mix(in srgb, var(--fs-accent) 18%, transparent); color: var(--fs-accent); }

.home-sec { display: flex; align-items: baseline; gap: .6rem; margin: 1.6rem 0 .5rem; }
.home-sec b { font-size: .8rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--fs-muted); }
.home-sec::after { content: ""; flex: 1; height: 1px; background: var(--fs-line); }

/* thanh bộ lọc: một khối viên thuốc gọn phía trên bảng */
[class*="st-key-fbar_"] { border: 1px solid var(--fs-line); border-radius: 14px; padding: .55rem .8rem .6rem; margin-bottom: .7rem;
  background: color-mix(in srgb, currentColor 3%, transparent); }

/* tin tức */
.news-meta { display: flex; flex-wrap: wrap; gap: .45rem; align-items: center; margin: .2rem 0 .35rem; font-size: .76rem; color: var(--fs-muted); }
.news-src { font-weight: 800; color: var(--fs-accent); }
.news-tag { padding: .02rem .5rem; border-radius: 999px; background: var(--fs-tint); font-weight: 800; color: inherit; font-size: .72rem; }
[class*="st-key-news_item_"] { transition: border-color .15s ease; }
[class*="st-key-news_item_"]:hover { border-color: var(--fs-ring) !important; }

/* Logo (chỉ biểu tượng) to hơn ở đầu thanh bên */
[data-testid="stSidebarHeader"] { padding: 1.1rem 1rem .4rem; height: auto; min-height: 0; }
[data-testid="stSidebarHeader"] img, [data-testid="stSidebarHeader"] [data-testid="stLogo"] {
  height: 3.9rem !important; max-height: none !important; width: auto !important; border-radius: 16px;
  box-shadow: 0 10px 24px -14px rgba(0,0,0,.7); }
/* Menu mục lục tự vẽ (key="side_nav" ở app.py): gọn, đường kẻ liền, icon Material cùng nét */
.st-key-side_nav { gap: 2px !important; margin: .6rem 0 .8rem; }
.st-key-side_nav [data-testid="stElementContainer"] { margin: 0; }
.st-key-side_nav [data-testid="stPageLink-NavLink"] {
  position: relative; border-radius: 9px; font-weight: 600; padding: .28rem .7rem; min-height: 36px; font-size: .92rem;
  color: var(--fs-muted); transition: background-color .15s ease, color .15s ease;
}
.st-key-side_nav [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] { color: var(--fs-muted); font-size: 1.25rem; }
.st-key-side_nav [data-testid="stPageLink-NavLink"]:hover:not([aria-current="page"]) { background: color-mix(in srgb, currentColor 7%, transparent); color: inherit; }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"] { background: var(--fs-tint); color: inherit; font-weight: 800; }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"] [data-testid="stIconMaterial"] { color: var(--fs-primary); }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"]::before {
  content: ""; position: absolute; left: 0; top: 22%; bottom: 22%; width: 3px; border-radius: 0 3px 3px 0; background: var(--fs-accent);
}
.st-key-side_nav [class*="st-key-nav_top_"] [data-testid="stPageLink-NavLink"] { font-weight: 700; font-size: .95rem; }
.st-key-side_nav [data-testid="stExpander"] details { border: 0 !important; background: transparent !important; }
.st-key-side_nav [data-testid="stExpander"] summary { padding: .3rem .7rem; min-height: 36px; border-radius: 9px; font-weight: 700; font-size: .95rem; }
.st-key-side_nav [data-testid="stExpander"] summary:hover { background: color-mix(in srgb, currentColor 7%, transparent); }
.st-key-side_nav [data-testid="stExpanderDetails"] { position: relative; gap: 1px; padding: .1rem 0 .3rem .5rem; margin-left: 1.15rem; border-left: 0; }
.st-key-side_nav [data-testid="stExpanderDetails"]::before { content: ""; position: absolute; left: 0; top: .15rem; bottom: .4rem; width: 1px; background: var(--fs-line); }
.st-key-side_nav [data-testid="stExpanderDetails"] [data-testid="stPageLink-NavLink"] { font-weight: 600; font-size: .9rem; min-height: 34px; }
/* Thẻ người dùng + chân thanh bên (key="side_user", "side_foot" ở app.py) */
.st-key-side_user { border: 1px solid var(--fs-line); border-radius: 12px; padding: .65rem .75rem .5rem; margin-top: .6rem;
  background: color-mix(in srgb, currentColor 4%, transparent); }
.side-id { display: flex; align-items: center; gap: .65rem; margin-bottom: .1rem; }
.side-av { flex: 0 0 auto; width: 2.35rem; height: 2.35rem; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 900;
  background: linear-gradient(135deg, var(--fs-primary), var(--fs-accent)); }
.side-name { font-weight: 800; letter-spacing: -.02em; line-height: 1.2; overflow-wrap: anywhere; }
.side-role { display: inline-block; margin-top: .15rem; padding: .05rem .5rem; border-radius: 999px; font-size: .72rem; font-weight: 800;
  background: var(--fs-tint); }
.st-key-side_foot { margin-top: .4rem; }
.st-key-side_logout { margin-top: .5rem; padding-bottom: .5rem; }
.st-key-side_foot [data-testid="stCaptionContainer"] { opacity: .6; font-size: .76rem; }

/* Cửa sổ biểu đồ */
[data-testid="stDialog"] [role="dialog"] { background: var(--fs-card) !important; border: 1px solid var(--fs-line); border-radius: 16px; }
.dlg-pills { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
.dlg-pill { padding: .15rem .65rem; border-radius: 999px; font-size: .8rem; font-weight: 700; background: var(--fs-tint); }
.dlg-pill.rs { background: color-mix(in srgb, var(--fs-accent) 22%, transparent); color: var(--fs-accent); }
.dlg-pill.mut { background: color-mix(in srgb, currentColor 8%, transparent); color: var(--fs-muted); }

.auth-card { background: color-mix(in srgb, currentColor 4%, transparent); border: 1px solid color-mix(in srgb, currentColor 11%, transparent);
             border-radius: 14px; padding: 1.4rem 1.2rem; text-align: center; margin-bottom: 1rem; box-shadow: 0 30px 60px -38px rgba(16,34,63,.28); }
.auth-title { font-weight: 900; font-size: 1.3rem; letter-spacing: -.02em; }
.auth-sub { opacity: .7; font-size: .88rem; margin-top: .2rem; }
.hint-box { background: color-mix(in srgb, currentColor 4%, transparent); border: 1px dashed color-mix(in srgb, currentColor 25%, transparent);
            border-radius: 10px; padding: .7rem .9rem; font-size: .85rem; opacity: .9; }
.asof { opacity: .7; font-size: .85rem; margin-bottom: .4rem; }

.auth-logo { width: 76px; height: 76px; margin: 0 auto .7rem; border-radius: 22px; overflow: hidden;
             box-shadow: 0 10px 24px -10px rgba(0,0,0,.55); }
.auth-logo img { display: block; width: 100%; height: 100%; }
.auth-head { text-align: center; margin-bottom: .6rem; }
.auth-foot { text-align: center; font-size: .75rem; opacity: .55; margin-top: .8rem; }

/* Hiệu ứng xuất hiện nhẹ cho tiêu đề và thẻ (backwards: không đè lên hiệu ứng mờ khi app đang chạy lại) */
@keyframes ux-rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
[data-testid="stMain"] h1 { animation: ux-rise .7s cubic-bezier(.2,.8,.2,1) backwards; }
[class*="st-key-card"] { animation: ux-rise .8s cubic-bezier(.2,.8,.2,1) .08s backwards; }
@media (prefers-reduced-motion: reduce) {
  [data-testid="stMain"] h1, [class*="st-key-card"] { animation: none; }
}

/* ---- Điện thoại ---- */
@media (max-width: 640px) {
  .block-container { padding: 3.6rem .8rem 2rem !important; }
  h1, h2 { font-size: 1.35rem !important; line-height: 1.3 !important; }
  [data-testid="stMain"] [data-testid="stColumn"] { min-width: 100% !important; flex: 1 1 100% !important; }
  /* hàng thẻ số: 2 thẻ / hàng */
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) > [data-testid="stColumn"] {
      min-width: calc(50% - .5rem) !important; flex: 1 1 calc(50% - .5rem) !important; }
  [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] { min-height: 44px; }
  [data-testid="stSidebarNavLink"], .st-key-side_nav [data-testid="stPageLink-NavLink"] { padding: .5rem .8rem; min-height: 44px; }
  [data-testid="stMetricValue"] { font-size: 1.25rem !important; }
  .pg-title { font-size: 1.3rem; } .pg-ic { width: 2.3rem; height: 2.3rem; }
  .home-kpi-value { font-size: 1.45rem; } .home-kpi { min-height: 4.6rem; }
  [data-testid="stMetricLabel"] p { font-size: .78rem; }
  [class*="st-key-card"] { border-radius: 12px; }
}
</style>
"""


# Bảng màu FinSight (lấy từ logo): navy = màu chính, xanh lục = điểm nhấn nhỏ; xanh lục/đỏ của giá tăng/giảm giữ riêng.
# Sáng/tối khác nhau nên chèn theo theme hiện tại mỗi lần chạy (không đặt cứng trong CSS).
_TOKENS = {
    "light": dict(primary="#14305A", accent="#12906A", tint="rgba(20,48,90,.09)", ring="rgba(20,48,90,.55)", shadow="rgba(20,48,90,.45)",
                  card="#FFFFFF", line="rgba(16,34,63,.12)", muted="#5B6B85"),
    "dark":  dict(primary="#4C86E8", accent="#2CC593", tint="rgba(108,155,232,.14)", ring="rgba(108,155,232,.75)", shadow="rgba(76,134,232,.5)",
                  card="#111A2C", line="rgba(148,163,184,.16)", muted="#93A1BA"),
}


def _tokens_css() -> str:
    mode = "dark" if getattr(st.context.theme, "type", None) == "dark" else "light"
    t = _TOKENS[mode]
    return (f"<style>:root{{--fs-primary:{t['primary']};--fs-accent:{t['accent']};--fs-tint:{t['tint']};"
            f"--fs-ring:{t['ring']};--fs-shadow:{t['shadow']};--fs-card:{t['card']};--fs-line:{t['line']};--fs-muted:{t['muted']};}}</style>")


def apply_css():
    st.markdown(_tokens_css() + CSS, unsafe_allow_html=True)
    st.html(_icon_css())


# ----------------------------------------------------------------------------
# Thành phần giao diện dùng chung: icon SVG nét đơn sắc, tiêu đề trang, tiêu đề mục
# ----------------------------------------------------------------------------
_ICONS = {
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "flow": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "news": '<path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2Zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M18 14h-8M15 18h-5M10 6h8v4h-8V6Z"/>',
    "file": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><path d="M16 13H8M16 17H8M10 9H8"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "game": '<line x1="6" x2="10" y1="11" y2="11"/><line x1="8" x2="8" y1="9" y2="13"/><line x1="15" x2="15.01" y1="12" y2="12"/><line x1="18" x2="18.01" y1="10" y2="10"/><path d="M17.32 5H6.68a4 4 0 0 0-3.978 3.59C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258A4 4 0 0 0 17.32 5z"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
}


def icon_svg(name: str) -> str:
    """Icon nét đơn sắc (lấy màu chữ hiện tại). Streamlit lọc bỏ thẻ <svg> trong st.html nên icon được vẽ bằng CSS mask
    (xem _icon_css); phần tử bọc ngoài cần class "fs-ic"."""
    return f'<i class="i-{name if name in _ICONS else "trend"}"></i>'


def _icon_css() -> str:
    from urllib.parse import quote
    rules = []
    for name, body in _ICONS.items():
        svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' "
               f"stroke-linecap='round' stroke-linejoin='round'>{body.replace(chr(34), chr(39))}</svg>")
        url = "url(\"data:image/svg+xml," + quote(svg, safe="/:=' ") + "\")"
        rules.append(f".fs-ic i.i-{name}{{-webkit-mask-image:{url};mask-image:{url}}}")
    return ("<style>.fs-ic i{display:block;width:1.2rem;height:1.2rem;background-color:currentColor;"
            "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:center;mask-position:center;"
            "-webkit-mask-size:contain;mask-size:contain}"
            ".pg-ic i{width:1.4rem;height:1.4rem}" + "".join(rules) + "</style>")


def page_header(icon: str, title: str, sub: str | None = None) -> None:
    """Đầu trang thống nhất: ô icon + tiêu đề + một dòng mô tả."""
    st.html(f'<div class="pg-head"><span class="pg-ic fs-ic">{icon_svg(icon)}</span><div>'
            f'<div class="pg-title">{_html.escape(title)}</div>'
            + (f'<div class="pg-sub">{_html.escape(sub)}</div>' if sub else "") + '</div></div>')


def section(title: str) -> None:
    """Tiêu đề mục nhỏ viết hoa + đường kẻ, thay cho st.subheader có emoji."""
    st.html(f'<div class="home-sec"><b>{_html.escape(title)}</b></div>')


# ----------------------------------------------------------------------------
# Cổng đăng nhập / đăng ký
# ----------------------------------------------------------------------------

AUTH_CSS = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: none !important; }
.block-container { padding-top: 9vh; max-width: 520px; }
[data-testid="stApp"] { background: radial-gradient(70% 45% at 50% 0%, rgba(44,197,147,.13), transparent 70%), var(--background-color, transparent); }
.auth-title span { background: linear-gradient(90deg, #1fa97a, #5ee0b8); -webkit-background-clip: text; background-clip: text; color: transparent; }
@media (max-width: 640px) { .block-container { padding-top: 3.6rem; } }
</style>
"""


@__import__("functools").lru_cache(maxsize=1)
def _logo_html() -> str:
    """Logo nhúng thẳng vào HTML (base64). Tìm ở rs_app/assets hoặc ../assets; thiếu ảnh thì dùng emoji, không để ảnh vỡ."""
    import base64
    from pathlib import Path
    here = Path(__file__).resolve().parent.parent
    for d in (here / "assets", here.parent / "assets"):
        f = next((d / n for n in ("logo-mark.png", "logo-160.png") if (d / n).is_file()), None)
        if f is not None:
            return f'<img src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}" alt="">'
    return '<div style="font-size:2.4rem;line-height:76px;text-align:center">📈</div>'


def render_auth_portal():
    """Cổng đăng nhập: thẻ gọn ở giữa trang, không sidebar."""
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    with st.container(border=True, key="card_auth"):
        st.markdown(
            f'<div class="auth-head"><div class="auth-logo">{_logo_html()}</div>'
            '<div class="auth-title">Fin<span>Sight</span></div>'
            '<div class="auth-sub">Xếp hạng sức mạnh giá · Lọc khối lượng · Cổ phiếu Việt Nam</div></div>',
            unsafe_allow_html=True,
        )
        tab_login, tab_reg = st.tabs(["Đăng nhập", "Đăng ký"])

        with tab_login:
            with st.form("form_login"):
                uname = st.text_input("Tên đăng nhập", placeholder="Tên đăng nhập", icon=":material/person:", label_visibility="collapsed")
                pwd = st.text_input("Mật khẩu", type="password", placeholder="Mật khẩu", icon=":material/lock:", label_visibility="collapsed")
                go_btn = st.form_submit_button("Đăng nhập", width="stretch", type="primary")
            if go_btn:
                ok, msg, user = auth.authenticate(uname, pwd)
                if ok and user:
                    auth.login(user)
                else:
                    st.error(msg)
            st.markdown('<div class="hint-box">Chưa có tài khoản? Chuyển sang tab <b>Đăng ký</b> — miễn phí, dùng được ngay.</div>',
                        unsafe_allow_html=True)

        with tab_reg:
            with st.form("form_register"):
                fullname = st.text_input("Họ và tên", icon=":material/badge:")
                email = st.text_input("Email", icon=":material/mail:")
                new_user = st.text_input("Tên đăng nhập", icon=":material/person:", help="3–20 ký tự: chữ không dấu, số, gạch dưới")
                pw1 = st.text_input("Mật khẩu", type="password", icon=":material/lock:", help=f"Tối thiểu {auth.MIN_PASSWORD_LEN} ký tự, gồm cả chữ và số")
                pw2 = st.text_input("Nhập lại mật khẩu", type="password", icon=":material/lock_reset:")
                reg_btn = st.form_submit_button("Tạo tài khoản", width="stretch", type="primary")
            if reg_btn:
                ok, msg = auth.register_user(new_user, fullname, email, pw1, pw2)
                (st.success if ok else st.error)(msg)

        st.markdown('<div class="auth-foot">Công cụ sàng lọc, không phải khuyến nghị đầu tư.</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Trang quản trị
# ----------------------------------------------------------------------------

def render_admin_page():
    page_header("shield", "Quản trị người dùng", "Tài khoản, quyền truy cập và plugin chỉ báo")
    status = auth.storage_status()
    (st.success if status["ok"] else st.warning)(f"{status['label']} — {status['detail']}")

    users = auth.list_users()
    st.caption(f"{len(users)} tài khoản")
    if users:
        view = pd.DataFrame(users)[["username", "fullname", "email", "role", "status", "created_at"]]
        view.columns = ["Tên đăng nhập", "Họ tên", "Email", "Quyền", "Trạng thái", "Ngày tạo"]
        st.dataframe(view, width="stretch", hide_index=True)

    try:
        from . import indicator_ui
        indicator_ui.render_admin_plugins()
    except Exception as e:  # noqa: BLE001
        st.caption(f":red[Không hiện được mục plugin chỉ báo ({type(e).__name__})]")

    members = [u["username"] for u in users if u.get("role") != "admin"]
    if not members:
        st.info("Chưa có thành viên nào.")
        return
    target = st.selectbox("Chọn thành viên", members)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🔒 Khoá", width="stretch"):
            ok, msg = auth.set_user_status(target, "blocked")
            (st.success if ok else st.error)(msg)
        if st.button("🔓 Mở khoá", width="stretch"):
            ok, msg = auth.set_user_status(target, "active")
            (st.success if ok else st.error)(msg)
    with c2:
        new_pw = st.text_input("Mật khẩu mới", type="password", key="admin_new_pw")
        if st.button("🔁 Đặt lại mật khẩu", width="stretch"):
            ok, msg = auth.reset_password(target, new_pw)
            (st.success if ok else st.error)(msg)
    with c3:
        confirm = st.checkbox(f"Xác nhận xoá '{target}'")
        if st.button("🗑️ Xoá tài khoản", width="stretch", disabled=not confirm):
            ok, msg = auth.delete_user(target)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()


# ----------------------------------------------------------------------------
# Thẻ số tổng quan
# ----------------------------------------------------------------------------

def kpi_row(items):
    """items: list[(nhãn, giá trị, ghi chú|None)] -> 1 hàng thẻ số cùng bố cục với trang chủ.
    Ghi chú bắt đầu bằng +/− kèm số thì tô xanh/đỏ."""
    cols = st.columns(len(items))
    for i, (col, (label, value, note)) in enumerate(zip(cols, items)):
        with col.container(border=True, key=f"card_kpi_{i}_{label[:6]}"):
            v = str(value)
            tone = ""
            if note and re.match(r"^[+\-−]\s?\d", str(note)):
                tone = " up" if str(note)[0] == "+" else " dn"
            chip = f'<div class="home-chip{tone}">{_html.escape(str(note))}</div>' if note else ""
            st.html(f'<div class="home-kpi"><div class="home-kpi-label">{_html.escape(str(label))}</div>'
                    f'<div class="home-kpi-value{" sm" if len(v) > 14 else ""}">{_html.escape(v)}</div>{chip}</div>')


# ----------------------------------------------------------------------------
# Tô màu bảng (Styler) — dùng rgba nên hợp cả nền sáng/tối
# ----------------------------------------------------------------------------
_ZEBRA = "background-color: rgba(127,127,127,.035)"


def _zebra(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame("", index=df.index, columns=df.columns)
    out.iloc[1::2, :] = _ZEBRA
    return out


def _cellmap(styler, func, subset):
    return (styler.map if hasattr(styler, "map") else styler.applymap)(func, subset=subset)


def _bg_drop(v):
    """% TB5 so với TB40: càng âm càng đỏ."""
    if pd.isna(v) or v >= 0:
        return ""
    a = 0.10 + 0.40 * min(abs(v) / 70.0, 1.0)
    return f"background-color: rgba(239,68,68,{a:.2f}); font-weight: 600"


def _bg_tiers(v):
    if v == "4/4":
        return "background-color: rgba(34,197,94,.30); font-weight: 700"
    if v == "3/4":
        return "background-color: rgba(234,179,8,.34); font-weight: 700"
    return ""


def _fg_sign(v):
    if pd.isna(v):
        return ""
    return "color: #1fb76a; font-weight: 600" if v > 0 else ("color: #e5484d; font-weight: 600" if v < 0 else "")


def style_volume(df: pd.DataFrame):
    """Bảng lọc KLGD: nền đỏ nhạt theo % giảm, nhãn mốc xanh/vàng, dòng xen kẽ."""
    d = df.copy()
    d["Số mốc đạt"] = d["Số mốc đạt"].astype(int).map(lambda n: f"{n}/4")
    from src import engine
    pct = engine.PCT_COL
    fmt = {c: "{:,.0f}" for c in engine.TB_COLS if c in d}
    fmt[pct] = "{:.1f}%"
    fmt["GTGD TB20 (tỷ)"] = "{:,.1f}"
    st_ = d.style.apply(_zebra, axis=None).format(fmt, na_rep="–")
    st_ = _cellmap(st_, _bg_drop, [pct])
    st_ = _cellmap(st_, _bg_tiers, ["Số mốc đạt"])
    return st_


def _fmt_pct(v) -> str:
    """%Δ có mũi tên: ▲ tăng, ▼ giảm."""
    if pd.isna(v):
        return "–"
    return f"▲ {v:.1f}%" if v > 0 else (f"▼ {abs(v):.1f}%" if v < 0 else f"{v:.1f}%")


def style_rs(df: pd.DataFrame):
    """Bảng RS: chữ xanh/đỏ cho %Δ từng khối, dòng xen kẽ. Cột RS dùng ProgressColumn."""
    pct_cols = [c for c in df.columns if c.startswith("Khối")]
    fmt = {c: _fmt_pct for c in pct_cols}
    fmt["Điểm thô"] = "{:.1f}"
    st_ = df.style.apply(_zebra, axis=None).format(fmt, na_rep="–")
    return _cellmap(st_, _fg_sign, pct_cols)


RS_COLUMN = st.column_config.ProgressColumn("RS", min_value=1, max_value=99, format="%d")
CODE_COLUMN = st.column_config.TextColumn("Mã", pinned=True)  # giữ cố định khi cuộn ngang (điện thoại)


# ----------------------------------------------------------------------------
# Biểu đồ nến + volume
# ----------------------------------------------------------------------------

def candle_chart(ohlcv: pd.DataFrame, title: str, tail: int | None = None) -> go.Figure:
    """Nến + volume + đường TB khối lượng 5/20. Không ép nền -> theo theme sáng/tối của app."""
    ohlcv = ohlcv.copy()
    has_vol = "volume" in ohlcv.columns
    if has_vol:
        ohlcv["ma5"] = ohlcv["volume"].rolling(5).mean()
        ohlcv["ma20"] = ohlcv["volume"].rolling(20).mean()
    if tail:
        ohlcv = ohlcv.tail(tail)

    # Trục x dạng 'category' (mỗi phiên 1 nến, liền nhau): không còn khoảng trống ở ngày lễ/Tết/phiên thiếu
    # và không phụ thuộc cách Plotly tự tính khoảng ngày (rangebreaks) -> hết lệch/cắt cụt cửa sổ thời gian.
    dts = pd.to_datetime(ohlcv.index)
    xs = list(dts.strftime("%Y-%m-%d"))
    step = max(1, len(xs) // 8)
    tickvals = xs[::step]
    ticktext = [pd.Timestamp(v).strftime("%d/%m/%y") for v in tickvals]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.74, 0.26], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=xs, open=ohlcv["open"], high=ohlcv["high"], low=ohlcv["low"], close=ohlcv["close"],
        increasing_line_color="#16a34a", decreasing_line_color="#dc2626", name="Giá"), row=1, col=1)
    if has_vol:
        colors = ["rgba(22,163,74,.45)" if c >= o else "rgba(220,38,38,.45)" for o, c in zip(ohlcv["open"], ohlcv["close"])]
        fig.add_trace(go.Bar(x=xs, y=ohlcv["volume"], marker_color=colors, name="KLGD"), row=2, col=1)
        fig.add_trace(go.Scatter(x=xs, y=ohlcv["ma5"], mode="lines", name="TB5",
                                 line=dict(color="#f59e0b", width=1.4)), row=2, col=1)
        fig.add_trace(go.Scatter(x=xs, y=ohlcv["ma20"], mode="lines", name="TB20",
                                 line=dict(color="#2F6FD0", width=1.4)), row=2, col=1)
    fig.update_layout(title=title, height=460, showlegend=has_vol, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=1.04, x=1, xanchor="right"),
                      xaxis_rangeslider_visible=False)
    grid = "rgba(128,128,128,.18)"
    # Đặt range tường minh + uirevision riêng theo dữ liệu: không phụ thuộc autorange và không "thừa hưởng"
    # vùng nhìn cũ khi mở biểu đồ mã khác (nghi nguyên nhân biểu đồ bị lệch/cắt cụt cửa sổ thời gian).
    fig.update_xaxes(type="category", tickmode="array", tickvals=tickvals, ticktext=ticktext,
                     range=[-1, len(xs) + 1], gridcolor=grid)
    fig.update_layout(uirevision=f"{title}|{len(xs)}|{xs[-1]}")
    fig.update_yaxes(gridcolor=grid)
    return fig


# ---------------------------------------------------------------- Biểu đồ kiểu TradingView
# TradingView Lightweight Charts v5.2.1 (Apache-2.0; giữ nguyên logo TradingView trên biểu đồ để ghi công).
# Kéo = di chuyển · lăn chuột = zoom quanh con trỏ · kéo trên trục = co giãn · các ngăn dùng chung trục thời gian.
# Mọi biểu đồ đều có thanh công cụ vẽ (nút to) và nút "Phóng to toàn trang": bản phóng to là một iframe thứ hai gắn vào <body>
# của trang cha (nên không bị thẻ/khung cha cắt), dựng lại từ chính mã HTML này; nét vẽ chia sẻ qua localStorage.
_LWC_VER = "5.2.1"
_TV_HTML = """<!doctype html><meta charset="utf-8">
<style>html,body{margin:0;height:100%;background:transparent;font:12px system-ui,sans-serif;overflow:hidden}
body.fs{background:__BG__}
#c{position:absolute;inset:0}
#t{position:absolute;left:10px;top:6px;z-index:3;font-weight:600;color:__FG__;pointer-events:none}
#o{position:absolute;left:10px;top:24px;right:90px;z-index:3;color:__FG__;font-size:11px;line-height:1.5;pointer-events:none}
#r{position:absolute;right:62px;top:6px;z-index:5;border:1px solid __GRID__;background:rgba(148,163,184,.12);color:__FG__;
border-radius:999px;padding:3px 12px;font-size:12px;cursor:pointer}
#dv{position:absolute;left:0;top:0;width:100%;height:100%;z-index:2;pointer-events:none}
#tb{position:absolute;left:6px;top:44px;z-index:4;display:flex;flex-direction:column;gap:3px;padding:3px;border-radius:10px;background:rgba(148,163,184,.10);backdrop-filter:blur(4px)}
#tb .fsonly{display:none}
#tb button{position:relative;width:32px;height:32px;padding:0;border:1px solid transparent;background:rgba(148,163,184,.10);color:__FG__;
border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:center}
#tb button svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;pointer-events:none}
#tb button:hover{background:rgba(148,163,184,.26)}
#tb button.on{background:rgba(76,134,232,.40);border-color:#4C86E8;color:#fff}
#tb .sep{height:1px;background:__GRID__;margin:3px 5px}
#tb button::after{content:attr(data-tip);position:absolute;left:calc(100% + 8px);top:50%;transform:translateY(-50%);white-space:nowrap;
background:#111827;color:#fff;font-size:12px;padding:4px 9px;border-radius:6px;opacity:0;pointer-events:none;transition:opacity .12s;z-index:9}
#tb button:hover::after{opacity:1}
#tb button:not([data-tip])::after{display:none}
#tb button.dim{opacity:.35}
#dl{position:absolute;left:52px;top:44px;z-index:6;width:260px;max-height:62%;overflow:auto;background:rgba(17,26,44,.97);border:1px solid rgba(148,163,184,.3);
border-radius:10px;padding:6px;font:12px system-ui,sans-serif;color:#d7dbe0;display:none;box-shadow:0 8px 24px rgba(0,0,0,.4)}
#dl .row{display:flex;align-items:center;gap:6px;padding:5px 6px;border-radius:6px;cursor:pointer}
#dl .row:hover,#dl .row.on{background:rgba(76,134,232,.28)}
#dl .row span{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#dl .row b{flex:0 0 auto;width:20px;height:20px;border-radius:50%;display:grid;place-items:center;background:#dc2626;color:#fff;font-size:14px;line-height:1;cursor:pointer}
#dl .foot{padding:7px 6px 2px;margin-top:4px;border-top:1px solid rgba(148,163,184,.2)}
#dl .foot a{color:#f87171;cursor:pointer;font-weight:600}
#dl .empty{padding:8px 6px;opacity:.7}
#tb button.warn{background:#dc2626;border-color:#dc2626;color:#fff}
#toast{position:absolute;left:50%;top:14px;transform:translateX(-50%);z-index:9;background:#111827;color:#fff;padding:6px 12px;border-radius:8px;display:none}
body.fs #c,body.fs #dv{left:66px;width:calc(100% - 66px)}
body.fs #t{left:78px;top:10px;font-size:16px}
body.fs #o{left:78px;top:36px;font-size:13px;right:200px}
body.fs #tb{left:8px;top:12px;gap:6px}
body.fs #tb .fsonly{display:flex}
body.fs #tb button{width:48px;height:48px}
body.fs #tb button svg{width:27px;height:27px}
@media (max-height:760px){body.fs #tb{gap:4px}body.fs #tb button{width:40px;height:40px}body.fs #tb button svg{width:23px;height:23px}}
@media (max-height:640px){body.fs #tb{gap:3px}body.fs #tb button{width:34px;height:34px}body.fs #tb button svg{width:20px;height:20px}}
body.fs #r{display:none}</style>
<div id="c"></div><canvas id="dv"></canvas><div id="t"></div><div id="o"></div><div id="tb"></div><div id="toast"></div>
<button id="r" title="Về mặc định">⟲ Reset</button>
__LIB__
<script>
const FS = !!window.__FS;                       // true: đây là bản phóng to (cửa sổ phủ toàn trang)
const PRISTINE = FS ? "" : "<!doctype html>" + document.documentElement.outerHTML;   // bản gốc, chụp trước khi vẽ biểu đồ
const D = __DATA__, FG = "__FG__", GRID = "__GRID__", L = LightweightCharts, UP = "#22c55e", DN = "#ef4444";
const BG = D.dark ? "#111A2C" : "#ffffff";
if (FS) document.body.classList.add("fs");
document.getElementById("t").textContent = D.title;
const chart = L.createChart(document.getElementById("c"), {
  autoSize: true,
  layout: { background: { type: "solid", color: "transparent" }, textColor: FG, fontFamily: "system-ui, sans-serif",
            fontSize: FS ? 14 : 12, panes: { separatorColor: GRID } },
  grid: { vertLines: { color: GRID }, horzLines: { color: GRID } },
  leftPriceScale: { visible: D.left, borderColor: GRID }, rightPriceScale: { borderColor: GRID },
  timeScale: { borderColor: GRID, rightOffset: 6, minBarSpacing: 0.4 },
  crosshair: { mode: L.CrosshairMode.Normal }
});
const H = [];
D.panes.forEach((p, pi) => p.series.forEach(s => {
  const o = { priceLineVisible: false, lastValueVisible: false, priceScaleId: s.scale || "right" };
  let T;
  if (s.type === "candle") { T = L.CandlestickSeries; Object.assign(o, { upColor: UP, downColor: DN, borderUpColor: UP,
    borderDownColor: DN, wickUpColor: UP, wickDownColor: DN }); }
  else if (s.type === "hist") { T = L.HistogramSeries; Object.assign(o, { color: s.color || "#888",
    priceFormat: s.fmt === "vol" ? { type: "volume" } : { type: "price" } }); }
  else { T = L.LineSeries; Object.assign(o, { color: s.color, lineWidth: s.width || 1.5, crosshairMarkerVisible: false });
    if (s.style === "dashed") o.lineStyle = 2; else if (s.style === "dotted") o.lineStyle = 1;
    else if (s.style === "dots") { o.lineVisible = false; o.pointMarkersVisible = true; o.pointMarkersRadius = 2; } }
  const ser = chart.addSeries(T, o, pi); ser.setData(s.data);
  (s.levels || []).forEach(v => ser.createPriceLine({ price: v, color: "rgba(128,128,128,.7)", lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: "" }));
  s.m = {}; s.data.forEach(x => s.m[x.time] = x); H.push([s, ser]);
}));
const ps = chart.panes(); D.panes.forEach((p, i) => ps[i] && ps[i].setStretchFactor(p.weight || 1));
chart.timeScale().fitContent();
if (window.__RANGE) { try { chart.timeScale().setVisibleLogicalRange(window.__RANGE); } catch (e) {} }   // giữ đúng đoạn đang xem khi phóng to

const fmtV = n => n >= 1e6 ? (n / 1e6).toFixed(2) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "K" : String(n);
const tkey = t => typeof t === "object" && t ? t.year + "-" + String(t.month).padStart(2, "0") + "-" + String(t.day).padStart(2, "0") : t;
function show(t) {
  const out = [t];
  H.forEach(([s]) => {
    const x = s.m[t]; if (!x || s.title === undefined || (s.type !== "candle" && x.value === undefined)) return;
    let txt;
    if (s.type === "candle") { const c = x.close >= x.open ? UP : DN;
      txt = (s.title ? s.title + " " : "") + "M " + x.open + " C " + x.high + " T " + x.low + " Đ <b style='color:" + c + "'>" + x.close + "</b>"; }
    else { const v = s.fmt === "vol" ? fmtV(x.value) : Number(x.value).toFixed(s.dec === undefined ? 2 : s.dec);
      txt = "<span style='color:" + (s.color || FG) + "'>" + s.title + "</span> " + v; }
    out.push(txt);
  });
  document.getElementById("o").innerHTML = out.join(" &nbsp; ");
}
const first = D.panes[0].series[0].data, lastT = first[first.length - 1].time; show(lastT);
chart.subscribeCrosshairMove(p => { show(p.time ? tkey(p.time) : lastT); });
document.getElementById("r").onclick = () => { chart.priceScale("right").applyOptions({ autoScale: true }); chart.timeScale().fitContent(); };

// ---- Biểu tượng + nút của thanh công cụ (nút to, có chú thích khi rê chuột)
const ICONS = {
  cur: '<path d="M5 3l14 7-6 2 4 7-3 1-4-7-5 4z"/>',
  m: '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>',
  t: '<circle cx="5" cy="19" r="2"/><circle cx="19" cy="5" r="2"/><path d="M6.5 17.5L17.5 6.5"/>',
  h: '<path d="M3 12h18"/><circle cx="12" cy="12" r="2"/>',
  r: '<rect x="4" y="6" width="16" height="12" rx="1"/>',
  f: '<path d="M3 5h18M3 10h18M3 15h18M3 20h18" opacity=".9"/><path d="M6 20L18 5" stroke-dasharray="2 2"/>',
  undo: '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 010 12h-3"/>',
  del: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  clr: '<path d="M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13"/><path d="M3 21L21 3"/>',
  zin: '<circle cx="11" cy="11" r="6"/><path d="M16 16l5 5M11 8v6M8 11h6"/>',
  zout: '<circle cx="11" cy="11" r="6"/><path d="M16 16l5 5M8 11h6"/>',
  fit: '<path d="M20 12a8 8 0 11-3-6.2"/><path d="M20 4v5h-5"/>',
  full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  close: '<path d="M5 5l14 14M19 5L5 19"/>'
};
function mkBtn(tb, tip, icon, fn, cls, aria) {     // tip rỗng = nút chỉ có biểu tượng, không hiện chữ khi rê chuột
  const b = document.createElement("button"); if (cls) b.className = cls; if (tip) b.setAttribute("data-tip", tip); b.setAttribute("aria-label", tip || aria || "");
  b.innerHTML = '<svg viewBox="0 0 24 24">' + ICONS[icon] + "</svg>"; b.onclick = fn; tb.appendChild(b); return b;
}
function mkSep(tb, cls) { const d = document.createElement("div"); d.className = "sep" + (cls ? " " + cls : ""); tb.appendChild(d); }
function toast(msg) {
  const t = document.getElementById("toast"); t.textContent = msg; t.style.display = "block";
  setTimeout(() => { t.style.display = "none"; }, 3500);
}

// ---- Phóng to: mở một cửa sổ phủ kín trang (gắn vào body của trang cha nên không bị khung/thẻ cha cắt)
let ov = null, savedOverflow = "", ovFix = 0;
function escParent(e) { if (e.key === "Escape") closeOv(); }
function closeOv() {
  if (!ov) return;
  const P = window.parent;
  try { if (P.document.fullscreenElement) P.document.exitFullscreen(); } catch (e) {}
  try { ov.remove(); } catch (e) {}
  ov = null; clearInterval(ovFix);
  try { P.document.body.style.overflow = savedOverflow; P.removeEventListener("keydown", escParent); P.__rsMax = null; } catch (e) {}
  if (window.__reload) window.__reload();          // nét vẽ mới vẽ ở bản phóng to hiện lại ở bản nhỏ
}
function openMax() {
  let P = null;
  try { P = window.parent; void P.document.body; } catch (e) { P = null; }
  if (!P || P === window) {                         // không chạm được trang cha: thử toàn màn hình thật của khung này
    const el = document.documentElement;
    if (el.requestFullscreen) el.requestFullscreen().catch(() => toast("Trình duyệt không cho phóng to biểu đồ này"));
    else toast("Trình duyệt không cho phóng to biểu đồ này");
    return;
  }
  if (ov) return;
  let rg = null; try { rg = chart.timeScale().getVisibleLogicalRange(); } catch (e) {}
  ov = P.document.createElement("iframe");
  ov.setAttribute("allow", "fullscreen"); ov.setAttribute("allowfullscreen", ""); ov.title = D.title;
  ov.style.cssText = "position:fixed;left:0;top:0;width:100vw;height:100vh;border:0;z-index:2147483000;background:" + BG;
  const flag = "<script>window.__FS=1;window.__RANGE=" + JSON.stringify(rg) + ";</" + "script>";
  ov.srcdoc = PRISTINE.replace("<head>", "<head>" + flag);
  ov.addEventListener("load", () => { try { ov.contentWindow.focus(); } catch (e) {} });
  savedOverflow = P.document.body.style.overflow; P.document.body.style.overflow = "hidden";
  // Biểu đồ mở trong st.dialog: Streamlit đặt mọi phần tử ngoài hộp thoại ở trạng thái "inert" (không nhận chuột/phím) và
  // hộp thoại đóng khi bấm ra ngoài -> gắn bản phóng to vào CHÍNH hộp thoại để vẫn thao tác được.
  let host = P.document.body;
  try { const dlg = P.document.querySelector('[role="dialog"]'); if (dlg) host = dlg; } catch (e) {}
  ov.inert = false;
  host.appendChild(ov);
  if (host !== P.document.body) {                   // hộp thoại có thể dịch chuyển/cắt nội dung: đặt lại khung cho phủ đúng cả màn hình
    const fix = () => {
      try {
        ov.inert = false;
        const r = host.getBoundingClientRect(), cs = P.getComputedStyle(host);
        const moved = cs.transform !== "none" || cs.filter !== "none" || cs.perspective !== "none" || /paint|layout|strict|content/.test(cs.contain || "");
        if (moved) { ov.style.left = (-r.left) + "px"; ov.style.top = (-r.top) + "px"; ov.style.width = P.innerWidth + "px"; ov.style.height = P.innerHeight + "px"; }
      } catch (e) {}
    };
    fix(); ovFix = setInterval(fix, 300);
  }
  P.addEventListener("keydown", escParent); P.__rsMax = { close: closeOv };
}
function closeMax() {                                // gọi từ bản phóng to
  try { const P = window.parent; if (P.__rsMax && P.__rsMax.close) { P.__rsMax.close(); return; } } catch (e) {}
  try { if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {}
}
function toggleReal() {                              // toàn màn hình thật của trình duyệt (ẩn cả thanh địa chỉ)
  try {
    const P = window.parent;
    if (P.document.fullscreenElement) P.document.exitFullscreen();
    else window.frameElement.requestFullscreen().catch(() => toast("Trình duyệt không cho bật toàn màn hình thật"));
  } catch (e) { toast("Trình duyệt không cho bật toàn màn hình thật"); }
}
window.addEventListener("pagehide", closeOv);

// ---- Công cụ vẽ: thước đo, đường xu hướng, đường ngang, hộp, Fibonacci (mọi biểu đồ, kể cả biểu đồ đường)
(function () {
  const tb = document.getElementById("tb");
  try {
    const main = H[0][1], wrap = document.getElementById("c"), ts = chart.timeScale();
    const cv = document.getElementById("dv"), g = cv.getContext("2d");
    const BLUE = "#2f6fd0", UPA = "rgba(22,163,74,.16)", DNA = "rgba(220,38,38,.16)", BLA = "rgba(47,111,208,.12)";
    const times = first.map(x => x.time), key = "rsdraw:" + D.title, last = times.length - 1;
    const FIB = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1], TOL = window.matchMedia("(pointer:coarse)").matches ? 22 : 11;
    let shapes = [], ruler = null, pend = null, hover = null, tool = "", sel = -1, hov = -1, drag = null;
    const load = () => { try { return JSON.parse(localStorage.getItem(key) || "[]"); } catch (e) { return []; } };
    shapes = load();
    const save = () => { try { localStorage.setItem(key, JSON.stringify(shapes)); } catch (e) {} };

    const offX = () => { try { return D.left ? chart.priceScale("left").width() : 0; } catch (e) { return 0; } };
    const plotW = () => ts.width(), plotH = () => chart.panes()[0].getHeight();
    const X = l => ts.logicalToCoordinate(l), Y = p => main.priceToCoordinate(p);
    const fp = p => Math.abs(p) >= 1000 ? p.toFixed(0) : p.toFixed(2);
    const day = l => { const i = Math.round(l); return i >= 0 && i < times.length ? new Date(times[i] + "T00:00:00Z") : null; };
    const fsz = FS ? 13 : 11;

    // ---- Hình vẽ của chỉ báo (SMC, ZigZag...) và vùng tô giữa hai đường (Bollinger, Ichimoku...)
    const tIdx = {}; times.forEach((t, i) => { tIdx[t] = i; });
    const idxOf = t => {
      if (t in tIdx) return tIdx[t];
      let lo = 0, hi = last, r = 0; while (lo <= hi) { const m = (lo + hi) >> 1; if (times[m] <= t) { r = m; lo = m + 1; } else hi = m - 1; }
      return r;
    };
    const IS = D.shapes || {};
    const ISEG = (IS.segments || []).map(s => ({ i1: idxOf(s.t1), p1: s.p1, i2: (s.t2 ? idxOf(s.t2) : last) + (s.ext || 0), p2: s.p2, color: s.color, style: s.style, width: s.width }));
    const IBOX = (IS.boxes || []).map(s => ({ i1: idxOf(s.t1), i2: (s.t2 ? idxOf(s.t2) : last) + (s.ext || 0), p1: s.p1, p2: s.p2, fill: s.fill, border: s.border }));
    const ILAB = (IS.labels || []).map(s => ({ i: idxOf(s.t) + (s.ext || 0), p: s.p, text: s.text, color: s.color, pos: s.pos, size: s.size }));
    const bySid = {}; H.forEach(([s]) => { if (s.sid) bySid[s.sid] = s; });
    const valsOf = s => times.map(t => { const x = s.m[t]; return x && x.value !== undefined ? x.value : null; });
    const FL = (D.fills || []).map(f => ({ a: bySid[f.a] && valsOf(bySid[f.a]), b: bySid[f.b] && valsOf(bySid[f.b]), color: f.color, up: f.up, down: f.down })).filter(f => f.a && f.b);
    const hasInd = FL.length || ISEG.length || IBOX.length || ILAB.length;

    function fillBand(f, i0, i1, step) {
      let pa = [], pb = [], col = null;
      const flush = () => {
        if (pa.length > 1) {
          g.fillStyle = col; g.beginPath();
          pa.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
          for (let k = pb.length - 1; k >= 0; k--) g.lineTo(pb[k][0], pb[k][1]);
          g.closePath(); g.fill();
        }
        pa = []; pb = [];
      };
      for (let i = i0; i <= i1; i += step) {
        const a = f.a[i], b = f.b[i];
        const x = a == null || b == null ? null : X(i), ya = a == null ? null : Y(a), yb = b == null ? null : Y(b);
        if (x == null || ya == null || yb == null) { flush(); col = null; continue; }
        const c = f.up && f.down ? (a >= b ? f.up : f.down) : f.color;
        if (col !== null && c !== col) { pa.push([x, ya]); pb.push([x, yb]); flush(); }
        col = c; pa.push([x, ya]); pb.push([x, yb]);
      }
      flush();
    }
    function drawInd() {
      const r = ts.getVisibleLogicalRange(); if (!r) return;
      const i0 = Math.max(0, Math.floor(r.from) - 1), i1 = Math.min(last, Math.ceil(r.to) + 1), step = Math.max(1, Math.ceil((i1 - i0) / 1500));
      FL.forEach(f => fillBand(f, i0, i1, step));
      IBOX.forEach(b => {
        const x1 = X(b.i1), x2 = X(b.i2), y1 = Y(b.p1), y2 = Y(b.p2); if (x1 == null || x2 == null || y1 == null || y2 == null) return;
        const L = Math.min(x1, x2), W = Math.abs(x2 - x1), T = Math.min(y1, y2), Hh = Math.abs(y2 - y1);
        if (L + W < 0 || L > plotW()) return;
        g.fillStyle = b.fill; g.fillRect(L, T, W, Hh);
        if (b.border) { g.strokeStyle = b.border; g.lineWidth = 1; g.strokeRect(L, T, W, Hh); }
      });
      ISEG.forEach(s => {
        const x1 = X(s.i1), x2 = X(s.i2), y1 = Y(s.p1), y2 = Y(s.p2); if (x1 == null || x2 == null || y1 == null || y2 == null) return;
        if (Math.max(x1, x2) < 0 || Math.min(x1, x2) > plotW()) return;
        g.strokeStyle = s.color; g.lineWidth = s.width || 1.2; g.setLineDash(s.style === "dashed" ? [6, 4] : s.style === "dotted" ? [2, 3] : []);
        g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
      });
      g.setLineDash([]);
      ILAB.forEach(s => {
        const x = X(s.i), y = Y(s.p); if (x == null || y == null || x < -60 || x > plotW() + 90) return;
        g.font = ((s.size || 10) + (FS ? 2 : 0)) + "px system-ui, sans-serif"; g.fillStyle = s.color;
        let tx = x, ty = y;
        if (s.pos === "above") { g.textAlign = "center"; g.textBaseline = "bottom"; ty = y - 3; }
        else if (s.pos === "below") { g.textAlign = "center"; g.textBaseline = "top"; ty = y + 3; }
        else if (s.pos === "right") {            // nhãn đầu mút phải: nếu tràn ra ngoài khung thì dồn vào sát mép phải
          g.textAlign = "left"; g.textBaseline = "middle"; tx = x + 4;
          if (tx + g.measureText(s.text).width > plotW() - 2) { g.textAlign = "right"; tx = plotW() - 4; ty = y - 8; }
        }
        else if (s.pos === "left") { g.textAlign = "right"; g.textBaseline = "middle"; tx = x - 4; }
        else { g.textAlign = "center"; g.textBaseline = "middle"; }
        g.fillText(s.text, tx, ty);
      });
      g.textAlign = "left"; g.textBaseline = "alphabetic";
    }

    // ---- Nét vẽ của người dùng: chọn, kéo, xoá từng nét
    function pt(e) {
      const r = wrap.getBoundingClientRect(), x = e.clientX - r.left - offX(), y = e.clientY - r.top;
      if (x < 0 || x > plotW() || y < 0 || y > plotH()) return null;
      const l = ts.coordinateToLogical(x), p = main.coordinateToPrice(y);
      return l == null || p == null ? null : { l: Math.round(l), p: p };
    }
    const px = e => { const r = wrap.getBoundingClientRect(); return { x: e.clientX - r.left - offX(), y: e.clientY - r.top }; };

    function tag(lines, x, y, col) {
      g.font = fsz + "px system-ui, sans-serif";
      const lh = fsz + 4, w = Math.max.apply(null, lines.map(s => g.measureText(s).width)) + 10, h = lines.length * lh + 6;
      x = Math.min(Math.max(x, 2), plotW() - w - 2); y = Math.min(Math.max(y, 2), plotH() - h - 2);
      g.fillStyle = col; g.fillRect(x, y, w, h); g.fillStyle = "#fff";
      lines.forEach((s, i) => g.fillText(s, x + 5, y + lh + i * lh - 4));
    }

    function drawShape(s, b, picked) {
      const a = s.a, x1 = X(a.l), y1 = Y(a.p);
      if (x1 == null || y1 == null) return;
      g.lineWidth = (FS ? 2 : 1.5) + (picked ? 1 : 0); g.setLineDash([]); g.strokeStyle = BLUE;
      if (s.t === "h") {
        g.setLineDash([5, 4]); g.beginPath(); g.moveTo(0, y1); g.lineTo(plotW(), y1); g.stroke(); g.setLineDash([]);
        tag([fp(a.p)], plotW() - 62, y1 - 10, BLUE); return;
      }
      b = b || s.b; if (!b) return;
      const x2 = X(b.l), y2 = Y(b.p);
      if (x2 == null || y2 == null) return;
      if (s.t === "m") {                       // thước đo
        const dp = b.p - a.p, pc = dp / a.p * 100, n = Math.round(Math.abs(b.l - a.l)), d1 = day(a.l), d2 = day(b.l);
        const days = d1 && d2 ? Math.round(Math.abs(d2 - d1) / 864e5) : null, col = dp >= 0 ? UP : DN;
        g.fillStyle = dp >= 0 ? UPA : DNA; g.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
        g.strokeStyle = col; g.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
        g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
        tag([(dp >= 0 ? "+" : "") + fp(dp) + " (" + (pc >= 0 ? "+" : "") + pc.toFixed(2) + "%)",
             n + " phiên" + (days != null ? " · " + days + " ngày" : "")], Math.max(x1, x2) + 8, (y1 + y2) / 2 - 17, col);
      } else if (s.t === "t") {                // đường xu hướng
        g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
      } else if (s.t === "r") {                // hộp chữ nhật
        g.fillStyle = BLA; g.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
        g.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
      } else if (s.t === "f") {                // Fibonacci thoái lui
        const L0 = Math.min(x1, x2), L1 = Math.max(x1, x2);
        FIB.forEach(lv => {
          const p = b.p + (a.p - b.p) * lv, y = Y(p); if (y == null) return;
          g.globalAlpha = 0.85; g.beginPath(); g.moveTo(L0, y); g.lineTo(L1, y); g.stroke(); g.globalAlpha = 1;
          g.fillStyle = BLUE; g.font = fsz + "px system-ui, sans-serif"; g.fillText(lv + "  (" + fp(p) + ")", L1 + 4, y + 4);
        });
      }
    }

    // toạ độ màn hình của một nét đã lưu (null nếu ngoài khung nhìn)
    function coords(s) {
      const x1 = X(s.a.l), y1 = Y(s.a.p); if (x1 == null || y1 == null) return null;
      if (s.t === "h") return { x1, y1 };
      const x2 = X(s.b.l), y2 = Y(s.b.p); if (x2 == null || y2 == null) return null;
      return { x1, y1, x2, y2 };
    }
    function distSeg(x, y, x1, y1, x2, y2) {
      const dx = x2 - x1, dy = y2 - y1, L = dx * dx + dy * dy; let t = L ? ((x - x1) * dx + (y - y1) * dy) / L : 0; t = Math.max(0, Math.min(1, t));
      return Math.hypot(x - (x1 + t * dx), y - (y1 + t * dy));
    }
    function hitDist(s, x, y) {
      const c = coords(s); if (!c) return 1e9;
      if (s.t === "h") return Math.abs(y - c.y1);
      const L = Math.min(c.x1, c.x2), R = Math.max(c.x1, c.x2), T = Math.min(c.y1, c.y2), B = Math.max(c.y1, c.y2);
      if (s.t === "t") return distSeg(x, y, c.x1, c.y1, c.x2, c.y2);
      if (s.t === "r" || s.t === "m") return Math.hypot(Math.max(L - x, 0, x - R), Math.max(T - y, 0, y - B));
      if (s.t === "f") {
        let best = 1e9; if (x < L - TOL || x > R + 70) return best;
        FIB.forEach(lv => { const yy = Y(s.b.p + (s.a.p - s.b.p) * lv); if (yy != null) best = Math.min(best, Math.abs(y - yy)); });
        return best;
      }
      return 1e9;
    }
    function pick(x, y) {
      let k = -1, best = TOL + 1;
      for (let i = shapes.length - 1; i >= 0; i--) { const d = hitDist(shapes[i], x, y); if (d <= TOL && d < best) { best = d; k = i; } }
      return k;
    }
    function handles(s) {
      const c = coords(s); if (!c || s.t === "h") return [];
      return [{ k: "a", x: c.x1, y: c.y1 }, { k: "b", x: c.x2, y: c.y2 }];
    }
    function badge(s) {                        // nút × đỏ để xoá nét đang chọn
      const c = coords(s); if (!c) return null;
      if (s.t === "h") return { x: plotW() - 84, y: c.y1 };
      return { x: Math.max(c.x1, c.x2) + 14, y: Math.min(c.y1, c.y2) - 14 };
    }
    function drawSel() {
      if (sel < 0 || !shapes[sel]) return;
      const s = shapes[sel];
      handles(s).forEach(h => { g.fillStyle = "#fff"; g.strokeStyle = BLUE; g.lineWidth = 2; g.beginPath(); g.arc(h.x, h.y, 5, 0, 6.3); g.fill(); g.stroke(); });
      const b = badge(s); if (!b) return;
      b.x = Math.min(Math.max(b.x, 12), plotW() - 12); b.y = Math.min(Math.max(b.y, 12), plotH() - 12);
      g.fillStyle = "#dc2626"; g.beginPath(); g.arc(b.x, b.y, 9, 0, 6.3); g.fill();
      g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath(); g.moveTo(b.x - 3.5, b.y - 3.5); g.lineTo(b.x + 3.5, b.y + 3.5); g.moveTo(b.x + 3.5, b.y - 3.5); g.lineTo(b.x - 3.5, b.y + 3.5); g.stroke();
    }
    function badgeHit(x, y) {
      if (sel < 0 || !shapes[sel]) return false;
      const b = badge(shapes[sel]); if (!b) return false;
      b.x = Math.min(Math.max(b.x, 12), plotW() - 12); b.y = Math.min(Math.max(b.y, 12), plotH() - 12);
      return Math.hypot(x - b.x, y - b.y) <= 11;
    }

    function paint() {
      const dpr = window.devicePixelRatio || 1, w = wrap.clientWidth, h = wrap.clientHeight;
      if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
      g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
      syncBtns(); renderList();
      if (!hasInd && !shapes.length && !ruler && !pend) return;
      g.save(); g.translate(offX(), 0); g.beginPath(); g.rect(0, 0, plotW(), plotH()); g.clip();
      if (hasInd) drawInd();
      shapes.forEach((s, k) => drawShape(s, null, k === sel || k === hov));
      if (ruler) drawShape(ruler);
      if (pend && hover) drawShape(pend, hover);
      else if (pend) { const x = X(pend.a.l), y = Y(pend.a.p); if (x != null && y != null) { g.fillStyle = BLUE; g.beginPath(); g.arc(x, y, 4.5, 0, 6.3); g.fill(); } }
      drawSel();
      g.restore();
    }
    let raf = 0;
    const redraw = () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; try { paint(); } catch (e) {} }); };
    window.__reload = () => { shapes = load(); ruler = null; pend = null; sel = -1; hov = -1; redraw(); };

    const TOOLS = [["", "cur", "Con trỏ: bấm vào nét vẽ để chọn, kéo để di chuyển (Esc)"], ["m", "m", "Thước đo: bấm 2 điểm để đo % và số phiên"],
                   ["t", "t", "Đường xu hướng: bấm 2 điểm"], ["h", "h", "Đường ngang: bấm 1 điểm"],
                   ["r", "r", "Hộp chữ nhật: bấm 2 góc"], ["f", "f", "Fibonacci thoái lui: bấm 2 điểm"]];
    const btns = {};
    function setTool(t) {
      tool = t; pend = null; hover = null; ruler = null; if (t) sel = -1;
      Object.keys(btns).forEach(k => btns[k].classList.toggle("on", k === t));
      wrap.style.cursor = t ? "crosshair" : ""; redraw();
    }
    TOOLS.forEach(([k, ic, tip]) => { btns[k] = mkBtn(tb, tip, ic, () => setTool(k)); });
    mkSep(tb);
    const dl = document.createElement("div"); dl.id = "dl"; document.body.appendChild(dl);
    let listOpen = false, lastSig = "", armedAll = 0;
    const NAMES = { m: "Thước đo", t: "Đường xu hướng", h: "Đường ngang", r: "Hộp chữ nhật", f: "Fibonacci" };
    const bList = mkBtn(tb, "Danh sách nét vẽ: xoá từng nét", "list", () => { listOpen = !listOpen; lastSig = ""; bList.classList.toggle("on", listOpen); renderList(); });
    function clearAll() { shapes = []; ruler = null; pend = null; sel = -1; hov = -1; save(); lastSig = ""; redraw(); }
    function renderList() {
      if (!listOpen) { dl.style.display = "none"; return; }
      dl.style.display = "block";
      const sig = sel + "|" + armedAll + "|" + JSON.stringify(shapes);
      if (sig === lastSig) return; lastSig = sig;
      const rows = shapes.map((s, i) => '<div class="row' + (i === sel ? " on" : "") + '" data-i="' + i + '"><span>' + (i + 1) + ". " + NAMES[s.t] + " · "
        + (s.t === "h" ? fp(s.a.p) : fp(s.a.p) + " → " + fp(s.b.p)) + '</span><b data-del="' + i + '" title="Xoá nét này">×</b></div>').join("");
      dl.innerHTML = (rows || '<div class="empty">Chưa có nét vẽ nào.</div>')
        + (shapes.length ? '<div class="foot"><a data-all="1">' + (armedAll ? "Bấm lại để xoá hết " + shapes.length + " nét" : "Xoá tất cả") + "</a></div>" : "");
    }
    dl.addEventListener("mousedown", e => e.stopPropagation());
    dl.addEventListener("click", e => {
      const d = e.target.closest("[data-del]"); if (d) { sel = +d.dataset.del; delSel(); lastSig = ""; return; }
      if (e.target.closest("[data-all]")) {
        if (!armedAll) { armedAll = setTimeout(() => { armedAll = 0; lastSig = ""; renderList(); }, 3000); lastSig = ""; renderList(); return; }
        clearTimeout(armedAll); armedAll = 0; clearAll(); return;
      }
      const r = e.target.closest("[data-i]"); if (r) { sel = +r.dataset.i; lastSig = ""; redraw(); }
    });
    dl.addEventListener("mouseover", e => { const r = e.target.closest("[data-i]"); const k = r ? +r.dataset.i : -1; if (k !== hov) { hov = k; redraw(); } });
    dl.addEventListener("mouseleave", () => { if (hov !== -1) { hov = -1; redraw(); } });
    function delSel() { if (sel < 0 || !shapes[sel]) return; shapes.splice(sel, 1); sel = -1; hov = -1; save(); lastSig = ""; redraw(); }
    const bSel = mkBtn(tb, "Xoá nét đang chọn (phím Delete)", "del", delSel);
    let armed = 0;
    const bAll = mkBtn(tb, "Xoá tất cả nét vẽ (bấm 2 lần)", "clr", () => {
      if (!shapes.length && !ruler) return;
      if (!armed) { armed = setTimeout(() => { armed = 0; bAll.classList.remove("warn"); bAll.setAttribute("data-tip", "Xoá tất cả nét vẽ (bấm 2 lần)"); }, 3000);
        bAll.classList.add("warn"); bAll.setAttribute("data-tip", "Bấm lại để xoá hết " + shapes.length + " nét"); return; }
      clearTimeout(armed); armed = 0; bAll.classList.remove("warn"); bAll.setAttribute("data-tip", "Xoá tất cả nét vẽ (bấm 2 lần)");
      clearAll();
    });
    function syncBtns() { bSel.classList.toggle("dim", !(sel >= 0 && shapes[sel])); }
    mkSep(tb, "fsonly");
    const zoom = f => { const r = ts.getVisibleLogicalRange(); if (!r) return; const c = (r.from + r.to) / 2, h = (r.to - r.from) / 2 * f;
      ts.setVisibleLogicalRange({ from: c - h, to: c + h }); redraw(); };
    mkBtn(tb, "Phóng to biểu đồ (zoom +)", "zin", () => zoom(0.7), "fsonly");
    mkBtn(tb, "Thu nhỏ biểu đồ (zoom −)", "zout", () => zoom(1.4), "fsonly");
    mkBtn(tb, "Xem toàn bộ dữ liệu", "fit", () => { chart.priceScale("right").applyOptions({ autoScale: true }); ts.fitContent(); setTimeout(redraw, 80); }, "fsonly");
    if (D.left && !FS) tb.style.left = "62px";
    btns[""].classList.add("on");

    function add(s) { shapes.push(s); save(); setTool(""); sel = shapes.length - 1; redraw(); }
    let down = null;
    function onDown(e) {
      down = [e.clientX, e.clientY];
      if (tool || e.button !== 0) return;
      const q = px(e); if (q.x < 0 || q.x > plotW() || q.y < 0 || q.y > plotH()) return;
      let start = null;
      if (badgeHit(q.x, q.y)) { delSel(); e.stopPropagation(); e.preventDefault(); return; }
      if (sel >= 0 && shapes[sel]) {
        const hd = handles(shapes[sel]).find(h => Math.hypot(q.x - h.x, q.y - h.y) <= 9);
        if (hd) start = { mode: hd.k };
      }
      if (!start) {
        const k = pick(q.x, q.y);
        if (k >= 0) { sel = k; start = { mode: "move" }; }
        else if (sel >= 0) { sel = -1; redraw(); return; }
      }
      if (!start) return;
      const p0 = pt(e); if (!p0) return;
      drag = { mode: start.mode, p0, orig: JSON.parse(JSON.stringify(shapes[sel])), moved: false };
      e.stopPropagation(); e.preventDefault(); redraw();
    }
    wrap.addEventListener("mousedown", onDown, true);
    wrap.addEventListener("pointerdown", e => { if (e.pointerType !== "mouse") onDown(e); }, true);   // cảm ứng/bút
    function onMove(e) {
      if (!drag) return;
      const p = pt(e); if (!p) return;
      const o = drag.orig, s = shapes[sel]; if (!s) return;
      const dl = p.l - drag.p0.l, dp = p.p - drag.p0.p;
      if (dl || dp) drag.moved = true;
      if (drag.mode === "move") { s.a = { l: o.a.l + (o.t === "h" ? 0 : dl), p: o.a.p + dp }; if (o.b) s.b = { l: o.b.l + dl, p: o.b.p + dp }; }
      else if (drag.mode === "a") s.a = { l: p.l, p: p.p };
      else if (drag.mode === "b") s.b = { l: p.l, p: p.p };
      redraw();
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("pointermove", e => { if (e.pointerType !== "mouse") onMove(e); });
    function onUp() {
      if (drag) { if (drag.moved) save(); drag = null; redraw(); }
      setTimeout(redraw, 0);
    }
    window.addEventListener("mouseup", onUp);
    window.addEventListener("pointerup", e => { if (e.pointerType !== "mouse") onUp(); });
    let lastTouch = 0;
    function onTap(e) {
      if (!tool || !down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > (e.pointerType === "touch" ? 12 : 4)) return;   // kéo thì bỏ qua
      const p = pt(e); if (!p) return;
      if (tool === "h") add({ t: "h", a: p });
      else if (!pend) { ruler = null; pend = { t: tool, a: p }; }
      else { const s = { t: pend.t, a: pend.a, b: p }; pend = null; add(s); }
      hover = null; redraw();
    }
    wrap.addEventListener("click", e => { if (Date.now() - lastTouch > 700) onTap(e); }, true);     // chuột
    wrap.addEventListener("pointerup", e => { if (e.pointerType !== "mouse") { lastTouch = Date.now(); onTap(e); } }, true);   // chạm: trình duyệt không bắn "click" trên biểu đồ
    wrap.addEventListener("mousemove", e => {
      if (tool && pend) hover = pt(e) || hover;
      if (!tool && !drag) {
        const q = px(e), k = q.x >= 0 && q.x <= plotW() && q.y >= 0 && q.y <= plotH() ? pick(q.x, q.y) : -1;
        const onBadge = badgeHit(q.x, q.y);
        if (k !== hov) hov = k;
        wrap.style.cursor = onBadge || k >= 0 ? "pointer" : "";
      }
      redraw();
    });
    wrap.addEventListener("mouseleave", () => { if (hov !== -1 && !drag) { hov = -1; redraw(); } });
    wrap.addEventListener("wheel", redraw, { passive: true });
    document.addEventListener("keydown", e => {
      if ((e.key === "Delete" || e.key === "Backspace") && sel >= 0) { e.preventDefault(); delSel(); return; }
      if (e.key !== "Escape") return;
      if (tool) setTool(""); else if (sel >= 0) { sel = -1; redraw(); } else if (FS) closeMax();   // Esc: bỏ công cụ → bỏ chọn → thoát phóng to
    });
    document.getElementById("r").addEventListener("click", () => setTimeout(redraw, 80));
    ts.subscribeVisibleLogicalRangeChange(redraw); chart.subscribeCrosshairMove(redraw);
    new ResizeObserver(redraw).observe(wrap); setInterval(redraw, 600); redraw();
  } catch (err) { /* lỗi công cụ vẽ thì chỉ còn các nút bên dưới */ }
  // ---- Nút phóng to / đóng ở cuối thanh công cụ
  mkSep(tb);
  if (!FS) mkBtn(tb, "", "full", openMax, "", "Toàn màn hình");
  else { mkBtn(tb, "", "full", toggleReal, "", "Toàn màn hình thật"); mkBtn(tb, "", "close", closeMax, "", "Đóng"); }
})();
</script>"""


@__import__("functools").lru_cache(maxsize=1)
def _lwc_read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _lwc_script() -> str:
    """Thư viện nhúng thẳng vào trang (không phụ thuộc phục vụ file tĩnh); thiếu file thì dùng CDN."""
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "static" / "lightweight-charts.standalone.production.js"
    try:
        return "<script>" + _lwc_read(str(f)).replace("</script", "<\\/script") + "</script>"
    except OSError:
        return f'<script src="https://unpkg.com/lightweight-charts@{_LWC_VER}/dist/lightweight-charts.standalone.production.js"></script>'


def _tv_clean(obj, cols=None):
    d = obj.dropna(subset=cols) if cols else obj.dropna()
    d = d.copy()
    d.index = pd.to_datetime(d.index)
    return d[~d.index.duplicated(keep="last")].sort_index()


def tv_candles(df: pd.DataFrame, title: str = "", scale: str = "right") -> dict:
    d = _tv_clean(df, ["open", "high", "low", "close"])
    t = d.index.strftime("%Y-%m-%d")
    data = [{"time": a, "open": round(float(o), 4), "high": round(float(h), 4), "low": round(float(l), 4),
             "close": round(float(c), 4)} for a, o, h, l, c in zip(t, d["open"], d["high"], d["low"], d["close"])]
    return {"type": "candle", "data": data, "title": title, "scale": scale}


def tv_line(s: pd.Series, color: str, title: str = "", width: float = 1.5, scale: str = "right", dec: int = 2,
            gaps: bool = False, levels: tuple = (), style: str = "solid", sid: str | None = None) -> dict:
    """gaps=True: chỗ NaN thành điểm trống (đường đứt đoạn thật sự, dùng cho SuperTrend...) thay vì nối thẳng qua."""
    if gaps:
        d = _tv_clean(s.dropna(how="all")) if s.notna().any() else s.iloc[0:0]
        data = [{"time": a} if pd.isna(v) else {"time": a, "value": round(float(v), 4)}
                for a, v in zip(d.index.strftime("%Y-%m-%d"), d)]
    else:
        d = _tv_clean(s.dropna())
        data = [{"time": a, "value": round(float(v), 4)} for a, v in zip(d.index.strftime("%Y-%m-%d"), d)]
    out = {"type": "line", "data": data, "color": color, "title": title, "width": width, "scale": scale, "dec": dec}
    if levels:
        out["levels"] = [float(v) for v in levels]
    if style != "solid":
        out["style"] = style
    if sid:
        out["sid"] = sid
    return out


def tv_hist(s: pd.Series, title: str = "", up: "pd.Series | None" = None, color: str = "rgba(128,128,128,.55)",
            fmt: str = "vol", dec: int = 3) -> dict:
    d = _tv_clean(s.fillna(0))
    flag = up.reindex(d.index) if up is not None else None
    data = []
    for i, (a, v) in enumerate(zip(d.index.strftime("%Y-%m-%d"), d)):
        p = {"time": a, "value": float(v)}
        if flag is not None:
            p["color"] = "rgba(22,163,74,.45)" if bool(flag.iloc[i]) else "rgba(220,38,38,.45)"
        data.append(p)
    return {"type": "hist", "data": data, "color": color, "title": title, "fmt": fmt, "dec": dec}


def tv_chart(title: str, panes: list, height: int = 560, extras: dict | None = None) -> None:
    """panes = [{"weight": 3, "series": [tv_candles(...), tv_line(...), ...]}, ...]"""
    import json
    panes = [p for p in panes if any(s["data"] for s in p["series"])]
    if not panes:
        st.info("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    left = any(s.get("scale") == "left" for p in panes for s in p["series"])
    dark = getattr(st.context.theme, "type", None) == "dark"
    html = (_TV_HTML.replace("__LIB__", _lwc_script())
            .replace("__DATA__", json.dumps({"title": title, "panes": panes, "left": left, "dark": dark, **(extras or {})}, ensure_ascii=False))
            .replace("__BG__", "#111A2C" if dark else "#ffffff")
            .replace("__FG__", "#AEBBD0" if dark else "#3b3a42").replace("__GRID__", "rgba(148,163,184,.14)" if dark else "rgba(128,128,128,.2)"))
    if hasattr(st, "iframe"):          # components.v1.html đã bị Streamlit loại bỏ dần -> ưu tiên st.iframe
        st.iframe(html, height=height)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=height)


_CHART_VN = None      # VN-Index (DataFrame có cột date/close) dùng cho chỉ báo; app.py đặt mỗi lần chạy lại


def set_chart_context(vnindex) -> None:
    global _CHART_VN
    _CHART_VN = vnindex


def _indicator_series(out, base_ohlc_index, uid: str = "i") -> list:
    """Output của indicators.compute -> danh sách series cho tv_chart (mỗi đường có sid để vùng tô tham chiếu)."""
    res = []
    for i, ln in enumerate(out.lines):
        title = out.label if i == 0 else f"{ln.name}"
        s = ln.series.reindex(base_ohlc_index) if len(ln.series) != len(base_ohlc_index) else ln.series
        if ln.kind == "hist":
            res.append(tv_hist(s, title, up=s >= 0, fmt="num", dec=3))
        else:
            res.append(tv_line(s, ln.color, title, ln.width, dec=3, gaps=True, levels=ln.levels, style=ln.style, sid=f"{uid}_{i}"))
    return res


def _indicator_fills(out, uid: str) -> list:
    names = {ln.name: i for i, ln in enumerate(out.lines)}
    return [{"a": f"{uid}_{names[f['a']]}", "b": f"{uid}_{names[f['b']]}", "color": f.get("color"),
             "up": f.get("up"), "down": f.get("down")} for f in out.fills if f.get("a") in names and f.get("b") in names]


def price_chart(ohlcv: pd.DataFrame, title: str, height: int = 560, key: str | None = None, vnindex=None,
                indicators: bool = True, in_dialog: bool = False, lead=None) -> None:
    """Biểu đồ giá: nến + khối lượng (TB5, TB20) + chỉ báo của người dùng (thanh "Các chỉ báo" kiểu TradingView).
    CHART_ENGINE=plotly để quay lại Plotly cũ. ``key`` nên khác nhau giữa các biểu đồ cùng một trang."""
    import hashlib
    import os
    if os.environ.get("CHART_ENGINE") == "plotly":
        st.plotly_chart(candle_chart(ohlcv, title), width="stretch")
        return
    d = _tv_clean(ohlcv, ["open", "high", "low", "close"])
    vol = d["volume"].fillna(0)
    overlays, extra, fills, shapes = [], [], [], {"segments": [], "boxes": [], "labels": []}
    if indicators:
        try:
            from . import indicator_ui
            user = st.session_state.get("user") or {}
            ck = key or hashlib.md5(title.encode("utf-8")).hexdigest()[:8]
            vn = vnindex if vnindex is not None else _CHART_VN
            for k, out in enumerate(indicator_ui.bar(ck, user.get("username"), d, vn, in_dialog, lead)):
                uid = f"i{k}"
                if out.placement == "overlay":
                    overlays += _indicator_series(out, d.index, uid)
                    fills += _indicator_fills(out, uid)
                    for kind in shapes:
                        shapes[kind] += (out.shapes or {}).get(kind, [])
                elif out.lines:
                    extra.append({"weight": 1, "series": _indicator_series(out, d.index, uid)})
        except Exception as e:  # noqa: BLE001 — chỉ báo hỏng không được làm mất biểu đồ giá
            st.caption(f":red[⚠ Không dựng được chỉ báo ({type(e).__name__})]")
            overlays, extra, fills, shapes = [], [], [], {"segments": [], "boxes": [], "labels": []}
    tv_chart(title, [
        {"weight": 3, "series": [tv_candles(d)] + overlays},
        {"weight": 1, "series": [tv_hist(vol, "KL", up=d["close"] >= d["open"]),
                                 tv_line(vol.rolling(5).mean(), "#f59e0b", "TB5", 1, dec=0),
                                 tv_line(vol.rolling(20).mean(), "#4C86E8", "TB20", 1, dec=0)]},
    ] + extra, height + 130 * len(extra), extras={"fills": fills, "shapes": shapes})
