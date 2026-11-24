# Vision law 1.1.0-test.2 — bản thử Claims 1–16

Ngày triển khai: 2026-11-24. Nhánh: `test/claims-1-16`. Chưa phát hành hoặc thay bộ cài 1.0.0 trong menu ứng dụng.

## Chạy và dữ liệu

```bash
cd /home/alexdang/Codex/vision-law
./run-test.sh
```

Các entry point từ mã nguồn (`run.sh`, `launch.py`, `app.py`) cũng chuyển vào profile thử nghiệm. File thực thi đã cài tại `~/.local/share/vision-law/current` không đổi.

- Cấu hình test: `.test-profile/settings.ini`.
- Vault test: `.test-profile/vaults/<tên>-test-<mã>/`.
- Lần đầu lấy bản sao vault gần đây của bản chính. Các lần sau mở lại bản sao, giữ các thay đổi thử nghiệm.
- Chọn một vault bên ngoài trong bản test sẽ tạo/mở bản sao riêng, không mở trực tiếp thư mục nguồn để ghi. Vault mới tạo trong test cũng nằm trong vùng vault test.
- **Không đồng bộ sau khi sao chép:** nội dung viết trong test không tự về bản chính; nội dung mới ở bản chính không tự xuất hiện trong bản sao đã tạo. Muốn cập nhật bản sao cần thực hiện một đợt sao chép có chủ đích, giữ lại dữ liệu thử nghiệm trước.
- Khóa vault, log và bản nháp phục hồi dùng riêng. Không đưa `.test-profile` hoặc vault cá nhân vào Git/GitHub.

## Đối chiếu thay đổi

| Claim | Bản test |
|---|---|
| 1 | Hover có tiêu đề/mô tả mới; chọn thẻ mở khung đọc có cuộn bên phải, giữ hộp màu bên dưới. Nhấp đúp vẫn mở note đầy đủ. |
| 2 | Màu ↔ T1–T10 đồng bộ. Dữ liệu màu tùy chọn cũ được chuẩn hóa theo bậc trong bản sao. |
| 3 | Trái là nguồn dẫn vào, giữa là note hiện tại, phải là các đích dẫn tới. |
| 4 | Editor trực quan; bảng/định dạng hiển thị ngay. Dòng văn bản đang sửa có thể hiện cú pháp và ẩn khi rời dòng; danh sách/bảng được chỉnh trực tiếp. |
| 5 | Bảng → Markdown tự động, kể cả gỡ dẫn chiếu do bảng quản lý khi xóa ống. Dẫn chiếu tạo ở hai bên không tự thêm lên bảng. Có menu chọn đưa quan hệ lên từng bảng. |
| 6 | Màu ống tự theo thẻ đích. |
| 7 | Tự lưu mặc định sau khoảng nghỉ 2 giây, lưu phần còn chờ khi đóng. Lỗi lưu giữ bản nháp và báo rõ. |
| 8 | Guide ngang/dọc và vùng hút hẹp khoảng 4 pixel màn hình khi kéo một thẻ. Kéo lệch là thoát; không hút khi kéo nhiều thẻ cùng chọn. |
| 9 | Bảng trực quan: sửa ô, thêm/xóa/chọn hàng/cột, chia đều, kéo biên cột/biên phải bảng hoặc nhập tỷ lệ kích thước. |
| 10 | Nút thu nhỏ/phóng to/đóng cửa sổ ghi chú; dấu + cạnh tab; giữ chia đôi. |
| 11 | Toolbar định dạng trên hàng “Bảng hiện tại”, công cụ bảng có ngữ cảnh, dùng chung lệnh với phím tắt/menu. |
| 12 | Menu ngữ cảnh tiếng Việt có icon, các nhóm Định dạng/Đoạn văn/Chèn và cắt/sao chép/dán/dán thuần/chọn tất cả. Nội dung submenu dựa trên chức năng cơ bản đã yêu cầu, vì ảnh gốc chưa mở submenu. |
| 13 | Sáu cách sắp xếp và lọc tất cả/chỉ ghi chú/chỉ bảng; giữ cây thư mục. Ngày tạo dùng birth time thật nếu hệ thống cung cấp, không dùng ctime. |
| 14 | Tạo ngay “Chưa đặt tên”, tự thêm số khi trùng. |
| 15 | Nhấp đúp nền trống tạo note/thẻ tại vị trí đó. |
| 16 | Bấm cổng đang có ống để chọn “Chuyển đầu ống…” hoặc tạo mới, rồi bấm cổng khác trên cùng thẻ; vẫn có kéo gần đầu ống, menu chuột phải và nền/Esc để hủy. |

## Nguyên tắc liên kết

Xóa ống gỡ đóng góp của đúng bảng khỏi khối dẫn chiếu trong Markdown. Nếu quan hệ còn trên bảng khác hoặc được tạo riêng từ ghi chú, dẫn chiếu đó vẫn còn. Đường ống có hướng và danh mục được giữ khi chỉ chuyển cổng.

