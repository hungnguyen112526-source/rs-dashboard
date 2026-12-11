# FinSight (Streamlit) — có đăng ký / đăng nhập

Bản Streamlit của FinSight (dự án rs-dashboard). Đợt 1 gồm: cổng đăng ký/đăng nhập, trang **Xếp hạng RS** (ngày/tuần),
trang **Lọc KLGD giảm dần / tăng dần**, và trang **Quản trị người dùng** (chỉ admin).
(Bản trang tĩnh HTML/GitHub Pages cũ đã được gỡ bỏ.)

## Đặt vào repo
Chép thư mục `rs_app/` vào repo `rs-dashboard` (cạnh `gia_lich_su_rs.csv`). App tự tìm file dữ liệu trong
`rs_app/` hoặc thư mục cha, và GitHub Actions hiện có vẫn cập nhật file đó như cũ.
Trên Streamlit Cloud chọn **Main file path = `rs_app/app.py`**.

## Cấu hình bí mật (Secrets)
Xem `.streamlit/secrets.toml.example`. Bắt buộc:
- `ADMIN_USERNAME`, `ADMIN_PASSWORD` — tài khoản quản trị tạo tự động ở lần chạy đầu (đặt mật khẩu mạnh).
- `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` — lưu tài khoản/phiên bền vững
  (tạo Redis miễn phí tại upstash.com, lấy mục REST API). Không có Redis thì app lưu file cục bộ và
  **mất tài khoản mỗi lần máy chủ khởi động lại**.

## Chạy thử trên máy
```
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # sửa lại giá trị
streamlit run app.py
```

## Bảo mật đã áp dụng (so với bản Dupont)
- bcrypt cho mật khẩu (salt riêng từng người); mật khẩu ≥ 8 ký tự, có cả chữ và số.
- Token phiên ngẫu nhiên, chỉ lưu hash phía server, hết hạn sau 7 ngày, huỷ khi đăng xuất.
- Sai mật khẩu 5 lần → khoá 15 phút; giới hạn 20 lượt đăng ký/giờ.
- Không có mật khẩu mặc định trong mã; không đưa hash mật khẩu vào session.
- Người dùng lưu theo từng field Redis (không ghi đè nhau khi đăng ký đồng thời).
- Giới hạn còn lại: token nằm trên URL (`?session=`) nên đừng chia sẻ link khi đã đăng nhập; chưa có xác thực email và quên mật khẩu (admin đặt lại).

## Lưu ý quan trọng về quyền riêng tư dữ liệu
Đăng nhập chỉ chặn việc vào ứng dụng. Nếu repo GitHub để **public**, ai cũng đọc được `gia_lich_su_rs.csv`.
Muốn dữ liệu thật sự riêng tư phải để repo **private** (nay không còn GitHub Pages nên không bị ràng buộc gói trả phí).

## Trợ lý AI (khung chat nổi, Gemini miễn phí)
Sau khi đăng nhập, góc dưới bên phải có nút **💬 Hỏi AI**. Bấm để mở khung chat, bấm **✕** để thu gọn (↔️ đổi cỡ, 🗑️ xoá cuộc trò chuyện, ⚙️ nhập API key riêng).
- AI chỉ trả lời dựa trên dữ liệu có trong web: giá/KLGD, RS cổ phiếu & ngành, bộ lọc KLGD giảm dần / tăng dần, BCTC, tin tức, vĩ mô, trái phiếu, lịch kinh tế
  (các công cụ chỉ đọc nằm trong `src/ai_tools.py`). Không có công cụ ghi và không truy cập internet.
- Cấu hình: thêm `GEMINI_API_KEY` (và tuỳ chọn `GEMINI_MODELS`, `AI_USER_PER_HOUR`, `AI_USER_PER_DAY`, `AI_GLOBAL_RPM`, `AI_GLOBAL_RPD`)
  vào Secrets — xem `.streamlit/secrets.toml.example`. Không có key chung thì mỗi người tự nhập key riêng ở ⚙️ (key chỉ lưu trong phiên, không ghi vào máy chủ).
- Gói miễn phí có hạn mức thấp và tính theo **project** (không theo key): mỗi câu hỏi tốn 2-4 request, nên app giới hạn lượt theo người dùng/hệ thống
  và tự chuyển sang model dự phòng khi gặp lỗi 429. Hãy đối chiếu tên model và hạn mức thực tế trong Google AI Studio.
- Lưu ý quyền riêng tư: với gói miễn phí, câu hỏi gửi tới Google có thể được xử lý theo điều khoản của gói đó — đừng nhập thông tin nhạy cảm.
- Lịch sử chat lưu theo người dùng (tối đa 20 tin gần nhất) trong cùng nơi lưu tuỳ chọn người dùng (Redis hoặc file cục bộ).

## Chỉ báo trên biểu đồ giá (kiểu TradingView)
Phía trên mỗi biểu đồ giá có nút **ƒx Các chỉ báo**. Bấm để mở hộp thoại (tìm kiếm + danh mục), thêm chỉ báo có sẵn hoặc tự gõ **công thức**.
Mỗi chỉ báo đang dùng hiện thành một thẻ: bấm tên = cài đặt (tham số, màu), 👁 = ẩn/hiện, ✕ = xoá. Chỉ báo lưu theo từng tài khoản
(tối đa 8, cùng nơi lưu tuỳ chọn khác) và áp dụng cho mọi biểu đồ giá của người đó.

