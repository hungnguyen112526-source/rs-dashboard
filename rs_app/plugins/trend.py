"""Chỉ báo cần trạng thái (vòng lặp) hoặc dữ liệu VN-Index: SuperTrend, đường RS so với VN-Index."""
import numpy as np
import pandas as pd

from src.indicators import indicator


@indicator("supertrend", "SuperTrend", category="Xu hướng", placement="overlay",
           params={"period": (10, 2, 100, 1, "ATR (phiên)"), "mult": (3, 0.5, 10, 0.5, "Hệ số")},
           colors=["#16a34a", "#dc2626"], desc="Đường theo xu hướng dựa trên ATR: xanh khi tăng, đỏ khi giảm.")
def supertrend(df, vn, period, mult):
    h, l, c = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    n = len(c)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    atr = pd.Series(tr, index=df.index).ewm(alpha=1 / period, adjust=False, min_periods=period).mean().to_numpy()
    mid = (h + l) / 2
    ub, lb = mid + mult * atr, mid - mult * atr
    fub, flb, st, up = ub.copy(), lb.copy(), np.full(n, np.nan), np.full(n, True)
    for i in range(1, n):
        if np.isnan(atr[i]):
            continue
        fub[i] = ub[i] if (ub[i] < fub[i - 1] or c[i - 1] > fub[i - 1] or np.isnan(fub[i - 1])) else fub[i - 1]
        flb[i] = lb[i] if (lb[i] > flb[i - 1] or c[i - 1] < flb[i - 1] or np.isnan(flb[i - 1])) else flb[i - 1]
        if np.isnan(st[i - 1]):
            up[i] = c[i] >= mid[i]                 # phiên đầu tiên có ATR: chọn hướng theo vị trí giá
        elif st[i - 1] == fub[i - 1]:              # đang giảm: lên khi giá đóng cửa vượt dải trên
            up[i] = c[i] > fub[i]
        else:                                      # đang tăng: giảm khi giá đóng cửa thủng dải dưới
            up[i] = c[i] >= flb[i]
        st[i] = flb[i] if up[i] else fub[i]
    s = pd.Series(st, index=df.index)
    return {"ST tăng": s.where(up), "ST giảm": s.where(~up)}


@indicator("rs_line", "RS so với VN-Index", category="Sức mạnh tương đối", placement="pane", needs_vnindex=True,
           params={"base": (100, 1, 1000, 1, "Mốc gốc")}, colors=["#00B8A9"],
           desc="Giá / VN-Index, quy về mốc gốc tại phiên đầu. Đường đi lên = mạnh hơn thị trường.")
def rs_line(df, vn, base):
    r = (df["close"] / vn).dropna()
    return r / r.iloc[0] * base


from src.indicators import Result   # noqa: E402


@indicator("adx", "ADX / DMI", category="Xu hướng", placement="pane", params={"period": (14, 2, 100, 1, "Chu kỳ")},
           colors=["#F59E0B", "#22C55E", "#EF4444"], levels=(20, 40),
           desc="ADX đo độ mạnh của xu hướng (trên 20–25 là có xu hướng); +DI và −DI cho biết bên mua hay bán đang chiếm ưu thế.")
def adx(df, vn, period):
    h, l, c = df["high"], df["low"], df["close"]
    up, dn = h.diff(), -l.diff()
    plus = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    minus = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    a = 1.0 / period
    atr = tr.ewm(alpha=a, adjust=False, min_periods=period).mean()
    pdi = 100 * plus.ewm(alpha=a, adjust=False, min_periods=period).mean() / atr
    mdi = 100 * minus.ewm(alpha=a, adjust=False, min_periods=period).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return {"ADX": dx.ewm(alpha=a, adjust=False, min_periods=period).mean(), "+DI": pdi, "−DI": mdi}


