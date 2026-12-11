"""Giao diện: CSS, cổng đăng nhập/đăng ký, trang quản trị, biểu đồ nến."""
import html as _html
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src import auth, themes

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400&display=swap');

/* ===== Nền tảng Typography & Khung trang FinSight ===== */
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
  font-family: 'Be Vietnam Pro', system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
}
/* Giữ nguyên font icon của Streamlit để không biến icon thành chữ */
[data-testid="stIconMaterial"] {
  font-family: "Material Symbols Rounded" !important;
}

/* Không đặt background-color cho stApp: để Streamlit tự vẽ (trùng token bg) — JS đồng bộ theme dùng chính màu nền này làm mốc đo */
[data-testid="stApp"] { color: var(--fs-text); }
[data-testid="stHeader"] { background: color-mix(in srgb, var(--fs-bg) 82%, transparent); backdrop-filter: blur(10px); }
.block-container { padding-top: 2.5rem; padding-bottom: 3rem; max-width: 1420px; }
footer, [data-testid="stDeployButton"] { display: none !important; }

h1, h2, h3, h4 { font-family: 'Be Vietnam Pro', sans-serif !important; font-weight: 700 !important; letter-spacing: -.02em !important; color: var(--fs-text); }
h1 { line-height: 1.2 !important; font-size: 1.75rem !important; }
h2 { font-size: 1.35rem !important; }
h3 { font-size: 1.12rem !important; }

/* Số liệu thẳng hàng theo cột dọc (chuẩn bảng điện & tài chính) */
[data-testid="stMetricValue"], [data-testid="stDataFrame"], .home-kpi-value, .home-chip,
.dlg-pill, .pt-price, .pt-cell b, .pt-row span:last-child {
  font-variant-numeric: tabular-nums;
}

/* ===== Thẻ nổi (Card Surface): trắng tinh ở chế độ Sáng, Navy nổi khối ở chế độ Tối ===== */
[class*="st-key-card"], .st-key-pt_ticket, .st-key-pt_create {
  border-radius: 14px !important;
  border: 1px solid var(--fs-line) !important;
  background: var(--fs-card) !important;
  box-shadow: var(--fs-card-shadow);
  padding: 1rem 1.15rem !important;
}
[data-testid="stMetricValue"] { font-weight: 700; letter-spacing: -.025em; font-size: 1.55rem; }
[data-testid="stMetricLabel"] p { color: var(--fs-muted); font-size: .78rem; font-weight: 600; text-transform: uppercase; letter-spacing: .04em; }

/* ===== Hệ nút & Ô nhập đồng bộ chiều cao 38px ===== */
[data-testid^="stBaseButton-"] {
  border-radius: 10px !important; font-weight: 600; font-size: .88rem; letter-spacing: -.005em; min-height: 38px; padding: .22rem 1rem;
  transition: background-color .15s ease, border-color .15s ease, box-shadow .15s ease, transform .12s ease;
}
[data-testid^="stBaseButton-"]:active { transform: scale(.985); }
[data-testid^="stBaseButton-"]:focus-visible { outline: 2px solid var(--fs-ring) !important; outline-offset: 2px; }
[data-testid^="stBaseButton-"]:disabled { opacity: .45; cursor: not-allowed; box-shadow: none !important; }

[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {
  background: var(--fs-card); border: 1px solid var(--fs-line-strong); color: var(--fs-text);
}
[data-testid="stBaseButton-secondary"]:hover:not(:disabled), [data-testid="stBaseButton-secondaryFormSubmit"]:hover:not(:disabled) {
  background: var(--fs-tint); border-color: var(--fs-ring); color: var(--fs-text);
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(135deg, var(--fs-primary), color-mix(in srgb, var(--fs-primary) 82%, var(--fs-accent))) !important;
  color: var(--fs-on-primary) !important; border: 0 !important;
  box-shadow: 0 6px 16px -6px var(--fs-btn-shadow);
}
[data-testid="stBaseButton-primary"]:hover:not(:disabled), [data-testid="stBaseButton-primaryFormSubmit"]:hover:not(:disabled) {
  filter: brightness(1.07); transform: translateY(-1px);
}
[data-testid="stBaseButton-tertiary"] { background: transparent; border: 0; min-height: 34px; padding: .2rem .55rem; color: var(--fs-muted); }
[data-testid="stBaseButton-tertiary"]:hover:not(:disabled) { background: var(--fs-tint); color: var(--fs-text); }

/* Segmented control & Pills: sắc nét, cao khớp hàng công cụ */
[data-testid="stButtonGroup"] [role="radiogroup"], [data-testid="stButtonGroup"] [role="group"] {
  display: inline-flex; flex-wrap: wrap; gap: 3px !important; padding: 3px; border-radius: 10px;
  background: var(--fs-subtle); border: 1px solid var(--fs-line); min-height: 38px; align-items: center;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"],
[data-testid="stButtonGroup"] button[data-variant="pills"] {
  border: 0 !important; background: transparent !important; box-shadow: none !important; border-radius: 7px !important;
  min-height: 30px !important; padding: 0 .85rem !important; font-weight: 600; font-size: .84rem; color: var(--fs-muted) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover:not([data-selected="true"]),
[data-testid="stButtonGroup"] button[data-variant="pills"]:hover:not([data-selected="true"]) {
  background: color-mix(in srgb, currentColor 7%, transparent) !important; color: var(--fs-text) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"],
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"],
[data-testid="stButtonGroup"] button[data-variant="pills"][data-selected="true"],
[data-testid="stButtonGroup"] button[data-variant="pills"][aria-checked="true"] {
  background: var(--fs-primary) !important; color: var(--fs-on-primary) !important;
  box-shadow: 0 2px 8px -2px var(--fs-btn-shadow) !important;
}
[data-testid="stButtonGroup"] button p { color: inherit !important; font-size: .84rem !important; font-weight: 600 !important; }

/* Inputs, Selectbox, Tabs, Dataframe, Expander */
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="input"] {
  border-radius: 10px !important; background-color: var(--fs-subtle) !important; border-color: var(--fs-line-strong) !important; min-height: 38px;
}
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
  border-radius: 10px !important; background-color: var(--fs-subtle) !important; border-color: var(--fs-line-strong) !important; min-height: 38px;
}
[data-testid="stWidgetLabel"] p { font-size: .8rem !important; font-weight: 600 !important; color: var(--fs-muted) !important; }
[data-testid="stDataFrame"] { border-radius: 11px; overflow: hidden; border: 1px solid var(--fs-line); }
[data-testid="stExpander"] details { border-radius: 12px; border: 1px solid var(--fs-line) !important; background: var(--fs-card); }
[data-testid="stExpander"] summary p { font-weight: 600; font-size: .9rem; }
[data-testid="stTabs"] [role="tablist"] { gap: .35rem; border-bottom: 1px solid var(--fs-line); }
[data-testid="stTabs"] [role="tab"] { font-weight: 600; font-size: .88rem; padding: .45rem .85rem; border-radius: 8px 8px 0 0; }

/* ===== Thanh bên (Sidebar): Thương hiệu + Menu thu gọn mượt + Thẻ tài khoản gọn ===== */
[data-testid="stSidebar"] { background-color: var(--fs-sidebar) !important; border-right: 1px solid var(--fs-line); }
[data-testid="stSidebar"] > div:first-child { padding-top: 0; }
[data-testid="stSidebarHeader"] { padding: .75rem .9rem .2rem; height: auto; min-height: 2.5rem; align-items: center; }
/* Ẩn logo mặc định trong khung mở rộng để dùng cụm thương hiệu FinSight sắc nét bên dưới; khi thu gọn vẫn hiện icon ở góc trái */
[data-testid="stSidebar"] [data-testid="stLogo"] { display: none !important; }
[data-testid="stSidebarCollapsedControl"] img, [data-testid="stExpandSidebarButton"] img {
  height: 1.9rem !important; width: auto !important; border-radius: 0 !important; box-shadow: none !important;
}

.side-brand { display: flex; align-items: center; gap: .7rem; padding: 0 .35rem .75rem; margin-bottom: .35rem; border-bottom: 1px solid var(--fs-line); }
.side-brand-logo { flex: 0 0 auto; width: 2.35rem; height: 2.35rem; display: grid; place-items: center; border-radius: 10px;
  background: var(--fs-tint); border: 1px solid var(--fs-line); padding: .22rem; }
.side-brand-logo img { width: 100%; height: 100%; object-fit: contain; display: block; }
.side-brand-title { font-size: 1.15rem; font-weight: 800; letter-spacing: -.03em; line-height: 1.1; color: var(--fs-text); }
.side-brand-title span { color: var(--fs-accent); }
.side-brand-sub { font-size: .72rem; font-weight: 500; color: var(--fs-muted); margin-top: .12rem; }

/* Menu mục lục thu gọn/mở ra từng nhóm (key="side_nav") */
.st-key-side_nav { gap: 3px !important; margin: .25rem 0 .75rem; }
.st-key-side_nav [data-testid="stElementContainer"] { margin: 0; }
.st-key-side_nav [data-testid="stPageLink-NavLink"] {
  position: relative; border-radius: 9px; font-weight: 500; padding: .35rem .7rem; min-height: 36px; font-size: .88rem;
  color: var(--fs-muted); transition: background-color .14s ease, color .14s ease;
}
.st-key-side_nav [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] { color: var(--fs-muted); font-size: 1.15rem; transition: color .14s ease; }
.st-key-side_nav [data-testid="stPageLink-NavLink"]:hover:not([aria-current="page"]) { background: var(--fs-tint); color: var(--fs-text); }
.st-key-side_nav [data-testid="stPageLink-NavLink"]:hover:not([aria-current="page"]) [data-testid="stIconMaterial"] { color: var(--fs-text); }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"] {
  background: var(--fs-tint); color: var(--fs-primary); font-weight: 700;
}
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"] [data-testid="stIconMaterial"] { color: var(--fs-primary); }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"]::before {
  content: ""; position: absolute; left: 0; top: 20%; bottom: 20%; width: 3px; border-radius: 0 3px 3px 0; background: var(--fs-accent);
}
.st-key-side_nav [class*="st-key-nav_top_"] [data-testid="stPageLink-NavLink"] { font-weight: 600; font-size: .9rem; min-height: 38px; }

