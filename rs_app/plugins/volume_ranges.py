"""Volume Ranges: tô màu cột khối lượng theo mức so với trung bình khối lượng.

Viết lại từ công thức toán học (không sao chép mã nguồn của bất kỳ script nào).

Gọi V là khối lượng, MA là trung bình khối lượng n phiên (mặc định SMA 30). Bốn ngưỡng = hệ số × MA
(mặc định 0,5 · 1,0 · 1,5 · 3,0). Quy tắc tô màu cột:

    V <  0,5×MA          -> đỏ        (rất thấp)
    0,5×MA <= V < 1,5×MA -> xanh lá   (trung bình)
    1,5×MA <= V < 3,0×MA -> cam       (cao)
    V >= 3,0×MA          -> xanh dương (cực đại / đột biến)

Ngưỡng 1,0×MA chỉ là đường tham chiếu, không tham gia tô màu. Chỉ báo vẽ thẳng vào khung khối lượng của biểu đồ và thay cột KL/TB5/TB20 mặc định khi đang bật (tắt bằng biểu tượng
con mắt để trở lại khung mặc định). Hai vùng tô nền: từ đáy lên ngưỡng 1,5× (nâu/cam)
và lên ngưỡng 3,0× (xanh navy), đúng như chỉ báo gốc trên TradingView. Các phiên đầu chưa đủ n nến để tính MA
được vẽ bằng cột xám.
"""
import numpy as np
import pandas as pd

from src.indicators import Choice, Num, indicator

RED, GREEN, ORANGE, BLUE, GRAY = "#F23645", "#26A65B", "#F59E0B", "#2196F3", "#787B86"
MA_TYPES = ("SMA", "EMA", "WMA", "RMA")


def _g(x: float) -> str:
    """0.5 -> '0,5' (hiển thị kiểu Việt Nam, bỏ số 0 thừa)."""
    return f"{x:g}".replace(".", ",")


def moving_average(v: pd.Series, n: int, kind: str = "SMA") -> pd.Series:
    """Trung bình khối lượng. Chuỗi có NaN trước khi đủ n nến (không đoán giá trị cho các phiên đầu)."""
    v = v.astype(float)
    if kind == "EMA":                      # như ta.ema của Pine: hạt giống là giá trị đầu, hệ số 2/(n+1)
        return v.ewm(span=n, adjust=False, min_periods=n).mean()
    if kind == "WMA":                      # trọng số 1..n, nến mới nhất nặng nhất
        w = np.arange(1, n + 1, dtype=float)
        return v.rolling(n).apply(lambda x: float(np.dot(x, w) / w.sum()), raw=True)
    if kind == "RMA":                      # như ta.rma của Pine: hạt giống là SMA(n) tại nến thứ n, hệ số 1/n
        sma = v.rolling(n).mean().to_numpy()
        arr = v.to_numpy()
        out = np.full(len(arr), np.nan)
        first = next((i for i in range(len(arr)) if not np.isnan(sma[i])), None)
        if first is None:
            return pd.Series(out, index=v.index)
        out[first] = sma[first]
        a = 1.0 / n
        for i in range(first + 1, len(arr)):
            x = arr[i]
            out[i] = out[i - 1] if np.isnan(x) else a * x + (1 - a) * out[i - 1]
        return pd.Series(out, index=v.index)
    return v.rolling(n).mean()             # SMA


def classify(v: pd.Series, ma: pd.Series, low: float, high: float, ext: float) -> pd.Series:
    """Mã vùng cho từng nến: 0=rất thấp, 1=trung bình, 2=cao, 3=cực đại, -1=chưa có MA/thiếu khối lượng."""
    lo, hi, ex = ma * low, ma * high, ma * ext
    code = np.select([v < lo, v < hi, v < ex], [0, 1, 2], default=3).astype(float)
    code[(ma.isna() | v.isna()).to_numpy()] = -1
    return pd.Series(code, index=v.index)


@indicator(
    "volume_ranges", "Volume Ranges", category="Khối lượng", placement="volume",
    desc="Cột khối lượng đổi màu theo mức so với trung bình: đỏ (rất thấp) · xanh lá (trung bình) · cam (cao) · xanh dương "
         "(đột biến), kèm bốn đường ngưỡng và hai vùng tô nền.",
    params={
        "length": Num(30, 2, 500, 1, "Chu kỳ trung bình", "Trung bình"),
        "ma_type": Choice("SMA", MA_TYPES, "Loại trung bình", "Trung bình"),
        "low": Num(0.5, 0.05, 10, 0.05, "Ngưỡng thấp (× MA)", "Ngưỡng"),
        "mid": Num(1.0, 0.05, 10, 0.05, "Ngưỡng tham chiếu (× MA)", "Ngưỡng"),
        "high": Num(1.5, 0.05, 10, 0.05, "Ngưỡng cao (× MA)", "Ngưỡng"),
        "ext": Num(3.0, 0.05, 20, 0.05, "Ngưỡng cực đại (× MA)", "Ngưỡng"),
    },
    colors=[BLUE, ORANGE, RED, GREEN, ORANGE, BLUE, GRAY, RED, GREEN],
    widths=[1, 1, 1, 1, 1, 1, 1, 1, 1],
    hist_solid=("KL rất thấp", "KL trung bình", "KL cao", "KL đột biến", "KL chưa đủ MA"),
    areas=("Ngưỡng cực đại", "Ngưỡng cao"),
    labels=("Ngưỡng cực đại", "Ngưỡng cao", "Ngưỡng tham chiếu", "Ngưỡng thấp",
            "KL rất thấp", "KL trung bình", "KL cao", "KL đột biến"),
    label_params=("length",),
)
def volume_ranges(df, vn, length, ma_type, low, mid, high, ext):
    v = df["volume"].astype(float)
    ma = moving_average(v, int(length), ma_type)
    high = max(high, low)               # giữ đúng thứ tự thấp <= cao <= cực đại để quy tắc tô màu có nghĩa
    ext = max(ext, high)
    code = classify(v, ma, low, high, ext)

    def band(k):
        return v.where(code == k)

    nan = pd.Series(np.nan, index=df.index)
    # Thứ tự khai báo = thứ tự vẽ (sau nằm trên): vùng tô nền -> cột -> đường ngưỡng mảnh
    return {
        "Ngưỡng cực đại": ma * ext,
        "Ngưỡng cao": ma * high,
        "KL rất thấp": band(0),
        "KL trung bình": band(1),
        "KL cao": band(2),
        "KL đột biến": band(3),
        "KL chưa đủ MA": v.where(code == -1) if ma.isna().any() else nan,
        "Ngưỡng thấp": ma * low,
        "Ngưỡng tham chiếu": ma * mid,
    }
