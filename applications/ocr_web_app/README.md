# PaddleOCR Document Search

Ứng dụng web chạy cục bộ trên Windows, sử dụng PaddleOCR Python trong repository này để OCR ảnh, tìm trong văn bản và lấy kết quả tìm kiếm Serper.

## Tính năng

- Sau khi OCR, tự tìm bốn gợi ý bằng Serper API: truy vấn riêng cho Shopee, Fahasa và hai chủ đề liên quan; hiển thị URL kết quả để bấm mở. Cấu hình key trong `.streamlit/secrets.toml` hoặc biến môi trường `SERPER_API_KEY`; app không hiển thị key trên giao diện.

- Nhận tối đa 3 ảnh trong một lần: PNG, JPG/JPEG, WEBP, BMP, TIFF.
- Chọn ngôn ngữ OCR: Tiếng Việt (kết quả tự bỏ dấu các ký tự Latin) hoặc English. Chuẩn hóa dấu tiếng Việt diễn ra sau nhận dạng, không làm tăng độ chính xác của mô hình OCR.
- Tự động phân loại hướng tài liệu và nhận diện hướng dòng chữ (có thể tắt trong cấu hình); không bật hiệu chỉnh cong/méo.
- Hiển thị văn bản theo tệp/trang cùng độ tin cậy; tìm từ khóa bên trong kết quả.
- Tác giả được nhận diện riêng bằng nhãn hoặc so khớp gần đúng tối thiểu 90% với danh sách trong `author_rules.json`. App chọn thêm ba gợi ý tìm kiếm khác, loại tác giả và tên/nhãn nhà xuất bản khỏi danh sách đó; KeyBERT xếp hạng các dòng OCR còn lại.
- KeyBERT xếp hạng các dòng OCR theo mức liên quan, dùng mô hình đa ngôn ngữ được tải ở lần đầu; nếu mô hình không khả dụng, app quay lại cách xếp hạng dự phòng.
- Tải kết quả OCR về TXT hoặc JSON.
- Khi chọn Tiếng Việt, app dùng model PP-OCRv6 medium để ưu tiên độ chính xác, sau đó chuyển kết quả sang không dấu; lần đầu có thể tải model và tốn thêm RAM/thời gian. Các ngôn ngữ khác dùng model nhỏ/mobile để giảm tải. App giới hạn một luồng CPU, tối đa 3 file mỗi lượt và tổng dung lượng tối đa 30 MB (15 MB/file).
- Khi chạy trên máy cá nhân, ảnh được OCR trên máy đó; khi dùng Cloud, ảnh tải lên được gửi tới máy chủ Cloud. Sau khi OCR, app tự gửi cụm từ trích xuất từ ảnh tới Serper để tìm web; ảnh không được gửi tới Serper.

## Cài đặt và chạy

Mở PowerShell tại thư mục gốc `PaddleOCR-main` và dùng đúng môi trường ảo đã cài PaddleOCR:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r applications\ocr_web_app\requirements.txt
python -m streamlit run applications\ocr_web_app\app.py
```

Streamlit sẽ in địa chỉ local, thường là `http://localhost:8501`. Mở địa chỉ đó trong trình duyệt. Lần đầu chọn OCR có thể tải model nên cần Internet; những lần sau model được lưu cache.

Để bật tìm kiếm Serper khi chạy local, tạo `.streamlit/secrets.toml` ở thư mục gốc (không commit file này lên GitHub):

```toml
SERPER_API_KEY = "YOUR_SERPER_KEY"
```

> Nếu PaddleOCR đã được cài ở môi trường khác, hãy kích hoạt môi trường đó thay cho `.venv`. App thêm thư mục repository vào đường dẫn import để ưu tiên package PaddleOCR trong repository.

## Đưa website lên Internet bằng Streamlit Community Cloud

Ứng dụng này có thể triển khai từ GitHub. Mã nguồn PaddleOCR trong thư mục gốc cũng cần có trên repository vì app dùng package trong repository; file phụ thuộc cloud riêng của app nằm cạnh `app.py`.

1. Tạo repository trên GitHub (nên để **Private** nếu chưa muốn công khai mã nguồn) và đẩy nhánh chứa dự án lên GitHub.
2. Không đẩy `.venv`, ảnh/tài liệu riêng, `ocr_output` hoặc model cache lên GitHub. Tạo/kiểm tra `.gitignore` trước khi commit; repository hiện tại chưa bỏ qua tất cả các mục này.
3. Đăng nhập tại [share.streamlit.io](https://share.streamlit.io/) bằng tài khoản GitHub, chọn **Create app**, rồi chọn repository, branch và đường dẫn entrypoint:
	`applications/ocr_web_app/app.py`
4. Chọn Python 3.12 để gần với môi trường phát triển hiện tại, rồi Deploy. Trong **App settings → Secrets**, thêm `SERPER_API_KEY = "YOUR_SERPER_KEY"` rồi Save để bật tìm kiếm web. Không đưa key vào mã nguồn hoặc GitHub. Lần đầu cài PaddleX và tải model có thể mất thời gian; nếu build hoặc chạy bị giới hạn RAM/CPU của gói cloud, hãy dùng VPS/máy chủ có tài nguyên cao hơn.
5. Chia sẻ URL dạng `https://<ten-app>.streamlit.app`. Khi sửa mã trong VS Code, commit và push lên cùng branch; Community Cloud sẽ tự cập nhật ứng dụng sau khi xử lý thay đổi.

App đặt giới hạn upload ở `.streamlit/config.toml` tại thư mục gốc. Khi cần xử lý file lớn hơn hoặc nhiều người dùng đồng thời, nên chuyển sang máy chủ có RAM/CPU cao hơn thay vì tăng giới hạn upload trên gói Cloud miễn phí.

> App hiện chưa có đăng nhập và cho phép tải tài liệu lên. Trên Cloud, người truy cập có thể dùng lượt Serper của cấu hình app; chỉ chia sẻ với nhóm đáng tin cậy, không tải giấy tờ nhạy cảm lên và không để lộ API key. Muốn mở rộng cho công chúng, cần bổ sung xác thực, giới hạn tần suất và thông báo quyền riêng tư.

## Ghi chú

- Ứng dụng hiện chỉ nhận ảnh; PDF không được hỗ trợ để giảm tải xử lý trên Cloud.
- Từ khóa sách được trích bằng heuristic từ OCR: tác giả chỉ được nhận diện khi có nhãn rõ như “Tác giả/Author/By”; các cụm 1–4 từ còn lại được xếp theo độ tin cậy và lặp lại giữa ảnh. Đây không phải nhận diện thực thể/ngữ nghĩa; nếu bìa chỉ ghi tên tác giả mà không có nhãn, có thể cần sửa tay. Luôn kiểm tra gợi ý khi OCR sai hoặc chỉ tải một ảnh.
- Kết quả OCR và từ khóa web không được lưu tự động sau khi đóng phiên; hãy tải TXT/JSON nếu cần lưu.
