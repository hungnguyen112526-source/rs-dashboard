"""Chỉ báo biến động: ATR, Keltner, Donchian, Bollinger %B."""
import numpy as np
import pandas as pd

from src.indicators import indicator


def _atr(df, n):
    h, l, c = df["high"], df["low"], df["close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


@indicator("atr", "ATR", category="Biến động", placement="pane", params={"period": (14, 1, 100, 1, "Chu kỳ")},
           colors=["#FF6D00"], desc="Average True Range: biên độ dao động trung bình (Wilder), dùng để đặt cắt lỗ theo biến động.")
def atr(df, vn, period):
    return _atr(df, period)


@indicator("keltner", "Keltner Channel", category="Biến động", placement="overlay",
           params={"period": (20, 2, 200, 1, "Chu kỳ EMA"), "mult": (2, 0.5, 6, 0.5, "Hệ số ATR")},
           colors=["#2962FF", "#FF6D00", "#2962FF"], widths=[1.3, 1.3, 1.3], fills=(("Trên", "Dưới"),),
           desc="Dải EMA ± hệ số × ATR: dải bám sát biến động thực, ít bị giật như Bollinger.")
def keltner(df, vn, period, mult):
    mid = df["close"].ewm(span=period, adjust=False, min_periods=period).mean()
    a = _atr(df, period)
    return {"Trên": mid + mult * a, "Giữa": mid, "Dưới": mid - mult * a}


@indicator("donchian", "Donchian Channel", category="Biến động", placement="overlay", params={"period": (20, 2, 250, 1, "Chu kỳ")},
           colors=["#43A047", "#9E9E9E", "#EF4444"], widths=[1.3, 1, 1.3], fills=(("Trên", "Dưới"),),
           desc="Cao nhất và thấp nhất n phiên. Giá phá dải trên là tín hiệu breakout.")
def donchian(df, vn, period):
    up, dn = df["high"].rolling(period).max(), df["low"].rolling(period).min()
    return {"Trên": up, "Giữa": (up + dn) / 2, "Dưới": dn}


@indicator("bbpb", "Bollinger %B", category="Biến động", placement="pane",
           params={"period": (20, 2, 200, 1, "Chu kỳ"), "mult": (2, 0.5, 5, 0.5, "Số độ lệch chuẩn")},
           colors=["#2962FF"], levels=(0, 0.5, 1),
           desc="Vị trí của giá trong dải Bollinger: 0 là chạm dải dưới, 1 là chạm dải trên, ngoài 0–1 là vượt dải.")
def bbpb(df, vn, period, mult):
    m, sd = df["close"].rolling(period).mean(), df["close"].rolling(period).std()
    return (df["close"] - (m - mult * sd)) / (2 * mult * sd).replace(0, np.nan)