Trong lược đồ, menu “Đưa liên kết lên bảng này” nhập một quan hệ; menu “Chọn liên kết đưa lên bảng…” trên thẻ hoặc menu ghi chú cho chọn nhiều quan hệ. Mặc định không chọn sẵn.

Xóa liên kết từ hai bên là thao tác khác: có xác nhận và gỡ quan hệ khỏi ghi chú/các bảng sử dụng nó, không xóa ghi chú đích. Wikilink cũ bị ẩn trong editor nhưng vẫn được giữ trong dữ liệu, không vô tình mất khi sửa nội dung giữa.

## Giới hạn cần kiểm tra thực tế

Đây là bản test thay đổi lớn editor, không bảo đảm tương đương toàn bộ Obsidian hoặc Word. Đã hỗ trợ các định dạng cơ bản, bảng không gộp ô và thao tác bố trí cột/bảng. Chưa hỗ trợ toàn bộ tính năng Word như gộp/tách ô hoặc chiều cao hàng cố định.

Bảng lưu nội dung bằng Markdown; tỷ lệ kích thước ở HTML comment `vision-law-table-widths`. Obsidian đọc nội dung bảng nhưng không nhất thiết dùng kích thước tùy chỉnh này. Khi sửa nội dung rich text, Markdown có thể được chuẩn hóa cú pháp; chỉ xem/rời dòng không tự ghi lại file.

Cần bạn thử trực tiếp: cảm giác hút, đổi cổng có nhiều đường chung cổng, nhập tiếng Việt/IME, chọn vùng trong bảng, độ rộng cửa sổ nhỏ, preview sát mép và kéo thả cửa sổ/tab. Bộ kiểm thử tự động offscreen không thay thế việc kiểm tra cảm giác sử dụng trên Wayland thật.

Menu ứng dụng “Vision law” vẫn là 1.0.0. Chỉ chốt nâng cấp và đăng GitHub sau khi bạn duyệt bản test.

## Kiểm tra đã thực hiện

- 53 unittest vượt qua trong khoảng 18 giây, gồm kiểm thử cũ đã cập nhật theo hành vi mới và 11 kiểm thử tích hợp cho đợt này.
- Kiểm tra khởi chạy từ `launch.py --smoke-test` trong profile tạm độc lập: `SMOKE_OK 1.1.0-test.2`.
- Đã mở cửa sổ test trên desktop Linux thật, xác nhận tiêu đề `Vision law TEST` và đường dẫn vault nằm trong `.test-profile/vaults`.
- Xác nhận binary đã cài vẫn báo `Vision law 1.0.0`; không thay launcher bản chính hoặc đăng thay đổi lên GitHub.


## Bổ sung: lọc ghi chú trước khi thêm lên bảng

Trong “Thêm từ thư mục”, dùng ô tìm kiếm và dropdown Thư mục. Chọn “Gốc vault” và bỏ “Gồm thư mục con” để chỉ xem ghi chú nằm trực tiếp ở gốc. Bộ lọc “Chỉ hiện ghi chú chưa có trên bảng” giúp tránh chọn lại các thẻ đã có. Để thêm toàn thư mục, chọn thư mục → Chọn tất cả kết quả → Thêm. Đổi bộ lọc sẽ bỏ chọn các mục bị ẩn.

Nếu cửa sổ TEST đang chạy từ trước khi sửa, đóng và mở lại bằng `./run-test.sh` để nhận giao diện này; không cần cập nhật bản chính.


## Bổ sung: tên ghi chú thống nhất — test.2

Tên trên đầu ghi chú đồng thời là tên tệp. Nhấn Enter sau khi sửa tên, hoặc chờ tự lưu, để cập nhật tệp, tab, cây thư mục, thẻ và các dẫn chiếu xác định được trên mọi bảng. Đổi bằng F2 trong cây tệp cũng cập nhật tiêu đề và giữ cửa sổ đang mở. Alias tự đặt được giữ nguyên; không tìm/thay mọi chữ trùng tên trong văn bản.

Với ghi chú đã lệch tên từ phiên bản test trước, nhấn Enter tại tiêu đề hoặc lưu một lần để đồng bộ. Tên phải hợp lệ với tệp; nếu trùng tên trong cùng thư mục, app báo lỗi và không ghi đè. Bản nháp của các ghi chú đang mở được lưu trước khi đổi đường dẫn.

Bản đang chạy cần đóng/mở lại để nạp mã mới; cửa sổ mới có nhãn `Vision law TEST 1.1.0-test.2`. Bản chính vẫn không đổi.

Kiểm tra sau sửa đổi tên: toàn bộ 60 unittest đạt (khoảng 20 giây); kiểm tra Enter tại tiêu đề đổi tên ngay và giữ cửa sổ ghi chú đang mở.