/* Nhóm thu gọn/mở ra đồng nhất kích thước với link đơn */
.st-key-side_nav [data-testid="stExpander"] { margin: 1px 0 !important; }
.st-key-side_nav [data-testid="stExpander"] details { border: 0 !important; background: transparent !important; border-radius: 9px; }
.st-key-side_nav [data-testid="stExpander"] summary {
  padding: .38rem .7rem !important; min-height: 38px; border-radius: 9px; font-weight: 600 !important; font-size: .9rem !important;
  color: var(--fs-text); transition: background-color .14s ease;
}
.st-key-side_nav [data-testid="stExpander"] summary p { font-weight: 600 !important; font-size: .9rem !important; }
.st-key-side_nav [data-testid="stExpander"] summary [data-testid="stIconMaterial"] { color: var(--fs-muted); font-size: 1.15rem; }
.st-key-side_nav [data-testid="stExpander"] summary:hover { background: var(--fs-tint); }
.st-key-side_nav [data-testid="stExpanderDetails"] {
  position: relative; gap: 2px; padding: .15rem 0 .25rem .65rem !important; margin-left: 1.15rem; border-left: 0;
}
.st-key-side_nav [data-testid="stExpanderDetails"]::before {
  content: ""; position: absolute; left: 0; top: .2rem; bottom: .35rem; width: 1.5px; border-radius: 2px; background: var(--fs-line-strong);
}
.st-key-side_nav [data-testid="stExpanderDetails"] [data-testid="stPageLink-NavLink"] { font-size: .86rem; min-height: 34px; padding: .26rem .65rem; }

/* Chân thanh bên gọn gàng: trạng thái dữ liệu + hồ sơ + nút thoát nhỏ */
.side-status { display: flex; align-items: center; gap: .45rem; font-size: .75rem; color: var(--fs-muted); padding: .4rem .6rem;
  border-radius: 9px; background: var(--fs-subtle); border: 1px solid var(--fs-line); margin-top: .5rem; }
.side-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--fs-accent); flex: 0 0 auto;
  box-shadow: 0 0 0 3px var(--fs-accent-tint); }
.st-key-side_user {
  border: 1px solid var(--fs-line); border-radius: 12px; padding: .55rem .65rem !important; margin-top: .45rem;
  background: var(--fs-subtle);
}
.side-id { display: flex; align-items: center; gap: .6rem; }
.side-av { flex: 0 0 auto; width: 2.1rem; height: 2.1rem; border-radius: 9px; display: grid; place-items: center; color: var(--fs-on-primary); font-weight: 700; font-size: .9rem;
  background: linear-gradient(135deg, var(--fs-primary), var(--fs-accent)); }
.side-name { font-weight: 700; font-size: .86rem; letter-spacing: -.01em; line-height: 1.2; overflow-wrap: anywhere; color: var(--fs-text); }
.side-role { display: inline-block; margin-top: .12rem; padding: .04rem .45rem; border-radius: 6px; font-size: .68rem; font-weight: 600;
  background: var(--fs-tint); color: var(--fs-primary); }
.st-key-side_foot { margin-top: .25rem; }
.st-key-side_foot [data-testid="stCaptionContainer"] { opacity: .68; font-size: .73rem; }

/* ===== Tiêu đề trang, Thẻ số KPI, Tiêu đề mục, Thanh bộ lọc ===== */
.pg-head { display: flex; align-items: center; gap: .85rem; margin: 0 0 1rem; padding-bottom: .75rem; border-bottom: 1px solid var(--fs-line); }
.pg-ic { flex: 0 0 auto; width: 2.6rem; height: 2.6rem; border-radius: 12px; display: grid; place-items: center; color: var(--fs-primary);
  background: linear-gradient(135deg, var(--fs-tint), var(--fs-accent-tint)); border: 1px solid var(--fs-line); }
.pg-title { font-size: 1.48rem; font-weight: 700; letter-spacing: -.022em; line-height: 1.2; color: var(--fs-text); }
.pg-sub { font-size: .86rem; color: var(--fs-muted); margin-top: .14rem; line-height: 1.45; }

.home-kpi { display: flex; flex-direction: column; justify-content: space-between; gap: .38rem; min-height: 5.2rem; }
.home-kpi-label { font-size: .73rem; font-weight: 600; letter-spacing: .045em; text-transform: uppercase; color: var(--fs-muted); }
.home-kpi-value { font-size: 1.62rem; font-weight: 700; letter-spacing: -.025em; line-height: 1.15; color: var(--fs-text); overflow-wrap: anywhere; }
.home-kpi-value.sm { font-size: 1.22rem; line-height: 1.3; }
.home-chip { align-self: flex-start; padding: .1rem .52rem; border-radius: 6px; font-size: .74rem; font-weight: 600; line-height: 1.45;
  background: var(--fs-subtle); color: var(--fs-muted); border: 1px solid var(--fs-line); }
.home-chip.up { background: rgba(22, 163, 74, .11); color: var(--fs-up); border-color: rgba(22, 163, 74, .22); }
.home-chip.dn { background: rgba(220, 38, 38, .11); color: var(--fs-dn); border-color: rgba(220, 38, 38, .22); }
.home-chip.ac { background: var(--fs-accent-tint); color: var(--fs-accent); border-color: color-mix(in srgb, var(--fs-accent) 25%, transparent); }

.home-sec { display: flex; align-items: center; gap: .65rem; margin: 1.35rem 0 .65rem; }
.home-sec::before { content: ""; width: 4px; height: 14px; border-radius: 2px; background: var(--fs-accent); flex: 0 0 auto; }
.home-sec b { font-size: .78rem; font-weight: 700; letter-spacing: .065em; text-transform: uppercase; color: var(--fs-muted); }
.home-sec::after { content: ""; flex: 1; height: 1px; background: var(--fs-line); }

/* Thanh công cụ / Bộ lọc chuẩn */
[class*="st-key-fbar_"] {
  border: 1px solid var(--fs-line) !important; border-radius: 12px !important; padding: .5rem .75rem !important; margin-bottom: .75rem;
  background: var(--fs-card) !important; box-shadow: 0 1px 2px rgba(15, 23, 42, .03);
}

