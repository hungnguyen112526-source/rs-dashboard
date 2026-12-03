"""Công thức chỉ báo do người dùng gõ, ví dụ ``SMA(close,20) - SMA(close,50)``.

An toàn theo thiết kế: KHÔNG dùng eval/compile/exec. Công thức được phân tích bằng ``ast`` rồi tự duyệt cây, chỉ
chấp nhận một số loại nút cố định (số, tên biến có sẵn, + - * /, so sánh, gọi hàm trong danh sách). Mọi thứ khác
(thuộc tính ``a.b``, chỉ mục ``a[0]``, lambda, chuỗi, import...) bị từ chối trước khi tính.
Module này không import streamlit nên kiểm thử được độc lập.
"""
from __future__ import annotations

import ast
import difflib
import math
from typing import Callable

import numpy as np
import pandas as pd

MAX_LEN = 300          # số ký tự tối đa của công thức
MAX_NODES = 80         # số nút cú pháp tối đa
MAX_DEPTH = 8          # độ sâu lồng nhau tối đa
MAX_PERIOD = 500       # chu kỳ lớn nhất
MAX_ABS_CONST = 1e9    # hằng số lớn nhất


class FormulaError(ValueError):
    """Lỗi công thức; ``str(e)`` là thông báo tiếng Việt để hiện thẳng cho người dùng."""


VARIABLES = ("open", "high", "low", "close", "volume", "vnindex")


def _period(n) -> int:
    n = int(n)
    if not 1 <= n <= MAX_PERIOD:
        raise FormulaError(f"Chu kỳ phải từ 1 đến {MAX_PERIOD}")
    return n


def _rsi(s: pd.Series, n: int) -> pd.Series:
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


# tên -> (hàm, số tham số, mô tả hiển thị). Với hàm 2 tham số: tham số 1 là chuỗi số liệu, tham số 2 là chu kỳ (hằng số).
FUNCS: dict[str, tuple[Callable, int, str]] = {
    "SMA": (lambda s, n: s.rolling(n).mean(), 2, "SMA(x, n): trung bình động đơn giản n phiên"),
    "EMA": (lambda s, n: s.ewm(span=n, adjust=False, min_periods=n).mean(), 2, "EMA(x, n): trung bình động hàm mũ"),
    "STD": (lambda s, n: s.rolling(n).std(), 2, "STD(x, n): độ lệch chuẩn n phiên"),
    "MAX": (lambda s, n: s.rolling(n).max(), 2, "MAX(x, n): cao nhất n phiên gần nhất"),
    "MIN": (lambda s, n: s.rolling(n).min(), 2, "MIN(x, n): thấp nhất n phiên gần nhất"),
    "SUM": (lambda s, n: s.rolling(n).sum(), 2, "SUM(x, n): tổng n phiên"),
    "REF": (lambda s, n: s.shift(n), 2, "REF(x, n): giá trị cách đây n phiên"),
    "ROC": (lambda s, n: (s / s.shift(n) - 1) * 100, 2, "ROC(x, n): % thay đổi so với n phiên trước"),
    "RSI": (_rsi, 2, "RSI(x, n): chỉ số sức mạnh tương đối (Wilder)"),
    "ABS": (lambda s: s.abs(), 1, "ABS(x): giá trị tuyệt đối"),
}

EXAMPLES = [
    ("RSI(close, 14)", "RSI 14 phiên"),
    ("close - SMA(close, 20)", "Độ lệch giá so với MA20"),
    ("EMA(close, 12) - EMA(close, 26)", "MACD (đường chính)"),
    ("close / vnindex", "Sức mạnh tương đối so với VN-Index"),
    ("volume / SMA(volume, 20)", "Khối lượng so với trung bình 20 phiên"),
    ("ROC(close, 10)", "Tốc độ thay đổi giá 10 phiên"),
]

_CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
_BIN = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}


def _suggest(name: str, options) -> str:
    m = difflib.get_close_matches(name.lower(), [o.lower() for o in options], n=1, cutoff=0.6)
    return f" — ý bạn là '{m[0]}'?" if m else ""


def _parse(src: str) -> ast.Expression:
    if not isinstance(src, str) or not src.strip():
        raise FormulaError("Chưa nhập công thức")
    if len(src) > MAX_LEN:
        raise FormulaError(f"Công thức quá dài (tối đa {MAX_LEN} ký tự)")
    try:
        tree = ast.parse(src.strip(), mode="eval")
    except SyntaxError as e:
        col = f" (gần ký tự {e.offset})" if e.offset else ""
        raise FormulaError(f"Sai cú pháp{col}") from None
    except (ValueError, RecursionError, MemoryError):
        raise FormulaError("Công thức không hợp lệ hoặc lồng quá sâu") from None
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise FormulaError("Công thức quá phức tạp")
    return tree


