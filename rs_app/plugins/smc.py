"""Smart Money Concepts (SMC) và ZigZag.

Chuyển thể sang Python từ script Pine "Smart Money Concepts [LuxAlgo]" và "SMC + ZigZag + 3 MAs" của LuxAlgo
(© LuxAlgo, giấy phép CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/).
Bản này viết lại toàn bộ bằng Python, có thay đổi so với bản gốc (xem ghi chú ở từng chỗ), và chia sẻ theo cùng giấy phép.

Khác biệt chính so với bản Pine:
- Không tô màu nến theo xu hướng; FVG chỉ tính trên đúng khung của biểu đồ (không gọi khung thời gian khác).
- Chỉ vẽ nét cho N nến gần nhất (tham số "Số nến vẽ gần nhất"), nhưng thuật toán vẫn chạy trên toàn bộ dữ liệu.
- ZigZag viết lại theo cùng tham số (độ lệch %, số nến pivot) vì thư viện ZigZag của TradingView không kèm theo; kết quả
  giống về ý nghĩa nhưng có thể lệch vài điểm.
- Mức giá ngày/tuần/tháng lấy kỳ liền trước (hoặc nến liền trước nếu cùng khung) và vẽ từ đỉnh/đáy của kỳ đó.
"""
import math

import numpy as np
import pandas as pd

from src.indicators import Bool, Choice, Color, Num, Result, indicator

GREEN, RED, BLUE, GRAY = "#089981", "#F23645", "#2157f3", "#878b94"
MONO_BULL, MONO_BEAR = "#b2b5be", "#5d606b"
CREDIT = "Chuyển thể từ Smart Money Concepts © LuxAlgo (CC BY-NC-SA 4.0), có thay đổi."
SIZE = {"Nhỏ": 8, "Vừa": 10, "Lớn": 12}
LINE_STYLE = {"Liền": "solid", "Đứt": "dashed", "Chấm": "dotted"}


def _rgba(hexcolor, alpha):
    h = hexcolor.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def _half_up(x):
    return int(math.floor(x + 0.5))


class _Pivot:
    __slots__ = ("cur", "last", "crossed", "idx")

    def __init__(self):
        self.cur = self.last = float("nan")
        self.crossed = False
        self.idx = 0


class _Leg:
    """Trạng thái của hàm leg(size) trong Pine (mỗi lần gọi có biến `leg` riêng)."""

    def __init__(self, size, h, l):
        self.size, self.h, self.l = size, h, l
        self.hi = pd.Series(h).rolling(size).max().to_numpy()
        self.lo = pd.Series(l).rolling(size).min().to_numpy()
        self.leg, self.prev = 0, 0

    def step(self, i):
        s = self.size
        if i >= s:
            if self.h[i - s] > self.hi[i]:
                self.leg = 0
            elif self.l[i - s] < self.lo[i]:
                self.leg = 1
        change = self.leg - self.prev
        self.prev = self.leg
        return change          # +1: bắt đầu chân tăng (đáy pivot), -1: bắt đầu chân giảm (đỉnh pivot)