- **Công thức** (`src/formula.py`): ví dụ `SMA(close,20) - SMA(close,50)`, `RSI(close,14)`, `close / vnindex`. Biến: `open high low close volume vnindex`;
  hàm: `SMA EMA STD MAX MIN SUM REF ROC RSI ABS`; phép `+ - * /` và so sánh. Công thức được phân tích bằng `ast` và tự duyệt cây (không dùng `eval`),
  nên không chạy được code Python; có giới hạn độ dài/độ phức tạp/chu kỳ (1–500).
- **Plugin do admin viết** (`plugins/*.py`, xem `plugins/README.md`): chỉ báo cần vòng lặp/trạng thái hoặc nhiều đường (MACD, Bollinger, SuperTrend, RS so với VN-Index...).
  Plugin là code tin cậy chạy cùng tiến trình với app: chỉ commit sau khi đã đọc kỹ. Admin bật/tắt từng plugin ở trang **Quản trị** (không cần deploy lại).
- Chạy kiểm thử: `python -m pytest tests -q` (có `tests/test_formula.py`, `tests/test_indicators.py`).

## Phân tích vĩ mô: Liên thị trường và So sánh
Mục **Phân tích vĩ mô** gồm 4 trang: **Vĩ mô** (Fed, lạm phát, kinh tế Việt Nam), **Liên thị trường**, **So sánh**, **Lịch kinh tế**.

- **Liên thị trường** (`src/macro_pages.py`): các mục Tổng quan · Trái phiếu · Cổ phiếu · Hàng hóa · Tiền tệ. Dùng lại các thẻ trái phiếu / chỉ số thế giới / VN-Index
  trong `pages_extra.py`, thêm đường cong lợi suất, bảng ngành Việt Nam và bảng hiệu suất từng nhóm.
- **So sánh**: chọn tối đa 8 chỉ số (trái phiếu, chỉ số thế giới, hàng hóa, tiền tệ, VN-Index, ngành, từng mã, một số chỉ số vĩ mô).
  Cách hiển thị: Chuẩn hóa 100 / Giá trị gốc (trục kép trái-phải) / Z-score. Chế độ xem: Đường giá · Tỷ số A/B và chênh lệch A−B · Tương quan trượt (+ ma trận).
  Bộ so sánh dựng sẵn (`PRESETS` trong `src/macro_compare.py`) và bộ riêng của từng người dùng (lưu cùng nơi lưu tuỳ chọn khác, tên tuỳ chọn `compare_presets`, tối đa 12 bộ).
- `src/macro_catalog.py` gom mọi chuỗi vào một danh mục (khoá dạng `bond:US10Y`, `world:SPX`, `macro:DXY`, `vn:VNINDEX`, `ind:<ngành>`, `stk:<mã>`);
  `src/macro_compare.py` chứa logic thuần pandas (căn chỉnh lịch, chuẩn hóa, tỷ số, tương quan) có kiểm thử ở `tests/test_macro_compare.py`.
- **Chỉ số ngành** trong So sánh là chỉ số tự tính: trung bình cộng lợi suất ngày của các mã trong ngành (trọng số bằng nhau, gốc 100, kẹp ±15%/ngày).
  Đây không phải chỉ số ngành chính thức và dùng danh sách mã hiện tại cho cả quá khứ.
- Trái phiếu lấy từ TradingView (theo tuần); `US10Y` của FRED bị bỏ khỏi danh mục để tránh trùng với bản TradingView (hai nguồn lệch số).
- Hàng hóa bổ sung (WTI, bạc, đồng, khí tự nhiên, cà phê, đường, gạo, đậu tương) lấy qua yfinance trong `fetch_macro.py`;
  cần chạy workflow `update_macro` một lần để có dữ liệu. Mã nào yfinance không trả dữ liệu sẽ bị bỏ qua và in cảnh báo.

## Bộ giao diện màu mắt (17 theme)
Ở thanh bên, nút **Giao diện** cho chọn theme gốc FinSight hoặc 1 trong 16 theme lấy cảm hứng từ màu mắt
(Xanh lá, Xám, Tím violet, Hổ phách, Xanh vàng kim…), kèm cường độ **họa tiết** Tắt / Nhẹ / Rõ.
- Lựa chọn lưu theo tài khoản (`auth.set_pref`: `eye_theme`, `eye_pattern`), đăng nhập lại vẫn giữ.
- Mỗi theme có cả bản **Sáng** và **Tối**; sáng/tối vẫn đổi ở menu ⋮ → Settings → Theme.
- Bảng màu nằm trong `src/themes.py`. Muốn thêm theme: thêm một dòng vào `_EYES`; độ tương phản được tự chỉnh,
  và `tests/test_themes.py` kiểm tra tương phản chữ/nút (WCAG) cho mọi theme ở cả hai chế độ.
- Màu tăng/giảm, màu trần/sàn/tham chiếu và màu mặc định của chỉ báo **không đổi theo theme** để không đọc nhầm tín hiệu giá.
- Giới hạn: `st.dataframe` và menu thả xuống được Streamlit vẽ theo `config.toml`, nên chỉ đổi sáng/tối, không đổi sắc màu theme.
