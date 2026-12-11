"""Khung chỉ báo cho biểu đồ giá: chỉ báo viết bằng công thức (người dùng) và plugin Python (admin, nằm trong rs_app/plugins/).

- Một "spec" là dict nhỏ lưu theo từng người dùng (pref ``my_indicators``):
  ``{"id", "kind": "formula"|"plugin", "name", "expr", "plugin", "params", "color", "placement", "enabled"}``.
- ``compute(spec, ohlcv, vnindex)`` là điểm vào duy nhất: trả về ``Output`` gồm các đường/cột để vẽ.
- Plugin là code tin cậy do admin commit vào repo; người dùng KHÔNG nhập được code Python.
Module không import streamlit ở mức đầu (chỉ import auth khi lưu/đọc pref) nên kiểm thử được độc lập.
"""
from __future__ import annotations

import importlib.util
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from . import formula

MAX_USER_INDICATORS = 8
PLUGIN_DIR = Path(__file__).resolve().parent.parent / "plugins"
PALETTE = ["#2962FF", "#F59E0B", "#E91E63", "#00B8A9", "#9C27B0", "#FF6D00", "#43A047", "#00ACC1"]
CATEGORIES = ["Xu hướng", "Động lượng", "Biến động", "Khối lượng", "Sức mạnh tương đối", "Cấu trúc giá", "Khác"]
STYLE_NAMES = ("solid", "dashed", "dotted", "dots")      # liền · đứt · chấm nhỏ · chấm tròn (không nối)
MAX_SHAPES = 3000
_ID_RE = re.compile(r"^[a-z0-9_]{1,32}$")
_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class IndicatorError(ValueError):
    """Lỗi khi tính chỉ báo; ``str(e)`` là thông báo tiếng Việt hiện cho người dùng."""


# ---------------------------------------------------------------- Đăng ký plugin
@dataclass
class Param:
    """Tham số của plugin. kind: "num" (số), "bool" (bật/tắt), "choice" (chọn trong options), "color" (#RRGGBB).
    Plugin cũ viết tuple (mặc định, min, max, bước, nhãn) vẫn dùng được (kind="num")."""
    default: object
    min: float = 0
    max: float = 1
    step: float = 1
    label: str = ""
    kind: str = "num"
    options: tuple = ()
    group: str = ""

    @property
    def is_int(self) -> bool:
        return self.kind == "num" and all(float(x).is_integer() for x in (self.default, self.min, self.max, self.step))

    def clean(self, v):
        if self.kind == "bool":
            if isinstance(v, str):
                return v.strip().lower() in ("1", "true", "yes", "on")
            return bool(v)
        if self.kind == "choice":
            return v if v in self.options else self.default
        if self.kind == "color":
            return v if _COLOR_RE.match(str(v or "")) else self.default
        try:
            v = float(v)
        except (TypeError, ValueError):
            v = float(self.default)
        v = min(max(v, self.min), self.max)
        return int(round(v)) if self.is_int else round(v, 4)


def Num(default, lo, hi, step=1, label="", group="") -> Param:
    return Param(default, lo, hi, step, label, "num", (), group)


def Bool(default, label="", group="") -> Param:
    return Param(bool(default), 0, 1, 1, label, "bool", (), group)


def Choice(default, options, label="", group="") -> Param:
    return Param(default, 0, 1, 1, label, "choice", tuple(options), group)


def Color(default, label="", group="") -> Param:
    return Param(default, 0, 1, 1, label, "color", (), group)


@dataclass
class IndicatorDef:
    id: str
    name: str
    fn: Callable
    desc: str = ""
    category: str = "Khác"
    placement: str = "pane"                  # "overlay" (chồng lên giá) | "pane" (khung riêng) | "volume" (vẽ thẳng vào khung khối lượng, thay cột KL mặc định)
    params: dict[str, Param] = field(default_factory=dict)
    colors: list[str] = field(default_factory=list)
    hist: tuple = ()                         # tên cột vẽ dạng cột (histogram)
    levels: tuple = ()                       # đường ngang tham chiếu (vd RSI: 30, 70)
    needs_vnindex: bool = False
    source: str = ""
    widths: list = field(default_factory=list)       # độ dày mặc định theo từng đường
    line_styles: list = field(default_factory=list)  # kiểu mặc định theo từng đường (STYLE_NAMES)
    fills: tuple = ()                                # [(tên đường A, tên đường B)] tô vùng giữa hai đường
    label_params: tuple | None = None                # tham số hiện trong nhãn (None = các tham số số, tối đa 4)
    credit: str = ""                                 # ghi công tác giả/giấy phép (hiện trong danh sách chỉ báo)
    hist_solid: tuple = ()                           # cột vẽ dạng histogram ĐƠN SẮC (màu của đường; khác `hist` tô xanh/đỏ theo dấu)
    areas: tuple = ()                                # đường vẽ kèm vùng tô từ đường xuống đáy khung (kiểu Area của TradingView)
    labels: tuple = ()                               # đường hiện nhãn giá trị cuối ở trục giá bên phải