def _compute_smc(df, P):
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n = len(df)
    dates = df.index
    cutoff = max(0, n - P["lookback"])
    mono = P["style"] == "Đơn sắc"
    bull_c = MONO_BULL if mono else P["bull_color"]
    bear_c = MONO_BEAR if mono else P["bear_color"]
    present = P["mode"] == "Hiện tại"
    tiny, small = SIZE["Nhỏ"], SIZE["Vừa"]

    # ---- ATR(200) kiểu RMA, TB biên độ tích luỹ ----
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    tr[0] = h[0] - l[0]
    atr = np.full(n, np.nan)
    if n >= 200:
        atr[199] = tr[:200].mean()
        for i in range(200, n):
            atr[i] = (atr[i - 1] * 199 + tr[i]) / 200
    cum_tr = np.cumsum(tr)
    with np.errstate(divide="ignore", invalid="ignore"):
        vol_measure = atr if P["ob_filter"] == "ATR" else cum_tr / np.arange(n)
    high_vol = np.zeros(n, bool)
    ok = ~np.isnan(vol_measure)
    high_vol[ok] = (h - l)[ok] >= 2 * vol_measure[ok]
    parsed_h = np.where(high_vol, l, h)
    parsed_l = np.where(high_vol, h, l)

    swing_hi, swing_lo = _Pivot(), _Pivot()
    int_hi, int_lo = _Pivot(), _Pivot()
    eq_hi, eq_lo = _Pivot(), _Pivot()
    swing_bias, int_bias = 0, 0
    trailing = {"top": math.nan, "bottom": math.nan, "idx": 0, "last_top": 0, "last_bottom": 0}
    legs = {"swing": _Leg(P["swings_len"], h, l), "int": _Leg(5, h, l), "eq": _Leg(P["eq_len"], h, l)}
    swing_obs, int_obs, fvgs = [], [], []
    segs, boxes, labels = [], [], []
    last_struct = {}                                # chế độ "Hiện tại": chỉ giữ nét mới nhất của mỗi loại
    cum_delta = 0.0

    def t(i):
        return dates[min(max(i, 0), n - 1)]

    def emit(key, seg=None, lab=None, start=0):
        if start < cutoff:
            return
        if present:
            last_struct[key] = (seg, lab)
        else:
            if seg:
                segs.append(seg)
            if lab:
                labels.append(lab)

    def draw_structure(i, p, tag, color, internal, bullish):
        seg = {"t1": t(p.idx), "p1": p.cur, "t2": t(i), "p2": p.cur, "color": color,
               "style": "dashed" if internal else "solid", "width": 1.0 if internal else 1.4}
        lab = {"t": t(_half_up(0.5 * (p.idx + i))), "p": p.cur, "text": tag, "color": color,
               "pos": "above" if bullish else "below", "size": tiny if internal else small}
        emit(("int" if internal else "swing", bullish), seg, lab, p.idx)

    def draw_equal(i, p, level, size, is_high):
        color = bear_c if is_high else bull_c
        seg = {"t1": t(p.idx), "p1": p.cur, "t2": t(i - size), "p2": level, "color": color, "style": "dotted", "width": 1.2}
        lab = {"t": t(_half_up(0.5 * (p.idx + i - size))), "p": level, "text": "EQH" if is_high else "EQL",
               "color": color, "pos": "above" if is_high else "below", "size": tiny}
        emit(("eq", is_high), seg, lab, p.idx)

    def current_structure(i, kind):
        nonlocal trailing
        size = {"swing": P["swings_len"], "int": 5, "eq": P["eq_len"]}[kind]
        ch = legs[kind].step(i)
        if ch == 0 or i < size:
            return
        equal, internal = kind == "eq", kind == "int"
        if ch == 1:                                   # đáy pivot
            p = eq_lo if equal else int_lo if internal else swing_lo
            lv = l[i - size]
            if equal and abs(p.cur - lv) < P["eq_thr"] * atr[i] and not math.isnan(p.cur):
                draw_equal(i, p, lv, size, False)
            p.last, p.cur, p.crossed, p.idx = p.cur, lv, False, i - size
            if kind == "swing":
                trailing.update(bottom=p.cur, idx=p.idx, last_bottom=p.idx)
                if P["show_swings"]:
                    lab = {"t": t(i - size), "p": p.cur, "text": "LL" if p.cur < p.last else "HL", "color": bull_c,
                           "pos": "below", "size": small}
                    if i - size >= cutoff:
                        labels.append(lab)
        else:                                         # đỉnh pivot
            p = eq_hi if equal else int_hi if internal else swing_hi
            hv = h[i - size]
            if equal and abs(p.cur - hv) < P["eq_thr"] * atr[i] and not math.isnan(p.cur):
                draw_equal(i, p, hv, size, True)
            p.last, p.cur, p.crossed, p.idx = p.cur, hv, False, i - size
            if kind == "swing":
                trailing.update(top=p.cur, idx=p.idx, last_top=p.idx)
                if P["show_swings"]:
                    lab = {"t": t(i - size), "p": p.cur, "text": "HH" if p.cur > p.last else "LH", "color": bear_c,
                           "pos": "above", "size": small}
                    if i - size >= cutoff:
                        labels.append(lab)

    def store_ob(i, p, internal, bias):
        if internal and not P["int_ob"] or (not internal and not P["swing_ob"]):
            return
        if bias == -1:
            seg_ = parsed_h[p.idx:i]
            pi = p.idx + int(np.argmax(seg_))
        else:
            seg_ = parsed_l[p.idx:i]
            pi = p.idx + int(np.argmin(seg_))
        ob = (parsed_h[pi], parsed_l[pi], pi, bias)
        arr = int_obs if internal else swing_obs
        if len(arr) >= 100:
            arr.pop()
        arr.insert(0, ob)

    def pass_filter(sel, tag):
        return sel == "Tất cả" or (sel == "BOS" and tag != "CHoCH") or (sel == "CHoCH" and tag == "CHoCH")

    def display_structure(i, internal):
        nonlocal swing_bias, int_bias
        bullish_bar = bearish_bar = True
        if P["confluence"]:
            bullish_bar = h[i] - max(c[i], o[i]) > min(c[i], o[i] - l[i])
            bearish_bar = h[i] - max(c[i], o[i]) < min(c[i], o[i] - l[i])
        ph = int_hi if internal else swing_hi
        bias = int_bias if internal else swing_bias
        extra = (int_hi.cur != swing_hi.cur and bullish_bar) if internal else True
        if i > 0 and not math.isnan(ph.cur) and c[i] > ph.cur and c[i - 1] <= ph.cur and not ph.crossed and extra:
            tag = "CHoCH" if bias == -1 else "BOS"
            ph.crossed = True
            bias = 1
            sel = P["int_bull"] if internal else P["swing_bull"]
            on = P["show_internal"] if internal else P["show_swing"]
            if on and pass_filter(sel, tag):
                draw_structure(i, ph, tag, bull_c, internal, True)
            if (internal and P["int_ob"]) or (not internal and P["swing_ob"]):
                store_ob(i, ph, internal, 1)
        pl = int_lo if internal else swing_lo
        extra = (int_lo.cur != swing_lo.cur and bearish_bar) if internal else True
        if i > 0 and not math.isnan(pl.cur) and c[i] < pl.cur and c[i - 1] >= pl.cur and not pl.crossed and extra:
            tag = "CHoCH" if bias == 1 else "BOS"
            pl.crossed = True
            bias = -1
            sel = P["int_bear"] if internal else P["swing_bear"]
            on = P["show_internal"] if internal else P["show_swing"]
            if on and pass_filter(sel, tag):
                draw_structure(i, pl, tag, bear_c, internal, False)
            if (internal and P["int_ob"]) or (not internal and P["swing_ob"]):
                store_ob(i, pl, internal, -1)
        if internal:
            int_bias = bias
        else:
            swing_bias = bias

    def delete_obs(i, internal):
        arr = int_obs if internal else swing_obs
        bear_src = c[i] if P["ob_mitigation"] == "Đóng cửa" else h[i]
        bull_src = c[i] if P["ob_mitigation"] == "Đóng cửa" else l[i]
        arr[:] = [ob for ob in arr
                  if not ((ob[3] == -1 and bear_src > ob[0]) or (ob[3] == 1 and bull_src < ob[1]))]

    show_hl_or_zone = P["show_hl"] or P["premium"]
    for i in range(n):
        if show_hl_or_zone:                               # math.max/min với na cho na: chưa có pivot thì chưa cập nhật
            if not math.isnan(trailing["top"]):
                trailing["top"] = max(h[i], trailing["top"])
                if trailing["top"] == h[i]:
                    trailing["last_top"] = i
            if not math.isnan(trailing["bottom"]):
                trailing["bottom"] = min(l[i], trailing["bottom"])
                if trailing["bottom"] == l[i]:
                    trailing["last_bottom"] = i
        if P["fvg"]:
            fvgs[:] = [g for g in fvgs if not ((l[i] < g["bottom"] and g["bias"] == 1) or (h[i] > g["top"] and g["bias"] == -1))]
        current_structure(i, "swing")
        current_structure(i, "int")
        if P["eq"]:
            current_structure(i, "eq")
        else:
            legs["eq"].step(i)
        if P["show_internal"] or P["int_ob"]:
            display_structure(i, True)
        if P["show_swing"] or P["swing_ob"] or P["show_hl"]:
            display_structure(i, False)
        if P["int_ob"]:
            delete_obs(i, True)
        if P["swing_ob"]:
            delete_obs(i, False)
        if i >= 1:
            delta = (c[i - 1] - o[i - 1]) / (o[i - 1] * 100) if o[i - 1] else 0.0
            cum_delta += abs(delta)
            if P["fvg"] and i >= 2:
                thr = cum_delta / i * 2 if P["fvg_auto"] else 0.0
                if l[i] > h[i - 2] and c[i - 1] > h[i - 2] and delta > thr:
                    fvgs.insert(0, {"top": l[i], "bottom": h[i - 2], "bias": 1, "i": i})
                elif h[i] < l[i - 2] and c[i - 1] < l[i - 2] and -delta > thr:
                    fvgs.insert(0, {"top": h[i], "bottom": l[i - 2], "bias": -1, "i": i})

    # ---- phần vẽ ở nến cuối ----
    for _, (sg, lb) in last_struct.items():
        if sg:
            segs.append(sg)
        if lb:
            labels.append(lb)

    def ob_color(ob, internal):
        bias = ob[3]
        if mono:
            return _rgba(MONO_BEAR if bias == -1 else MONO_BULL, 0.2)
        if internal:
            return _rgba("#f77c80" if bias == -1 else "#3179f5", 0.2)
        return _rgba("#b22833" if bias == -1 else "#1848cc", 0.2)

    for internal, arr, k in ((True, int_obs, P["int_ob_n"]), (False, swing_obs, P["swing_ob_n"])):
        if (internal and P["int_ob"]) or (not internal and P["swing_ob"]):
            for ob in arr[:k]:
                col = ob_color(ob, internal)
                boxes.append({"t1": t(ob[2]), "t2": t(n - 1), "ext": 0, "p1": ob[0], "p2": ob[1], "fill": col,
                              "border": None if internal else col})

    for g in fvgs:
        if g["i"] - 1 >= cutoff:
            col = _rgba(MONO_BULL if mono and g["bias"] == 1 else MONO_BEAR if mono else ("#00ff68" if g["bias"] == 1 else "#ff0008"), 0.3)
            boxes.append({"t1": t(g["i"] - 1), "t2": t(g["i"]), "ext": P["fvg_ext"], "p1": g["top"], "p2": g["bottom"],
                          "fill": col, "border": None})

    if P["show_hl"] and not math.isnan(trailing["top"]) and not math.isnan(trailing["bottom"]):
        segs.append({"t1": t(trailing["last_top"]), "p1": trailing["top"], "t2": t(n - 1), "p2": trailing["top"], "ext": 20,
                     "color": bear_c, "style": "solid", "width": 1.0})
        labels.append({"t": t(n - 1), "p": trailing["top"], "text": "Strong High" if swing_bias == -1 else "Weak High",
                       "color": bear_c, "pos": "right", "size": tiny, "ext": 20})
        segs.append({"t1": t(trailing["last_bottom"]), "p1": trailing["bottom"], "t2": t(n - 1), "p2": trailing["bottom"], "ext": 20,
                     "color": bull_c, "style": "solid", "width": 1.0})
        labels.append({"t": t(n - 1), "p": trailing["bottom"], "text": "Strong Low" if swing_bias == 1 else "Weak Low",
                       "color": bull_c, "pos": "right", "size": tiny, "ext": 20})

    if P["premium"] and not math.isnan(trailing["top"]) and not math.isnan(trailing["bottom"]):
        top, bot = trailing["top"], trailing["bottom"]
        prem = MONO_BEAR if mono else P["bear_color"]
        disc = MONO_BULL if mono else P["bull_color"]
        mid_i = _half_up(0.5 * (trailing["idx"] + n - 1))
        boxes.append({"t1": t(trailing["idx"]), "t2": t(n - 1), "ext": 0, "p1": top, "p2": 0.95 * top + 0.05 * bot, "fill": _rgba(prem, 0.2)})
        labels.append({"t": t(mid_i), "p": top, "text": "Premium", "color": prem, "pos": "above", "size": small})
        boxes.append({"t1": t(trailing["idx"]), "t2": t(n - 1), "ext": 0, "p1": 0.525 * top + 0.475 * bot, "p2": 0.525 * bot + 0.475 * top,
                      "fill": _rgba(GRAY, 0.2)})
        labels.append({"t": t(n - 1), "p": (top + bot) / 2, "text": "Equilibrium", "color": GRAY, "pos": "left", "size": small})
        boxes.append({"t1": t(trailing["idx"]), "t2": t(n - 1), "ext": 0, "p1": 0.95 * bot + 0.05 * top, "p2": bot, "fill": _rgba(disc, 0.2)})
        labels.append({"t": t(mid_i), "p": bot, "text": "Discount", "color": disc, "pos": "below", "size": small})

    # ---- mức cao/thấp kỳ trước (ngày/tuần/tháng) ----
    if P["lvl_d"] or P["lvl_w"] or P["lvl_m"]:
        gap = float(np.median(np.diff(dates.values).astype("timedelta64[D]").astype(float))) if n > 2 else 1.0
        frame = "D" if gap <= 3 else "W" if gap <= 9 else "M"
        order = {"D": 0, "W": 1, "M": 2}
        for key, f, nm in (("lvl_d", "D", "PD"), ("lvl_w", "W", "PW"), ("lvl_m", "M", "PM")):
            if not P[key] or order[f] < order[frame]:
                continue
            if f == frame:                                           # cùng khung: nến liền trước
                if n < 2:
                    continue
                ti, bi = n - 2, n - 2
                top, bot = h[ti], l[bi]
            else:
                per = dates.to_period(f)
                sel = np.asarray(per == (per[-1] - 1))
                if not sel.any():
                    continue
                idxs = np.where(sel)[0]
                ti = idxs[int(np.argmax(h[idxs]))]
                bi = idxs[int(np.argmin(l[idxs]))]
                top, bot = h[ti], l[bi]
            col, sty = P["lvl_color"], LINE_STYLE[P["lvl_style"]]
            segs.append({"t1": t(ti), "p1": top, "t2": t(n - 1), "p2": top, "ext": 20, "color": col, "style": sty, "width": 1.0})
            segs.append({"t1": t(bi), "p1": bot, "t2": t(n - 1), "p2": bot, "ext": 20, "color": col, "style": sty, "width": 1.0})
            labels.append({"t": t(n - 1), "p": top, "text": nm + "H", "color": col, "pos": "right", "size": small, "ext": 20})
            labels.append({"t": t(n - 1), "p": bot, "text": nm + "L", "color": col, "pos": "right", "size": small, "ext": 20})

    return Result(segments=segs, boxes=boxes, labels=labels)