/* ===== Trang Tin tức (Editorial Cards 2 cột đều nhau) ===== */
.news-card-title { font-size: .96rem; font-weight: 700; line-height: 1.42; margin: 0 0 .35rem; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.news-card-title a { color: var(--fs-text); text-decoration: none; transition: color .14s ease; }
.news-card-title a:hover { color: var(--fs-primary); text-decoration: underline; }
.news-meta { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; margin: 0 0 .45rem; font-size: .74rem; color: var(--fs-muted); }
.news-src { font-weight: 700; color: var(--fs-accent); }
.news-dot { opacity: .45; }
.news-tag { padding: .04rem .46rem; border-radius: 5px; background: var(--fs-tint); font-weight: 700; color: var(--fs-primary); font-size: .7rem; font-variant-numeric: tabular-nums; }
.news-sum { font-size: .84rem; color: var(--fs-muted); line-height: 1.55; margin: 0; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
[class*="st-key-card_news_"] { transition: border-color .15s ease, transform .15s ease, box-shadow .15s ease; height: 100%; }
[class*="st-key-card_news_"]:hover { border-color: var(--fs-ring) !important; transform: translateY(-2px); }

/* ===== Cửa sổ biểu đồ & Cổng đăng nhập ===== */
[data-testid="stDialog"] [role="dialog"] { background: var(--fs-card) !important; border: 1px solid var(--fs-line-strong); border-radius: 16px; box-shadow: 0 25px 60px -15px rgba(0,0,0,.45); }
.dlg-pills { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
.dlg-pill { padding: .16rem .6rem; border-radius: 6px; font-size: .78rem; font-weight: 600; background: var(--fs-tint); color: var(--fs-primary); }
.dlg-pill.rs { background: var(--fs-accent-tint); color: var(--fs-accent); font-weight: 700; }
.dlg-pill.mut { background: var(--fs-subtle); color: var(--fs-muted); border: 1px solid var(--fs-line); }

.auth-logo { width: 68px; height: 68px; margin: 0 auto .65rem; border-radius: 18px; padding: .55rem;
             background: linear-gradient(135deg, var(--fs-tint), var(--fs-accent-tint)); border: 1px solid var(--fs-line); }
.auth-logo img { display: block; width: 100%; height: 100%; object-fit: contain; }
.auth-head { text-align: center; margin-bottom: .75rem; }
.auth-title { font-weight: 800; font-size: 1.55rem; letter-spacing: -.03em; color: var(--fs-text); }
.auth-sub { color: var(--fs-muted); font-size: .86rem; margin-top: .2rem; line-height: 1.45; }
.hint-box { background: var(--fs-subtle); border: 1px solid var(--fs-line);
            border-radius: 10px; padding: .65rem .85rem; font-size: .82rem; color: var(--fs-muted); text-align: center; margin-top: .5rem; }
.hint-box b { color: var(--fs-text); }
.auth-foot { text-align: center; font-size: .74rem; color: var(--fs-muted); margin-top: .85rem; }

/* Hiệu ứng xuất hiện mượt và tinh tế */
@keyframes ux-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
.pg-head { animation: ux-rise .35s cubic-bezier(.2,.8,.2,1) backwards; }
[class*="st-key-card"] { animation: ux-rise .42s cubic-bezier(.2,.8,.2,1) .03s backwards; }
@media (prefers-reduced-motion: reduce) {
  .pg-head, [class*="st-key-card"] { animation: none; }
}


/* ===== Token thiết kế dùng chung (bo góc · khoảng cách · bóng · tăng/giảm) — các module khác dùng var(--fs-r-*), var(--sp-*) ===== */
:root {
  --fs-r-sm: 8px; --fs-r-md: 10px; --fs-r-lg: 14px; --fs-r-xl: 18px;
  --sp-1: .25rem; --sp-2: .5rem; --sp-3: .75rem; --sp-4: 1rem; --sp-5: 1.5rem; --sp-6: 2rem;
  --fs-up-bg: color-mix(in srgb, var(--fs-up) 12%, transparent); --fs-dn-bg: color-mix(in srgb, var(--fs-dn) 12%, transparent);
  --fs-up-line: color-mix(in srgb, var(--fs-up) 28%, transparent); --fs-dn-line: color-mix(in srgb, var(--fs-dn) 28%, transparent);
}
/* Vòng focus nhìn thấy được cho mọi điều khiển (bàn phím) */
a:focus-visible, button:focus-visible, [role="tab"]:focus-visible, [role="button"]:focus-visible, input:focus-visible {
  outline: 2px solid var(--fs-accent) !important; outline-offset: 2px;
}

/* ===== HIỆU ỨNG BỔ SUNG (FX) — chỉ thêm lớp trang trí, không đổi bố cục/màu gốc ===== */
:root { --fx-ease: cubic-bezier(.2,.8,.2,1); }

/* 1. Nền có ánh sáng dịu navy + emerald ở hai góc (cố định khi cuộn) */
[data-testid="stApp"] {
  background-image:
    radial-gradient(900px 480px at 100% -8%, color-mix(in srgb, var(--fs-primary) 9%, transparent), transparent 70%),
    radial-gradient(760px 420px at -6% 105%, color-mix(in srgb, var(--fs-accent) 8%, transparent), transparent 70%);
  background-attachment: fixed;
}

/* 2. Thanh tiến trình mảnh trên cùng khi app đang tính toán/tải */
[data-testid="stApp"][data-test-script-state="running"]::before {
  content: ""; position: fixed; z-index: 999999; top: 0; left: 0; right: 0; height: 2px; pointer-events: none;
  background: linear-gradient(90deg, transparent, var(--fs-accent), var(--fs-primary), transparent);
  background-size: 40% 100%; background-repeat: no-repeat; animation: fx-load 1.1s linear infinite;
}
@keyframes fx-load { from { background-position: -40% 0; } to { background-position: 140% 0; } }

/* 3. Thẻ: viền sáng nhẹ + bóng sâu hơn khi rê chuột (không dùng transform để không phá phần tử fixed bên trong) */
[class*="st-key-card"], .st-key-pt_ticket, .st-key-pt_create {
  transition: border-color .2s var(--fx-ease), box-shadow .25s var(--fx-ease);
}
[class*="st-key-card"]:hover {
  border-color: color-mix(in srgb, var(--fs-accent) 38%, var(--fs-line)) !important;
  box-shadow: var(--fs-card-shadow), 0 0 0 3px var(--fs-accent-tint);
}
/* Thẻ KPI và thẻ tin tức nâng nhẹ lên */
[class*="st-key-card_kpi"] { transition: border-color .2s var(--fx-ease), box-shadow .25s var(--fx-ease), transform .2s var(--fx-ease); }
[class*="st-key-card_kpi"]:hover { transform: translateY(-3px); }
[class*="st-key-card_news_"]:hover { box-shadow: var(--fs-card-shadow), 0 14px 30px -16px rgba(15,30,54,.22); }

/* 4. Thẻ xuất hiện lần lượt từ trái sang phải (stagger) */
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) [class*="st-key-card"] { animation-delay: .07s; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) [class*="st-key-card"] { animation-delay: .14s; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) [class*="st-key-card"] { animation-delay: .21s; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(5) [class*="st-key-card"] { animation-delay: .28s; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+6) [class*="st-key-card"] { animation-delay: .34s; }

/* 5. Số KPI hiện dần, chip tăng/giảm có phản hồi khi rê chuột */
@keyframes fx-pop { from { opacity: 0; transform: translateY(6px) scale(.97); } to { opacity: 1; transform: none; } }
.home-kpi-value { animation: fx-pop .5s var(--fx-ease) .12s backwards; }
.home-chip { transition: transform .15s var(--fx-ease), box-shadow .15s var(--fx-ease); }
.home-chip:hover { transform: translateY(-1px); box-shadow: 0 4px 10px -4px rgba(15,30,54,.25); }
.home-chip.up:hover { box-shadow: 0 4px 12px -4px color-mix(in srgb, var(--fs-up) 55%, transparent); }
.home-chip.dn:hover { box-shadow: 0 4px 12px -4px color-mix(in srgb, var(--fs-dn) 55%, transparent); }

/* 6. Nút chính: vệt sáng lướt qua khi rê chuột */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { position: relative; overflow: hidden; }
[data-testid="stBaseButton-primary"]::after, [data-testid="stBaseButton-primaryFormSubmit"]::after {
  content: ""; position: absolute; inset: 0; transform: translateX(-130%); pointer-events: none;
  background: linear-gradient(105deg, transparent 35%, rgba(255,255,255,.28) 50%, transparent 65%);
}
[data-testid="stBaseButton-primary"]:hover:not(:disabled)::after, [data-testid="stBaseButton-primaryFormSubmit"]:hover:not(:disabled)::after {
  transform: translateX(130%); transition: transform .7s var(--fx-ease);
}
[data-testid="stBaseButton-secondary"]:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 6px 14px -8px var(--fs-btn-shadow); }

/* 7. Tiêu đề trang: icon có vòng sáng, đường kẻ dưới chạy gradient */
.pg-head { position: relative; border-bottom-color: transparent; }
.pg-head::after {
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 1px;
  background: linear-gradient(90deg, var(--fs-accent), var(--fs-line) 28%, var(--fs-line) 100%);
  transform-origin: left; animation: fx-line .7s var(--fx-ease) .1s backwards;
}
@keyframes fx-line { from { transform: scaleX(0); } to { transform: scaleX(1); } }
.pg-ic { transition: transform .25s var(--fx-ease), box-shadow .25s var(--fx-ease); }
.pg-head:hover .pg-ic { transform: rotate(-4deg) scale(1.06); box-shadow: 0 6px 16px -6px var(--fs-btn-shadow); }

/* 8. Tiêu đề mục: thanh nhấn dài ra khi rê chuột */
.home-sec::before { transition: height .25s var(--fx-ease); }
.home-sec:hover::before { height: 20px; }

/* 9. Thanh bên: menu trượt nhẹ, mục đang chọn có nền chuyển sắc, chấm trạng thái nhấp nháy */
.st-key-side_nav [data-testid="stPageLink-NavLink"] { transition: background-color .16s ease, color .16s ease, transform .18s var(--fx-ease); }
.st-key-side_nav [data-testid="stPageLink-NavLink"]:hover:not([aria-current="page"]) { transform: translateX(3px); }
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"] {
  background: linear-gradient(90deg, var(--fs-accent-tint), var(--fs-tint) 55%, transparent);
}
.st-key-side_nav [data-testid="stPageLink-NavLink"][aria-current="page"]::before { animation: fx-bar .35s var(--fx-ease) backwards; }
@keyframes fx-bar { from { top: 50%; bottom: 50%; } to { top: 20%; bottom: 20%; } }
.side-brand-logo { transition: transform .3s var(--fx-ease), box-shadow .3s var(--fx-ease); }
.side-brand:hover .side-brand-logo { transform: scale(1.07) rotate(-3deg); box-shadow: 0 6px 16px -6px var(--fs-btn-shadow); }
.side-dot { animation: fx-pulse 2.2s ease-out infinite; }
@keyframes fx-pulse {
  0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--fs-accent) 55%, transparent); }
  70%, 100% { box-shadow: 0 0 0 7px transparent; }
}
.side-av { transition: transform .25s var(--fx-ease); }
.st-key-side_user:hover .side-av { transform: scale(1.08); }

/* 10. Tab & nhóm nút: chuyển trạng thái mượt */
[data-testid="stTabs"] [role="tab"] { transition: color .16s ease, background-color .16s ease; }
[data-testid="stTabs"] [role="tab"]:hover { background: var(--fs-tint); }
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] .react-aria-SelectionIndicator { background-color: var(--fs-accent) !important; height: 3px !important; border-radius: 3px 3px 0 0; transition: all .28s var(--fx-ease) !important; }
[data-testid="stButtonGroup"] button[data-variant="segmented_control"],
[data-testid="stButtonGroup"] button[data-variant="pills"] { transition: background-color .18s ease, color .18s ease, box-shadow .18s ease; }

