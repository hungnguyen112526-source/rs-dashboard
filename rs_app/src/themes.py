"""Bộ giao diện FinSight: theme gốc (Navy + Emerald) và 16 theme lấy cảm hứng từ màu mắt.

Mỗi theme có ĐỦ hai bản Sáng và Tối, nên công tắc sáng/tối của Streamlit (⋮ → Settings → Theme) vẫn hoạt động,
và bảng st.dataframe (vẽ bằng canvas theo theme gốc của Streamlit) không bị lệch tông sáng/tối.

Quy tắc màu:
- up/dn (tăng/giảm) cố định ở mọi theme, không bao giờ lấy theo màu nhấn, để không đọc nhầm tín hiệu giá.
- Màu chữ, màu phụ, màu nhấn được tự chỉnh độ sáng cho đạt tương phản WCAG (xem tests/test_themes.py).
"""
from __future__ import annotations

from functools import lru_cache

DEFAULT = "finsight"
PATTERN_LEVELS = {"Tắt": 0.0, "Nhẹ": 0.5, "Rõ": 0.95}
DEFAULT_PATTERN = "Nhẹ"

# Màu tăng/giảm dùng chung mọi theme (giữ nguyên như FinSight gốc)
_UPDN = {"light": dict(up="#15803D", dn="#DC2626"), "dark": dict(up="#22C55E", dn="#EF4444")}

# Theme gốc: giữ nguyên từng mã màu đang dùng để giao diện mặc định không thay đổi.
_FINSIGHT = {
    "light": dict(
        bg="#F4F6F9", sidebar="#FFFFFF", card="#FFFFFF", subtle="#F8FAFC",
        primary="#14305A", accent="#0D9468", on_primary="#FFFFFF",
        tint="rgba(20,48,90,.065)", accent_tint="rgba(13,148,104,.10)",
        ring="rgba(20,48,90,.32)", btn_shadow="rgba(20,48,90,.28)",
        card_shadow="0 1px 2px rgba(15,23,42,.04), 0 8px 24px -12px rgba(15,30,54,.07)",
        line="rgba(15,30,54,.085)", line_strong="rgba(15,30,54,.15)",
        text="#0F1E36", muted="#5A6B85",
        chart_bg="#FFFFFF", chart_text="#334155", chart_fg="#5A6B85",
        grid="rgba(15,30,54,.075)", axis="rgba(15,30,54,.16)", chart_line="rgba(15,30,54,.085)",
        tip_bg="#FFFFFF", tip_line="rgba(15,30,54,.14)",
    ),
    "dark": dict(
        bg="#0B111E", sidebar="#0E1525", card="#121C2E", subtle="#172339",
        primary="#3B82F6", accent="#10B981", on_primary="#FFFFFF",
        tint="rgba(59,130,246,.13)", accent_tint="rgba(16,185,129,.14)",
        ring="rgba(59,130,246,.55)", btn_shadow="rgba(59,130,246,.35)",
        card_shadow="0 1px 2px rgba(0,0,0,.3), 0 12px 28px -14px rgba(0,0,0,.45)",
        line="rgba(148,163,184,.13)", line_strong="rgba(148,163,184,.22)",
        text="#E6ECF5", muted="#8E9DB5",
        chart_bg="#121C2E", chart_text="#AEBBD0", chart_fg="#B6C2D6",
        grid="rgba(148,163,184,.12)", axis="rgba(148,163,184,.28)", chart_line="rgba(148,163,184,.12)",
        tip_bg="#0B1424", tip_line="rgba(148,163,184,.28)",
    ),
}