_SEL = ("Tất cả", "BOS", "CHoCH")
_G1, _G2, _G3, _G4, _G5 = "Cấu trúc", "Order Block", "EQH/EQL & FVG", "Mức giá & vùng", "Hiển thị"


@indicator("smc", "Smart Money Concepts (SMC)", category="Cấu trúc giá", placement="overlay", label_params=(),
           credit=CREDIT,
           desc="Cấu trúc thị trường theo Smart Money Concepts: BOS/CHoCH (nội bộ và swing), Order Block, EQH/EQL, Fair Value Gap, "
                "Strong/Weak High–Low, vùng Premium/Discount, mức cao/thấp ngày-tuần-tháng. Chuyển thể từ LuxAlgo (CC BY-NC-SA 4.0).",
           params={
               "show_internal": Bool(True, "Cấu trúc nội bộ (Internal)", _G1),
               "int_bull": Choice("Tất cả", _SEL, "Nội bộ tăng", _G1),
               "int_bear": Choice("Tất cả", _SEL, "Nội bộ giảm", _G1),
               "confluence": Bool(False, "Lọc hội tụ (Confluence)", _G1),
               "show_swing": Bool(True, "Cấu trúc swing", _G1),
               "swing_bull": Choice("Tất cả", _SEL, "Swing tăng", _G1),
               "swing_bear": Choice("Tất cả", _SEL, "Swing giảm", _G1),
               "swings_len": Num(50, 10, 100, 1, "Độ dài swing (nến)", _G1),
               "show_swings": Bool(False, "Hiện điểm HH/HL/LH/LL", _G1),
               "show_hl": Bool(True, "Strong/Weak High–Low", _G1),
               "int_ob": Bool(True, "Order Block nội bộ", _G2),
               "int_ob_n": Num(5, 1, 20, 1, "Số OB nội bộ", _G2),
               "swing_ob": Bool(False, "Order Block swing", _G2),
               "swing_ob_n": Num(5, 1, 20, 1, "Số OB swing", _G2),
               "ob_filter": Choice("ATR", ("ATR", "Biên độ TB"), "Bộ lọc OB", _G2),
               "ob_mitigation": Choice("Cao/Thấp", ("Cao/Thấp", "Đóng cửa"), "OB bị phá khi", _G2),
               "eq": Bool(True, "Đỉnh/đáy bằng (EQH/EQL)", _G3),
               "eq_len": Num(3, 1, 10, 1, "Số nến xác nhận", _G3),
               "eq_thr": Num(0.1, 0.0, 0.5, 0.1, "Ngưỡng (x ATR)", _G3),
               "fvg": Bool(False, "Fair Value Gap", _G3),
               "fvg_auto": Bool(True, "Tự đặt ngưỡng FVG", _G3),
               "fvg_ext": Num(1, 0, 10, 1, "Kéo dài FVG (nến)", _G3),
               "lvl_d": Bool(False, "Mức cao/thấp ngày trước", _G4),
               "lvl_w": Bool(False, "Mức cao/thấp tuần trước", _G4),
               "lvl_m": Bool(False, "Mức cao/thấp tháng trước", _G4),
               "lvl_style": Choice("Liền", tuple(LINE_STYLE), "Kiểu nét mức giá", _G4),
               "lvl_color": Color(BLUE, "Màu mức giá", _G4),
               "premium": Bool(False, "Vùng Premium/Discount", _G4),
               "mode": Choice("Lịch sử", ("Lịch sử", "Hiện tại"), "Chế độ", _G5),
               "style": Choice("Màu", ("Màu", "Đơn sắc"), "Kiểu màu", _G5),
               "bull_color": Color(GREEN, "Màu tăng", _G5),
               "bear_color": Color(RED, "Màu giảm", _G5),
               "lookback": Num(600, 100, 3000, 100, "Số nến vẽ gần nhất", _G5),
           })