def _check(node: ast.AST, depth: int = 0) -> None:
    """Duyệt kiểm tra cú pháp (chưa tính). Ném FormulaError nếu có nút không được phép."""
    if depth > MAX_DEPTH:
        raise FormulaError(f"Công thức lồng nhau quá sâu (tối đa {MAX_DEPTH} tầng)")
    if isinstance(node, ast.Expression):
        return _check(node.body, depth)
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise FormulaError("Chỉ cho phép hằng số là số")
        if not math.isfinite(v) or abs(v) > MAX_ABS_CONST:
            raise FormulaError("Hằng số quá lớn")
        return
    if isinstance(node, ast.Name):
        if node.id.lower() not in VARIABLES:
            hint = _suggest(node.id, VARIABLES + tuple(FUNCS))
            raise FormulaError(f"Không biết '{node.id}'{hint}")
        return
    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.USub, ast.UAdd)):
            raise FormulaError("Chỉ cho phép dấu + và - ở đầu số")
        return _check(node.operand, depth + 1)
    if isinstance(node, ast.BinOp):
        if type(node.op) not in _BIN:
            raise FormulaError("Chỉ cho phép phép tính + - * /")
        _check(node.left, depth + 1)
        return _check(node.right, depth + 1)
    if isinstance(node, ast.Compare):
        if len(node.ops) != 1 or type(node.ops[0]) not in _CMP:
            raise FormulaError("Chỉ cho phép một phép so sánh (<, <=, >, >=, ==, !=)")
        _check(node.left, depth + 1)
        return _check(node.comparators[0], depth + 1)
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise FormulaError("Gọi hàm không hợp lệ (không dùng tham số đặt tên)")
        fn = node.func.id.upper()
        if fn not in FUNCS:
            raise FormulaError(f"Hàm '{node.func.id}' không có{_suggest(node.func.id, FUNCS)}")
        want = FUNCS[fn][1]
        if len(node.args) != want or any(isinstance(a, ast.Starred) for a in node.args):
            raise FormulaError(f"{fn} cần {want} tham số: {FUNCS[fn][2].split(':')[0]}")
        if want == 2:
            p = node.args[1]
            if isinstance(p, ast.UnaryOp):          # -3 hay +3 -> số âm/dương: để _period báo lỗi chu kỳ
                raise FormulaError(f"Chu kỳ của {fn} phải là số nguyên từ 1 đến {MAX_PERIOD}")
            if not (isinstance(p, ast.Constant) and isinstance(p.value, (int, float)) and not isinstance(p.value, bool)
                    and float(p.value).is_integer()):
                raise FormulaError(f"Chu kỳ của {fn} phải là số nguyên cố định, ví dụ {fn}(close, 20)")
            if not 1 <= int(p.value) <= MAX_PERIOD:
                raise FormulaError(f"Chu kỳ phải từ 1 đến {MAX_PERIOD}")
        for a in node.args:
            _check(a, depth + 1)
        return
    raise FormulaError("Cú pháp không được hỗ trợ (chỉ dùng số, biến, + - * /, so sánh và các hàm trong danh sách)")


def _run(node: ast.AST, env: dict[str, pd.Series]):
    if isinstance(node, ast.Expression):
        return _run(node.body, env)
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        k = node.id.lower()
        if k not in env:
            raise FormulaError(f"Không có dữ liệu '{k}' cho biểu đồ này")
        return env[k]
    if isinstance(node, ast.UnaryOp):
        v = _run(node.operand, env)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        a, b = _run(node.left, env), _run(node.right, env)
        op = type(node.op)
        with np.errstate(all="ignore"):
            if op is ast.Add:
                return a + b
            if op is ast.Sub:
                return a - b
            if op is ast.Mult:
                return a * b
            return a / b
    if isinstance(node, ast.Compare):
        a, b = _run(node.left, env), _run(node.comparators[0], env)
        o = type(node.ops[0])
        r = {ast.Lt: lambda: a < b, ast.LtE: lambda: a <= b, ast.Gt: lambda: a > b,
             ast.GtE: lambda: a >= b, ast.Eq: lambda: a == b, ast.NotEq: lambda: a != b}[o]()
        return r.astype(float) if isinstance(r, pd.Series) else float(r)
    if isinstance(node, ast.Call):
        fn, nargs, _ = FUNCS[node.func.id.upper()]
        s = _run(node.args[0], env)
        if not isinstance(s, pd.Series):
            s = pd.Series(float(s), index=next(iter(env.values())).index)
        if nargs == 2:
            return fn(s, _period(node.args[1].value))
        return fn(s)
    raise FormulaError("Cú pháp không được hỗ trợ")


def validate(src: str) -> None:
    """Chỉ kiểm tra cú pháp (không cần dữ liệu). Ném FormulaError nếu sai."""
    _check(_parse(src))


def uses_vnindex(src: str) -> bool:
    try:
        return any(isinstance(n, ast.Name) and n.id.lower() == "vnindex" for n in ast.walk(_parse(src)))
    except FormulaError:
        return False


def eval_formula(src: str, variables: dict[str, pd.Series]) -> pd.Series:
    """Tính công thức trên các chuỗi dữ liệu cùng chỉ mục. Trả về pd.Series float (inf -> NaN)."""
    tree = _parse(src)
    _check(tree)
    env = {k.lower(): v for k, v in variables.items() if v is not None}
    if not env:
        raise FormulaError("Không có dữ liệu để tính")
    idx = next(iter(env.values())).index
    try:
        out = _run(tree, env)
    except FormulaError:
        raise
    except (ValueError, TypeError, ZeroDivisionError, OverflowError) as e:
        raise FormulaError(f"Không tính được công thức ({type(e).__name__})") from None
    if not isinstance(out, pd.Series):
        out = pd.Series(float(out), index=idx)
    out = out.astype(float).replace([np.inf, -np.inf], np.nan)
    if out.notna().sum() == 0:
        raise FormulaError("Kết quả rỗng (chu kỳ dài hơn dữ liệu, hoặc phép chia cho 0)")
    return out
