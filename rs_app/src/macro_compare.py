"""Logic thuần pandas cho trang So sánh (không phụ thuộc streamlit, có kiểm thử trong tests/test_macro_compare.py)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.macro_catalog import KIND_RATE

MAX_SERIES = 8
RANGES = {"1T": pd.DateOffset(months=1), "3T": pd.DateOffset(months=3), "6T": pd.DateOffset(months=6),
          "1N": pd.DateOffset(years=1), "3N": pd.DateOffset(years=3), "5N": pd.DateOffset(years=5), "Tất cả": None}
MODE_NORM, MODE_RAW, MODE_Z = "Chuẩn hóa 100", "Giá trị gốc", "Z-score"
MODES = [MODE_NORM, MODE_RAW, MODE_Z]

# Số ngày tối đa được kéo dài giá trị cũ (ffill) cho từng tần suất
FFILL_LIMIT = {"D": 5, "W": 8, "M": 40, "Q": 100, "Y": 380}

# Bộ so sánh dựng sẵn. Khoá có thể là mẫu tiền tố kết thúc bằng '*'; khoá không tồn tại sẽ bị bỏ qua.
PRESETS = {
    "VN-Index vs DXY vs Vàng": {"keys": ["vn:VNINDEX", "macro:DXY", "macro:GOLD_WORLD"], "mode": MODE_NORM, "range": "3N"},
    "Ngân hàng vs VN-Index vs lợi suất Mỹ 10Y": {"keys": ["ind:Ngân hàng Thương mại", "vn:VNINDEX", "bond:US10Y"],
                                                  "mode": MODE_Z, "range": "3N"},
    "Châu Á: VN-Index, Nikkei, Hang Seng, KOSPI": {"keys": ["vn:VNINDEX", "world:NI225", "world:HSI", "world:KOSPI"],
                                                    "mode": MODE_NORM, "range": "1N"},
    "Lãi suất Mỹ 2Y / 10Y / 30Y": {"keys": ["bond:US02Y", "bond:US10Y", "bond:US30Y"], "mode": MODE_RAW, "range": "5N"},
    "Dầu, vàng, đồng": {"keys": ["macro:BRENT_OIL", "macro:GOLD_WORLD", "macro:COPPER"], "mode": MODE_NORM, "range": "3N"},
    "USD mạnh: DXY, USD/VND, VN-Index": {"keys": ["macro:DXY", "macro:USDVND", "vn:VNINDEX"], "mode": MODE_NORM, "range": "1N"},
}


# ----------------------------------------------------------------------------
# Khoảng thời gian + căn chỉnh
# ----------------------------------------------------------------------------
def range_start(end: pd.Timestamp, label: str):
    off = RANGES.get(label)
    return None if off is None else end - off


def align(series: dict, freqs: dict, start=None, end=None) -> pd.DataFrame:
    """Đưa nhiều chuỗi về cùng một lịch.

    - Lịch = hợp các ngày của những chuỗi theo NGÀY (nếu không có chuỗi ngày nào thì hợp tất cả) → không làm mất ngày
      giao dịch của VN-Index.
    - Chuỗi tuần/tháng/năm được kéo giá trị cũ sang các ngày sau, có giới hạn (FFILL_LIMIT) để không "bịa" dữ liệu quá xa.
    - Ngày bắt đầu chung = ngày muộn nhất trong các ngày bắt đầu của từng chuỗi (trong khoảng chọn)."""
    series = {k: s for k, s in series.items() if s is not None and len(s) > 0}
    if not series:
        return pd.DataFrame()
    daily = [s.index for k, s in series.items() if freqs.get(k, "D") == "D"]
    pool = daily or [s.index for s in series.values()]      # không có chuỗi ngày nào thì dùng lịch của tất cả
    cal = pool[0]
    for ix in pool[1:]:
        cal = cal.union(ix)
    cal = cal.sort_values()
    cols = {}
    for k, s in series.items():
        full = s.reindex(s.index.union(cal)).sort_index()
        full = full.ffill(limit=FFILL_LIMIT.get(freqs.get(k, "D"), 5))
        cols[k] = full.reindex(cal)
    df = pd.DataFrame(cols)
    if end is not None:
        df = df[df.index <= pd.Timestamp(end)]
    if start is not None:
        df = df[df.index >= pd.Timestamp(start)]
    df = df.dropna(how="all")
    if df.empty:
        return df
    first_valid = [df[c].first_valid_index() for c in df.columns]
    first_valid = [x for x in first_valid if x is not None]
    if first_valid:
        df = df[df.index >= max(first_valid)]
    return df


def freq_warning(freqs: list) -> str | None:
    f = set(freqs)
    if "D" in f and (f & {"M", "Q", "Y"}):
        return ("Có chuỗi theo tháng/quý/năm đang được so với chuỗi theo ngày: giá trị cũ được kéo dài tới kỳ công bố "
                "kế tiếp nên đường có dạng bậc thang. Hãy đọc xu hướng chung, đừng đọc từng ngày.")
    if "D" in f and "W" in f:
        return "Có chuỗi theo tuần (trái phiếu) đang được so với chuỗi theo ngày: mỗi điểm tuần được kéo dài sang các ngày trong tuần."
    return None


# ----------------------------------------------------------------------------
# Chuẩn hóa
# ----------------------------------------------------------------------------
def transform(df: pd.DataFrame, mode: str):
    """Trả (DataFrame đã chuyển đổi, danh sách cảnh báo)."""
    warns = []
    if df.empty or mode == MODE_RAW:
        return df.copy(), warns
    out = {}
    if mode == MODE_NORM:
        for c in df.columns:
            s = df[c].dropna()
            if s.empty:
                continue
            base = float(s.iloc[0])
            if base <= 0:
                warns.append(f"Bỏ '{c}': giá trị đầu kỳ ≤ 0 nên không chuẩn hóa về 100 được (hãy dùng Z-score hoặc Giá trị gốc).")
                continue
            out[c] = df[c] / base * 100
    elif mode == MODE_Z:
        for c in df.columns:
            s = df[c]
            sd = float(s.std())
            if not np.isfinite(sd) or sd == 0:
                warns.append(f"Bỏ '{c}': không đổi trong khoảng đã chọn.")
                continue
            out[c] = (s - float(s.mean())) / sd
    return pd.DataFrame(out), warns


def auto_left_axis(df: pd.DataFrame) -> list:
    """Chuỗi nào cùng bậc độ lớn với chuỗi đầu tiên thì để trục trái, còn lại trục phải (dùng cho Giá trị gốc)."""
    if df.empty:
        return []
    med = df.abs().median()
    ref = med.iloc[0]
    if not np.isfinite(ref) or ref == 0:
        return [df.columns[0]]
    return [c for c in df.columns if np.isfinite(med[c]) and 0.2 <= med[c] / ref <= 5]


# ----------------------------------------------------------------------------
# Tỷ số / chênh lệch
# ----------------------------------------------------------------------------
def ratio(a: pd.Series, b: pd.Series) -> pd.Series:
    df = pd.concat([a, b], axis=1).dropna()
    if df.empty:
        return pd.Series(dtype=float)
    r = df.iloc[:, 0] / df.iloc[:, 1].where(df.iloc[:, 1] > 0)
    return r.replace([np.inf, -np.inf], np.nan).dropna()


def spread(a: pd.Series, b: pd.Series) -> pd.Series:
    df = pd.concat([a, b], axis=1).dropna()
    return (df.iloc[:, 0] - df.iloc[:, 1]) if not df.empty else pd.Series(dtype=float)


def describe_level(s: pd.Series) -> dict:
    """Giá trị hiện tại, trung bình, phân vị (0-100) của giá trị hiện tại trong chính chuỗi."""
    s = s.dropna()
    if s.empty:
        return {}
    last = float(s.iloc[-1])
    return {"last": last, "mean": float(s.mean()), "min": float(s.min()), "max": float(s.max()),
            "pct_rank": float((s <= last).mean() * 100)}


# ----------------------------------------------------------------------------
# Tương quan
# ----------------------------------------------------------------------------
def corr_frequency(freqs: list, requested: str = "Ngày") -> tuple[str, str | None]:
    """Chọn nhịp tính tương quan. Chuỗi tháng/năm kéo dài ra ngày sẽ cho lợi suất 0 giả → bắt buộc dùng nhịp thích hợp."""
    f = set(freqs)
    if f & {"M", "Q", "Y"}:
        return "Tháng", "Có chuỗi theo tháng/quý/năm nên tương quan được tính trên thay đổi theo THÁNG (ít điểm, chỉ mang tính tham khảo)."
    if "W" in f and requested == "Ngày":
        return "Tuần", "Có chuỗi theo tuần (trái phiếu) nên tương quan được tính trên thay đổi theo TUẦN."
    return requested, None


def changes(df: pd.DataFrame, kinds: dict, freq: str) -> pd.DataFrame:
    """Thay đổi theo kỳ: giá → % thay đổi, lãi suất/lợi suất → thay đổi tuyệt đối (điểm %)."""
    if freq == "Tuần":
        d = df.resample("W-FRI").last()
    elif freq == "Tháng":
        d = df.resample("ME").last()
    else:
        d = df
    out = {}
    for c in d.columns:
        s = d[c]
        out[c] = s.diff() if kinds.get(c) == KIND_RATE else s.pct_change(fill_method=None)
    return pd.DataFrame(out).replace([np.inf, -np.inf], np.nan)


def rolling_corr(ch: pd.DataFrame, base: str, window: int, lead: int = 0) -> pd.DataFrame:
    """Tương quan trượt của `base` với từng chuỗi còn lại. lead=k: chuỗi so sánh đi trước base k kỳ (dịch xuống k hàng)."""
    out = {}
    for c in ch.columns:
        if c == base:
            continue
        other = ch[c].shift(lead) if lead else ch[c]
        out[c] = ch[base].rolling(window, min_periods=max(5, window // 2)).corr(other)
    return pd.DataFrame(out).dropna(how="all")


def corr_matrix(ch: pd.DataFrame) -> pd.DataFrame:
    return ch.corr(min_periods=10)


# ----------------------------------------------------------------------------
# Bảng hiệu suất
# ----------------------------------------------------------------------------
def perf(s: pd.Series, kind: str, freq: str) -> dict:
    """Thay đổi theo mốc lịch tính từ điểm cuối. Giá: % ; lãi suất: điểm %."""
    s = s.dropna()
    if len(s) < 2:
        return {}
    last, d = float(s.iloc[-1]), s.index[-1]

    def chg(base):
        if base is None or not np.isfinite(base):
            return None
        return (last - float(base)) if kind == KIND_RATE else ((last / float(base) - 1) * 100 if float(base) else None)

    def back(off):
        x = s[s.index <= d - off]
        return x.iloc[-1] if len(x) else None

    ytd = s[s.index < pd.Timestamp(d.year, 1, 1)]
    return {"Giá trị": last,
            "1 ngày": chg(s.iloc[-2]) if freq == "D" else None,
            "1 tuần": chg(back(pd.Timedelta(days=7))),
            "1 tháng": chg(back(pd.DateOffset(months=1))),
            "YTD": chg(ytd.iloc[-1] if len(ytd) else None),
            "1 năm": chg(back(pd.DateOffset(years=1))),
            "Đến ngày": d.strftime("%d/%m/%Y"),
            "Đơn vị Δ": "điểm %" if kind == KIND_RATE else "%"}


def window_return(s: pd.Series, kind: str) -> float | None:
    s = s.dropna()
    if len(s) < 2:
        return None
    a, b = float(s.iloc[0]), float(s.iloc[-1])
    if kind == KIND_RATE:
        return b - a
    return (b / a - 1) * 100 if a > 0 else None