def smc(df, vn, **P):
    if len(df) < 60:
        return Result()
    return _compute_smc(df, P)


# ------------------------------------------------------------------ ZigZag
def zigzag_pivots(df, deviation: float, depth: int, project: bool = True):
    """Danh sách pivot [(vị trí, giá, 'H'|'L')], xen kẽ đỉnh/đáy, mỗi bước lệch ít nhất `deviation` %."""
    h, l = df["high"].to_numpy(float), df["low"].to_numpy(float)
    n = len(df)
    if n < 2 * depth + 3:
        return []
    hmax = pd.Series(h).rolling(2 * depth + 1, center=True).max().to_numpy()
    lmin = pd.Series(l).rolling(2 * depth + 1, center=True).min().to_numpy()
    piv = []

    def add(i, p, typ):
        if not piv:
            piv.append([i, p, typ])
            return
        last = piv[-1]
        if last[2] == typ:
            if (typ == "H" and p > last[1]) or (typ == "L" and p < last[1]):
                piv[-1] = [i, p, typ]
        elif abs(p - last[1]) / last[1] * 100.0 >= deviation:
            piv.append([i, p, typ])

    for i in range(depth, n - depth):
        is_h, is_l = h[i] == hmax[i], l[i] == lmin[i]
        if is_h and is_l:
            first = "L" if (piv and piv[-1][2] == "H") else "H"       # nến ngoài biên độ: ưu tiên phía còn thiếu
            order = (("L", l[i]), ("H", h[i])) if first == "L" else (("H", h[i]), ("L", l[i]))
            for typ, p in order:
                add(i, p, typ)
        elif is_h:
            add(i, h[i], "H")
        elif is_l:
            add(i, l[i], "L")
    if project and piv:                                               # pivot dự phóng ở đoạn cuối chưa đủ nến xác nhận
        last = piv[-1]
        seg_from = last[0] + 1
        if seg_from < n:
            if last[2] == "H":
                j = seg_from + int(np.argmin(l[seg_from:]))
                if abs(l[j] - last[1]) / last[1] * 100.0 >= deviation:
                    piv.append([j, l[j], "L"])
            else:
                j = seg_from + int(np.argmax(h[seg_from:]))
                if abs(h[j] - last[1]) / last[1] * 100.0 >= deviation:
                    piv.append([j, h[j], "H"])
    return [tuple(x) for x in piv]