/* 11. Ô nhập: vòng sáng khi focus */
[data-testid="stTextInput"] [data-baseweb="input"], [data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="input"], [data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div { transition: border-color .18s ease, box-shadow .2s ease, background-color .18s ease; }
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within, [data-testid="stNumberInput"] [data-baseweb="input"]:focus-within,
[data-testid="stDateInput"] [data-baseweb="input"]:focus-within, [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {
  border-color: var(--fs-accent) !important; box-shadow: 0 0 0 3px var(--fs-accent-tint);
}

/* 12. Bảng, biểu đồ, expander, hộp thoại */
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stExpander"] details { transition: border-color .2s ease, box-shadow .25s ease; }
[data-testid="stDataFrame"]:hover { border-color: var(--fs-line-strong); box-shadow: var(--fs-card-shadow); }
[data-testid="stPlotlyChart"], [data-testid="stCustomComponentV1"], iframe[title*="html"] { animation: ux-rise .5s var(--fx-ease) backwards; }
[data-testid="stExpander"] details:hover { border-color: var(--fs-line-strong) !important; }
[data-testid="stExpander"] details[open] { box-shadow: var(--fs-card-shadow); }
@keyframes fx-dialog { from { opacity: 0; transform: translateY(14px) scale(.97); } to { opacity: 1; transform: none; } }
[data-testid="stDialog"] [role="dialog"] { animation: fx-dialog .28s var(--fx-ease); }
[data-testid="stDialog"] { backdrop-filter: blur(3px); }

/* 13. Cổng đăng nhập: logo nổi nhẹ, vòng sáng phía sau */
.auth-logo { position: relative; animation: fx-float 4.5s ease-in-out infinite; box-shadow: 0 10px 30px -10px var(--fs-btn-shadow); }
.auth-logo::before { content: ""; position: absolute; inset: -14px; z-index: -1; border-radius: 28px;
  background: radial-gradient(closest-side, var(--fs-accent-tint), transparent); }
@keyframes fx-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
.auth-title { background: linear-gradient(90deg, var(--fs-text) 40%, var(--fs-accent)); -webkit-background-clip: text; background-clip: text; color: transparent; }

/* 14. Spinner & thanh cuộn */
[data-testid="stSpinner"] { color: var(--fs-muted); }
[data-testid="stSpinner"] i, [data-testid="stSpinner"] svg { color: var(--fs-accent); }
::selection { background: var(--fs-accent-tint); color: var(--fs-text); }
* { scrollbar-width: thin; scrollbar-color: var(--fs-line-strong) transparent; }
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-thumb { background: var(--fs-line-strong); border-radius: 9px; border: 2px solid transparent; background-clip: padding-box; }
::-webkit-scrollbar-thumb:hover { background: var(--fs-muted); background-clip: padding-box; border: 2px solid transparent; }


/* ===== Sparkline CSS (clip-path, không cần <svg>) trong thẻ KPI ===== */
.home-kpi { position: relative; }
.fx-spark { position: absolute; right: .1rem; top: 1.45rem; width: 44%; height: 2.5rem; opacity: .95; pointer-events: none;
  background: linear-gradient(to top, color-mix(in srgb, var(--sp-c) 4%, transparent), color-mix(in srgb, var(--sp-c) 34%, transparent)); }
.fx-spark.up { --sp-c: var(--fs-up); } .fx-spark.dn { --sp-c: var(--fs-dn); } .fx-spark.ac { --sp-c: var(--fs-accent); } .fx-spark.nu { --sp-c: var(--fs-primary); }
.fx-spark-line { position: absolute; right: .1rem; top: 1.45rem; width: 44%; height: 2.5rem; background: var(--sp-c); pointer-events: none; }
.fx-spark-line.up { --sp-c: var(--fs-up); } .fx-spark-line.dn { --sp-c: var(--fs-dn); } .fx-spark-line.ac { --sp-c: var(--fs-accent); } .fx-spark-line.nu { --sp-c: var(--fs-primary); }

/* ===== Thanh phân bố (độ rộng thị trường) ===== */
.fx-dist { display: flex; height: 12px; border-radius: 999px; overflow: hidden; background: var(--fs-subtle); border: 1px solid var(--fs-line); }
.fx-dist > i { display: block; height: 100%; transition: flex-basis .6s var(--fx-ease); }
.fx-dist-legend { display: flex; flex-wrap: wrap; gap: .4rem 1.1rem; margin-top: .55rem; font-size: .78rem; color: var(--fs-muted); font-variant-numeric: tabular-nums; }
.fx-dist-legend b { color: var(--fs-text); font-weight: 700; }
.fx-dot { display: inline-block; width: 9px; height: 9px; border-radius: 3px; margin-right: .35rem; vertical-align: -1px; }

/* ===== Heatmap ngành ===== */
.fx-heat { display: grid; grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); gap: 6px; }
.fx-tile { position: relative; border-radius: var(--fs-r-md); padding: .5rem .65rem .55rem; min-height: 3.7rem; overflow: hidden;
  border: 1px solid var(--fs-line); background: var(--fs-subtle); transition: transform .18s var(--fx-ease), box-shadow .2s var(--fx-ease); }
.fx-tile::before { content: ""; position: absolute; inset: 0; background: var(--hc); opacity: var(--ho); }
.fx-tile:hover { transform: translateY(-2px); box-shadow: 0 8px 18px -10px rgba(15,30,54,.35); }
.fx-tile b, .fx-tile span { position: relative; display: block; }
.fx-tile b { font-size: .78rem; font-weight: 600; line-height: 1.25; color: var(--fs-text); overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.fx-tile span { margin-top: .22rem; font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; color: var(--fs-text); font-variant-numeric: tabular-nums; }
.fx-tile small { position: relative; font-size: .68rem; font-weight: 500; color: var(--fs-muted); margin-left: .35rem; }

/* ===== Trạng thái: trống · skeleton · thông báo ===== */
.fx-empty { display: flex; flex-direction: column; align-items: center; text-align: center; gap: .35rem; padding: 2.1rem 1rem; color: var(--fs-muted); }
.fx-empty .fx-empty-ic { width: 3rem; height: 3rem; border-radius: 14px; display: grid; place-items: center; color: var(--fs-primary);
  background: linear-gradient(135deg, var(--fs-tint), var(--fs-accent-tint)); border: 1px solid var(--fs-line); margin-bottom: .3rem; }
.fx-empty b { color: var(--fs-text); font-size: .98rem; font-weight: 700; letter-spacing: -.01em; }
.fx-empty p { margin: 0; font-size: .84rem; line-height: 1.5; max-width: 30rem; }
@keyframes fx-shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
.fx-skel { border-radius: var(--fs-r-md); background: linear-gradient(90deg, var(--fs-subtle) 25%, color-mix(in srgb, var(--fs-line-strong) 70%, var(--fs-subtle)) 50%, var(--fs-subtle) 75%);
  background-size: 200% 100%; animation: fx-shimmer 1.4s linear infinite; }
.fx-skel-row { display: grid; gap: .6rem; }
[data-testid="stSpinner"] { padding: .55rem .8rem; border-radius: var(--fs-r-md); background: var(--fs-subtle); border: 1px solid var(--fs-line); width: fit-content; }
[data-testid="stToast"], [data-testid="stToastContainer"] > div { border-radius: var(--fs-r-md) !important; border: 1px solid var(--fs-line-strong) !important; box-shadow: 0 14px 34px -12px rgba(10,18,36,.4) !important; }
[data-testid="stAlert"] { border-radius: var(--fs-r-md); border: 1px solid var(--fs-line); }
.fx-status { display: inline-flex; align-items: center; gap: .45rem; padding: .22rem .65rem; border-radius: 999px; font-size: .78rem; font-weight: 600; border: 1px solid var(--fs-line); background: var(--fs-subtle); color: var(--fs-text); }
.fx-status.ok { color: var(--fs-up); background: var(--fs-up-bg); border-color: var(--fs-up-line); }
.fx-status.warn { color: #B45309; background: rgba(217,119,6,.12); border-color: rgba(217,119,6,.3); }
.fx-status.bad { color: var(--fs-dn); background: var(--fs-dn-bg); border-color: var(--fs-dn-line); }

/* ===== Máy tính bảng & di động bổ sung ===== */
@media (max-width: 1024px) { .block-container { padding-left: 1.4rem; padding-right: 1.4rem; } }
@media (max-width: 820px) {
  .block-container { padding-top: 3.2rem; }
  .fx-heat { grid-template-columns: repeat(auto-fill, minmax(108px, 1fr)); }
  [data-testid="stTabs"] [role="tablist"] { overflow-x: auto; scrollbar-width: none; }
  [data-testid="stTabs"] [role="tab"] { white-space: nowrap; min-height: 40px; }
  .home-hero { padding: 1.1rem 1.1rem 1rem !important; }
}
@media (max-width: 640px) {
  [data-testid="stDataFrame"] { border-radius: var(--fs-r-md); }
  .fx-spark, .fx-spark-line { width: 38%; height: 2.1rem; top: 1.3rem; }
  .fx-tile { min-height: 3.3rem; }
  [data-testid="stButtonGroup"] [role="radiogroup"], [data-testid="stButtonGroup"] [role="group"] { overflow-x: auto; flex-wrap: nowrap; max-width: 100%; }
}

/* ===== Thanh bên v2: gọn, phẳng, chân ghim đáy ===== */
[data-testid="stSidebarHeader"] { position: absolute; top: .55rem; right: .45rem; padding: 0 !important; min-height: 0 !important; height: auto !important; width: auto; z-index: 5; background: transparent; }
[data-testid="stSidebarHeader"] [data-testid="stLogoLink"], [data-testid="stSidebarHeader"] [data-testid="stSidebarLogo"], [data-testid="stSidebarHeader"] a { display: none !important; }
[data-testid="stSidebarCollapseButton"] button { color: var(--fs-muted); opacity: .75; transition: opacity .15s, background-color .15s; border-radius: var(--fs-r-sm); }
[data-testid="stSidebarCollapseButton"] button:hover { opacity: 1; background: var(--fs-tint); }
[data-testid="stSidebarUserContent"] { padding: 1.15rem 0 .85rem !important; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { min-height: calc(100dvh - 2.4rem); gap: .2rem; }
.side-brand { padding: 0 1.9rem .85rem .2rem; margin-bottom: .55rem; }
.side-brand-sub { white-space: nowrap; }
.st-key-side_nav { gap: 2px !important; margin: .15rem 0 .5rem; }
.st-key-side_nav [data-testid="stExpander"] { margin: 0 !important; }
.st-key-side_nav [data-testid="stExpander"] details { background: transparent !important; box-shadow: none !important; }
.st-key-side_nav [data-testid="stExpander"] details[open] { background: transparent !important; box-shadow: none !important; }
.st-key-side_nav [data-testid="stExpander"] summary { padding: .3rem .7rem !important; min-height: 38px; }
.st-key-side_nav [data-testid="stExpander"] summary p { font-size: .88rem !important; }
.st-key-side_nav [data-testid="stExpander"] details[open] > summary { color: var(--fs-text); border-bottom: 0 !important; }
.st-key-side_nav [data-testid="stExpander"] details[open] > summary [data-testid="stIconMaterial"] { color: var(--fs-primary); }
.st-key-side_nav [data-testid="stExpanderDetails"], .st-key-side_nav [data-testid="stExpanderDetails"] > [data-testid="stVerticalBlock"] { gap: 1px !important; }
.st-key-side_nav [data-testid="stExpanderDetails"] { margin-left: 1.05rem; padding: .1rem 0 .3rem .5rem !important; }
.st-key-side_nav [data-testid="stExpanderDetails"]::before { top: .15rem; bottom: .3rem; width: 1px; background: var(--fs-line-strong); opacity: .7; }
.st-key-side_nav [data-testid="stExpanderDetails"] [data-testid="stElementContainer"] { margin: 0 !important; }
.st-key-side_nav [data-testid="stExpanderDetails"] [data-testid="stPageLink-NavLink"] { min-height: 34px; padding: .22rem .65rem; font-size: .85rem; }
.st-key-side_nav [data-testid="stExpanderDetails"] [data-testid="stPageLink-NavLink"][aria-current="page"]::before { left: -.5rem; top: 22%; bottom: 22%; }
[data-testid="stLayoutWrapper"]:has(> .st-key-side_foot) { margin-top: auto; }
.st-key-side_foot { padding-top: .8rem; gap: .5rem !important; border-top: 1px solid var(--fs-line); }
.side-status { background: transparent; border: 0; padding: 0 .25rem; margin: 0; font-size: .72rem; }
.st-key-side_user { margin-top: 0; background: var(--fs-subtle); }

.st-key-fs_ping, [data-testid="stLayoutWrapper"]:has(> .st-key-fs_ping) { display: none !important; }

/* ===== Bố cục chung: khoảng cách dọc thống nhất, thanh công cụ gọn ===== */
.block-container { max-width: 1360px; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { gap: .9rem; }
.pg-head { margin-bottom: .6rem; }
.home-sec { margin: 1.1rem 0 .4rem; }
[data-testid="stCaptionContainer"] { line-height: 1.45; }
[data-testid="stSelectbox"] label p, [data-testid="stTextInput"] label p, [data-testid="stNumberInput"] label p,
[data-testid="stDateInput"] label p, [data-testid="stMultiSelect"] label p { font-size: .8rem; font-weight: 600; color: var(--fs-muted); }
[data-testid="stTabs"] [role="tablist"] { gap: .25rem; border-bottom: 1px solid var(--fs-line); }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { margin-bottom: .1rem; }

/* Hàng thẻ KPI cao bằng nhau (ghi chú dài không làm lệch hàng) */
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) { align-items: stretch; }
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"],
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) [class*="st-key-card_kpi"] { height: 100%; }

/* ===== Cổng đăng nhập hai cột ===== */
[data-testid="stMainBlockContainer"]:has(.st-key-card_auth) > [data-testid="stVerticalBlock"] { flex: 1; justify-content: center; }
[data-testid="stMainBlockContainer"]:has(.st-key-card_auth) { max-width: 940px; min-height: 100dvh; display: flex; flex-direction: column; justify-content: center; padding-top: 2rem; padding-bottom: 2rem; }
.st-key-card_auth { padding: 0 !important; overflow: hidden; border-radius: var(--fs-r-xl) !important; box-shadow: 0 30px 70px -30px rgba(8,16,34,.5), var(--fs-card-shadow); }
.st-key-card_auth [data-testid="stHorizontalBlock"] { gap: 0 !important; align-items: stretch; }
.st-key-auth_left { height: 100%; padding: 2.4rem 2.2rem; position: relative; overflow: hidden;
  background: linear-gradient(155deg, color-mix(in srgb, var(--fs-primary) 14%, var(--fs-card)), color-mix(in srgb, var(--fs-accent) 16%, var(--fs-card))); border-right: 1px solid var(--fs-line); }
.st-key-auth_left::after { content: ""; position: absolute; width: 320px; height: 320px; right: -140px; bottom: -150px; border-radius: 50%; background: radial-gradient(closest-side, var(--fs-accent-tint), transparent); pointer-events: none; }
.st-key-auth_right { padding: 2.4rem 2.2rem 1.6rem; }
.auth-brand { position: relative; z-index: 1; }
.auth-brand .auth-logo { margin: 0 0 1rem; width: 72px; height: 72px; }
.auth-brand .auth-title { font-size: 2rem; text-align: left; }
.auth-brand .auth-sub { font-size: .92rem; margin-top: .35rem; max-width: 20rem; }
.auth-feats { margin: 1.7rem 0 0; padding: 0; display: grid; gap: 1rem; }
.auth-feat { display: flex; gap: .75rem; align-items: flex-start; }
.auth-feats .fi { flex: 0 0 auto; width: 2.1rem; height: 2.1rem; border-radius: 10px; display: grid; place-items: center; color: var(--fs-primary); background: var(--fs-card); border: 1px solid var(--fs-line); }
.auth-feats b { display: block; font-size: .88rem; color: var(--fs-text); letter-spacing: -.01em; }
.auth-feats span { display: block; font-size: .8rem; color: var(--fs-muted); line-height: 1.45; margin-top: .1rem; }
.auth-form-title { font-size: 1.25rem; font-weight: 800; letter-spacing: -.02em; color: var(--fs-text); margin: 0 0 .15rem; }
.auth-form-sub { font-size: .84rem; color: var(--fs-muted); margin: 0 0 1rem; }
.st-key-auth_right [data-testid="stTabs"] [role="tablist"] { display: grid; grid-template-columns: 1fr 1fr; gap: 0; }
.st-key-auth_right [data-testid="stTabs"] [role="tab"] { justify-content: center; min-height: 42px; font-weight: 600; }
.st-key-auth_right [data-testid="stTextInput"] [data-baseweb="input"] { min-height: 44px; }
.st-key-auth_right [data-testid="stBaseButton-primaryFormSubmit"] { min-height: 46px; font-size: .95rem; font-weight: 700; margin-top: .25rem; }
.st-key-auth_right .auth-foot { margin-top: 1.1rem; }
@media (max-width: 820px) {
  .st-key-auth_left { padding: 1.6rem 1.4rem 1.2rem; border-right: 0; border-bottom: 1px solid var(--fs-line); }
  .st-key-auth_right { padding: 1.4rem 1.4rem 1.2rem; }
  .auth-feats { display: none; }
  .auth-brand .auth-logo { width: 56px; height: 56px; margin-bottom: .6rem; }
  .auth-brand .auth-title { font-size: 1.6rem; }
}

/* Tôn trọng người dùng bật "giảm chuyển động" */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition-duration: .01ms !important; }
  [data-testid="stApp"][data-test-script-state="running"]::before { display: none; }
}

/* ---- Điện thoại ---- */
@media (max-width: 640px) {
  .block-container { padding: 3.4rem .8rem 2rem !important; }
  h1, h2 { font-size: 1.28rem !important; line-height: 1.3 !important; }
  [data-testid="stMain"] [data-testid="stColumn"] { min-width: 100% !important; flex: 1 1 100% !important; }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-card_kpi"]) > [data-testid="stColumn"] {
      min-width: calc(50% - .5rem) !important; flex: 1 1 calc(50% - .5rem) !important; }
  [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] { min-height: 42px; }
  .st-key-side_nav [data-testid="stPageLink-NavLink"] { padding: .48rem .75rem; min-height: 42px; }
  [data-testid="stMetricValue"] { font-size: 1.25rem !important; }
  .pg-title { font-size: 1.22rem; } .pg-ic { width: 2.25rem; height: 2.25rem; }
  .home-kpi-value { font-size: 1.35rem; } .home-kpi { min-height: 4.4rem; }
  [class*="st-key-card"] { border-radius: 12px !important; padding: .85rem .95rem !important; }
}