# 16 theme màu mắt: (id, tên, tên gốc, tỉ lệ, cảm hứng, họa tiết, nền, bề mặt, chữ, màu chính, màu phụ)
# Bộ màu nền/bề mặt/chữ là bản đã thiết kế; bản còn lại (sáng hoặc tối) được sinh từ màu chính.
_EYES = [
    ("green", "Xanh lá", "Green Eyes", "2%", "Rừng sâu, mặt nước và cực quang", "forest",
     "#0B1F12", "#12301C", "#E3F5E8", "#34D1A6", "#1F7A47"),
    ("grey", "Xám", "Grey Eyes", "0.5%", "Khói, đá phân tầng và núi tuyết", "storm",
     "#F1F2F3", "#FFFFFF", "#1F2226", "#4A5057", "#8B9096"),
    ("blue-green", "Xanh lam lục", "Blue Green Eyes", "1.3%", "Cực quang trên hang đá và tinh vân", "aurora",
     "#061A1C", "#0C2A2E", "#DFF5F2", "#2EC4B6", "#1D6F8A"),
    ("green-grey", "Xám xanh lục", "Green Grey Eyes", "0.2%", "Khu vườn sương mù và tượng đá rêu", "fog",
     "#E9EEEA", "#F7F9F7", "#22302A", "#4F6B5E", "#7E968A"),
    ("violet", "Tím violet", "Violet Eyes", "0.01%", "Tia sét, đêm tím và thành phố xa", "storm",
     "#140A24", "#22113D", "#EFE6FF", "#A970FF", "#5B2E9E"),
    ("dark-blue", "Xanh dương đậm", "Dark Blue Eyes", "1%", "Lụa xanh, biển đêm dưới trăng", "waves",
     "#070B1F", "#0F1838", "#DCE4FF", "#5C78FF", "#2A3A85"),
    ("blue", "Xanh dương", "Blue Eyes", "8%", "Trăng tròn, sứa phát sáng, sóng biển", "moon",
     "#0A1A33", "#102A4C", "#E6F0FF", "#4DA3FF", "#2B5C94"),
    ("hazel", "Nâu hạt dẻ", "Hazel Eyes", "5%", "Thân gỗ, dây thường xuân, nắng rừng", "leaves",
     "#1A1F14", "#262D1C", "#EEE8D5", "#C8902F", "#6E7F3A"),
    ("sea-green", "Xanh ngọc biển", "Sea Green Eyes", "0.8%", "Thủy tinh biển, rong tảo và rùa biển", "waves",
     "#E8F6F2", "#FFFFFF", "#0F3B34", "#1F7A6F", "#7FD1C4"),
    ("aqua-gold", "Xanh vàng kim", "Aqua Gold Eyes", "0.3%", "Đá cẩm thạch xanh dát vàng", "marble",
     "#0B1E3F", "#12305E", "#EAF2FF", "#E2B13C", "#3E8EDE"),
    ("diamond", "Kim cương", "Diamond Eyes", "0.04%", "Pha lê, tuyết trắng và tinh thể băng", "crystal",
     "#F7F8FA", "#FFFFFF", "#2A2E36", "#3A4150", "#D9A35B"),
    ("brown", "Nâu", "Brown Eyes", "70%", "Đồi cỏ, lá thu và hoàng hôn trên biển", "moon",
     "#F4ECE2", "#FFFDF9", "#3B2416", "#8A4E22", "#C9A27A"),
    ("amber", "Hổ phách", "Amber Eyes", "0.9%", "Hổ phách, lửa, mật ong và nắng", "rays",
     "#FFF6E5", "#FFFFFF", "#3A2405", "#B86E00", "#F0A020"),
    ("light-blue", "Xanh nhạt", "Light Blue Eyes", "3.5%", "Lụa xanh, hoa baby và rừng sương", "fog",
     "#EEF4FA", "#FFFFFF", "#1C2B3A", "#3E6E99", "#8FB3D6"),
    ("red", "Đỏ", "Red Eyes", "0.02%", "Rừng đỏ, trăng máu và kính màu", "forest",
     "#160707", "#2A0C0E", "#FBE9E9", "#E0457B", "#8C1C24"),
    ("dark-brown", "Nâu sẫm", "Dark Brown Eyes", "79%", "Hạt cà phê, hành lang cổ, nắng rừng", "beans",
     "#1E1410", "#2E211A", "#F3E6DA", "#C17F45", "#6B4A35"),
]

