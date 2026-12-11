# Plugin chỉ báo (do admin viết)

Mỗi file `*.py` trong thư mục này (không bắt đầu bằng `_`) được nạp khi app khởi động. Plugin là **code tin cậy chạy cùng tiến trình
với app** nên chỉ commit code đã đọc kỹ; người dùng không có cách nào tải code lên qua web.

```python
from src.indicators import indicator

@indicator("my_ma", "MA của tôi", category="Xu hướng", placement="overlay",      # overlay = chồng lên giá, pane = khung riêng
           params={"period": (20, 2, 200, 1, "Chu kỳ")},                         # (mặc định, min, max, bước, nhãn)
           colors=["#2962FF"], desc="Mô tả ngắn hiện trong hộp thoại")
def my_ma(df, vn, period):
    return df["close"].rolling(period).mean()      # Series | DataFrame (mỗi cột một đường) | dict[str, Series]
```

- `df`: OHLCV (cột open/high/low/close/volume, chỉ mục ngày); `vn`: đóng cửa VN-Index cùng chỉ mục, chỉ có khi khai báo `needs_vnindex=True`.
- `hist=("hist",)` vẽ cột tên đó dạng histogram; `levels=(30, 70)` vẽ đường ngang tham chiếu.
- Plugin lỗi khi nạp sẽ bị bỏ qua (xem trang Quản trị); lỗi khi tính chỉ hiện thông báo trên biểu đồ, không làm sập app.
- Admin có thể tắt/bật từng plugin ở trang Quản trị mà không cần deploy lại.


---

## Mở rộng (v2): kiểu tham số, kiểu đường, vùng tô, hình vẽ

### Kiểu tham số
Ngoài tuple số `(mặc định, min, max, bước, nhãn)`, dùng các hàm của `src.indicators`:

```python
from src.indicators import indicator, Result, Num, Bool, Choice, Color

params={"len": Num(20, 2, 200, 1, "Chu kỳ", "Nhóm A"),     # nhãn, tên nhóm (nhóm hiện thành mục gập trong cài đặt)
        "on": Bool(True, "Bật vùng tô", "Nhóm A"),
        "mode": Choice("Lịch sử", ("Lịch sử", "Hiện tại"), "Chế độ"),
        "col": Color("#2962FF", "Màu")}
```

### Kiểu đường mặc định và vùng tô
`@indicator(..., widths=[2, 1], line_styles=["solid", "dots"], fills=(("Trên", "Dưới"),), label_params=(), credit="...")`

- `line_styles`: `solid` liền · `dashed` đứt · `dotted` chấm nhỏ · `dots` chấm tròn không nối (vd. Parabolic SAR).
- `fills`: tô vùng giữa hai đường (theo tên đường), màu lấy từ đường đầu và đổi theo màu người dùng chọn.
- Người dùng chỉnh màu, độ dày, kiểu nét **từng đường** trong cài đặt chỉ báo (lưu ở `spec["styles"]`, khoá là chỉ số đường).
- Tối đa 12 đường mỗi chỉ báo.

### Hình vẽ tự do: `Result`
Hàm plugin có thể trả về `Result(lines=..., fills=[...], segments=[...], boxes=[...], labels=[...])` (chỉ vẽ khi `placement="overlay"`):

```python
return Result(
    lines={"Tenkan": t, "Senkou A": a, "Senkou B": b},
    fills=[{"a": "Senkou A", "b": "Senkou B", "up": "rgba(34,197,94,.16)", "down": "rgba(239,68,68,.16)"}],  # mây hai màu
    segments=[{"t1": ts1, "p1": 50.0, "t2": ts2, "p2": 55.0, "color": "#2962FF", "style": "dashed", "width": 1.2, "ext": 0}],
    boxes=[{"t1": ts1, "t2": None, "p1": 60.0, "p2": 58.0, "fill": "rgba(247,124,128,.2)"}],     # t2=None: kéo tới nến cuối
    labels=[{"t": ts1, "p": 50.0, "text": "BOS", "color": "#089981", "pos": "above", "size": 10}],  # pos: above/below/left/right/center
)
```

- Thời gian là `pd.Timestamp` hoặc chuỗi `YYYY-MM-DD`; `ext` kéo dài thêm số nến về bên phải.
- Mỗi loại tối đa 3000 hình; hình sai toạ độ bị bỏ. Chỉ báo không có đường nào (chỉ hình) vẫn hợp lệ nếu còn hình để vẽ.
- Hình vẽ theo thang giá của khung giá, tự co giãn khi zoom/kéo biểu đồ, và hiện lại ở chế độ phóng to.

### Chỉ báo có sẵn (sau mở rộng)
Xu hướng: SMA, EMA, WMA, Hull MA, MA 50/150/200, SuperTrend, ADX/DMI, Ichimoku, Parabolic SAR · Động lượng: RSI, MACD, Stochastic, Stochastic RSI, CCI, Williams %R, ROC ·
Biến động: Bollinger, %B, ATR, Keltner, Donchian · Khối lượng: OBV, CMF, MFI, A/D, VWAP trượt · Sức mạnh tương đối: RS so với VN-Index, Mansfield RS ·
Cấu trúc giá: Smart Money Concepts (SMC), ZigZag.

### Ghi công và giấy phép
`plugins/smc.py` (SMC và ZigZag) chuyển thể từ script Pine "Smart Money Concepts" của **LuxAlgo**
(© LuxAlgo, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)): phải ghi công tác giả, nêu rõ chỗ đã thay đổi, chia sẻ lại theo cùng giấy phép và **không dùng cho mục đích thương mại**.
Nếu FinSight thu phí hoặc có mục đích thương mại, hãy tắt hai plugin `smc` và `zigzag` ở trang Quản trị hoặc xoá file này trước khi triển khai.


---

## Mở rộng (v3): cột đơn sắc, vùng tô dưới đường, nhãn giá trị cuối

Ba tuỳ chọn mới của `@indicator`, mỗi tuỳ chọn là tên các đường (khoá của dict trả về) áp dụng cho:

- `hist_solid=("KL cao", ...)`: vẽ đường đó dạng **cột đơn sắc** theo màu của đường (khác `hist` tô xanh/đỏ theo dấu). Giá trị NaN không vẽ cột,
  nên có thể tách một chuỗi thành nhiều nhóm màu (mỗi nhóm một đường, chỉ có giá trị ở nến thuộc nhóm đó).
- `areas=("Ngưỡng cực đại", ...)`: vẽ đường kèm **vùng tô từ đường xuống đáy khung** (màu tô = màu đường, độ trong suốt cố định).
  Series tạo trước nằm dưới: khai báo vùng tô trước, rồi cột, rồi các đường mảnh.
- `labels=("Ngưỡng cao", ...)`: hiện **nhãn giá trị cuối** có màu ở trục giá bên phải. Với cột đơn sắc chỉ nhóm chứa nến cuối cùng mới hiện nhãn.

Ví dụ hoàn chỉnh: `volume_ranges.py` (Volume Ranges: cột khối lượng đổi màu theo bội số của trung bình khối lượng).

### Vị trí `placement="volume"`
Ngoài `overlay` (chồng lên giá) và `pane` (khung riêng bên dưới), `placement="volume"` vẽ chỉ báo **thẳng vào khung khối lượng** của biểu đồ:
khi đang bật, nó **thay** cột KL + TB5 + TB20 mặc định (tắt chỉ báo bằng biểu tượng con mắt để trở lại khung mặc định). Dùng cho chỉ báo
mà bản thân nó là cách hiển thị khối lượng, như `volume_ranges.py`, để không phải có hai khung khối lượng chồng nhau.