/* ===== BỘ GIAO DIỆN MÀU MẮT (src/themes.py) =====
   Nền trang & thanh bên lấy từ token (đặt ở lớp con của stApp, để JS dò sáng/tối vẫn đo đúng nền gốc của Streamlit). */
[data-testid="stAppViewContainer"] {
  background-color: var(--fs-bg);
  background-image:
    radial-gradient(900px 480px at 100% -8%, color-mix(in srgb, var(--fs-primary) 9%, transparent), transparent 70%),
    radial-gradient(760px 420px at -6% 105%, color-mix(in srgb, var(--fs-accent) 8%, transparent), transparent 70%);
  background-attachment: fixed;
}
[data-testid="stSidebar"] { background-color: var(--fs-sidebar); }
/* Ô nhập/ô chọn theo bề mặt của theme */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
  background-color: var(--fs-subtle) !important; border-color: var(--fs-line-strong) !important;
}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] div { color: var(--fs-text); }
/* Màu nhấn cho widget gốc của Streamlit (vốn lấy primaryColor cố định trong config.toml) */
[data-baseweb="tab-highlight"] { background-color: var(--fs-primary) !important; }
[data-baseweb="tab"][aria-selected="true"] p { color: var(--fs-primary) !important; }
[data-testid="stSlider"] [role="slider"] { background-color: var(--fs-primary) !important; box-shadow: 0 0 0 3px var(--fs-tint) !important; }
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] { color: var(--fs-primary) !important; }
[data-testid="stCheckbox"] input:checked + div, [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span[class] { accent-color: var(--fs-primary); }
[data-testid="stCheckbox"] label[data-baseweb="checkbox"] input:checked ~ div:first-of-type,
[data-testid="stToggle"] label[data-baseweb="checkbox"] input:checked + div { background-color: var(--fs-primary) !important; border-color: var(--fs-primary) !important; }
[data-testid="stRadio"] input:checked + div { background-color: var(--fs-primary) !important; border-color: var(--fs-primary) !important; }
[data-testid="stProgress"] [role="progressbar"] > div > div { background-color: var(--fs-primary) !important; }
a, [data-testid="stMarkdownContainer"] a { color: var(--fs-primary); }

/* Họa tiết: dải trang trí bên phải đầu trang và đầu thanh bên, mờ dần về phía chữ.
   Cường độ: --fs-pattern-opacity (Tắt / Nhẹ / Rõ). Không đặt sau bảng số liệu hay biểu đồ. */
.pg-head, .side-brand { position: relative; isolation: isolate; }
.pg-head::before, .side-brand::before {
  content: ""; position: absolute; z-index: -1; inset: -.4rem -.2rem .35rem 35%; border-radius: 14px; pointer-events: none;
  background: var(--fs-pattern, none); opacity: var(--fs-pattern-opacity, 0);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 55%); mask-image: linear-gradient(90deg, transparent, #000 55%);
}
.side-brand::before { inset: -.5rem -.4rem .3rem 30%; }
.pg-head::after {
  content: ""; position: absolute; right: 1.1rem; top: 50%; width: 2.6rem; height: 2.6rem; margin-top: -1.6rem; border-radius: 50%;
  background: var(--fs-iris, none); opacity: var(--fs-iris-opacity, 0); pointer-events: none;
  box-shadow: 0 0 0 3px var(--fs-card), 0 6px 16px rgba(0,0,0,.35);
}
@media (max-width: 640px) { .pg-head::after { display: none; } .pg-head::before { left: 50%; } }

/* Thẻ xem trước trong bộ chọn giao diện */
.eye-prev { border: 1px solid var(--fs-line); border-radius: 12px; overflow: hidden; background: var(--fs-card); }
.eye-prev-band { height: 74px; display: grid; place-items: center; }
.eye-prev-iris { width: 52px; height: 52px; border-radius: 50%; box-shadow: 0 0 0 3px var(--fs-card), 0 6px 16px rgba(0,0,0,.35); }
.eye-prev-body { padding: .55rem .7rem .65rem; }
.eye-prev-name { font-weight: 700; font-size: .9rem; color: var(--fs-text); }
.eye-prev-mood { font-size: .74rem; color: var(--fs-muted); margin-top: .1rem; }
.eye-prev-sw { display: flex; gap: 4px; margin-top: .5rem; }
.eye-prev-sw span { flex: 1; height: 14px; border-radius: 4px; border: 1px solid var(--fs-line); }
</style>
"""


# Bảng màu phân lớp FinSight (hỗ trợ đồng thời Light Mode và Dark Mode sắc nét):
# Token màu nằm trong src/themes.py: theme gốc FinSight (Navy + Emerald) + 16 theme màu mắt, mỗi theme có bản Sáng và Tối.
_TOKENS = {m: themes.tokens(themes.DEFAULT, m) for m in ("light", "dark")}   # giữ tên cũ cho mã khác còn dùng

# Bảng màu biểu đồ hài hòa (dùng chung cho Plotly và Lightweight Charts nhiều chuỗi); theme màu mắt đẩy màu chính lên đầu.
CHART_PALETTE = list(themes.BASE_PALETTE)

THEME_KEY = "fs_eye_theme"          # session_state: id theme đang dùng
PATTERN_KEY = "fs_eye_pattern"      # session_state: cường độ họa tiết (Tắt / Nhẹ / Rõ)


def is_dark() -> bool:
    return getattr(st.context.theme, "type", None) == "dark"


def current_theme() -> str:
    return themes.valid(st.session_state.get(THEME_KEY, themes.DEFAULT))


def tokens(mode: str | None = None) -> dict:
    """Token của theme đang chọn, theo chế độ sáng/tối hiện tại (hoặc chế độ chỉ định)."""
    return themes.tokens(current_theme(), mode or ("dark" if is_dark() else "light"))


def chart_palette() -> list[str]:
    return themes.chart_palette(current_theme(), "dark" if is_dark() else "light")


def _token_block(name: str, theme_id: str | None = None) -> str:
    theme_id = theme_id or current_theme()
    t = themes.tokens(theme_id, name)
    css = ";".join(f"--fs-{k.replace('_', '-')}:{v}" for k, v in t.items()) + f";--fs-shadow:{t['btn_shadow']}"
    level = themes.PATTERN_LEVELS.get(st.session_state.get(PATTERN_KEY, themes.DEFAULT_PATTERN), .5)
    if st.session_state.get("temple_night"):        # nền Temple Night đã đủ trang trí -> tắt họa tiết
        level = 0
    if theme_id != themes.DEFAULT:
        css += (f";--fs-pattern:{themes.pattern_css(theme_id, name)};--fs-pattern-opacity:{level}"
                f";--fs-iris:{themes.iris_css(theme_id, name)};--fs-iris-opacity:{1 if level else 0}")
    else:
        css += ";--fs-pattern:none;--fs-pattern-opacity:0;--fs-iris:none;--fs-iris-opacity:0"
    return css


def _tokens_css(theme_id: str | None = None) -> str:
    """Token mặc định theo theme máy chủ đoán được, nhưng thuộc tính data-fs-theme (do JS đặt theo màu nền thật của app) ghi đè ngay,
    nên đổi sáng/tối trong menu Settings đổi màu tức thì, không cần chạy lại app."""
    guess = "dark" if is_dark() else "light"
    return (f"<style>:root{{{_token_block(guess, theme_id)}}}"
            f":root[data-fs-theme=\"light\"]{{{_token_block('light', theme_id)};color-scheme:light}}"
            f":root[data-fs-theme=\"dark\"]{{{_token_block('dark', theme_id)};color-scheme:dark}}</style>")


def apply_theme(username: str) -> None:
    """Gọi sau khi đăng nhập: nạp theme đã lưu của người dùng (lần đầu trong phiên) và chèn token đè lên token mặc định."""
    if THEME_KEY not in st.session_state:
        st.session_state[THEME_KEY] = themes.valid(auth.get_pref(username, "eye_theme", themes.DEFAULT))
    if PATTERN_KEY not in st.session_state:
        lv = auth.get_pref(username, "eye_pattern", themes.DEFAULT_PATTERN)
        st.session_state[PATTERN_KEY] = lv if lv in themes.PATTERN_LEVELS else themes.DEFAULT_PATTERN
    if current_theme() != themes.DEFAULT:
        st.markdown(_tokens_css(), unsafe_allow_html=True)


def _theme_preview(theme_id: str) -> str:
    mode = "dark" if is_dark() else "light"
    t = themes.tokens(theme_id, mode)
    i = themes.info(theme_id)
    band = themes.pattern_css(theme_id, mode)
    band = band if band != "none" else f"linear-gradient(135deg, {t['primary']}, {t['accent']})"
    sw = "".join(f'<span style="background:{t[k]}" title="{k}"></span>' for k in ("bg", "card", "text", "primary", "accent"))
    sub = f"{i['en']}{' · ' + i['pct'] if i['pct'] else ''} — {i['mood']}"
    return (f'<div class="eye-prev"><div class="eye-prev-band" style="background:{band}">'
            f'<div class="eye-prev-iris" style="background:{themes.iris_css(theme_id, mode)}"></div></div>'
            f'<div class="eye-prev-body"><div class="eye-prev-name">{_html.escape(i["name"])}</div>'
            f'<div class="eye-prev-mood">{_html.escape(sub)}</div><div class="eye-prev-sw">{sw}</div></div></div>')


def render_theme_picker(username: str) -> None:
    """Nút 'Giao diện' ở thanh bên: chọn 1 trong 17 theme + cường độ họa tiết; lưu theo tài khoản."""
    def _save_theme():
        auth.set_pref(username, "eye_theme", st.session_state[THEME_KEY])

    def _save_pattern():
        auth.set_pref(username, "eye_pattern", st.session_state[PATTERN_KEY])

    with st.popover("Giao diện", icon=":material/palette:", width="stretch"):
        st.selectbox("Bộ màu", themes.theme_ids(), format_func=themes.label, key=THEME_KEY, on_change=_save_theme)
        st.html(_theme_preview(current_theme()))
        if current_theme() != themes.DEFAULT:
            st.segmented_control("Họa tiết", list(themes.PATTERN_LEVELS), key=PATTERN_KEY, on_change=_save_pattern)
        st.caption("Sáng/Tối đổi ở menu ⋮ → Settings → Theme. Mỗi bộ màu có cả hai bản.")


_THEME_JS = """
(function () {
  var R = document.documentElement;
  R.dataset.fsServer = "__SERVER__";
  if (window.__fsThemeWatch) { return; }
  window.__fsThemeWatch = true;
  var tries = 0, lastT = null, nextAt = 0;
  function actual() {
    var a = document.querySelector('[data-testid="stApp"]'); if (!a) { return null; }
    var m = getComputedStyle(a).backgroundColor.match(/[\\d.]+/g); if (!m) { return null; }
    return (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) < 128 ? "dark" : "light";
  }
  function rerun() {
    // Ưu tiên ô nhập ẩn (ổn định hơn): đổi giá trị rồi xác nhận để Streamlit chạy lại; dự phòng là phím tắt R.
    var box = document.querySelector('.st-key-fs_ping input');
    if (box && tries < 3) {
      var setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
      setter.call(box, String(Date.now()));
      box.dispatchEvent(new Event('input', {bubbles: true}));
      box.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
      box.dispatchEvent(new FocusEvent('focusout', {bubbles: true}));
      return;
    }
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'r', code: 'KeyR', keyCode: 82, which: 82, bubbles: true}));
  }
  function sync() {
    var t = actual(); if (!t) { return; }
    if (R.dataset.fsTheme !== t) { R.dataset.fsTheme = t; }
    if (t === R.dataset.fsServer) { tries = 0; lastT = null; return; }
    // Biểu đồ vẽ phía máy chủ cần chạy lại (phím tắt R của Streamlit; không reload trang nên giữ đăng nhập).
    // Máy chủ đôi khi còn báo theme cũ ngay sau khi đổi, nên thử lại tối đa 3 lần, cách nhau 2,5 giây.
    if (lastT !== t) { lastT = t; tries = 0; nextAt = Date.now() + 500; }
    if (tries < 3 && Date.now() >= nextAt) { tries++; nextAt = Date.now() + 2500; rerun(); }
  }
  setInterval(sync, 300); sync();
})();
"""


def apply_css():
    st.markdown(_tokens_css() + CSS, unsafe_allow_html=True)
    st.html(_icon_css())
    try:    # st.html chạy được JS chỉ từ bản Streamlit mới; bản cũ thì bỏ qua (tokens vẫn theo theme máy chủ như trước)
        st.html("<script>" + _THEME_JS.replace("__SERVER__", "dark" if is_dark() else "light") + "</script>", unsafe_allow_javascript=True)
    except TypeError:
        pass
    with st.container(key="fs_ping"):       # ô ẩn để JS yêu cầu chạy lại khi người dùng đổi theme (xem _THEME_JS)
        st.text_input("fs_ping", key="_fs_ping", label_visibility="collapsed")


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
    "hub": '<circle cx="12" cy="12" r="3"/><circle cx="19" cy="5" r="2"/><circle cx="5" cy="5" r="2"/><circle cx="19" cy="19" r="2"/><circle cx="5" cy="19" r="2"/><path d="M14.2 9.8 17.5 6.5M9.8 9.8 6.5 6.5M14.2 14.2l3.3 3.3M9.8 14.2l-3.3 3.3"/>',
    "compare": '<path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M21 3l-7 7"/><path d="M3 3l7 7"/><path d="M16 21h5v-5"/><path d="M21 21l-7-7"/><path d="M3 16v5h5"/><path d="M3 21l7-7"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "game": '<line x1="6" x2="10" y1="11" y2="11"/><line x1="8" x2="8" y1="9" y2="13"/><line x1="15" x2="15.01" y1="12" y2="12"/><line x1="18" x2="18.01" y1="10" y2="10"/><path d="M17.32 5H6.68a4 4 0 0 0-3.978 3.59C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.605-7.258A4 4 0 0 0 17.32 5z"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "chat": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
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
[data-testid="stApp"] {
  background-image: radial-gradient(70% 55% at 50% 42%, var(--fs-accent-tint), transparent 75%),
                    radial-gradient(50% 40% at 0% 0%, var(--fs-tint), transparent 70%);
  background-attachment: fixed;
}
.auth-title span { color: var(--fs-accent); }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: none !important; }
</style>
"""


