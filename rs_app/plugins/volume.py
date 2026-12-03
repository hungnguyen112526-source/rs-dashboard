"""Chỉ báo khối lượng và dòng tiền: OBV, CMF, MFI, A/D, VWAP trượt."""
import numpy as np
import pandas as pd

from src.indicators import indicator


@indicator("obv", "OBV", category="Khối lượng", placement="pane", colors=["#2962FF"],
           desc="On-Balance Volume: cộng khối lượng phiên tăng, trừ khối lượng phiên giảm. Đường đi lên cùng giá là dòng tiền xác nhận xu hướng.")
def obv(df, vn):
    return (np.sign(df["close"].diff().fillna(0)) * df["volume"]).cumsum()


@indicator("cmf", "Chaikin Money Flow", category="Khối lượng", placement="pane", params={"period": (20, 2, 200, 1, "Chu kỳ")},
           colors=["#43A047"], levels=(0,), desc="Dòng tiền Chaikin: dương là lực mua chiếm ưu thế, âm là lực bán (−1 đến +1).")
def cmf(df, vn, period):
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    mfv = ((df["close"] - df["low"]) - (df["high"] - df["close"])) / rng * df["volume"]
    return mfv.rolling(period).sum() / df["volume"].rolling(period).sum().replace(0, np.nan)


@indicator("mfi", "MFI", category="Khối lượng", placement="pane", params={"period": (14, 2, 100, 1, "Chu kỳ")},
           colors=["#9C27B0"], levels=(20, 80),
           desc="Money Flow Index: giống RSI nhưng có khối lượng. Trên 80 quá mua, dưới 20 quá bán.")
def mfi(df, vn, period):
    tp = (df["high"] + df["low"] + df["close"]) / 3
    flow = tp * df["volume"]
    pos = flow.where(tp.diff() > 0, 0.0).rolling(period).sum()
    neg = flow.where(tp.diff() < 0, 0.0).rolling(period).sum()
    return 100 - 100 / (1 + pos / neg.replace(0, np.nan))


@indicator("adline", "Accumulation/Distribution", category="Khối lượng", placement="pane", colors=["#F59E0B"],
           desc="Đường tích luỹ/phân phối: cộng dồn dòng tiền theo vị trí giá đóng cửa trong biên độ phiên.")
def adline(df, vn):
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    return (((df["close"] - df["low"]) - (df["high"] - df["close"])) / rng * df["volume"]).fillna(0).cumsum()


@indicator("vwap", "VWAP trượt", category="Khối lượng", placement="overlay", params={"period": (20, 2, 250, 1, "Chu kỳ")},
           colors=["#FF6D00"], desc="Giá trung bình gia quyền theo khối lượng trong n phiên gần nhất.")
def vwap(df, vn, period):
    tp = (df["high"] + df["low"] + df["close"]) / 3
    return (tp * df["volume"]).rolling(period).sum() / df["volume"].rolling(period).sum().replace(0, np.nan)