REGISTRY: dict[str, IndicatorDef] = {}
LOAD_ERRORS: list[str] = []
_loading_source = ""


def indicator(id: str, name: str, *, desc: str = "", category: str = "Khác", placement: str = "pane",
              params: dict | None = None, colors: list | None = None, hist: tuple = (), levels: tuple = (),
              needs_vnindex: bool = False, widths: list | None = None, line_styles: list | None = None,
              fills: tuple = (), label_params: tuple | None = None, credit: str = "",
              hist_solid: tuple = (), areas: tuple = (), labels: tuple = ()):
    """Decorator đăng ký plugin. Hàm nhận ``(df, vn, **params)``: df là OHLCV (cột open/high/low/close/volume),
    vn là chuỗi đóng cửa VN-Index cùng chỉ mục (hoặc None). Trả về Series, DataFrame (mỗi cột một đường) hoặc dict."""
    def deco(fn):
        if not _ID_RE.match(id):
            raise ValueError(f"id plugin không hợp lệ: {id!r} (chỉ a-z, 0-9, _; tối đa 32 ký tự)")
        if id in REGISTRY:
            raise ValueError(f"id plugin bị trùng: {id}")
        if placement not in ("overlay", "pane", "volume"):
            raise ValueError("placement phải là 'overlay', 'pane' hoặc 'volume'")
        ps = {k: v if isinstance(v, Param) else Param(*v) for k, v in (params or {}).items()}
        REGISTRY[id] = IndicatorDef(id, name, fn, desc, category if category in CATEGORIES else "Khác", placement,
                                    ps, [c for c in (colors or []) if _COLOR_RE.match(c)], tuple(hist), tuple(levels),
                                    needs_vnindex, _loading_source, list(widths or []),
                                    [x for x in (line_styles or []) if x in STYLE_NAMES], tuple(fills), label_params, credit,
                                    tuple(hist_solid), tuple(areas), tuple(labels))
        return fn
    return deco