@__import__("functools").lru_cache(maxsize=1)
def _logo_html() -> str:
    """Logo trong suốt nhúng thẳng vào HTML (base64). Ưu tiên logo-clean.png đã tách nền trắng."""
    import base64
    from pathlib import Path
    here = Path(__file__).resolve().parent.parent
    for d in (here / "assets", here.parent / "assets"):
        f = next((d / n for n in ("logo-clean.png", "logo-mark.png", "logo-160.png") if (d / n).is_file()), None)
        if f is not None:
            return f'<img src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}" alt="FinSight">'
    return '<div class="fs-ic" style="display:grid;place-items:center;width:100%;height:100%;color:var(--fs-primary)">' + icon_svg("trend") + '</div>'


def render_sidebar_brand(subtitle: str = "Cổ phiếu & Vĩ mô Việt Nam") -> None:
    """Cụm nhận diện thương hiệu FinSight ở đầu thanh bên (thích ứng tự động Sáng/Tối)."""
    st.html(
        f'<div class="side-brand">'
        f'<div class="side-brand-logo">{_logo_html()}</div>'
        f'<div><div class="side-brand-title">Fin<span>Sight</span></div>'
        f'<div class="side-brand-sub">{_html.escape(subtitle)}</div></div>'
        f'</div>'
    )


def _auth_features() -> str:
    feats = (("trend", "Xếp hạng RS 1–99", "Tìm cổ phiếu và ngành dẫn dắt thị trường theo từng khung thời gian."),
             ("flow", "Dòng tiền & khối lượng", "Lọc mã tích luỹ, bung nở và theo dõi thanh khoản toàn thị trường."),
             ("chat", "Trợ lý AI tại chỗ", "Hỏi đáp trực tiếp trên dữ liệu RS, BCTC, vĩ mô đang xem."))
    items = "".join(f'<div class="auth-feat"><div class="fi fs-ic">{icon_svg(i)}</div><div><b>{t}</b><span>{d}</span></div></div>' for i, t, d in feats)
    return f'<div class="auth-feats">{items}</div>'


