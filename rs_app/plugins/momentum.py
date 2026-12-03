"""Động lượng: RSI, MACD."""
import numpy as np
import pandas as pd

from src.indicators import indicator


@indicator("rsi", "RSI", category="Động lượng", placement="pane", params={"period": (14, 2, 100, 1, "Chu kỳ")},
           colors=["#7E57C2"], levels=(30, 70), desc="Chỉ số sức mạnh tương đối (Wilder), vùng 30/70.")
def rsi(df, vn, period):
    d = df["close"].diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    return 100 - 100 / (1 + up / dn.where(dn != 0))


@indicator("macd", "MACD", category="Động lượng", placement="pane", hist=("Histogram",),
           params={"fast": (12, 2, 100, 1, "EMA nhanh"), "slow": (26, 3, 200, 1, "EMA chậm"), "signal": (9, 2, 50, 1, "Tín hiệu")},
           colors=["#2962FF", "#FF6D00", "#888888"], desc="Hiệu hai EMA, đường tín hiệu và histogram.")
def macd(df, vn, fast, slow, signal):
    if fast >= slow:
        raise ValueError("EMA nhanh phải nhỏ hơn EMA chậm")
    line = (df["close"].ewm(span=fast, adjust=False, min_periods=fast).mean()
            - df["close"].ewm(span=slow, adjust=False, min_periods=slow).mean())
    sig = line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    return {"MACD": line, "Tín hiệu": sig, "Histogram": line - sig}


@indicator("stoch", "Stochastic", category="Động lượng", placement="pane",
           params={"k": (14, 2, 100, 1, "Chu kỳ %K"), "smooth": (3, 1, 20, 1, "Làm mượt %K"), "d": (3, 1, 20, 1, "Chu kỳ %D")},
           colors=["#2962FF", "#FF6D00"], levels=(20, 80),
           desc="Vị trí của giá đóng cửa trong biên độ cao–thấp n phiên (0–100). Dưới 20 là quá bán, trên 80 là quá mua.")
def stoch(df, vn, k, smooth, d):
    ll, hh = df["low"].rolling(k).min(), df["high"].rolling(k).max()
    raw = 100 * (df["close"] - ll) / (hh - ll).replace(0, np.nan)
    kk = raw.rolling(smooth).mean()
    return {"%K": kk, "%D": kk.rolling(d).mean()}


@indicator("cci", "CCI", category="Động lượng", placement="pane", params={"period": (20, 2, 200, 1, "Chu kỳ")},
           colors=["#9C27B0"], levels=(-100, 100),
           desc="Commodity Channel Index: độ lệch của giá điển hình so với trung bình. Vượt ±100 là biến động mạnh.")
def cci(df, vn, period):
    tp = (df["high"] + df["low"] + df["close"]) / 3
    ma = tp.rolling(period).mean()
    mad = tp.rolling(period).apply(lambda x: float(np.abs(x - x.mean()).mean()), raw=True)
    return (tp - ma) / (0.015 * mad.replace(0, np.nan))


@indicator("willr", "Williams %R", category="Động lượng", placement="pane", params={"period": (14, 2, 100, 1, "Chu kỳ")},
           colors=["#00B8A9"], levels=(-80, -20),
           desc="Từ −100 đến 0. Trên −20 là quá mua, dưới −80 là quá bán.")
def willr(df, vn, period):
    hh, ll = df["high"].rolling(period).max(), df["low"].rolling(period).min()
    return -100 * (hh - df["close"]) / (hh - ll).replace(0, np.nan)


@indicator("roc", "ROC", category="Động lượng", placement="pane", params={"period": (12, 1, 250, 1, "Chu kỳ")},
           colors=["#43A047"], levels=(0,), desc="Tốc độ thay đổi giá: % thay đổi so với n phiên trước.")
def roc(df, vn, period):
    return (df["close"] / df["close"].shift(period) - 1) * 100


@indicator("stochrsi", "Stochastic RSI", category="Động lượng", placement="pane",
           params={"rsi": (14, 2, 100, 1, "Chu kỳ RSI"), "stoch": (14, 2, 100, 1, "Chu kỳ Stoch"),
                   "k": (3, 1, 20, 1, "Làm mượt %K"), "d": (3, 1, 20, 1, "Chu kỳ %D")},
           colors=["#2962FF", "#FF6D00"], levels=(20, 80),
           desc="Stochastic áp dụng lên RSI: nhạy hơn RSI thường, dao động 0–100.")
def stochrsi(df, vn, rsi, stoch, k, d):
    dlt = df["close"].diff()
    up = dlt.clip(lower=0).ewm(alpha=1 / rsi, adjust=False, min_periods=rsi).mean()
    dn = (-dlt.clip(upper=0)).ewm(alpha=1 / rsi, adjust=False, min_periods=rsi).mean()
    r = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    lo, hi = r.rolling(stoch).min(), r.rolling(stoch).max()
    kk = (100 * (r - lo) / (hi - lo).replace(0, np.nan)).rolling(k).mean()
    return {"%K": kk, "%D": kk.rolling(d).mean()}
