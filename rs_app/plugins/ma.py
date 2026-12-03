"""Trung bình động: SMA, EMA, Bollinger Bands."""
import numpy as np
import pandas as pd

from src.indicators import indicator


@indicator("sma", "SMA", category="Xu hướng", placement="overlay", params={"period": (20, 2, 500, 1, "Chu kỳ")},
           colors=["#2962FF"], desc="Trung bình động đơn giản của giá đóng cửa.")
def sma(df, vn, period):
    return df["close"].rolling(period).mean()


@indicator("ema", "EMA", category="Xu hướng", placement="overlay", params={"period": (20, 2, 500, 1, "Chu kỳ")},
           colors=["#F59E0B"], desc="Trung bình động hàm mũ, nhạy hơn SMA với giá gần đây.")
def ema(df, vn, period):
    return df["close"].ewm(span=period, adjust=False, min_periods=period).mean()


@indicator("bb", "Bollinger Bands", category="Biến động", placement="overlay",
           params={"period": (20, 2, 200, 1, "Chu kỳ"), "mult": (2, 0.5, 5, 0.5, "Số độ lệch chuẩn")},
           colors=["#2962FF", "#FF6D00", "#2962FF"], widths=[1.4, 1.4, 1.4], fills=(("Trên", "Dưới"),),
           desc="Dải trên/dưới cách đường giữa k độ lệch chuẩn, có nền tô giữa hai dải. Chỉnh màu từng đường trong cài đặt.")
def bollinger(df, vn, period, mult):
    mid = df["close"].rolling(period).mean()
    sd = df["close"].rolling(period).std()
    return {"Trên": mid + mult * sd, "Giữa": mid, "Dưới": mid - mult * sd}


def _wma(s, n):
    w = np.arange(1, n + 1, dtype=float)
    return s.rolling(n).apply(lambda x: float(np.dot(x, w) / w.sum()), raw=True)


@indicator("wma", "WMA", category="Xu hướng", placement="overlay", params={"period": (20, 2, 300, 1, "Chu kỳ")},
           colors=["#00ACC1"], desc="Trung bình động có trọng số: phiên gần nhất nặng nhất.")
def wma(df, vn, period):
    return _wma(df["close"], period)


@indicator("hma", "Hull MA", category="Xu hướng", placement="overlay", params={"period": (21, 4, 300, 1, "Chu kỳ")},
           colors=["#E91E63"], desc="Hull Moving Average: rất mượt nhưng ít trễ hơn SMA/EMA cùng chu kỳ.")
def hma(df, vn, period):
    half, root = max(period // 2, 1), max(int(round(period ** 0.5)), 1)
    raw = 2 * _wma(df["close"], half) - _wma(df["close"], period)
    return _wma(raw, root)


@indicator("ma_triple", "MA 50 / 150 / 200", category="Xu hướng", placement="overlay",
           params={"p1": (50, 2, 500, 1, "MA ngắn"), "p2": (150, 2, 500, 1, "MA vừa"), "p3": (200, 2, 500, 1, "MA dài")},
           colors=["#2962FF", "#FF9800", "#F23645"], widths=[2, 2, 2],
           label_params=("p1", "p2", "p3"), desc="Ba đường trung bình động (SMA) cùng lúc, mặc định 50, 150, 200 phiên.")
def ma_triple(df, vn, p1, p2, p3):
    c = df["close"]
    return {f"MA {p1}": c.rolling(p1).mean(), f"MA {p2}": c.rolling(p2).mean(), f"MA {p3}": c.rolling(p3).mean()}