def load_plugins(directory: Path | str = PLUGIN_DIR, reset: bool = True) -> None:
    """Quét ``*.py`` (không bắt đầu bằng _) trong thư mục plugin. Plugin lỗi bị bỏ qua và ghi vào LOAD_ERRORS."""
    global _loading_source
    if reset:
        REGISTRY.clear()
        LOAD_ERRORS.clear()
    d = Path(directory)
    if not d.is_dir():
        return
    for f in sorted(d.glob("*.py")):
        if f.name.startswith("_"):
            continue
        before = set(REGISTRY)
        _loading_source = f.name
        try:
            spec = importlib.util.spec_from_file_location(f"rs_plugin_{f.stem}", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:  # noqa: BLE001 — plugin lỗi không được làm sập app
            for k in set(REGISTRY) - before:
                REGISTRY.pop(k, None)
            LOAD_ERRORS.append(f"{f.name}: {type(e).__name__}: {e}")
        finally:
            _loading_source = ""


# ---------------------------------------------------------------- Tính toán
@dataclass
class Line:
    name: str
    series: pd.Series
    color: str
    kind: str = "line"                       # "line" | "hist" (theo dấu) | "hist_c" (đơn sắc) | "area" (đường + vùng tô)
    levels: tuple = ()
    width: float = 1.6
    style: str = "solid"                     # solid | dashed | dotted | dots
    label: bool = False                      # hiện nhãn giá trị cuối ở trục giá


@dataclass
class Output:
    label: str
    placement: str
    lines: list[Line]
    fills: list = field(default_factory=list)    # [{"a": tên đường, "b": tên đường, "color": rgba} | {..., "up": rgba, "down": rgba}]
    shapes: dict = field(default_factory=dict)   # {"segments": [...], "boxes": [...], "labels": [...]} (chỉ vẽ khi placement="overlay")


@dataclass
class Result:
    """Plugin trả về Result khi cần vẽ thêm ngoài các đường: vùng tô, đoạn thẳng, hộp, nhãn.
    Thời gian (t1, t2, t) là pd.Timestamp hoặc chuỗi YYYY-MM-DD; t2=None nghĩa là kéo tới nến cuối.
    segments: {t1, p1, t2, p2, color, style="solid"|"dashed"|"dotted", width, ext=số nến kéo dài thêm về bên phải}
    boxes:    {t1, t2, p1, p2, fill, border?}      labels: {t, p, text, color, pos="above"|"below"|"left"|"right"|"center", size}"""
    lines: object = None
    fills: list = field(default_factory=list)
    segments: list = field(default_factory=list)
    boxes: list = field(default_factory=list)
    labels: list = field(default_factory=list)


def _ts(t):
    if t is None:
        return None
    try:
        return pd.Timestamp(t).strftime("%Y-%m-%d")
    except Exception:  # noqa: BLE001
        return None


def _rgba(hexcolor: str, alpha: float) -> str:
    h = hexcolor.lstrip("#")
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        r, g, b = 41, 98, 255
    return f"rgba({r},{g},{b},{alpha})"


def clean_styles(v) -> dict:
    """Làm sạch tuỳ chỉnh màu/độ dày/kiểu theo từng đường: {"0": {"color", "width", "style"}, ...}."""
    out = {}
    if isinstance(v, dict):
        for k, st in list(v.items())[:12]:
            if not (isinstance(st, dict) and re.match(r"^\d{1,2}$", str(k))):
                continue
            e = {}
            if _COLOR_RE.match(str(st.get("color") or "")):
                e["color"] = st["color"]
            try:
                e["width"] = min(max(round(float(st.get("width")) * 2) / 2, 0.5), 5.0)
            except (TypeError, ValueError):
                pass
            if st.get("style") in STYLE_NAMES:
                e["style"] = st["style"]
            if e:
                out[str(k)] = e
    return out


def _clean_shapes(r: Result, index: pd.Index) -> dict:
    def num(x):
        try:
            x = float(x)
            return round(x, 4) if np.isfinite(x) else None
        except (TypeError, ValueError):
            return None
    seg, box, lab = [], [], []
    for g in (r.segments or [])[:MAX_SHAPES]:
        t1, p1, p2 = _ts(g.get("t1")), num(g.get("p1")), num(g.get("p2"))
        if t1 and p1 is not None and p2 is not None:
            seg.append({"t1": t1, "p1": p1, "t2": _ts(g.get("t2")), "p2": p2, "color": str(g.get("color") or "#888888"),
                        "style": g.get("style") if g.get("style") in STYLE_NAMES else "solid",
                        "width": float(g.get("width") or 1.2), "ext": int(g.get("ext") or 0)})
    for g in (r.boxes or [])[:MAX_SHAPES]:
        t1, p1, p2 = _ts(g.get("t1")), num(g.get("p1")), num(g.get("p2"))
        if t1 and p1 is not None and p2 is not None:
            box.append({"t1": t1, "t2": _ts(g.get("t2")), "ext": int(g.get("ext") or 0), "p1": p1, "p2": p2,
                        "fill": str(g.get("fill") or "rgba(128,128,128,.2)"), "border": g.get("border")})
    for g in (r.labels or [])[:MAX_SHAPES]:
        t, p = _ts(g.get("t")), num(g.get("p"))
        if t and p is not None and g.get("text"):
            lab.append({"t": t, "p": p, "text": str(g["text"])[:24], "color": str(g.get("color") or "#888888"),
                        "pos": g.get("pos") if g.get("pos") in ("above", "below", "left", "right", "center") else "above",
                        "size": int(g.get("size") or 10), "ext": int(g.get("ext") or 0)})
    return {"segments": seg, "boxes": box, "labels": lab} if (seg or box or lab) else {}


def _align_vn(df: pd.DataFrame, vn) -> pd.Series | None:
    if vn is None:
        return None
    if isinstance(vn, pd.DataFrame):
        if "date" in vn.columns:
            vn = vn.set_index("date")
        s = vn["close"]
    else:
        s = vn
    if s is None or len(s) == 0:
        return None
    s = pd.Series(s).astype(float)
    s.index = pd.to_datetime(s.index).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    out = s.reindex(pd.to_datetime(df.index).normalize(), method="ffill")
    out.index = df.index
    return out


def _as_lines(res, d: IndicatorDef, allow_empty: bool = False) -> list[Line]:
    if res is None:
        res = {}
    if isinstance(res, pd.Series):
        res = {d.name: res}
    elif isinstance(res, pd.DataFrame):
        res = {str(c): res[c] for c in res.columns}
    elif not isinstance(res, dict):
        raise IndicatorError("Plugin phải trả về Series, DataFrame, dict hoặc Result")
    if not res and allow_empty:
        return []
    if not res or len(res) > 12:
        raise IndicatorError("Plugin phải trả về từ 1 đến 12 đường")
    cols = d.colors or PALETTE
    out = []
    for i, (k, s) in enumerate(res.items()):
        if not isinstance(s, pd.Series):
            raise IndicatorError("Mỗi đường của plugin phải là pd.Series")
        name = str(k)
        kind = ("hist" if name in d.hist else "hist_c" if name in d.hist_solid else "area" if name in d.areas else "line")
        out.append(Line(name, s.astype(float).replace([np.inf, -np.inf], np.nan), cols[i % len(cols)],
                        kind, d.levels if i == 0 else (),
                        float(d.widths[i]) if i < len(d.widths) else 1.6,
                        d.line_styles[i] if i < len(d.line_styles) else "solid", name in d.labels))
    return out


def _apply_styles(lines: list[Line], spec: dict) -> None:
    """Áp tuỳ chỉnh của người dùng: spec["styles"] theo chỉ số đường; spec["color"] cũ chỉ áp cho chỉ báo MỘT đường."""
    styles = clean_styles(spec.get("styles"))
    legacy = spec.get("color") if _COLOR_RE.match(str(spec.get("color") or "")) else None
    if legacy and len(lines) == 1 and "0" not in styles:
        lines[0].color = legacy
    for i, ln in enumerate(lines):
        st = styles.get(str(i))
        if st:
            ln.color = st.get("color", ln.color)
            ln.width = st.get("width", ln.width)
            ln.style = st.get("style", ln.style)


def _build_fills(d: IndicatorDef | None, lines: list[Line], extra: Result | None) -> list:
    by = {l.name: l for l in lines}
    out = []
    for a, b in (d.fills if d else ()):
        if a in by and b in by:
            out.append({"a": a, "b": b, "color": _rgba(by[a].color, 0.12)})
    for f in (extra.fills if extra else []):
        if f.get("a") in by and f.get("b") in by:
            out.append({k: f[k] for k in ("a", "b", "color", "up", "down") if k in f})
    return out


def clean_params(d: IndicatorDef, params: dict | None) -> dict:
    params = params or {}
    return {k: p.clean(params.get(k, p.default)) for k, p in d.params.items()}


def compute(spec: dict, ohlcv: pd.DataFrame, vnindex=None, disabled: set | None = None) -> Output:
    """Tính một chỉ báo. Ném IndicatorError (tiếng Việt) nếu sai — nơi gọi nên bắt và hiện cho người dùng."""
    color = spec.get("color") if _COLOR_RE.match(str(spec.get("color") or "")) else None   # chỉ dùng cho công thức
    if ohlcv is None or ohlcv.empty:
        raise IndicatorError("Không có dữ liệu giá")
    df = ohlcv.sort_index()
    if spec.get("kind") == "formula":
        expr = str(spec.get("expr") or "")
        env = {c: df[c].astype(float) for c in ("open", "high", "low", "close", "volume") if c in df}
        if formula.uses_vnindex(expr):
            vs = _align_vn(df, vnindex)
            if vs is None:
                raise IndicatorError("Công thức dùng 'vnindex' nhưng chưa có dữ liệu VN-Index cho khung này")
            env["vnindex"] = vs
        try:
            s = formula.eval_formula(expr, env)
        except formula.FormulaError as e:
            raise IndicatorError(str(e)) from None
        placement = "overlay" if spec.get("placement") == "overlay" else "pane"
        name = str(spec.get("name") or expr)[:40]
        lines = [Line(name, s, color or PALETTE[0])]
        _apply_styles(lines, spec)
        return Output(name, placement, lines)
    if spec.get("kind") == "plugin":
        d = REGISTRY.get(spec.get("plugin"))
        if d is None:
            raise IndicatorError(f"Plugin '{spec.get('plugin')}' không còn tồn tại")
        if disabled and d.id in disabled:
            raise IndicatorError(f"Plugin '{d.name}' đang bị admin tắt")
        params = clean_params(d, spec.get("params"))
        vs = _align_vn(df, vnindex) if d.needs_vnindex else None
        if d.needs_vnindex and vs is None:
            raise IndicatorError(f"'{d.name}' cần dữ liệu VN-Index nhưng chưa có cho khung này")
        try:
            res = d.fn(df, vs, **params)
        except IndicatorError:
            raise
        except Exception as e:  # noqa: BLE001
            raise IndicatorError(f"Plugin '{d.name}' gặp lỗi khi tính ({type(e).__name__})") from None
        extra = res if isinstance(res, Result) else None
        shapes = _clean_shapes(extra, df.index) if extra else {}
        lines = _as_lines(extra.lines if extra else res, d, allow_empty=bool(shapes))
        if (lines and all(l.series.notna().sum() == 0 for l in lines)) or (not lines and not shapes):
            raise IndicatorError("Kết quả rỗng (chu kỳ dài hơn dữ liệu?)" if lines or not extra else
                                 "Chưa có tín hiệu nào để vẽ với dữ liệu và thiết lập hiện tại")
        _apply_styles(lines, spec)
        shown = [str(params[k]) for k in (d.label_params if d.label_params is not None
                                          else [k for k, p in d.params.items() if p.kind == "num"][:4]) if k in params]
        label = d.name + (" (" + ", ".join(shown) + ")" if shown else "")
        return Output(label, d.placement, lines, _build_fills(d, lines, extra), shapes)
    raise IndicatorError("Loại chỉ báo không hợp lệ")


# ---------------------------------------------------------------- Spec & lưu trữ theo người dùng
def new_id() -> str:
    return uuid.uuid4().hex[:8]


def next_color(specs: list[dict]) -> str:
    used = {s.get("color") for s in specs}
    return next((c for c in PALETTE if c not in used), PALETTE[len(specs) % len(PALETTE)])


def make_formula_spec(name: str, expr: str, color: str, placement: str, spec_id: str | None = None) -> dict:
    """Kiểm tra + tạo spec công thức. Ném IndicatorError nếu công thức sai."""
    try:
        formula.validate(expr)
    except formula.FormulaError as e:
        raise IndicatorError(str(e)) from None
    name = (name or "").strip()[:40] or expr.strip()[:40]
    return {"id": spec_id or new_id(), "kind": "formula", "name": name, "expr": expr.strip(),
            "color": color if _COLOR_RE.match(color or "") else PALETTE[0],
            "placement": "overlay" if placement == "overlay" else "pane", "enabled": True}


def make_plugin_spec(plugin_id: str, params: dict | None, color: str | None = None, spec_id: str | None = None) -> dict:
    d = REGISTRY.get(plugin_id)
    if d is None:
        raise IndicatorError("Plugin không tồn tại")
    return {"id": spec_id or new_id(), "kind": "plugin", "plugin": plugin_id, "name": d.name,
            "params": clean_params(d, params), "color": color if _COLOR_RE.match(color or "") else None,
            "enabled": True}


def sanitize(specs) -> list[dict]:
    """Làm sạch dữ liệu đọc từ kho (có thể bị sửa tay/cũ): bỏ mục hỏng, cắt còn tối đa MAX_USER_INDICATORS."""
    out, seen = [], set()
    for s in specs if isinstance(specs, list) else []:
        if not isinstance(s, dict) or s.get("kind") not in ("formula", "plugin"):
            continue
        sid = str(s.get("id") or "")
        if not re.match(r"^[0-9a-f]{8}$", sid) or sid in seen:
            sid = new_id()
        seen.add(sid)
        try:
            if s["kind"] == "formula":
                t = make_formula_spec(s.get("name", ""), str(s.get("expr", "")), s.get("color", ""), s.get("placement", "pane"), sid)
            else:
                if str(s.get("plugin")) not in REGISTRY:
                    t = {"id": sid, "kind": "plugin", "plugin": str(s.get("plugin"))[:32], "name": str(s.get("name") or "?")[:40],
                         "params": {}, "color": None, "enabled": True}
                else:
                    t = make_plugin_spec(str(s["plugin"]), s.get("params"), s.get("color"), sid)
        except IndicatorError:
            continue
        t["enabled"] = bool(s.get("enabled", True))
        st = clean_styles(s.get("styles"))
        if st:
            t["styles"] = st
        out.append(t)
    return out[:MAX_USER_INDICATORS]


def load_user(username: str) -> list[dict]:
    from . import auth
    return sanitize(auth.get_pref(username, "my_indicators", []))


def save_user(username: str, specs: list[dict]) -> None:
    from . import auth
    auth.set_pref(username, "my_indicators", sanitize(specs))


def get_disabled_plugins() -> set:
    try:
        from . import auth
        v = auth.get_pref("_system", "disabled_plugins", [])
        return {str(x) for x in v} if isinstance(v, list) else set()
    except Exception:  # noqa: BLE001
        return set()


def set_disabled_plugins(ids) -> None:
    from . import auth
    auth.set_pref("_system", "disabled_plugins", sorted({str(i) for i in ids}))


load_plugins()
