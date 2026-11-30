# Kiểm tra Vision law 1.1.0

Ngày chốt: 30/11/2026. Chốt từ test .105; sửa thêm guard sự kiện khi hủy popup cấp và vòng đời widget của hai bộ test.

- 329 kiểm thử qua trong 98 module riêng; mỗi module chạy HOME/XDG tạm, Qt offscreen. test_profile.py là module chạy app, không phải bộ unittest.
- Lệnh lặp lại: `python3 packaging/run_checks.py`; log và summary ở `release/checks/`. Script trả mã lỗi nếu có bài test lỗi, timeout hoặc tiến trình sập.
- Tập trung: bảo toàn ghi chú, backup/conflict/lease, references và rename; undo/redo, kéo và nhánh; trình soạn/table/ảnh; folder/navigation, bản nháp và thùng rác.
- Có kiểm thử bảng lớn/overview và benchmark rename; số đo hiệu năng theo môi trường, không cam kết mọi vault đều có cùng tốc độ.

## Đóng gói

Python 3.14.4, PyQt6/Qt 6.10.2, PyInstaller 6.22.3; Ubuntu 26.04 x86_64, glibc 2.43. Build Linux portable và Debian từ cùng nguồn đã commit. `packaging/build_release.py` từ chối working tree chưa commit; mã nguồn trong archive được lấy từ Git, không từ vault thử nghiệm.

`packaging/verify_release.py` giải nén và chạy smoke-test, cài/cài lại/gỡ trong XDG tạm, validate desktop, kiểm tra thư viện thiếu. Báo cáo máy sinh nằm trong `release/package-tests.txt`, đi kèm bộ chuẩn bị phát hành. `BUILD-INFO.json` ghi phiên bản và commit nguồn; `SHA256SUMS` kiểm tra ba gói chính.

Không cài đè ứng dụng thật hoặc mở vault người dùng trong quy trình kiểm tra. Chưa xác nhận máy ảo sạch, desktop/gesture thật, Windows hoặc Linux cũ hơn. Ảnh data URI trong Obsidian chưa được xác minh.

## Kiểm tra gói sau build

Đã phát hiện và sửa thiếu module nạp động khi mở note trong binary: build_binary.py đưa toàn bộ runtime module vào gói, loại test suite/launch_test. Smoke mode báo lỗi và thoát thay vì chờ modal offscreen. Chạy trực tiếp binary mới tạo/mở/sửa/lưu note trả `SMOKE_OK 1.1.0`, mã 0. 21 bài gate về release safety/stress/shortcuts/tiers chạy lại đạt sau sửa cấu hình.