@indicator("ichimoku", "Ichimoku Cloud", category="Xu hướng", placement="overlay",
           params={"tenkan": (9, 2, 100, 1, "Tenkan"), "kijun": (26, 2, 200, 1, "Kijun"),
                   "senkou": (52, 2, 300, 1, "Senkou B"), "shift": (26, 1, 100, 1, "Dịch mây/Chikou")},
           colors=["#2962FF", "#B71C1C", "#22C55E", "#EF4444", "#9C27B0"], widths=[1.3, 1.3, 1, 1, 1.2],
           label_params=("tenkan", "kijun", "senkou"),
           desc="Ichimoku Kinko Hyo: đường chuyển đổi/cơ sở, mây Senkou (xanh khi A trên B) và đường trễ Chikou. "
                "Phần mây dự phóng vượt quá nến cuối không được vẽ.")
def ichimoku(df, vn, tenkan, kijun, senkou, shift):
    h, l, c = df["high"], df["low"], df["close"]
    mid = lambda n: (h.rolling(n).max() + l.rolling(n).min()) / 2
    t, k = mid(tenkan), mid(kijun)
    a = ((t + k) / 2).shift(shift)
    b = mid(senkou).shift(shift)
    return Result(lines={"Tenkan": t, "Kijun": k, "Senkou A": a, "Senkou B": b, "Chikou": c.shift(-shift)},
                  fills=[{"a": "Senkou A", "b": "Senkou B", "up": "rgba(34,197,94,.16)", "down": "rgba(239,68,68,.16)",
                          "color": "rgba(34,197,94,.16)"}])


@indicator("psar", "Parabolic SAR", category="Xu hướng", placement="overlay",
           params={"start": (0.02, 0.005, 0.1, 0.005, "Gia tốc đầu"), "inc": (0.02, 0.005, 0.1, 0.005, "Bước tăng"),
                   "maxaf": (0.2, 0.05, 0.5, 0.05, "Gia tốc tối đa")},
           colors=["#22C55E", "#EF4444"], line_styles=["dots", "dots"], label_params=(),
           desc="Chấm SAR: chấm dưới giá (xanh) là xu hướng tăng, chấm trên giá (đỏ) là xu hướng giảm; đổi phía là tín hiệu đảo chiều.")
def psar(df, vn, start, inc, maxaf):
    h, l = df["high"].to_numpy(float), df["low"].to_numpy(float)
    n = len(df)
    sar, bull = np.full(n, np.nan), np.zeros(n, bool)
    if n < 3:
        return pd.Series(sar, index=df.index)
    up = df["close"].iloc[1] >= df["close"].iloc[0]
    af, ep = start, (h[0] if up else l[0])
    sar[0], bull[0] = (l[0] if up else h[0]), up
    for i in range(1, n):
        s = sar[i - 1] + af * (ep - sar[i - 1])
        if up:
            s = min(s, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
            if l[i] < s:
                up, s, ep, af = False, ep, l[i], start
            elif h[i] > ep:
                ep, af = h[i], min(af + inc, maxaf)
        else:
            s = max(s, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
            if h[i] > s:
                up, s, ep, af = True, ep, h[i], start
            elif l[i] < ep:
                ep, af = l[i], min(af + inc, maxaf)
        sar[i], bull[i] = s, up
    s = pd.Series(sar, index=df.index)
    b = pd.Series(bull, index=df.index)
    return {"SAR tăng": s.where(b), "SAR giảm": s.where(~b)}


@indicator("mansfield", "Mansfield RS", category="Sức mạnh tương đối", placement="pane", needs_vnindex=True,
           params={"period": (100, 10, 500, 1, "Chu kỳ")}, colors=["#00B8A9"], levels=(0,),
           desc="Sức mạnh tương đối Mansfield: (Giá/VN-Index) so với trung bình của chính nó. Trên 0 là mạnh hơn thị trường.")
def mansfield(df, vn, period):
    rs = df["close"] / vn
    return (rs / rs.rolling(period).mean() - 1) * 100