@indicator("zigzag", "ZigZag", category="Cấu trúc giá", placement="overlay", label_params=("deviation", "depth"), credit=CREDIT,
           params={"deviation": Num(5.0, 0.5, 50, 0.5, "Độ lệch giá (%)"), "depth": Num(10, 2, 50, 1, "Số nến pivot"),
                   "project": Bool(True, "Dự phóng pivot cuối"), "color": Color("#2962FF", "Màu đường"),
                   "labels": Bool(False, "Ghi giá tại pivot")},
           desc="Nối các đỉnh/đáy pivot quan trọng, bỏ qua dao động nhỏ hơn độ lệch % đã chọn. Viết lại theo ý tưởng ZigZag của TradingView.")
def zigzag(df, vn, deviation, depth, project, color, labels):
    piv = zigzag_pivots(df, deviation, depth, project)
    if len(piv) < 2:
        return Result()
    segs = [{"t1": df.index[a[0]], "p1": a[1], "t2": df.index[b[0]], "p2": b[1], "color": color, "width": 1.8}
            for a, b in zip(piv[:-1], piv[1:])]
    labs = []
    if labels:
        labs = [{"t": df.index[i], "p": p, "text": f"{p:,.2f}", "color": color, "pos": "above" if typ == "H" else "below", "size": 9}
                for i, p, typ in piv]
    return Result(segments=segs, labels=labs)
