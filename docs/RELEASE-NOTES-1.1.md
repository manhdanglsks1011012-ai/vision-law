# Vision law 1.1.0

Chốt từ bản thử nghiệm 1.1.0-test.105 và các sửa lỗi phát hiện khi kiểm tra phát hành.

## Có gì mới

- Bảng: nhánh trên ống; các dạng U/C và dạng ngược; điều chỉnh khoảng vòng; căn thẻ khi giữ Ctrl; tìm vị trí ghi chú; chèn bảng bằng khung xem trước; di chuyển nhóm.
- Khu vực 5 cấp; lọc nhiều cấp ghi chú T1–T10 bằng dấu tích; thẻ mới mặc định T10.
- Ctrl+E bật/tắt Chế độ xem bảng; highlight liên kết ở Chế độ xem hoặc khi zoom dưới 60%.
- Trình soạn thảo: live Markdown, thanh công cụ, heading thu gọn, bảng hàng/cột, footnote, highlight, ảnh nhúng, liên kết web Ctrl+click.
- Mở/xem nhanh, sao chép trong xem nhanh, chọn ghi chú/thư mục bằng tìm kiếm; cửa sổ và tab nội bộ.
- Sửa lịch sử Ctrl+Z/Y sau đổi tên, thao tác nhanh và mất sự kiện thả chuột; giữ bản nháp khi hoàn tác bảng.
- Đổi tên đồng bộ tệp/tham chiếu/tab/bảng; giảm chi phí cập nhật lịch sử. Cây thư mục giữ vùng nhìn khi làm việc ở bảng và ghi chú.
- Thùng rác hệ điều hành, khôi phục/xóa vĩnh viễn; dẫn chiếu dự phòng có nguồn gốc rõ ràng.

## Cập nhật và dữ liệu

Đóng phiên cũ trước khi cập nhật. Giữ một bản sao toàn bộ vault, gồm `.vlaw`, `.vision-law`, `.md` và ảnh đính kèm cũ. Cài binary không chép dữ liệu TEST vào vault chính. Các tính năng bảng mới có thể không hiện đúng nếu quay về 1.0.0.

Ảnh mới nằm trong Markdown dưới dạng data URI. Chưa xác minh khả năng hiển thị ảnh nhúng này trong Obsidian; ảnh cũ dùng đường dẫn không bị chuyển đổi tự động. Wikilink vẫn được xuất trong phần dẫn chiếu dự phòng.

## Tải và chạy

- Portable: giải nén `vision-law-1.1.0-linux-x86_64.tar.gz`, chạy `./app/vision-law`; `./install-user.sh` thêm vào menu ứng dụng.
- Debian/Ubuntu: `vision-law_1.1.0_amd64.deb`.
- Nguồn tương ứng: `vision-law-1.1.0-source.tar.gz`.
- Kiểm tra các tệp bằng `sha256sum --check SHA256SUMS`.

Nền tảng đóng gói: Ubuntu 26.04 x86_64, glibc 2.43. Chưa xác nhận Windows, Linux cũ hơn hay máy ảo sạch. Kết quả tự động dùng Qt offscreen; không thay thế kiểm tra mọi cử chỉ desktop.

GPL-3.0-only. Không kèm vault hoặc tài liệu cá nhân. Xem `docs/RELEASE-VALIDATION-1.1.md` để biết bằng chứng kiểm tra.