# Bảng màu cho các chuỗi dữ liệu nhiều đường (giống FinSight gốc); theme đẩy màu chính lên đầu.
BASE_PALETTE = ["#2563EB", "#0D9488", "#D97706", "#7C3AED", "#E11D48",
                "#0891B2", "#65A30D", "#EA580C", "#4F46E5", "#DB2777"]


# ---------------------------------------------------------------- tiện ích màu
def _rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in rgb)


def mix(a: str, b: str, t: float) -> str:
    """t=0 → a, t=1 → b."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(ra[i] + (rb[i] - ra[i]) * t for i in range(3))


def rgba(c: str, alpha: float) -> str:
    r, g, b = _rgb(c)
    return f"rgba({r},{g},{b},{alpha})"


def luminance(c: str) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(c)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hue(c: str) -> float:
    r, g, b = (v / 255 for v in _rgb(c))
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return 0.0
    d = mx - mn
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60


def saturation(c: str) -> float:
    """Độ bão hòa HSL (0–1): màu xám ngả xanh có độ bão hòa thấp, không bị đọc thành tín hiệu tăng/giảm."""
    r, g, b = (v / 255 for v in _rgb(c))
    mx, mn = max(r, g, b), min(r, g, b)
    lum = (mx + mn) / 2
    return 0.0 if mx == mn else (mx - mn) / (1 - abs(2 * lum - 1))


def _fit(color: str, grounds: list[str], target: float, toward: str) -> str:
    """Đẩy dần `color` về phía `toward` (trắng/đen) cho tới khi đạt tương phản `target` với mọi nền."""
    c = color
    for step in range(51):
        c = mix(color, toward, step / 50)
        if min(contrast(c, g) for g in grounds) >= target:
            return c
    return c


# ---------------------------------------------------------------- sinh token
def _surfaces(mode: str, spec) -> dict:
    """Nền, bề mặt, chữ cho một chế độ. Dùng màu đã thiết kế nếu đúng chế độ, ngược lại sinh từ màu chính."""
    _, _, _, _, _, _, bg, card, text, p, _ = spec
    designed = "dark" if luminance(bg) < 0.2 else "light"
    if mode == designed:
        return dict(bg=bg, card=card, text=text)
    if mode == "light":
        return dict(bg=mix("#FFFFFF", p, .07), card=mix("#FFFFFF", p, .015), text=mix("#0A0A0A", p, .22))
    return dict(bg=mix("#050505", p, .09), card=mix("#050505", p, .16), text=mix("#FFFFFF", p, .08))


def _eye_tokens(spec, mode: str) -> dict:
    dark = mode == "dark"
    s = _surfaces(mode, spec)
    bg, card, text = s["bg"], s["card"], s["text"]
    sidebar = mix(bg, card, .55)
    subtle = mix(card, bg, .45) if not dark else mix(card, text, .045)
    grounds = [bg, card, subtle, sidebar]
    away = "#FFFFFF" if dark else "#000000"
    text = _fit(text, grounds, 7.0, away)
    primary = _fit(spec[9], grounds, 4.5, away)
    accent = _fit(spec[10], grounds, 3.0, away)
    on_primary = max(("#FFFFFF", mix("#0A0A0A", primary, .12)), key=lambda c: contrast(c, primary))
    muted = text
    for t in (.5, .45, .4, .35, .3, .25, .2):
        muted = mix(text, bg, t)
        if min(contrast(muted, g) for g in grounds) >= 4.6:
            break
    tok = dict(
        bg=bg, sidebar=sidebar, card=card, subtle=subtle,
        primary=primary, accent=accent, on_primary=on_primary,
        tint=rgba(primary, .13 if dark else .07), accent_tint=rgba(accent, .14 if dark else .10),
        ring=rgba(primary, .55 if dark else .32), btn_shadow=rgba(primary, .35 if dark else .28),
        card_shadow=_FINSIGHT[mode]["card_shadow"],
        line=rgba(text, .13 if dark else .085), line_strong=rgba(text, .22 if dark else .15),
        text=text, muted=muted,
        chart_bg=card, chart_text=mix(text, muted, .5), chart_fg=muted,
        grid=rgba(text, .10 if dark else .075), axis=rgba(text, .26 if dark else .16),
        chart_line=rgba(text, .11 if dark else .085),
        tip_bg=mix(card, "#000000", .25) if dark else card, tip_line=rgba(text, .26 if dark else .14),
    )
    return tok


@lru_cache(maxsize=None)
def tokens(theme_id: str, mode: str) -> dict:
    """Token đầy đủ cho một theme ở chế độ 'light' hoặc 'dark'."""
    mode = "dark" if mode == "dark" else "light"
    if theme_id in _BY_ID:
        t = _eye_tokens(_BY_ID[theme_id], mode)
    else:
        t = dict(_FINSIGHT[mode])
    return {**t, **_UPDN[mode]}


_BY_ID = {s[0]: s for s in _EYES}


def theme_ids() -> list[str]:
    return [DEFAULT] + [s[0] for s in _EYES]


def valid(theme_id) -> str:
    return theme_id if theme_id in _BY_ID or theme_id == DEFAULT else DEFAULT


def label(theme_id: str) -> str:
    if theme_id in _BY_ID:
        s = _BY_ID[theme_id]
        return f"{s[1]} · {s[3]}"
    return "FinSight (mặc định)"


def info(theme_id: str) -> dict:
    if theme_id in _BY_ID:
        s = _BY_ID[theme_id]
        return dict(name=s[1], en=s[2], pct=s[3], mood=s[4], pattern=s[5])
    return dict(name="FinSight", en="Navy & Emerald", pct="", mood="Bảng màu gốc lấy từ logo", pattern="none")


def chart_palette(theme_id: str, mode: str) -> list[str]:
    if theme_id not in _BY_ID:
        return list(BASE_PALETTE)
    t = tokens(theme_id, mode)
    head = [t["primary"], t["accent"]]
    rest = [c for c in BASE_PALETTE if min(abs(hue(c) - hue(h)) % 360 for h in head) > 20]
    return head + rest


# ---------------------------------------------------------------- họa tiết (CSS gradient, không cần ảnh)
def _pat(kind: str, a: str, b: str, c: str) -> str:
    P = {
        "forest": f"linear-gradient(115deg, transparent 35%, rgba(255,255,255,.20) 48%, transparent 60%), "
                  f"repeating-linear-gradient(90deg, transparent 0 14px, {rgba(c, .55)} 14px 20px, transparent 20px 34px), "
                  f"linear-gradient({a}, {b})",
        "storm": f"linear-gradient(110deg, transparent 46%, {a} 47% 49%, transparent 50%) 0 0/100% 50% no-repeat, "
                 f"linear-gradient(70deg, transparent 46%, {a} 47% 49%, transparent 50%) 0 100%/100% 50% no-repeat, "
                 f"radial-gradient(circle at 50% 0%, {b}, {c} 80%)",
        "aurora": f"linear-gradient(160deg, transparent 15%, {rgba(a, .85)} 35%, transparent 55%), "
                  f"linear-gradient(200deg, transparent 35%, {rgba(b, .7)} 55%, transparent 75%), "
                  f"radial-gradient(circle, rgba(255,255,255,.45) 0 1px, transparent 2px) 0 0/22px 22px, {c}",
        "fog": f"radial-gradient(ellipse at 25% 35%, {rgba(a, .8)}, transparent 55%), "
               f"radial-gradient(ellipse at 75% 65%, {rgba(b, .8)}, transparent 60%), "
               f"repeating-linear-gradient(90deg, transparent 0 26px, {rgba(b, .35)} 26px 30px), {c}",
        "waves": f"radial-gradient(circle at 50% 100%, transparent 9px, {rgba(a, .55)} 10px 12px, transparent 13px) 0 0/28px 14px, "
                 f"linear-gradient({b}, {c})",
        "moon": f"radial-gradient(circle at 80% 38%, {a} 0 16px, {rgba(a, .22)} 17px 26px, transparent 27px), "
                f"radial-gradient(circle, rgba(255,255,255,.5) 0 1px, transparent 1.5px) 0 0/26px 26px, linear-gradient({b}, {c})",
        "leaves": f"radial-gradient(12px 6px at 50% 50%, {rgba(a, .75)} 95%, transparent) 0 0/30px 24px, "
                  f"radial-gradient(6px 12px at 50% 50%, {rgba(b, .75)} 95%, transparent) 15px 12px/30px 24px, {c}",
        "marble": f"radial-gradient(ellipse at 25% 30%, {a} 0 6%, transparent 22%), "
                  f"repeating-linear-gradient(35deg, transparent 0 12px, {rgba(a, .4)} 12px 14px, transparent 14px 30px), "
                  f"radial-gradient(ellipse at 75% 70%, {b}, transparent 60%), {c}",
        "crystal": f"repeating-linear-gradient(60deg, transparent 0 16px, {rgba(a, .55)} 16px 17px), "
                   f"repeating-linear-gradient(-60deg, transparent 0 16px, {rgba(a, .55)} 16px 17px), "
                   f"conic-gradient(from 20deg at 40% 50%, {c}, {b}, {c}, {b}, {c})",
        "rays": f"repeating-conic-gradient(from 0deg at 80% 15%, {rgba(a, .5)} 0 5deg, transparent 5deg 13deg), "
                f"radial-gradient(circle at 80% 15%, {a}, {b} 45%, {c})",
        "beans": f"radial-gradient(7px 10px at 50% 50%, {rgba(a, .8)} 90%, transparent) 0 0/26px 26px, "
                 f"radial-gradient(7px 10px at 50% 50%, {rgba(a, .8)} 90%, transparent) 13px 13px/26px 26px, linear-gradient({b}, {c})",
    }
    return P.get(kind, "none")


def pattern_css(theme_id: str, mode: str) -> str:
    """Nền họa tiết cho dải trang trí (đầu trang, thanh bên). 'none' với theme gốc."""
    if theme_id not in _BY_ID:
        return "none"
    t = tokens(theme_id, mode)
    kind = _BY_ID[theme_id][5]
    a, b = t["primary"], t["accent"]
    base = mix(t["card"], t["primary"], .18)
    if kind in ("forest", "beans"):        # họa tiết tối trên nền màu
        return _pat(kind, mix(t["bg"], "#000000", .4) if kind == "beans" else a, base if kind == "beans" else mix(a, t["bg"], .6),
                    t["bg"] if kind == "forest" else t["card"])
    return _pat(kind, a if mode == "dark" else mix(a, "#FFFFFF", .25), b, base)


def iris_css(theme_id: str, mode: str) -> str:
    """Mống mắt vẽ bằng gradient: con ngươi đen, viền tối, vân tỏa tròn theo màu theme."""
    t = tokens(theme_id, mode)
    a, b = t["primary"], t["accent"]
    return ("radial-gradient(circle, #050505 0 21%, transparent 23%), "
            "radial-gradient(circle, transparent 52%, rgba(0,0,0,.5) 72%), "
            f"repeating-conic-gradient({a} 0 3deg, {b} 3deg 7deg, {mix(a, '#FFFFFF', .35)} 7deg 9deg)")
