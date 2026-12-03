"""Danh mục chuỗi thị trường dùng chung cho trang Liên thị trường và trang So sánh.

Gom dữ liệu từ nhiều file (trái phiếu, chỉ số thế giới, vĩ mô/hàng hoá/tỷ giá, VN-Index, ngành và mã Việt Nam)
thành một Catalog duy nhất: mỗi chuỗi có khoá, nhãn, nhóm, tần suất, loại (level/rate) và một pd.Series giá đóng cửa.

Module này KHÔNG phụ thuộc streamlit (dễ kiểm thử). Quy ước khoá:
  bond:US10Y   world:SPX   macro:DXY   vn:VNINDEX   ind:<tên ngành>   ind:ALL   stk:<mã>
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

# Thứ tự nhóm hiển thị
CAT_BOND, CAT_EQUITY, CAT_COMMODITY, CAT_FX = "Trái phiếu", "Cổ phiếu", "Hàng hóa", "Tiền tệ"
CAT_VN_IND, CAT_VN_STK, CAT_MACRO = "Ngành VN", "Mã VN", "Vĩ mô"
CATS = [CAT_BOND, CAT_EQUITY, CAT_COMMODITY, CAT_FX, CAT_VN_IND, CAT_VN_STK, CAT_MACRO]

# kind: "level" = giá/chỉ số (đổi theo %), "rate" = lợi suất/lãi suất/tỷ lệ % (đổi theo điểm %)
KIND_LEVEL, KIND_RATE = "level", "rate"

# freq: D ngày, W tuần, M tháng, Q quý, Y năm
_MACRO_FREQ = {"daily": "D", "weekly": "W", "monthly": "M", "quarterly": "Q", "yearly": "Y"}

# Phân loại các series trong macro_data.json
COMMODITY_KEYS = {"GOLD_WORLD", "BRENT_OIL", "WTI_OIL", "SILVER", "COPPER", "NATGAS", "COFFEE", "SUGAR", "RICE", "SOYBEAN"}
FX_KEYS = {"DXY", "EUR/USD", "USD/JPY", "GBP/USD", "USD/CAD", "USD/SEK", "USD/CHF", "USDVND"}
SKIP_MACRO_KEYS = {"US10Y"}      # trùng với trái phiếu TradingView (bond:US10Y); chọn 1 nguồn cho khớp các nước khác
RATE_MACRO_KEYS = {"FedFunds", "FedTargetUpper", "FedTargetLower", "CPI_US", "PCE", "CPI_VN", "YIELD_SPREAD_10Y2Y",
                   "INFLATION_EXPECTATION", "GDP_VN", "UNEMPLOYMENT_VN", "M2_GROWTH_VN", "INDPROD_VN", "EXPORT_VN",
                   "IMPORT_VN", "CURRENT_ACCOUNT_VN"}

BOND_TENORS = (("series_2y", "2Y"), ("series_10y", "10Y"), ("series", "30Y"))
MAX_DAILY_RET = 0.15     # kẹp lợi suất ngày khi dựng chỉ số ngành (chống nến lỗi/ chưa điều chỉnh)


@dataclass
class Meta:
    key: str
    label: str
    cat: str
    sub: str = ""            # khu vực / nhóm con
    freq: str = "D"
    kind: str = KIND_LEVEL
    source: str = ""

    @property
    def full_label(self) -> str:
        return f"{self.cat} · {self.label}"


@dataclass
class Catalog:
    meta: dict = field(default_factory=dict)         # key -> Meta
    _series: dict = field(default_factory=dict)      # key -> pd.Series (đã nạp sẵn)
    _pivot: pd.DataFrame | None = None               # close theo ngày × mã (cho stk:)

    def keys(self, cat: str | None = None) -> list:
        return [k for k, m in self.meta.items() if cat is None or m.cat == cat]

    def get(self, key: str) -> pd.Series:
        """Chuỗi giá đóng cửa (index = ngày, đã sắp xếp, không trùng). Rỗng nếu không có."""
        if key in self._series:
            return self._series[key]
        if key.startswith("stk:") and self._pivot is not None:
            t = key[4:]
            if t in self._pivot.columns:
                return self._pivot[t].dropna().astype(float)
        return pd.Series(dtype=float)

    def label(self, key: str) -> str:
        m = self.meta.get(key)
        return m.label if m else key

    def full_label(self, key: str) -> str:
        m = self.meta.get(key)
        return m.full_label if m else key

    def resolve(self, wanted: list) -> list:
        """Đổi danh sách khoá (có thể là mẫu 'ind:Ngân hàng') thành các khoá có thật; bỏ khoá không tồn tại."""
        out = []
        for k in wanted:
            if k in self.meta:
                out.append(k)
            elif k.endswith("*"):                     # mẫu tiền tố: 'ind:Ngân hàng*'
                hit = [x for x in self.meta if x.startswith(k[:-1])]
                if hit:
                    out.append(hit[0])
        return list(dict.fromkeys(out))


def _clean(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce").dropna()
    s.index = pd.to_datetime(s.index, errors="coerce")
    s = s[s.index.notna()]
    s.index = s.index.tz_localize(None) if s.index.tz is not None else s.index
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s.astype(float)


def _from_pairs(rows, close_idx: int = 1) -> pd.Series:
    """rows: [[date, ..., close]]; close_idx=-1 lấy cột cuối nếu là nến OHLC."""
    idx, val = [], []
    for r in rows or []:
        if r is None or len(r) < 2 or r[close_idx if close_idx >= 0 else -1] is None:
            continue
        idx.append(r[0])
        val.append(r[close_idx if close_idx >= 0 else -1])
    return _clean(pd.Series(val, index=idx, dtype="object")) if idx else pd.Series(dtype=float)


def build_industry_indices(stocks: pd.DataFrame, ind_col: str = "industry") -> dict:
    """Chỉ số ngành tự tính: trung bình cộng lợi suất ngày của các mã trong ngành (trọng số bằng nhau), gốc 100.
    Trả {tên ngành: Series}; thêm khoá '__ALL__' cho toàn bộ thị trường. Cần cột date, ticker, close, industry."""
    need = {"date", "ticker", "close", ind_col}
    if stocks is None or stocks.empty or not need <= set(stocks.columns):
        return {}
    d = stocks[["date", "ticker", "close"]].copy()
    d["date"] = pd.to_datetime(d["date"]).dt.normalize()
    piv = d.pivot_table(index="date", columns="ticker", values="close", aggfunc="last").sort_index()
    ret = piv.pct_change(fill_method=None).clip(-MAX_DAILY_RET, MAX_DAILY_RET)
    ind_map = stocks.drop_duplicates("ticker").set_index("ticker")[ind_col].dropna().to_dict()
    out = {}

    def _idx(cols):
        r = ret[cols]
        n = r.notna().sum(axis=1)
        m = r.mean(axis=1, skipna=True)
        m = m[n > 0]
        if m.empty:
            return None
        s = (1 + m).cumprod() * 100
        first = pd.Series([100.0], index=[m.index[0] - pd.Timedelta(days=1)])
        return pd.concat([first, s])

    for name in sorted(set(ind_map.values())):
        cols = [t for t, g in ind_map.items() if g == name and t in ret.columns]
        if cols:
            s = _idx(cols)
            if s is not None and len(s) > 5:
                out[name] = s
    allc = [t for t in ind_map if t in ret.columns]
    if allc:
        s = _idx(allc)
        if s is not None:
            out["__ALL__"] = s
    return out


def build_catalog(macro=None, bonds=None, world=None, vnindex: pd.DataFrame | None = None,
                  stocks: pd.DataFrame | None = None) -> Catalog:
    cat = Catalog()

    def add(meta: Meta, s: pd.Series):
        if s is not None and len(s) >= 2:
            cat.meta[meta.key] = meta
            cat._series[meta.key] = s

    # --- Trái phiếu (TradingView, theo tuần) ---
    for field_name, tenor in BOND_TENORS:
        for k, v in ((bonds or {}).get(field_name) or {}).items():
            add(Meta(f"bond:{k}", f"TPCP {tenor} {v.get('label', k)}", CAT_BOND, sub=tenor, freq="W",
                     kind=KIND_RATE, source="TradingView"), _from_pairs(v.get("data")))

    # --- Cổ phiếu thế giới (TradingView, nến ngày) + VN-Index ---
    for k, v in ((world or {}).get("indices") or {}).items():
        add(Meta(f"world:{k}", v.get("label", k), CAT_EQUITY, sub=v.get("region", "Khác"), freq="D",
                 kind=KIND_LEVEL, source="TradingView"), _from_pairs(v.get("data"), -1))
    if vnindex is not None and not vnindex.empty:
        g = vnindex[vnindex["ticker"] == "VNINDEX"] if "ticker" in vnindex.columns else vnindex
        if {"date", "close"} <= set(g.columns):
            s = _clean(pd.Series(g["close"].values, index=pd.to_datetime(g["date"]).dt.normalize()))
            add(Meta("vn:VNINDEX", "VN-Index", CAT_EQUITY, sub="Việt Nam", freq="D", source="Dashboard"), s)

    # --- Vĩ mô / hàng hoá / tiền tệ (macro_data.json) ---
    for k, e in ((macro or {}).get("series") or {}).items():
        if k in SKIP_MACRO_KEYS:
            continue
        vals = e.get("values") or []
        if not vals:
            continue
        s = _from_pairs(vals, -1)
        freq = _MACRO_FREQ.get(e.get("freq"), "D")
        label = e.get("label", k)
        if k in COMMODITY_KEYS or e.get("group") == "Hàng hóa":
            add(Meta(f"macro:{k}", label, CAT_COMMODITY, sub="Hàng hóa", freq=freq, source="yfinance"), s)
        elif k in FX_KEYS or e.get("group") == "Tỷ giá & Dollar":
            add(Meta(f"macro:{k}", label, CAT_FX, sub="Tỷ giá", freq=freq, source="yfinance"), s)
        else:
            kind = KIND_RATE if k in RATE_MACRO_KEYS else KIND_LEVEL
            add(Meta(f"macro:{k}", label, CAT_MACRO, sub=e.get("group", "Vĩ mô"), freq=freq, kind=kind,
                     source="FRED / World Bank"), s)

    # --- Ngành và mã Việt Nam ---
    if stocks is not None and not stocks.empty:
        for name, s in build_industry_indices(stocks).items():
            if name == "__ALL__":
                add(Meta("ind:ALL", "Toàn thị trường (TB các mã)", CAT_VN_IND, sub="Việt Nam", freq="D",
                         source="Tự tính"), _clean(s))
            else:
                add(Meta(f"ind:{name}", name, CAT_VN_IND, sub="Ngành", freq="D", source="Tự tính"), _clean(s))
        d = stocks[["date", "ticker", "close"]].copy()
        d["date"] = pd.to_datetime(d["date"]).dt.normalize()
        cat._pivot = d.pivot_table(index="date", columns="ticker", values="close", aggfunc="last").sort_index()
        ind_map = stocks.drop_duplicates("ticker").set_index("ticker")["industry"].to_dict() \
            if "industry" in stocks.columns else {}
        for t in sorted(cat._pivot.columns):
            if cat._pivot[t].notna().sum() >= 2:
                cat.meta[f"stk:{t}"] = Meta(f"stk:{t}", t, CAT_VN_STK, sub=str(ind_map.get(t, "")), freq="D",
                                            source="Dashboard")
    return cat