def render_auth_portal():
    """Cổng đăng nhập: thẻ rộng chia hai cột (thương hiệu | biểu mẫu), căn giữa theo cả hai chiều, không sidebar."""
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    with st.container(border=True, key="card_auth"):
        left, right = st.columns([1, 1.05], gap="xxsmall")
        with left.container(key="auth_left"):
            st.html(f'<div class="auth-brand"><div class="auth-logo">{_logo_html()}</div>'
                    '<div class="auth-title">Fin<span>Sight</span></div>'
                    '<div class="auth-sub">Phân tích sức mạnh giá (RS), dòng tiền &amp; vĩ mô thị trường Việt Nam</div>'
                    f'{_auth_features()}</div>')
        with right.container(key="auth_right"):
            tab_login, tab_reg = st.tabs(["Đăng nhập", "Đăng ký"])

            with tab_login:
                st.html('<div class="auth-form-title">Chào mừng trở lại</div><div class="auth-form-sub">Đăng nhập để xem bảng điều khiển của bạn.</div>')
                with st.form("form_login", border=False):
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
                st.html('<div class="auth-form-title">Tạo tài khoản</div><div class="auth-form-sub">Miễn phí, dùng được ngay sau khi đăng ký.</div>')
                with st.form("form_register", border=False):
                    fullname = st.text_input("Họ và tên", icon=":material/badge:")
                    email = st.text_input("Email", icon=":material/mail:")
                    new_user = st.text_input("Tên đăng nhập", icon=":material/person:", help="3–20 ký tự: chữ không dấu, số, gạch dưới")
                    pw1 = st.text_input("Mật khẩu", type="password", icon=":material/lock:", help=f"Tối thiểu {auth.MIN_PASSWORD_LEN} ký tự, gồm cả chữ và số")
                    pw2 = st.text_input("Nhập lại mật khẩu", type="password", icon=":material/lock_reset:")
                    reg_btn = st.form_submit_button("Tạo tài khoản", width="stretch", type="primary")
                if reg_btn:
                    ok, msg = auth.register_user(new_user, fullname, email, pw1, pw2)
                    (st.success if ok else st.error)(msg)

            st.markdown('<div class="auth-foot">Công cụ sàng lọc dữ liệu, không phải khuyến nghị đầu tư.</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Trang quản trị
# ----------------------------------------------------------------------------

def render_admin_page():
    page_header("shield", "Quản trị hệ thống", "Quản lý tài khoản, quyền truy cập và danh mục plugin chỉ báo")
    status = auth.storage_status()
    st.html(status_chip(status["label"], "ok" if status["ok"] else "warn") + (f' <span class="pg-sub" style="margin-left:.4rem">{_html.escape(status["detail"])}</span>' if status["detail"] else ""))

    users = auth.list_users()
    with st.container(border=True, key="card_admin_users"):
        section(f"Danh sách tài khoản ({len(users)})")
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
    with st.container(border=True, key="card_admin_actions"):
        section("Thao tác trên thành viên")
        target = st.selectbox("Chọn thành viên", members)
        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.caption("Trạng thái truy cập")
            b1, b2 = st.columns(2)
            if b1.button("Khoá", icon=":material/lock:", width="stretch"):
                ok, msg = auth.set_user_status(target, "blocked")
                (st.success if ok else st.error)(msg)
            if b2.button("Mở khoá", icon=":material/lock_open:", width="stretch"):
                ok, msg = auth.set_user_status(target, "active")
                (st.success if ok else st.error)(msg)
        with c2:
            new_pw = st.text_input("Mật khẩu mới", type="password", key="admin_new_pw", placeholder="Nhập mật khẩu mới...")
            if st.button("Đặt lại mật khẩu", icon=":material/key:", width="stretch"):
                ok, msg = auth.reset_password(target, new_pw)
                (st.success if ok else st.error)(msg)
        with c3:
            confirm = st.checkbox(f"Xác nhận xoá '{target}'")
            if st.button("Xoá tài khoản", icon=":material/delete:", width="stretch", disabled=not confirm):
                ok, msg = auth.delete_user(target)
                (st.success if ok else st.error)(msg)
                if ok:
                    st.rerun()


# ----------------------------------------------------------------------------
# Thẻ số tổng quan & Tiện ích Plotly chuẩn
# ----------------------------------------------------------------------------

def spark_html(values, tone: str = "nu") -> str:
    """Sparkline vẽ bằng CSS clip-path (st.html lọc <svg>): vùng tô + đường mảnh. values: dãy số; tone: up|dn|ac|nu."""
    vals = [float(v) for v in (values or []) if v is not None and v == v]
    if len(vals) < 3:
        return ""
    if len(vals) > 60:                      # lấy mẫu để chuỗi clip-path gọn
        step = len(vals) / 60
        vals = [vals[int(i * step)] for i in range(60)] + [vals[-1]]
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1.0
    n = len(vals) - 1
    pts = [(i / n * 100, 8 + (1 - (v - lo) / rng) * 80) for i, v in enumerate(vals)]
    area = ",".join(f"{x:.1f}% {y:.1f}%" for x, y in pts) + ",100% 100%,0% 100%"
    line = ",".join(f"{x:.1f}% {y:.1f}%" for x, y in pts) + "," + ",".join(f"{x:.1f}% {y + 3.2:.1f}%" for x, y in reversed(pts))
    return (f'<div class="fx-spark {tone}" style="clip-path:polygon({area})"></div>'
            f'<div class="fx-spark-line {tone}" style="clip-path:polygon({line})"></div>')


def kpi_row(items, tag: str = ""):
    """items: list[(nhãn, giá trị, ghi chú|None[, tone[, sparkline]])] -> 1 hàng thẻ KPI đồng bộ trên toàn ứng dụng.
    tone: 'up' | 'dn' | 'ac' | '' (để trống thì tự nhận diện +/- ở đầu ghi chú). sparkline: dãy số (tuỳ chọn)."""
    cols = st.columns(len(items))
    for i, (col, item) in enumerate(zip(cols, items)):
        label, value, note = item[0], item[1], item[2]
        explicit_tone = item[3] if len(item) > 3 else None
        spark = item[4] if len(item) > 4 else None
        with col.container(border=True, key=f"card_kpi_{tag}{i}_{re.sub(r'[^A-Za-z0-9]', '', str(label))[:8]}"):
            v = str(value)
            if explicit_tone is not None:
                tone = f" {explicit_tone}" if explicit_tone else ""
            elif note and re.match(r"^[+\-−]\s?\d", str(note)):
                tone = " up" if str(note)[0] == "+" else " dn"
            else:
                tone = ""
            chip = f'<div class="home-chip{tone}">{_html.escape(str(note))}</div>' if note else ""
            sp = spark_html(spark, tone.strip() or "nu") if spark is not None else ""
            st.html(f'<div class="home-kpi">{sp}<div class="home-kpi-label">{_html.escape(str(label))}</div>'
                    f'<div class="home-kpi-value{" sm" if len(v) > 14 else ""}">{_html.escape(v)}</div>{chip}</div>')


def empty_state(icon: str, title: str, text: str = "") -> None:
    """Màn hình trống thống nhất: icon + tiêu đề + gợi ý hành động."""
    st.html(f'<div class="fx-empty"><div class="fx-empty-ic fs-ic">{icon_svg(icon)}</div><b>{_html.escape(title)}</b>'
            f'{f"<p>{_html.escape(text)}</p>" if text else ""}</div>')


def skeleton(rows: int = 4, height: str = "1.1rem") -> None:
    """Khung xương khi tải (dùng trong st.empty() rồi .empty() khi có dữ liệu)."""
    st.html('<div class="fx-skel-row">' + "".join(
        f'<div class="fx-skel" style="height:{height};width:{100 - (i * 11) % 38}%"></div>' for i in range(rows)) + '</div>')


def notify(msg: str, kind: str = "ok") -> None:
    """Toast thống nhất cho thao tác lưu/xoá/thêm: kind = ok | warn | err | info."""
    icon = {"ok": ":material/check_circle:", "warn": ":material/warning:", "err": ":material/error:", "info": ":material/info:"}.get(kind, ":material/info:")
    st.toast(msg, icon=icon)


def status_chip(text: str, kind: str = "ok") -> str:
    """HTML chip trạng thái (ok | warn | bad) — dùng thay cho emoji 📁 ⚡ ⚠️."""
    return f'<span class="fx-status {kind}"><span class="side-dot"></span>{_html.escape(text)}</span>'


def heat_tiles(rows, value_key: str, label_key: str, sub_key: str | None = None, vmin: float = 1, vmax: float = 99) -> str:
    """Heatmap ô vuông (HTML). rows: list[dict]. Ô càng đậm (emerald) khi giá trị càng cao; dưới trung bình ngả đỏ."""
    out = []
    mid = (vmin + vmax) / 2
    for r in rows:
        v = float(r[value_key])
        t = max(0.0, min(1.0, (v - vmin) / ((vmax - vmin) or 1)))
        if v >= mid:
            col, op = "var(--fs-up)", .10 + .42 * ((v - mid) / ((vmax - mid) or 1))
        else:
            col, op = "var(--fs-dn)", .08 + .34 * ((mid - v) / ((mid - vmin) or 1))
        sub = f'<small>{_html.escape(str(r[sub_key]))}</small>' if sub_key and r.get(sub_key) is not None else ""
        out.append(f'<div class="fx-tile" style="--hc:{col};--ho:{op:.2f}"><b>{_html.escape(str(r[label_key]))}</b>'
                   f'<span>{v:.0f}{sub}</span></div>')
    return '<div class="fx-heat">' + "".join(out) + '</div>'


def dist_bar(parts) -> str:
    """Thanh phân bố nhiều đoạn. parts: list[(nhãn, số lượng, màu CSS)]."""
    total = sum(p[1] for p in parts) or 1
    bar = "".join(f'<i style="flex:{p[1] / total:.4f} 0 0;background:{p[2]}"></i>' for p in parts if p[1] > 0)
    leg = "".join(f'<span><span class="fx-dot" style="background:{p[2]}"></span>{_html.escape(p[0])} <b>{p[1]:,}</b> ({p[1] / total:.0%})</span>' for p in parts)
    return f'<div class="fx-dist">{bar}</div><div class="fx-dist-legend">{leg}</div>'


def chart_colors() -> dict:
    """Màu biểu đồ lấy từ cùng bảng token với giao diện (dùng chung cho Plotly và các biểu đồ khác)."""
    t = tokens()
    dark = is_dark()
    return dict(
        fg=t["chart_fg"], text=t["text"], up=t["up"], dn=t["dn"],
        up_fill="rgba(34,197,94,.42)" if dark else "rgba(21,128,61,.38)",
        dn_fill="rgba(239,68,68,.42)" if dark else "rgba(220,38,38,.36)",
        accent=t["accent"], primary=t["primary"], card=t["card"],
        grid=t["grid"], axis=t["axis"], tip_bg=t["tip_bg"], tip_line=t["tip_line"],
        ma5="#F59E0B", ma20="#60A5FA" if dark else "#2F6FD0",
    )


def hex_to_rgba(color: str, alpha: float) -> str:
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def area_fill(color: str, strong: float = .22) -> str:
    """Màu fill nhạt dưới đường giá (dùng với fill='tozeroy'/'tonexty'; Plotly không hỗ trợ gradient dọc cho scatter)."""
    return hex_to_rgba(color, strong)


def plotly_layout(fig: go.Figure, height: int = 340, weekend_gaps: bool = False, **kwargs) -> go.Figure:
    """Giao diện Plotly đồng bộ token FinSight: nền trong suốt, lưới mảnh, trục/tooltip/chú giải theo theme sáng-tối."""
    c = chart_colors()
    font = "Be Vietnam Pro, system-ui, sans-serif"
    defaults = dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=font, size=12, color=c["fg"]),
        colorway=chart_palette(),
        margin=dict(l=10, r=10, t=24, b=10),
        hovermode="x unified",
        hoverlabel=dict(bgcolor=c["tip_bg"], font_size=12, font_family=font, font_color=c["text"], bordercolor=c["tip_line"]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, bgcolor="rgba(0,0,0,0)",
                    font=dict(size=11.5, color=c["fg"]), itemsizing="constant"),
        transition=dict(duration=250, easing="cubic-in-out"),
    )
    defaults.update(kwargs)
    fig.update_layout(**defaults)
    ax = dict(gridcolor=c["grid"], zerolinecolor=c["axis"], linecolor=c["axis"], tickfont=dict(size=11, color=c["fg"]),
              showspikes=True, spikecolor=c["axis"], spikethickness=1, spikedash="dot", spikemode="across")
    fig.update_xaxes(**ax, **({"rangebreaks": [dict(bounds=["sat", "mon"])]} if weekend_gaps else {}))
    fig.update_yaxes(**{**ax, "showspikes": False})
    return fig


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
    """% TB5 so với TB40: càng âm càng đỏ (thang liên tục)."""
    if pd.isna(v) or v >= 0:
        return ""
    a = 0.08 + 0.42 * min(abs(v) / 70.0, 1.0)
    return f"background-color: rgba(239,68,68,{a:.2f}); font-weight: 600"


def _bg_tiers(v):
    if v == "4/4":
        return "background-color: rgba(34,197,94,.30); font-weight: 700"
    if v == "3/4":
        return "background-color: rgba(234,179,8,.34); font-weight: 700"
    return ""


def _fg_sign(v):
    """Chữ xanh/đỏ + nền nhạt tỉ lệ độ lớn (thang liên tục, đạt tương phản ở cả sáng/tối)."""
    if pd.isna(v):
        return ""
    if v == 0:
        return ""
    a = 0.05 + 0.17 * min(abs(v) / 25.0, 1.0)
    if v > 0:
        return f"color: #22a55a; font-weight: 600; background-color: rgba(34,197,94,{a:.2f})"
    return f"color: #e5484d; font-weight: 600; background-color: rgba(239,68,68,{a:.2f})"


def _bg_scale(series: pd.Series):
    """Thang nền liên tục (xanh lục theo phân vị) cho một cột số: giá trị càng cao nền càng đậm."""
    lo, hi = series.min(), series.max()
    rng = (hi - lo) or 1.0

    def f(v):
        if pd.isna(v):
            return ""
        a = 0.04 + 0.30 * ((v - lo) / rng)
        return f"background-color: rgba(16,185,129,{a:.2f})"
    return f


def style_volume(df: pd.DataFrame):
    """Bảng lọc KLGD: nền đỏ nhạt theo % giảm, GTGD có thang xanh liên tục, nhãn mốc xanh/vàng, dòng xen kẽ."""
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
    if "GTGD TB20 (tỷ)" in d and d["GTGD TB20 (tỷ)"].notna().any():
        st_ = _cellmap(st_, _bg_scale(d["GTGD TB20 (tỷ)"]), ["GTGD TB20 (tỷ)"])
    return st_


def _fmt_pct(v) -> str:
    """%Δ có mũi tên: ▲ tăng, ▼ giảm."""
    if pd.isna(v):
        return "–"
    return f"▲ {v:.1f}%" if v > 0 else (f"▼ {abs(v):.1f}%" if v < 0 else f"{v:.1f}%")


def style_rs(df: pd.DataFrame):
    """Bảng RS: %Δ từng khối có ▲▼ + nền nhạt theo độ lớn, điểm thô có thang liên tục, dòng xen kẽ. Cột RS dùng ProgressColumn."""
    pct_cols = [c for c in df.columns if c.startswith("Khối")]
    fmt = {c: _fmt_pct for c in pct_cols}
    fmt["Điểm thô"] = "{:.1f}"
    st_ = df.style.apply(_zebra, axis=None).format(fmt, na_rep="–")
    st_ = _cellmap(st_, _fg_sign, pct_cols)
    if "Điểm thô" in df and df["Điểm thô"].notna().any():
        st_ = _cellmap(st_, _bg_scale(df["Điểm thô"]), ["Điểm thô"])
    return st_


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

    _cc = chart_colors()
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.74, 0.26], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=xs, open=ohlcv["open"], high=ohlcv["high"], low=ohlcv["low"], close=ohlcv["close"],
        increasing_line_color=_cc["up"], decreasing_line_color=_cc["dn"],
        increasing_fillcolor=_cc["up"], decreasing_fillcolor=_cc["dn"], name="Giá"), row=1, col=1)
    if has_vol:
        colors = [_cc["up_fill"] if c >= o else _cc["dn_fill"] for o, c in zip(ohlcv["open"], ohlcv["close"])]
        fig.add_trace(go.Bar(x=xs, y=ohlcv["volume"], marker_color=colors, name="KLGD"), row=2, col=1)
        fig.add_trace(go.Scatter(x=xs, y=ohlcv["ma5"], mode="lines", name="TB5",
                                 line=dict(color=_cc["ma5"], width=1.4)), row=2, col=1)
        fig.add_trace(go.Scatter(x=xs, y=ohlcv["ma20"], mode="lines", name="TB20",
                                 line=dict(color=_cc["ma20"], width=1.4)), row=2, col=1)
    fig.update_layout(title=dict(text=title, font=dict(size=14, color=_cc["text"])), showlegend=has_vol,
                      xaxis_rangeslider_visible=False)
    plotly_layout(fig, height=460, margin=dict(l=10, r=10, t=44, b=10), hovermode="x")
    grid = _cc["grid"]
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
const BG = "__BG__";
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
  const o = { priceLineVisible: false, lastValueVisible: !!s.label, priceScaleId: s.scale || "right" };
  let T;
  if (s.type === "candle") { T = L.CandlestickSeries; Object.assign(o, { upColor: UP, downColor: DN, borderUpColor: UP,
    borderDownColor: DN, wickUpColor: UP, wickDownColor: DN }); }
  else if (s.type === "hist") { T = L.HistogramSeries; Object.assign(o, { color: s.color || "#888",
    priceFormat: s.fmt === "vol" ? { type: "volume" } : { type: "price" } }); }
  else if (s.type === "area") { T = L.AreaSeries; Object.assign(o, { lineColor: s.color, topColor: s.fill, bottomColor: s.fill,
    lineWidth: s.width || 1, crosshairMarkerVisible: false, priceFormat: s.fmt === "vol" ? { type: "volume" } : { type: "price" } }); }
  else { T = L.LineSeries; Object.assign(o, { color: s.color, lineWidth: s.width || 1.5, crosshairMarkerVisible: false });
    if (s.style === "dashed") o.lineStyle = 2; else if (s.style === "dotted") o.lineStyle = 1;
    else if (s.style === "dots") { o.lineVisible = false; o.pointMarkersVisible = true; o.pointMarkersRadius = 2; } }
  const ser = chart.addSeries(T, o, pi); ser.setData(s.data);
  if (s.type === "area") { try { ser.priceScale().applyOptions({ scaleMargins: { top: 0.12, bottom: 0 } }); } catch (e) {} }   // vùng tô kết thúc đúng ở mức 0, không kéo xuống dải trống bên dưới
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
            fmt: str = "vol", dec: int = 3, label: bool = False, gaps: bool = False) -> dict:
    """gaps=True: chỗ NaN thành điểm trống (không vẽ cột, không hiện số 0 trên chú thích) — dùng cho cột nhiều màu."""
    d = (_tv_clean(s.dropna(how="all")) if s.notna().any() else s.iloc[0:0]) if gaps else _tv_clean(s.fillna(0))
    flag = up.reindex(d.index) if up is not None else None
    data = []
    for i, (a, v) in enumerate(zip(d.index.strftime("%Y-%m-%d"), d)):
        if gaps and pd.isna(v):
            data.append({"time": a})
            continue
        p = {"time": a, "value": float(v)}
        if flag is not None:
            p["color"] = "rgba(22,163,74,.45)" if bool(flag.iloc[i]) else "rgba(220,38,38,.45)"
        data.append(p)
    out = {"type": "hist", "data": data, "color": color, "title": title, "fmt": fmt, "dec": dec}
    if label:
        out["label"] = True
    return out


def tv_area(s: pd.Series, color: str, title: str = "", width: float = 1.0, alpha: float = 0.16, fmt: str = "vol",
            label: bool = False, sid: str | None = None) -> dict:
    """Đường kèm vùng tô từ đường xuống đáy khung (AreaSeries của lightweight-charts). Vẽ theo thứ tự tạo series: tạo trước thì nằm dưới."""
    d = _tv_clean(s.dropna()) if s.notna().any() else s.iloc[0:0]
    data = [{"time": a, "value": round(float(v), 4)} for a, v in zip(d.index.strftime("%Y-%m-%d"), d)]
    out = {"type": "area", "data": data, "color": color, "fill": hex_to_rgba(color, alpha), "title": title,
           "width": width, "fmt": fmt}
    if label:
        out["label"] = True
    if sid:
        out["sid"] = sid
    return out


def tv_chart(title: str, panes: list, height: int = 560, extras: dict | None = None) -> None:
    """panes = [{"weight": 3, "series": [tv_candles(...), tv_line(...), ...]}, ...]"""
    import json
    panes = [p for p in panes if any(s["data"] for s in p["series"])]
    if not panes:
        st.info("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    left = any(s.get("scale") == "left" for p in panes for s in p["series"])
    dark = getattr(st.context.theme, "type", None) == "dark"
    tok = tokens("dark" if dark else "light")
    html = (_TV_HTML.replace("__LIB__", _lwc_script())
            .replace("__DATA__", json.dumps({"title": title, "panes": panes, "left": left, "dark": dark, **(extras or {})}, ensure_ascii=False))
            .replace("__BG__", tok["chart_bg"]).replace("__FG__", tok["chart_text"]).replace("__GRID__", tok["chart_line"]))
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
        elif ln.kind == "hist_c":
            # cột đơn sắc theo màu của đường; chỉ hiện nhãn giá trị trên chuỗi đang chứa nến cuối cùng
            res.append(tv_hist(s, title, color=hex_to_rgba(ln.color, .85), fmt="vol", gaps=True,
                               label=bool(ln.label and len(s) and pd.notna(s.iloc[-1]))))
        elif ln.kind == "area":
            res.append(tv_area(s, ln.color, title, ln.width, fmt="vol", label=ln.label, sid=f"{uid}_{i}"))
        else:
            res.append(tv_line(s, ln.color, title, ln.width, dec=3, gaps=True, levels=ln.levels, style=ln.style, sid=f"{uid}_{i}"))
            if ln.label:
                res[-1]["label"] = True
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
    extra_h, vol_inds = 0, []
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
                elif out.placement == "volume" and out.lines:
                    vol_inds += _indicator_series(out, d.index, uid)      # vẽ thẳng vào khung khối lượng (thay cột KL, TB5, TB20 mặc định)
                elif out.lines:
                    tall = any(l.kind in ("area", "hist_c") for l in out.lines)      # chỉ báo khối lượng nhiều lớp cần khung cao hơn
                    extra.append({"weight": 1.5 if tall else 1, "series": _indicator_series(out, d.index, uid)})
                    extra_h += 190 if tall else 130
        except Exception as e:  # noqa: BLE001 — chỉ báo hỏng không được làm mất biểu đồ giá
            st.caption(f":red[:material/warning: Không dựng được chỉ báo ({type(e).__name__})]")
            overlays, extra, fills, shapes, extra_h, vol_inds = [], [], [], {"segments": [], "boxes": [], "labels": []}, 0, []
    # Khung khối lượng: mặc định là cột KL + TB5 + TB20; nếu có chỉ báo đặt vào khung này thì nó thay thế (như Volume Ranges trên TradingView)
    vol_series = vol_inds or [tv_hist(vol, "KL", up=d["close"] >= d["open"]),
                              tv_line(vol.rolling(5).mean(), "#f59e0b", "TB5", 1, dec=0),
                              tv_line(vol.rolling(20).mean(), "#4C86E8", "TB20", 1, dec=0)]
    if vol_inds:
        extra_h += 70
    tv_chart(title, [
        {"weight": 3, "series": [tv_candles(d)] + overlays},
        {"weight": 1.5 if vol_inds else 1, "series": vol_series},
    ] + extra, height + extra_h, extras={"fills": fills, "shapes": shapes})
