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


## Liên kết và accent tím — test.3

Đóng/mở lại bản TEST để nạp sửa đổi. Dùng Ctrl+K hoặc nút ↗ để chèn/sửa link. Có thể chọn chữ rồi dán URL để biến chữ thành liên kết. Gõ `[tên](URL)` rồi chuyển con trỏ sang dòng khác để xem tên được định dạng. Ctrl+click để mở khi soạn thảo; chế độ đọc chỉ cần click. Liên kết nội bộ [[...]] vẫn quản lý ở hai bên.

Màu tím áp dụng cho liên kết và ký hiệu Markdown, không đổi màu chữ thường/tiêu đề hoặc ý nghĩa màu bậc. Dạng link lồng lỗi do rich-paste cũ được nhận diện hẹp và sửa khi note được mở lại/tự lưu, giữ backup. Đã chạy 80 kiểm thử cho toàn bộ working tree, bao gồm các thay đổi bàn giao.


## Footnote — test.4

Dùng Ctrl+Alt+F hoặc nút x¹ để thêm chú thích. App chèn tham chiếu và chuyển xuống cuối ghi chú để viết nội dung. Có thể gõ trực tiếp:

```markdown
Nội dung cần chú thích[^1].

[^1]: Nội dung chú thích.
    Dòng tiếp theo thuộc cùng chú thích.
```

Rời dòng để thấy số nhỏ màu tím. Ctrl+click vào số để tới nội dung trong chế độ soạn; bấm nhãn ↩ để quay lại (Ctrl+click khi soạn). Chế độ đọc và preview dùng click thường. ID số tạo mới lấy số tiếp theo; ID gõ thủ công được giữ nguyên. Footnote nằm trong file Markdown, đọc được bằng Obsidian.

Bản test cũ cần đóng/mở lại để nạp thay đổi. Bản chính và GitHub giữ nguyên.

Kiểm tra sau bổ sung footnote: toàn bộ 89 unittest đạt trong khoảng 29 giây; 9 ca riêng cho chú thích, gồm giữ dữ liệu, bàn phím, nhiều dòng, điều hướng, tự lưu và định dạng cũ.


## Mở link ngoài — test.5

Đóng và mở lại bản TEST bằng `./run-test.sh`. Giữ Ctrl rồi click chuột trái vào tên liên kết trong phần soạn thảo để mở bằng trình duyệt mặc định của desktop. Click thường vẫn dùng để soạn thảo; chế độ đọc mở bằng click thường. Cấu hình trình duyệt lấy từ desktop thật, còn vault và cấu hình Vision law TEST vẫn độc lập với bản chính.


## Soạn thảo và cửa sổ — test.6

- Gõ văn bản dài: không dựng lại phần đọc bị ẩn; định dạng màu được gom sau khi gõ. Autosave nội dung không dựng lại hai cột dẫn chiếu.
- Ctrl+Z hoàn tác; Ctrl+Y hoặc Ctrl+Shift+Z khôi phục trong trình soạn thảo, không bị bảng chặn.
- Ctrl++ (hoặc Ctrl+=) tăng cỡ chữ nội dung; Ctrl+- giảm. Áp dụng cho phần giữa, cả soạn và đọc, không sửa Markdown.
- Giãn dòng 115%; khoảng cách đoạn 10,4 px (mốc 8 px tăng 30%). Giữ các dòng trắng người dùng nhập.
- Thu nhỏ cửa sổ ghi chú trở về bảng; ghi chú vẫn mở, chọn lại bằng bộ chuyển cửa sổ.


## Ký tự đặc biệt — test.7

Gõ chậm các ký tự `[`, `]`, `*`, `_`, dấu gạch chéo ngược hoặc `|`: không tự chèn dấu escape lên màn hình và không đổi vị trí con trỏ. Việc escape ký tự để lưu Markdown không còn bị nhầm thành yêu cầu hiển thị mã định dạng. Kiểm tra cả khi quay lại một dòng có ngoặc vuông. Các định dạng đậm, liên kết và footnote vẫn hiện mã theo vị trí soạn thảo.


## Hoàn tác chính xác — test.8

Lịch sử tách các thao tác gõ, thay vùng chọn, định dạng, dán, footnote, chèn/chỉnh bảng; không gộp chỉ vì chúng diễn ra liên tiếp trong nửa giây. Các ký tự gõ liền cùng vị trí được gom thành một lượt gõ; di chuyển con trỏ, xuống dòng hoặc thao tác khác bắt đầu lượt mới. Ctrl+Z/Ctrl+Y giữ bản hiển thị, vùng chọn và vị trí con trỏ, không dựng lại từ Markdown. Sửa sau hoàn tác sẽ bỏ nhánh khôi phục cũ.


## Đổi tên không chen ngang — test.9

Tự lưu không đổi tên khi con trỏ còn trong tiêu đề. Nhấn Enter hoặc chuyển sang phần nội dung để hoàn tất tên. Tên tạm rỗng, ký tự bị cấm, tên quá dài hoặc trùng tệp chỉ được báo ngay trong ghi chú khi lưu tự động, không bật hộp lỗi lặp lại. Nội dung tiếp tục lưu dưới tên cũ; tiêu đề đang nhập được giữ lại để sửa. Kiểm thử tên tiếng Việt `Bẫy`, tên tạm rỗng, dấu chấm cuối, dấu phân cách và tên trùng.


## Ghi chú mới theo thư mục bảng — test.10

Ghi chú tạo bằng ba click trên nền bảng hoặc nút `＋ Ghi chú` của bảng nằm cùng thư mục với tệp `.vlaw` đang mở. Ví dụ `Luật/Dân sự/Bảng.vlaw` tạo `Luật/Dân sự/Chưa đặt tên.md`. Bảng ở gốc vault tạo ghi chú ở gốc. Chuyển bảng sẽ dùng thư mục bảng mới. Chức năng tạo tại thư mục trong cây tệp và thiết lập nơi lưu mặc định vẫn giữ cách hoạt động riêng.


## Enter, danh sách thủ công và đường kẻ — test.11

- Đường kẻ ngang lưu đúng số dòng trắng đã nhập; chỉnh sửa, Ctrl+Z/Ctrl+Y và mở lại không tự thêm khoảng trắng.
- Enter sau chữ giữ định dạng ký tự cho dòng mới. Enter tiếp khi dòng định dạng còn trống chuyển chính dòng đó sang văn bản thường, không xóa dòng.
- Tắt tự nối số/gạch đầu dòng khi Enter. Số và dấu đầu dòng là ký tự chỉnh sửa được, không có thụt lề danh sách tự động; phần đọc cũng giữ số đã nhập. Các nút danh sách vẫn chèn dấu đầu dòng theo yêu cầu.


## Bảng trong chế độ soạn — test.12

Sửa ZeroDivisionError khi rê chuột trên bảng có độ rộng cột bằng 0 (đặc biệt bảng dán từ HTML). Bảng nhận độ rộng cột hợp lệ và khung ô thống nhất khi dán, mở hoặc hoàn tác. Dán bảng Markdown sẽ tạo bảng chỉnh sửa được ngay, không cần Ctrl+E. Kiểm tra dán Markdown/HTML, sửa ô, rê chuột, chỉnh độ rộng, hoàn tác/khôi phục và mở lại.


## Menu bảng — test.13

Sửa nền đen của menu Bố trí: kiểu nền trong suốt của phần nội dung không còn áp dụng sang menu con. Menu có nền xám đậm, khung lưới chọn kích thước nhìn rõ, tô tím vùng hàng/cột khi rê chuột.


## Đổi cấp tiêu đề — test.14

Sửa đổi H1–H6 trên dòng đang lộ mã Markdown: chỉ thay dấu `#` đầu dòng, không chọn/xóa dấu ngắt đoạn hoặc nội dung. Giữ nguyên chữ đậm bên trong, các dòng lân cận và vị trí chọn; Ctrl+Z/Ctrl+Y khôi phục đúng thao tác đổi cấp. Kiểm tra cả chọn H3 từ toolbar và quay về đoạn văn thường.


## Heading và thu gọn — test.15

H1–H6 cùng cỡ chữ bằng 120% chữ thường, đồng bộ khi Ctrl++/Ctrl+- và khi chuyển chế độ đọc. Bấm mũi tên cạnh heading để thu gọn nội dung đến heading tiếp theo cùng cấp hoặc cao hơn. Mở bằng mũi tên giữ trạng thái heading con; bấm `…` cạnh heading đã thu gọn sẽ mở toàn bộ nội dung và mọi heading con. Đây là trạng thái hiển thị, không xóa nội dung hoặc thay đổi Markdown.


## Dán bảng kèm link — test.16

Ưu tiên cấu trúc bảng HTML trong clipboard trước xử lý văn bản có liên kết/footnote. Bảng có đoạn văn trước/sau và liên kết trong ô vẫn hiện ngay ở phần soạn; undo/redo giữ cấu trúc và nguồn link. Cần đóng hoàn toàn cửa sổ TEST rồi chạy lại `./run-test.sh`; sửa file mã nguồn không tự thay mã trong tiến trình đang mở. Phiên bản mới hiển thị ở tiêu đề cửa sổ chính.


## Nhiều H1 liên tiếp — test.17

Giữ cấp heading khi rời dòng đang hiện mã Markdown; các H1 liên tiếp không bị chuyển thành đoạn văn chỉ có chữ đậm. Áp dụng cả gõ `#`, chọn H1 trên toolbar, dán và chèn footnote. Toolbar nhận đúng cấp của dòng đang hiện mã. Thu gọn H1 đầu không ẩn H1 tiếp theo; đổi vị trí soạn, undo/redo và mở lại vẫn giữ cấp.


## Mở ghi chú từ cây tệp — test.18

Click ghi chú trong danh sách trái hoặc chọn rồi Enter chỉ mở tài liệu, không thêm thẻ vào bảng, không thay bố cục hoặc vị trí nhìn của bảng. Thêm ghi chú vào bảng vẫn dùng chức năng thêm chủ động. Ghi chú tạo mới trực tiếp trên bảng vẫn được thêm vào bảng như trước.


## Khung xem nhanh — test.19

Nới khung xem nhanh từ 355 lên tối đa 560 px, tự co theo vùng bảng khi cửa sổ hẹp. Cuộn trong nội dung vẫn đọc bình thường; đến đầu/cuối không truyền thao tác sang bảng. Cuộn trên tiêu đề/viền cũng không làm bảng di chuyển. Chặn cử chỉ native trong vùng đọc để không truyền thu phóng xuống bảng.


## Giữ cổng đã có ống để nối mới — test.20

Giữ chuột trái trên dấu + đã có kết nối trong khoảng 3 giây để chọn tạo liên kết mới. Sau đó kéo tới cổng đích và thả, hoặc thả tại nguồn rồi click cổng đích. Các ống cũ giữ nguyên; kéo nhanh trước mốc giữ vẫn chuyển đầu ống. Click nền hoặc Esc hủy. Thanh trạng thái báo khi đã chuyển sang nối mới.


## Ưu tiên đọc khi thu nhỏ bảng — test.21

Dưới 55%, dấu + không bắt chuột để tạo/chuyển đường nối; click vào thẻ/cổng sẽ xem nhanh, nhấp đúp mở ghi chú. Từ 55% trở lên, nối và chuyển cổng hoạt động như trước, gồm giữ cổng 3 giây. Thu nhỏ xuống dưới ngưỡng khi đang nối sẽ hủy thao tác chờ, giữ nguyên các liên kết đã lưu.


## Vòng giữ chuột ở cổng nối — test.22

Cổng + đã có một/nhiều ống hiển thị vòng tím chạy 3 giây khi giữ chuột. Khi đủ thời gian vòng chuyển xanh, hiện dấu kiểm: kéo tới đích hoặc thả rồi click đích để thêm liên kết mới, giữ nguyên mọi ống cũ. Rung tay nhỏ trong vùng cổng không kích hoạt chuyển đầu ống. Kéo ra ngoài vùng cổng trước khi đủ thời gian vẫn chuyển đầu ống; Esc, click nền, thu nhỏ dưới 55% hủy và dừng vòng.


## Nhãn liên kết gần đích — test.23

Chuyển nhãn phân loại và ghi chú đường nối về sát cổng đi vào ghi chú đích, không đặt giữa đoạn dài nhất của ống. Nét dẫn mảnh nối nhãn tới cổng để xác định rõ liên kết. Các nhãn cùng vào một cổng xếp lệch nhau; ghi chú riêng vẫn ở phía đối diện nhãn phân loại. Khi di chuyển ghi chú hoặc chuyển cổng, nhãn bám theo vị trí mới.


## Kéo thả thư mục — test.24

Kéo ghi chú có thẻ xem trước gọn đi theo chuột; thư mục đích có viền tím chuyển động nhẹ, tự mở sau 650 ms giữ chuột. Thả thành công hiện viền xanh/dấu kiểm rồi mờ dần tại ghi chú đã chuyển. Vị trí không hợp lệ (trùng tên, cùng thư mục, kéo thư mục vào chính nó/thư mục con) báo đỏ và không di chuyển. Giữ cơ chế cập nhật đường dẫn/liên kết của thao tác di chuyển cũ.


## Kéo từ danh sách vào bảng — test.25

Kéo ghi chú từ cây tệp sang bảng: khung tím đứt nét xem trước vị trí thẻ; thả để thêm vào bảng, giữ nguyên tệp và thư mục. Nếu thẻ đã có trong bảng, chuyển thẻ đó tới điểm thả, không tạo bản trùng. Kéo vào thư mục vẫn là di chuyển tệp. Hủy kéo không thêm thẻ; Ctrl+Z/Ctrl+Y hoàn tác/khôi phục thao tác thả.


## Ngưỡng nối cổng — test.26

Nâng ngưỡng tương tác cổng từ 40% lên 55%. Dưới 55% click để đọc; từ đúng 55% mới nối/chuyển đầu ống.


## Vị trí xem trước tránh thanh phân loại — test.27

Ưu tiên khung bên phải; khi thiếu chỗ hoặc che bảng màu/cấp T, thử bên trái/trên/dưới và các góc trống. Nếu không đủ chỗ cho khung đầy đủ, co vừa vùng trống để giữ thanh phân loại có thể thao tác. Vị trí cập nhật khi thu phóng, di chuyển bảng hoặc đổi kích thước cửa sổ.


## Xóa tệp ghi chú từ bảng — test.28

Menu chuột phải trên thẻ có `Xóa ghi chú khỏi vault…`, tách biệt với `Bỏ ghi chú khỏi bảng (giữ tệp)`. Xác nhận xóa sẽ lưu bản nháp đang mở, chuyển Markdown vào `.trash` và tải lại danh sách/bảng. Ghi chú không còn xuất hiện ở mọi bảng do tệp đã bị loại khỏi vault đang dùng. Chọn Không giữ nguyên tệp và tài liệu đang mở.


## Sao chép trong xem nhanh — test.29

Khung xem nhanh nhận focus khi bôi đen để Ctrl+C/context menu sao chép đúng nội dung, không truyền thao tác chuột xuống bảng. Thêm nút sao chép: có vùng chọn thì chép vùng chọn; không có thì chép toàn bộ phần nội dung. Tiêu đề và mô tả cũng bôi đen được. Tương tác trong khung không tự đóng khung; click nền bảng hoặc nút × vẫn đóng như trước.


## Đóng mở ghi chú — test.30

Thêm chuyển cảnh mờ nhẹ khoảng 145 ms khi mở/đóng ghi chú, thu nhỏ hoặc trở về bảng. Dùng ảnh chụp của khung cũ để không chạy hiệu ứng trên toàn bộ trình soạn thảo; không chặn thao tác hay trì hoãn lưu/đóng dữ liệu. Chuyển nhanh sẽ thay hiệu ứng đang chạy thay vì xếp hàng.


## Chế độ xem bảng — test.31

Nút `Chế độ xem` trên thanh bảng bật/tắt khóa chỉnh sửa, lưu riêng trong từng tệp bảng. Vẫn chọn/xem nhanh, mở ghi chú và đổi T1–T10/màu tương ứng; cuộn/thu phóng để đọc. Khóa kéo thẻ, tạo thẻ ba click, thêm từ danh sách, xóa thẻ/tệp từ bảng, tạo/xóa/chuyển ống, chỉnh nhãn đường nối và undo/redo bố cục. Tắt chế độ để chỉnh sửa lại. Khi bật sẽ hủy thao tác nối/kéo đang chờ.


## Dán thuần bỏ dòng trống — test.32

Ctrl+Shift+V bỏ các dòng rỗng hoặc chỉ có khoảng trắng trong phần clipboard trước khi dán. Giữ nguyên thụt lề/khoảng trắng của dòng có chữ, không động vào các dòng trống đã có trong ghi chú. Ctrl+V không lọc. Paste chỉ có dòng trống không xóa vùng chọn. Undo/redo xử lý một lần dán như một thao tác.


## Đổi tên và tự lưu không nháy — test.33

Gom cập nhật giao diện của đổi tên thành một lượt, giữ focus và các trường tiêu đề/mô tả không thay đổi. Không chạy chuyển cảnh khi đổi tên/lưu. Tự lưu nội dung không dựng lại đường ống, tooltip thẻ hoặc sắp xếp cây theo tên; chỉ sắp xếp khi dùng thứ tự theo ngày sửa. Phần đọc không dựng lại nếu nguồn không đổi. Hiệu ứng mở/đóng vẫn giữ cho thao tác mở/đóng thật.


## Căn lề phần soạn — test.34

Tiêu đề và mô tả ngắn dùng cùng khoảng lề trong 24 px của nội dung, chừa vùng mũi tên thu gọn ở bên trái. Khi rời ô mô tả/tiêu đề, đưa vị trí hiển thị về đầu dòng để mô tả dài không còn bị trượt mất phần mở đầu; văn bản vẫn giữ nguyên.


## Mô tả ngắn tự ngắt dòng — test.35

Ô mô tả chuyển sang văn bản nhiều dòng, tự ngắt khi dài và tăng chiều cao theo nội dung. Giữ lề 24 px đồng bộ tiêu đề/nội dung, không cuộn ngang cắt mất chữ. Tự lưu/đổi tên giữ nguyên toàn bộ mô tả; xuống dòng tự hiển thị không thêm ký tự ngắt dòng vào dữ liệu.


## Giãn dòng khi dán thuần — test.36

Ctrl+Shift+V áp dụng giãn dòng 115% và khoảng cách đoạn 10,4 px cho toàn bộ các đoạn vừa dán, thay vì chỉ đoạn cuối. Hiệu lực ngay trong chế độ soạn; undo/redo giữ định dạng hiển thị. Bộ lọc dòng trống riêng của Ctrl+Shift+V vẫn hoạt động, không đổi văn bản ngoài vùng dán.


## Căn lưới chọn bảng — test.38

Lưới chọn hàng/cột nằm giữa menu và ô chứa vừa khít kích thước các ô, bỏ khoảng dư dưới/phải. Màu chọn được xóa khi rời lưới, kể cả khi chuyển sang các lệnh bố trí bảng trong cùng menu.


## Đóng tab bảng cuối — test.39

Đóng tab bảng cuối hiển thị màn hình `Bạn muốn mở bảng nào?` với nút + chọn bảng đã lưu, không tạo tệp bảng mới. Các bảng đã lưu vẫn nằm trong cây tệp. Trạng thái không mở bảng được giữ khi tải lại/khởi động lại. Tạo bảng mới chỉ thực hiện khi chủ động chọn chức năng tạo.


## Quản lý thùng rác vault — test.40

Mở từ menu tên vault hoặc chuột phải danh sách tệp → `Thùng rác của vault…`. Có danh sách tên/vị trí gốc/loại/ngày xóa, tìm kiếm, chọn nhiều mục, khôi phục, xóa vĩnh viễn và dọn sạch. Khôi phục về vị trí gốc; tên trùng không bị ghi đè. Mọi thao tác xóa vĩnh viễn đều hỏi xác nhận, mặc định Không. Chỉ thao tác các mục được lập chỉ mục bên trong `.trash`; không theo symlink ra ngoài.


## Nhóm mặc định Đi tiếp / Câu hỏi — test.41

Hai bên lược đồ có `Đi tiếp` ở trên cùng (trước Chưa phân loại) và `Câu hỏi` ở dưới cùng danh sách nhóm. Bảng cũ tự bổ sung hai nhóm nếu chưa có; nhóm đã tạo sẵn cùng tên được giữ ID và thành viên, không tạo trùng. Các nhóm tùy chỉnh ở giữa giữ thứ tự; không thay đổi liên kết hiện có.


## Màu danh mục — test.42

Các nhóm mặc định có màu riêng: Đi tiếp xanh dương, Giải thích tím, Ví dụ minh họa xanh lá, Phản biện cam, Ngoại lệ vàng, Câu hỏi hồng. Chưa phân loại và danh mục mới tự tạo mặc định xám. Bảng cũ được cập nhật bảng màu nhóm mặc định một lần, giữ ID và liên kết.


## Điều chỉnh danh mục — test.43

Chưa phân loại xuống cuối cùng, sau Câu hỏi. Màu: Đi tiếp xanh lá; Giải thích tím; Ví dụ minh họa xanh dương; Phản biện đỏ; Ngoại lệ hồng; Câu hỏi vàng. Nhóm mới và Chưa phân loại vẫn xám. Cập nhật bảng cũ theo bảng màu mới một lần.


## Rê chuột làm sáng liên kết — test.44

Rê lên ống hoặc nhãn liên kết sẽ làm sáng ống và hai ghi chú ở hai đầu, đồng thời làm dịu các thẻ/ống còn lại. Rời đường nối phục hồi độ sáng ban đầu. Không thay vùng chọn, cấp bậc, liên kết hay dữ liệu bảng; hoạt động cả trong chế độ xem.


## Nút rẽ nhánh trên đường liên kết — test.46

Thân mỗi ống có cổng + ở giữa. Nối từ cổng này tới ghi chú tạo quan hệ với chính đường gốc, không tự đổi thành liên kết trực tiếp giữa các ghi chú gốc. Có thể nối từ ghi chú vào đường, giữa các đường/nhánh, hoặc tạo nhánh từ một nhánh khác. Bấm–bấm hoặc kéo thả; giữ 3 giây ở cổng đã có nhánh để xác định thêm nhánh mới, kèm vòng tiến trình. Kéo nhanh cổng đã dùng để chuyển đầu nhánh; nền/Esc hủy.

Nhánh có menu phân loại/ghi chú/xóa riêng, lưu độc lập trong `branch_links` của tệp bảng; di chuyển hoặc đổi tên ghi chú giữ quan hệ, undo/redo lưu đúng cấu trúc. Xóa đường gốc xóa các nhánh phụ thuộc. Chế độ xem và ngưỡng 55% vẫn khóa tạo/sửa. Markdown dự phòng ghi dẫn chiếu kèm mô tả nhánh, không biến chúng thành cạnh trực tiếp trên bảng.


## Cấp mặc định cho thẻ mới — test.47

Ghi chú tạo trực tiếp trên bảng hoặc được thêm từ thư mục/kéo từ cây tệp nhận T10 màu xám (Normal Module) khi chưa có cấp đã lưu trên bảng đó. Không đổi cấp các thẻ đang có hoặc ghi đè cấp người dùng đã đặt.


## Nối từ ghi chú vào dấu + giữa ống — test.48

Sửa trường hợp kéo từ cổng ghi chú đã có ống vào dấu + giữa một ống khác: nhận là tạo nhánh mới, giữ nguyên ống cũ. Bấm–bấm và kéo thả từ cổng trống vẫn hoạt động; đổi cổng trên cùng ghi chú và giữ 3 giây để nối mới giữ nguyên. Kiểm thử chuột thực tế qua QTest cho hai chiều nối, cổng đã dùng, lưu nhánh, cùng hồi quy chuyển cổng/giữ chuột/ngưỡng thu phóng: 10 tests đạt.


## Highlight — test.49

Đồng nhất xử lý cú pháp ==...== khi tải ghi chú, rời dòng soạn thảo và đọc/xem trước. Sửa bật lại tô sáng sau khi bỏ định dạng; giữ Markdown và undo/redo. Không tô trong mã nội dòng/khối mã. Kiểm thử highlight cùng hồi quy editor, undo, link, footnote: 30 tests đạt.


## Giảm nháy khi soạn tên/mô tả — test.50

Tự lưu tên nháp dùng giá trị metadata riêng, không thay rồi khôi phục văn bản trong ô tên (giữ vùng chọn/con trỏ). Lưu mô tả chỉ cập nhật nhãn/tooltip dẫn chiếu tại chỗ, không dựng lại các nhóm hai bên. 14 kiểm thử liên quan tự lưu, đổi tên, bố cục và giữ focus/vùng chọn đạt; cần người dùng kiểm tra nháy thực tế trên desktop.


## Mũi tên xuống ở dòng kẻ — test.51

Sửa chuyển dòng kẻ Markdown sang dạng hiển thị khi rời dòng: đặt định dạng trên chính đoạn hiện tại thay vì chèn fragment Qt có thêm đoạn trống phía trước. Kiểm thử tái hiện mũi tên xuống xác nhận số đoạn và nguồn Markdown không đổi; cùng hồi quy Enter/undo/ký tự đặc biệt: 17 tests đạt.


## Tự focus nội dung khi mở/chuyển ghi chú — test.52

Theo yêu cầu mới, mở ghi chú, chuyển tab hoặc chọn cửa sổ qua Tab+Space đặt focus vào nội dung, giữ vị trí con trỏ hiện có. Chế độ đọc focus vào phần xem. Tab+Space giữ cơ chế cũ; Tab riêng trong editor vẫn thụt dòng. 8 kiểm thử chuyển trang/tab, gõ ngay, chuyển động và tự lưu không nháy đạt.


## Xóa nhanh/chuyển cổng nhánh — test.53

Ba lần bấm nhanh trên thân ống hoặc nhãn nhánh xóa nhánh, theo cùng cài đặt triple_click_unlink; đợi hết khoảng bấm mới mở hộp phân loại để không chặn thao tác. Xóa dùng lịch sử hoàn tác và dọn nhánh phụ thuộc. Cổng ghi chú chỉ gắn nhánh nhận kéo nhanh để chuyển đầu nhánh sang cổng khác; giữ 3 giây hoặc bấm ngắn rồi chọn đích để nối mới. Kiểm thử chuột cho cả đầu nguồn/đích, hủy bằng Esc, lưu/mở lại, ba click, bật/tắt, undo và hồi quy nối thường: 14 tests đạt.


## Ưu tiên ống ngắn khi chồng nhau — test.54

Xếp lớp chung ống thường và nhánh theo tổng chiều dài đường đi: ngắn hơn nằm trên và nhận click trước tại vùng giao/chồng. Cập nhật khi di chuyển ghi chú hoặc thay đổi đường; tất cả ống vẫn dưới ghi chú và đường nối tạm. 12 kiểm thử xếp lớp, đổi chiều dài, nối nhánh, hover và sửa ống đạt.


## Tiêu đề tab dài — test.55

Tab ghi chú dùng ElideRight: giữ phần đầu tên và rút gọn cuối bằng dấu … thay vì cắt chữ ở hai phía. Tooltip vẫn hiển thị tên đầy đủ. Kiểm tra style thực tế, tên dài, focus/chuyển tab và chuyển động cửa sổ: 5 tests đạt.


## Nút ghi chú đang mở trên bảng — test.56

Góc dưới bên phải có nút Ghi chú đang mở kèm số lượng. Menu nhóm theo cửa sổ, chọn tiêu đề để đưa đúng tab/cửa sổ hiện có ra trước, khôi phục cửa sổ thu nhỏ và giữ bản nháp. Không tạo thêm ghi chú hoặc thêm thẻ lên bảng; Tab+Space giữ nguyên. Nút khóa khi không còn ghi chú và neo theo kích thước viewport. 5 kiểm thử liên quan menu, khôi phục, bản nháp, resize, chuyển trang và hiệu ứng đạt.


## Chọn vùng, kéo nhóm và khu vực kiến thức — test.57

- Giữ chuột phải ở khoảng trống rồi kéo để chọn các thẻ giao với khung. Thanh nổi có Tạo khu vực / Bỏ chọn; Esc bỏ chọn, hoặc hủy kéo nhóm và trả về vị trí ban đầu.
- Kéo thân một thẻ trong nhóm đã chọn để di chuyển cả nhóm, giữ nguyên khoảng cách và không hút căn hàng riêng từng thẻ. Ống thường/nhánh theo các đầu nối, các ghi chú ngoài nhóm giữ nguyên. Lưu một lượt sau khi thả, hỗ trợ Ctrl+Z/Y.
- Tạo khu vực có cờ tên, nền mờ, bảng 72 màu từ đậm đến nhạt và chọn màu tùy chỉnh. Lưu riêng trong trường regions của .vlaw; kiểm tra dữ liệu trước ghi. Hình nằm phía sau thẻ/ống.
- Nút ⚑ Khu vực trên thanh bảng cho phép chọn thẻ trong vùng, đổi tên/màu/vị trí/kích thước hoặc xóa vùng (giữ ghi chú). Hiện khu vực có thể bật/tắt cả trong chế độ xem; các thao tác chỉnh sửa vẫn bị khóa khi xem.
- Kiểm thử kéo chuột phải, kéo nhóm giữ khoảng cách, cập nhật ống/nhánh, lưu/mở lại, undo/redo, tạo vùng, bảng màu, ẩn/hiện và khóa chỉnh sửa: toàn bộ 190 tests đạt. Đã kiểm tra ảnh giao diện bằng dữ liệu tạm; không thay ghi chú người dùng.


## Hộp mở ghi chú từ dấu + — test.58

Thay QInputDialog danh sách đường dẫn dài bằng NoteOpenPicker có kích thước giới hạn theo màn hình: tìm theo tên/tiêu đề, chọn thư mục dạng cây, gồm thư mục con, chỉ ghi chú đang mở. Danh sách tên/thư mục/trạng thái, mô tả ngắn của mục chọn, Enter/nhấp đúp để mở. Không thêm thẻ lên bảng; ghi chú chưa mở vào cửa sổ gọi dấu +, ghi chú đã mở dùng lại editor. Đồng bộ khi đổi tên trong lúc hộp đang tồn tại. 13 kiểm thử bao gồm đường dẫn dài, bộ lọc, Enter, mở/hủy, focus soạn thảo, đổi tên và tab đạt.


## Tối ưu kéo chọn chuột phải — test.59

Bỏ clearSelection/chọn lại toàn bộ theo từng sự kiện: chỉ đổi trạng thái thẻ thực sự thay đổi, chặn signal selectionChanged theo nhóm, không dựng lại ống hoặc bảng phân cấp trong khi kéo. Gộp cập nhật khung ở chu kỳ 16 ms và cache biên thẻ cho cả thao tác; thả chuột cập nhật ngay vị trí cuối. Chặn context menu phát ra từ lúc nhấn chuột (Linux) để không cướp thao tác kéo; click phải không kéo vẫn mở menu khi thả. Kiểm thử với 300 thẻ bổ sung không tạo tệp, không phát signal/reroute theo từng thẻ; kiểm thử context ở lúc nhấn/thả, kéo nhóm và hồi quy nhánh/chế độ xem: 16 tests đạt. Cần người dùng kiểm tra độ mượt thực tế trên touchpad/desktop.


## Ống chữ U ngược — test.60

Nối cổng trên với cổng trên tự đi lên–ngang–xuống. Đường ngang cao hơn các thẻ nằm giữa hai đầu để tránh xuyên thẻ; cập nhật khi thẻ di chuyển, hỗ trợ xem trước và chuyển cổng. Tận dụng cấu hình ports đã lưu, áp dụng cả liên kết hiện có có hai cổng trên, không thay dữ liệu quan hệ. Các kiểu L/ngang/dọc khác giữ nguyên. 15 kiểm thử hình học, thao tác chuột thật, tránh thẻ giữa, lưu cổng, đổi vị trí, nhánh, chuyển cổng và xếp lớp đạt.


## Tự cuộn khi nối tới mép bảng — test.61

Khi đang nối hoặc chuyển đầu ống thường/nhánh, con trỏ trong dải 48px ở mép viewport kích hoạt cuộn 16ms, tốc độ tăng dần khi sát mép và hỗ trợ góc chéo. Bảng tiếp tục dịch khi giữ chuột yên ở mép; đường nối tạm cập nhật đúng tọa độ thế giới dưới con trỏ. Dừng ở vùng giữa, rời viewport, chuyển cửa sổ, đóng app, Esc/hoàn tất, ngưỡng 55% hoặc chế độ xem. Mở rộng scene nếu chạm giới hạn không gian sẵn có. 14 kiểm thử riêng và hồi quy nối/nhánh/U/chuyển cổng đạt.


## Xóa trực tiếp và cờ khu vực dễ đọc khi thu nhỏ — test.62

Cờ khu vực là ô nổi theo viewport, giữ font 13px và tự xuống dòng, neo góc vùng và ghim trong màn hình khi góc vùng khuất; xếp dọc để giảm chồng nhãn. Tooltip có tên đầy đủ. Có nút × xóa trực tiếp và menu chuột phải sửa/xóa; giữ nguyên ghi chú/ống, hỗ trợ hoàn tác và lưu tệp bảng. Chế độ xem ẩn nút xóa, tùy chọn ẩn khu vực cũng ẩn cờ. 11 kiểm thử có hiển thị ở 10%, giữ cỡ chữ/chiều rộng, click xóa thật, dữ liệu ghi chú không đổi, undo và hồi quy vùng/view/autopan đạt.


## Đồng bộ tương tác các dạng ống và thêm chữ U — test.63

- Hai cổng dưới tạo U chạy phía dưới các thẻ nằm giữa, đối xứng U ngược hai cổng trên. Dùng cùng router cho preview, ống đã lưu và chuyển cổng; không đổi dữ liệu quan hệ.
- Chọn ống theo khoảng cách hình học tính bằng pixel viewport (10px), không phụ thuộc độ zoom. Ưu tiên đường gần con trỏ hơn, bằng khoảng cách thì ngắn hơn. Nhãn và các cổng/thẻ vẫn nhận thao tác riêng. Tooltip chỉ hiện phân loại.
- Tất cả dạng ống dùng chung Pipe/BranchPipe và pipe_interactions.py: hover làm sáng, tooltip, click phân loại, ba click xóa theo cài đặt, chuyển cổng, cổng giữa tạo nhánh, màu theo đích, xếp lớp, lưu/undo và khóa chỉnh sửa khi xem. Khi bổ sung dạng ống sau này, chỉ thay hình học; phải chạy lại cùng nhóm kiểm thử tương tác thay vì tạo luồng thao tác riêng.
- Kiểm thử U/U ngược cho hover, mở phân loại, tạo nhánh, xóa gốc dọn nhánh; kiểm tra ở zoom 25% đường gần hơn thắng đường ngắn hơn và tooltip đúng; kiểm tra trùng hẳn vẫn ưu tiên đường ngắn. 15 kiểm thử liên quan đạt.

Toàn bộ bộ kiểm thử sau cập nhật test.63: 203 tests đạt.


## Chữ C/C ngược và chỉnh khoảng vòng U/C — test.64

- Hai cổng trái → C vòng bên trái; hai cổng phải → C ngược vòng bên phải. Hai cổng trên/dưới giữ U ngược/U. Tự tránh thân thẻ nằm giữa, dùng chung renderer/preview/rewire và toàn bộ tương tác cũ.
- Bấm ống để mở tùy chỉnh, mục Khoảng vòng ra ngoài nhận 16–10.000 đơn vị bảng: tăng đẩy đoạn ngoài ra xa, giảm thu gần; không phụ thuộc zoom. Lưu route_gap riêng cho edge_styles hoặc branch_links; nhánh có cùng trường trong hộp phân loại. Giá trị cũ mặc định 64. Có undo/redo, giữ cổng/quan hệ/phân loại và vị trí ghi chú.
- Xác thực khoảng vòng hữu hạn trước khi lưu. Các dạng mới tiếp tục phải dùng cùng bộ nhận diện gần nhất, tooltip, hover, click phân loại, ba click xóa, cổng nhánh, màu/xếp lớp và khóa chế độ xem.
- 15 kiểm thử liên quan đạt, trong đó hợp đồng tương tác được chạy tham số hóa cho đủ top/bottom/left/right, chỉnh khoảng vòng/lưu/mở lại/undo/redo và từ chối giá trị không hợp lệ.

Toàn bộ suite: 205 tests đạt; thêm 1 kiểm thử riêng chỉnh khoảng vòng nhánh đạt.


## Chỉnh khung khu vực bằng tay nắm — test.65

Trong menu Khu vực → tên khu vực, thêm Chỉnh khung khu vực (kéo cạnh / góc). Cũng có trong menu chuột phải trên cờ. Hiện 8 tay nắm cố định theo pixel ở góc/cạnh; kéo thân khung để di chuyển riêng khu vực. Nếu khung ở ngoài màn hình hoặc quá nhỏ thì đưa vừa góc nhìn để thao tác. Thanh Xong, Enter hoặc bấm ra ngoài kết thúc; Esc hủy lượt kéo đang làm. Kích thước tối thiểu 32 đơn vị, không lật khung. Lưu một lượt khi thả chuột, hỗ trợ Ctrl+Z/Y; không di chuyển ghi chú/ống. Chế độ xem khóa chỉnh khung.

11 kiểm thử liên quan đạt, bao gồm thao tác đủ 8 tay nắm, di chuyển, lưu/mở lại, undo/redo, Esc, vị trí ghi chú không đổi, mục menu và khóa khi xem. Đã kiểm tra ảnh render với theme thật, khung trong suốt và tay nắm rõ.


## Ảnh ngay trong nội dung ghi chú — test.66

- Ctrl+V ảnh từ clipboard, kéo thả tệp ảnh vào phần soạn hoặc nút ▧ Chèn ảnh trên toolbar / menu Chèn → Ảnh. Hỗ trợ nhiều tệp. Ảnh được giải mã rồi lưu PNG tĩnh trong _attachments của vault, tên theo hash để tránh trùng/lặp và không thay đổi tệp gốc.
- Bấm ảnh hiện viền và góc kéo giữ tỉ lệ; chuột phải → Kích thước ảnh để nhập rộng/cao (mặc định khóa tỉ lệ), hoặc Xóa ảnh khỏi ghi chú. Chèn/đổi kích thước/xóa hỗ trợ undo/redo. Xóa khỏi nội dung không tự xóa tệp đính kèm, để các ghi chú khác và redo không mất ảnh.
- Lưu Markdown ![Ảnh|rộngxcao](<đường-dẫn-tương-đối>), hiển thị ảnh thật trong editor/chế độ đọc/xem nhanh. Thiết lập base URL theo thư mục ghi chú và cập nhật đường dẫn khi chuyển thư mục/đổi tên; không nhúng đường dẫn tuyệt đối tới tệp ngoài vault.
- Kiểm thử ảnh clipboard thật, MIME nhiều tệp/dedup, sự kiện drag/drop thật, toolbar chọn tệp, resize góc giữ tỉ lệ, lưu/mở lại, đọc/xem nhanh, di chuyển ghi chú, undo/redo và xóa ảnh giữ tệp. 28 kiểm thử riêng và hồi quy editor/undo/rename/footnote đạt; đã xem ảnh render theo theme thực tế.

Toàn bộ bộ kiểm thử test.66: 213 tests đạt.


## Bảng lớn 20.000–50.000 ghi chú — test.67

Thay đổi kỹ thuật:

- Tìm ống/cổng qua chỉ mục không gian của QGraphicsScene, chỉ kiểm tra ứng viên gần con trỏ. Cache hình học nhãn/bounding rect; giữ quy tắc đường gần hơn/đường ngắn hơn, tooltip và mọi loại U/C/nhánh.
- Chỉ cập nhật các cạnh/nhánh phụ thuộc khi kéo thẻ, tái sử dụng item/cổng giữa; không dựng lại toàn bộ đồ thị theo mỗi sự kiện chuột. Chỉ mục range min/max tìm khoảng tránh thẻ cho U/C, hỗ trợ thẻ di chuyển và nhóm thẻ.
- Cache sprite thẻ; chỉ animate các ống trong góc nhìn. Bảng từ 500 thẻ trở lên ở zoom dưới 15% dùng lớp tổng quan chia tile/raster cache (LRU 32 MiB), không vẽ từng chữ/mũi tên không đọc được. Vẫn giữ các item trong scene để chọn, mở/xem nhanh, tooltip và các thao tác; palette/drop preview được vẽ riêng. Phóng lại sẽ dùng renderer đầy đủ. Nút Toàn cảnh và khôi phục góc nhìn cũng đồng bộ mức chi tiết.
- Khung làm việc tự mở rộng chứa các thẻ ở xa; kiểm thử thẻ tại (60.000,70.000).
- Tạo ghi chú mới cập nhật cây/thẻ/chỉ mục tại chỗ thay vì tải lại toàn vault. Sắp xếp cây cache khóa tên/ngày trong mỗi lượt sort. Metadata cache kiểm tra mtime/ctime/size khi dựng thẻ.
- Chỉ mục hai chiều dẫn chiếu cập nhật khi lưu và kiểm tra thay đổi ngoài app; đồng bộ Markdown chỉ đọc/ghi các nguồn có đóng góp thay đổi. Cache resolver vẫn giữ quy tắc phân biệt tên trùng.
- Lịch sử chia sẻ các phần snapshot không đổi để tránh nhân bản toàn bộ đồ thị; gộp lịch sử sau 700ms nghỉ, lưu bố cục sau 1 giây nghỉ. Ctrl+Z/Y vẫn chụp trạng thái hiện tại trước khi thực hiện.
- Kiểm tra/duyệt/xóa dây chuyền nhánh dùng thuật toán lặp, tránh recursion và quét tuyến tính lồng nhau; kiểm thử chuỗi 2.500 nhánh.

Số đo tham khảo (Python 3.14.4, Qt/PyQt 6.10.2, CPU offscreen, cửa sổ khoảng 1380×850):

| Phép đo (median) | 20.000 ghi chú / 19.800 cạnh | 50.000 ghi chú / 49.500 cạnh |
| --- | ---: | ---: |
| Tìm cổng | 0,054 ms | 0,056 ms |
| Tìm ống | 0,056 ms | 0,060 ms |
| Bật/tắt highlight một cạnh | 1,176 ms | 2,153 ms |
| Vẽ viewport chi tiết (sau warm-up) | 11,258 ms | 11,889 ms |
| Vẽ viewport tổng quan (sau warm-up) | 13,095 ms | 9,770 ms |
| Cập nhật hình học một lượt kéo | 2,462 ms | 1,462 ms |
| Mở một ghi chú | 397 ms | 655 ms |
| Nạp note/cây/thẻ ban đầu | 15,1 giây | 36,9 giây |
| Dựng cạnh lần đầu | 3,5 giây | 9,3 giây |
| Peak RSS của tiến trình benchmark | 304 MiB | 761 MiB |

Chạy lại: `QT_QPA_PLATFORM=offscreen python3 benchmarks/board_scale.py 20000 50000`. Kết quả raw tại `benchmarks/results-test67.jsonl`. Benchmark tạo và tự xóa vault tạm, ghi chú văn bản ngắn, lưới 100 cột, mỗi thẻ nối thẻ kế bên trong hàng; các cạnh được nạp trực tiếp vào mô hình để tách chi phí frame khỏi xuất Markdown/backup. Phép đo nạp note/cây/thẻ chưa bao gồm nạp một tệp .vlaw đã có cạnh; dựng cạnh được đo riêng. Không dùng dữ liệu cá nhân. Số đo không phải FPS desktop/GPU, không đảm bảo mọi thiết bị; không so sánh trực tiếp hai case về FPS vì khác phần đồ thị nằm trong viewport và nhiệt/cache/CPU khác thời điểm. Peak RSS là đỉnh tiến trình chạy tuần tự các case.

Giới hạn: nạp vault rất lớn, lần đầu dựng đồ thị, cache lạnh sau đổi mức zoom hoặc thay bố cục lớn vẫn tốn thời gian. Đồ thị đặc với nhiều ống dài chồng nhau, ghi chú rất dài/nhiều ảnh, hoặc di chuyển hàng chục nghìn thẻ cùng lúc chưa có bảo đảm 60 FPS. Khi kiểm tra thực tế cần dùng bản TEST và cùng vault test; không thay bản phát hành đã cài.

Kiểm thử bổ sung: không quét mọi ống khi pick; kéo chỉ route cạnh/nhánh phụ thuộc; các cổng/item giữ identity; tổng quan vẫn pick được và khôi phục đầy đủ; palette/drop preview; Toàn cảnh; tạo note không reload; range index so với cách duyệt toàn bộ; đồng bộ nguồn liên quan; thay đổi ngoài app; chia sẻ lịch sử không sửa snapshot cũ; chuỗi 2.500 nhánh và tọa độ xa.

Xác nhận cuối test.67: 223 kiểm thử toàn bộ đạt (69,733 giây, offscreen); kiểm thử click xem nhanh trong tổng quan cũng đạt.


## Tên ghi chú tự xuống dòng — test.68

Thay ô tiêu đề bằng TitleEdit dùng word wrap và tự tăng/giảm chiều cao như mô tả; giữ font đậm 27px và lề 24px. Tên vẫn là một dòng dữ liệu/tên tệp; Enter xác nhận đổi tên, không chèn newline. Dán văn bản nhiều dòng chuyển dấu xuống dòng thành khoảng trắng. Giữ API chọn chữ/cursor, tự lưu, Ctrl+S và focus sau đổi tên. 17 kiểm thử liên quan wrap, Enter, paste, tên tệp, đổi tên, tự lưu không nháy, lề và mô tả đạt.


## Ctrl+Shift+V nhận bảng — test.69

Dán văn bản thuần nhận bảng Markdown có dòng phân cách, bảng tab-separated từ bảng tính, hoặc dùng cấu trúc HTML table của clipboard khi text không giữ cột. Bỏ định dạng chữ/màu/ảnh gốc, giữ hàng/cột/ô trống và khung bảng theo app. Văn bản thường tiếp tục bỏ dòng trống như trước; Ctrl+V giữ cơ chế cũ. Tách bảng khỏi đoạn đứng trước để Markdown lưu/mở lại đúng. 18 kiểm thử cho phím tắt, 3 nguồn bảng, strip style, ô trống, undo/redo, reload và hồi quy dán/soạn bảng đạt.


## Tối giản phần khoảng vòng liên kết — test.70

Bỏ ô chọn tự động theo cổng và hai dòng mô tả khoảng vòng/màu tự động trong hộp sửa liên kết. Giữ spinbox số đơn vị, tooltip/accessibility name và nút lưu; routing/màu vẫn tự động như trước. Hộp nhánh cũng bỏ dòng mô tả khoảng vòng để nhất quán.


## Chuột phải dấu + để chọn ghi chú đích — test.71

Chuột phải cổng + của ghi chú hoặc giữa ống/nhánh mở hộp tìm ghi chú trên bảng hiện tại, lọc theo thư mục và chọn cổng đích (mặc định gần nhất). Không thêm ghi chú ngoài bảng; không ghi đè cổng của quan hệ đã tồn tại. Nhánh giữ cấu trúc tham chiếu đường ống, lưu/undo dùng cơ chế hiện có. Hủy không tạo liên kết; giữ giới hạn 55% và khóa chế độ xem. 16 kiểm thử chọn ghi chú, context event, cổng, hủy, khóa, lưu nhánh, undo và hồi quy mở/chuyển cổng đạt bằng Qt offscreen; cần người dùng kiểm tra cảm giác thao tác trên desktop.


## Bút tô sáng liên tục — test.72

Nút tô sáng trên toolbar bật/tắt chế độ, có nền tím khi bật. Bật khi đã chọn chữ tô ngay; khi bật, mỗi lần kéo chọn rồi thả chuột trái tô thêm đoạn mới. Chọn lại đoạn đã tô giữ nguyên màu; tắt trở về chọn bình thường. Không tạo ký hiệu rỗng khi chưa chọn chữ, không sửa ở chế độ đọc. Giữ lưu Markdown ==...==, undo/redo và xử lý dòng đang lộ mã. Kiểm thử nút, nhiều lựa chọn, tô lặp, tắt, read-only, dòng Markdown và hồi quy editor.


## Đổi tên không tải lại vault / dựng lại lược đồ — test.73

Đổi tên tệp ghi chú trong cùng thư mục cập nhật tại chỗ danh sách, thẻ bảng, cache/index, dữ liệu bảng, revision, tab và bản ghi dẫn chiếu. Không window.load, không dựng lại hai cột, không tắt/bật updates toàn cửa sổ. Link trong cột dùng tên mới từ record thay vì closure giữ tên cũ. Di chuyển thư mục tiếp tục dùng luồng tải lại cũ. 23 kiểm thử hồi quy đổi tên, focus/selection, identity của card/panel/row, click dẫn chiếu mới, lưu/reload bảng và nhánh đạt với Qt offscreen. Việc cập nhật dẫn chiếu trên đĩa vẫn cần đọc các ghi chú để bảo toàn dữ liệu; chưa khẳng định không khựng trên mọi kích thước vault.


## Không giãn ống vì ghi chú không chắn đường — test.74

Bỏ lấy cực trị toàn dải ngang/dọc khi tính khoảng vòng U/C. Bắt đầu ở khoảng vòng người dùng đặt, dùng spatial scene query tìm thân thẻ thực sự cắt hành lang đường ống (đệm 8 đơn vị), chỉ đẩy ra ngoài khi có va chạm; kiểm tra lại để tránh vật cản kế tiếp. Dùng chung cho U/C, dạng ngược, nhánh và preview. Ghi chú xa hoặc nằm bên trong vòng nhưng không chắn ống không làm giãn đường. 16 kiểm thử cho bốn hướng, vật cản thật/không liên quan, di chuyển vật cản, khoảng vòng, undo/save và bảng lớn đạt.


## Chèn toàn bộ bảng bằng khung đặt công trình — test.75

Trong hộp thêm ghi chú có nút Chèn bảng khác, mở danh sách tìm theo tên/thư mục. Chọn bảng khác trong vault để bắt đầu xem trước bằng khung bao cả bố cục, rail U/C, nhãn và khu vực. Khung gợi ý chỗ trống gần tâm vùng nhìn, có khoảng đệm tối thiểu 160 đơn vị với thẻ/ống/nhãn/khu vực hiện có; xanh là đặt được, đỏ là chồng lấn. Di chuột chọn chỗ, click trái đặt, Esc/chuột phải hủy, giữ chuột giữa kéo camera; cuộn/pinch giữ cơ chế bảng hiện có. Không fit toàn cảnh sau khi đặt.

Chèn snapshot độc lập, giữ vị trí tương đối, tier, ports, khoảng vòng, nhãn, phân loại, nhánh lồng nhau và khu vực. Remap category/branch/region IDs để không xung đột; giữ nguyên tệp ghi chú và bảng nguồn. Lưu và Ctrl+Z/Y dùng history bảng, một bước cho việc chèn. Từ chối khi có thẻ ghi chú trùng trên hai bảng hoặc ghi chú nguồn bị thiếu, với giải thích trong hộp chọn; kiến trúc hiện tại chưa cho một note có nhiều card trên cùng board.

35 kiểm thử Qt offscreen đạt: chèn chuột, chọn qua hộp thoại, padding/collision, hủy, khóa/switch, persistence/undo/redo, lưu lỗi trước khi ghi, snapshot, category/region/branch IDs, spatial index và hồi quy note picker, regions, junctions, view mode, large board. Đã xem ảnh chụp render khung đặt offscreen. Benchmark riêng index 50.000 vật cản: build 0,287s; 1.000 truy vấn 0,015s (tổng hợp hình học, không phải đo FPS desktop).


## Trở lại đúng trường đang soạn — test.76

Mỗi lược đồ nhớ trường tên, mô tả hoặc nội dung vừa sử dụng, cùng vị trí cursor/anchor khi rời trường. Các đường chuyển tab, mở lại ghi chú, quay về từ bảng và cửa sổ ghi chú dùng focus_content để phục hồi trường đó; ghi chú mới tiếp tục focus nội dung. Phục hồi focus có guard để việc Qt tự chuyển focus không ghi đè bộ nhớ trường. Theo chế độ đọc thì phần nội dung chuyển sang pane phù hợp. Kiểm thử cả title đổi tên thật khi mất focus, vùng chọn mô tả, chuyển tab lặp và bảng; các hồi quy page switcher, note picker và editor no-flash đạt.


## Kéo trái từ khoảng trống trong vùng chọn — test.77

Vùng marquee đã chọn cho phép bắt đầu kéo nhóm từ bất kỳ vị trí bên trong (khoảng trống, thân thẻ hoặc đường nối), giữ cổng + hoạt động theo cơ chế riêng. Không còn bắt buộc bấm trúng một trong nhiều thẻ; vùng có một thẻ cũng dùng được. Có ngưỡng kéo theo pixel để click nhẹ không thay đổi vị trí, không lưu/redraw thừa. Dùng batch movement và cập nhật ống hiện có; giữ các thẻ ngoài vùng, các đường nối ra ngoài tự điều chỉnh. Undo/redo theo nhóm, Esc trả về vị trí ban đầu. Kiểm thử ở 14% và 65%, click nhẹ, hủy và hồi quy vùng/bảng.


## Tạo khu vực bằng khung nháp và lọc 5 cấp — test.78

Nút + cạnh Khu vực và lệnh Tạo khu vực mở overlay vẽ trực tiếp bằng kéo trái, không cần marquee ghi chú. Vẽ xong dùng 8 handle và kéo thân khung chỉnh kích thước/vị trí, nhập tên, màu tùy chọn, cấp 1–5; chỉ Xác nhận/Enter mới lưu. Hủy/Esc không thêm dữ liệu; kéo/resize draft không autosave và không di chuyển ghi chú. Minimum draft 32 đơn vị, cần tên. Luồng chỉnh khung khu vực đã lưu giữ nguyên hành vi.

Khu vực có level tùy chọn, mặc định 1 cho dữ liệu cũ. RegionDialog cũng chỉnh được cấp. Menu Hiển thị theo cấp cho Tất cả hoặc chỉ một cấp 1–5; cả nền và cờ tuân theo bộ lọc, không ẩn ghi chú/ống. Bộ lọc được lưu riêng từng bảng và dùng được trong chế độ xem; tạo/chỉnh bị khóa khi read-only. Chọn sửa khu vực đang bị lọc sẽ đưa bộ lọc về cấp phù hợp. Validate chặn cấp ngoài 1–5, bool và bộ lọc sai. Chèn bảng giữ nguyên level của khu vực, undo/redo giữ metadata.

Đã kiểm tra ảnh render offscreen của khung nháp, toolbar, handle. Kiểm thử tạo/resize/move/confirm/persist/undo, hủy/read-only, cấp mặc định, lọc 5 cấp, menu và hồi quy vùng/transform/view mode/board insert đạt.


## Ctrl+Z/Y không bị ô thu phóng chặn — test.79

Tái hiện lỗi phím thật: focus ở zoom spinbox khiến ShortcutOverride của line edit bên trong nhận Ctrl+Z trước QShortcut của Window. Thay shortcut cửa sổ bằng bộ định tuyến event theo ngữ cảnh, nhận ShortcutOverride/KeyPress ở bảng và toolbar/zoom, gọi history đúng một lần. Ghi chú đang mở, ô tìm kiếm/đổi tên, hộp thoại và chế độ đặt bảng/chỉnh khung giữ xử lý riêng. Chế độ xem khóa sửa bảng thì hiện thông báo cần tắt chế độ xem, không âm thầm bỏ qua. Không thay thuật toán/history snapshots. 22 kiểm thử đạt bằng Qt offscreen: phím thật ở bảng/zoom/button, quay từ note về bảng, undo/redo camera, text undo ghi chú/search, khóa xem và hồi quy editor undo/regions/transform.


## Dòng trống quanh bảng không tự xuất hiện lại — test.80

Tách paragraph trống do Qt/Markdown tạo ở biên QTextTable khỏi dòng trống thật của người dùng. Dòng separator bắt buộc trong Markdown không tạo thêm dòng soạn thảo cao cả hàng. Render đánh dấu/collapse paragraph cấu trúc (1px); serialize bỏ các paragraph đó và tạo đúng separator Markdown. Dòng trống thật vẫn giữ số lượng qua nhiều lần mở/lưu. Backspace/Delete trên dòng trống cạnh bảng xóa khoảng trống mà không phá khung bảng; Enter vẫn thêm dòng mới. Giữ horizontal rule, code và định dạng bảng.

Kiểm thử save–close–reopen qua vault tạm, trước/sau bảng, 2 bảng liên tiếp, 5 vòng roundtrip, khoảng trống cố ý, Enter và undo/redo; thêm hồi quy table edit/paste, plain paste, editor, horizontal rule, footnote. Không thay dữ liệu vault người dùng trong quá trình sửa.


## Đồng bộ giới hạn cuộn nội dung ghi chú — test.81

Thêm ScrollRangeSync vào các view render Markdown (soạn, đọc và xem nhanh). Coalesce contentsChanged/documentSizeChanged và resize/show bằng timer 60ms; resolve lazy layout đến paragraph cuối trước khi đối chiếu chiều cao tài liệu. Nếu scrollbar thiếu range thì mở rộng theo chiều cao thực, không thay source/cursor, không ensureCursorVisible hay dựng lại ghi chú. Cuộn tới đáy, PageDown/Down/End và bấm scrollbar cũng kiểm tra ngay để không cần đóng/mở ghi chú. Không tự mở heading đang thu gọn; giữ range shrink bình thường do Qt xử lý.

Kiểm thử range bị cắt ngắn giả lập, wheel/scrollbar/PageDown, timer/resize, chế độ đọc, không nhảy vị trí/đổi nguồn/thêm undo, heading folding và hồi quy responsiveness/no-flash/table spacing/preview scroll. Cần người dùng xác nhận lại tình huống thực tế vì chưa có toàn bộ nội dung ghi chú trong ảnh để tái hiện nguyên trạng.


## Hộp tùy chỉnh liên kết không giãn theo tên dài — test.82

Tiêu đề hai đầu liên kết chuyển sang QLabel word wrap, plain text và horizontal QSizePolicy.Ignored để tên dài không ép minimum width. Dialog mở rộng khoảng 520px, giới hạn 620px hoặc chiều rộng màn hình nhỏ hơn; áp dụng đồng nhất cho liên kết chính và nhánh. Các trường phân loại/ghi chú/khoảng vòng/lưu giữ nguyên. Kiểm thử hai tên dài, sizeHint và wrap, hồi quy chỉnh khoảng vòng và phân loại liên kết.


## Thùng rác hệ thống Linux — test.83

Xóa mới dùng QFile.moveToTrash thay vì đổi tên vào vault/.trash. Nếu native trash thất bại thì báo lỗi, không fallback xóa vĩnh viễn. Liệt kê native Trash/info theo chuẩn freedesktop, lọc đường dẫn gốc thuộc vault; hỗ trợ home XDG Trash và Trash theo mount. Khôi phục/xóa vĩnh viễn trong app thao tác cùng payload/info của hệ thống, kiểm tra lại metadata, chặn ghi đè đường dẫn gốc, symlink và path traversal. Đọc thông tin một mục khi thao tác, tránh scan toàn bộ trash cho từng row.

Mục .trash cũ vẫn xem/khôi phục/xóa trong app, không tự di chuyển dữ liệu cũ. Thùng rác UI có cột Nơi lưu (Máy tính/Vault cũ), mở thùng rác máy, làm mới và refresh khi trở lại cửa sổ. Dọn mục của vault chỉ tác động danh sách thuộc vault hiện tại, không dọn toàn bộ thùng rác máy. Windows dùng native move qua Qt và nút mở Recycle Bin; phần liệt kê/restore native của app ở bản này chỉ triển khai Linux.

18 kiểm thử đạt: native QFile thật trong subprocess với XDG_DATA_HOME tạm (không chạm thùng rác người dùng), folder/Unicode, khôi phục, mục bị xóa ngoài app, trùng tên, hai vault, legacy access, thất bại giữ tệp, path giả, thao tác explorer/board và hồi quy shortcut. Test GUI dùng trash sandbox trong /tmp. Đồng thời tháo application event filter BoardShortcuts khi đóng Window, sửa lỗi cleanup Qt phát hiện trong các kiểm thử đóng cửa sổ.

Tham khảo cấu trúc metadata: https://specifications.freedesktop.org/trash/1.0/


## Kéo chọn theo trọn từ — test.84

Trong LiveEditor, kéo chuột trái thông thường mở rộng cả hai biên lựa chọn tới đầu/cuối từ Unicode, giữ hướng kéo và anchor gốc để có thể kéo ngược lại. Dấu câu/khoảng trắng không bị kéo thêm ngoài phạm vi đã chọn. Dùng word boundary của QTextCursor; nhận ký tự tiếng Việt và combining marks. Snap trong lúc di chuyển và thả chuột, trước paint highlight. Click một lần giữ đặt caret, double click giữ Qt word selection, link Ctrl+click và resize bảng không bị chiếm; selection ô bảng phức tạp không đổi, phím/modifier selection giữ native. Kiểm thử forward/reverse, Unicode, click/caret, kéo thật và highlight, hồi quy links/table.


## Tooltip tên thư mục đầy đủ — test.85

ExplorerItem cung cấp tooltip tập trung cho thư mục: tên đầy đủ và đường dẫn tương đối nếu là thư mục lồng nhau, escape HTML. Không đổi tooltip ghi chú/bảng. Bổ sung folder-role cho nhánh dựng cây dự phòng. Kiểm tra bằng Qt offscreen với tên mục luật dài và sau đổi tên/reload.


## Xóa bảng và nội dung đã chọn trong ghi chú — test.86

Chọn toàn bảng rồi Delete/Backspace xóa cả QTextTable; chọn một phần hàng/cột/ô hoặc chữ xóa nội dung, giữ khung. Marker chọn toàn bảng hỗ trợ cả bảng 1x1 rỗng. Lệnh Xóa bảng cập nhật cursor đúng sau khi loại frame. Các thao tác menu bảng trả focus về editor để phím xóa không đi vào title/summary đang giữ focus. Read-only chặn thao tác sửa/xóa. Thêm Xóa phần đã chọn vào context menu và icon trash; kết nối QAction bằng lambda bỏ checked bool, sửa TypeError của các action soạn thảo được bọc edit_action. Kiểm thử Delete/Backspace, chọn một phần, context menu, bảng một ô, focus từ title, save/close/reopen, undo/redo và hồi quy bảng/spacing/word selection.


## Tìm vị trí ghi chú trên bảng — test.87

Nút Tìm ghi chú trên toolbar và Ctrl+F khi focus bảng mở hộp tìm theo tiêu đề/tên/đường dẫn, kèm lọc thư mục. Chỉ lấy các card của bảng hiện tại. Click một kết quả hoặc Enter đóng hộp và center camera vào tâm card, đánh dấu card được chọn, giữ zoom; không mở editor, không thêm note ngoài bảng, không mở palette/preview. Dùng được ở chế độ xem; hủy giữ camera. Dọn thao tác nối/đặt bảng/vùng chọn khi thực sự chọn đích. Kiểm thử tìm card xa, whitelist, click, Ctrl+F, read-only, không thêm/mở note, giữ zoom và hủy.


## Xóa phần cấu trúc bảng đang chọn — test.88

Sửa giới hạn test.86 chỉ xóa frame khi chọn toàn bảng. Vùng chọn đủ toàn chiều ngang xóa tất cả hàng đã chọn; đủ toàn chiều dọc xóa các cột đã chọn; chọn toàn bảng xóa cả frame. Row/column operations dùng selectedTableCells thay vì chỉ cell ở cursor. Vùng hình chữ nhật không đủ hàng/cột mở lựa chọn xóa các hàng hoặc cột chứa vùng, ghi rõ bao gồm ô ngoài vùng chọn; hủy không làm trống ô. Chọn chữ trong một ô giữ xóa văn bản thông thường.

Context menu đưa trực tiếp các lệnh Xóa hàng đã chọn / Xóa cột đã chọn / Xóa toàn bộ bảng và Chỉ xóa nội dung đã chọn (giữ khung bảng). Delete/Backspace và Xóa phần đã chọn dùng chung xử lý chọn cấu trúc. Kiểm thử nhiều hàng, nhiều cột, bỏ nội dung/biên tương ứng, giữ hàng/cột khác, undo/redo và reopen, dialog chọn/hủy, giữ chức năng clear contents.


## Hover xem đầy đủ ghi chú riêng trên ống — test.89

Tooltip xét đúng hit rectangle của note: rê trên ô note hiện toàn bộ nội dung, không dùng chuỗi elide. Rê ống hoặc nhãn phân loại vẫn chỉ hiện loại quan hệ. Dùng rich tooltip có escape HTML và giữ newline để Qt wrap văn bản dài. Áp dụng chung Pipe/BranchPipe, mọi routing dùng cùng note_rect. Kiểm tra QHelpEvent thật trên note/label của ống chính và nhánh bằng vault tạm; hồi quy pipe label/interactions.


## Ctrl+Z/Y sau dùng khu vực và tự lưu — test.90

Tái hiện trường hợp bật/tắt khu vực chiếm bước undo nên vị trí thẻ không đổi khi Ctrl+Z. Tách view_only/show_regions/region_level_filter khỏi snapshot thao tác; restore giữ các tùy chọn hiển thị hiện tại, còn tạo/xóa/đổi tên/màu/kích thước khu vực vẫn undo được. Camera vẫn undo như trước. Bộ định tuyến bắt Ctrl+Z/Y cả trong QMenu thuộc bảng, đóng menu rồi thực hiện; không chiếm menu của explorer/editor. Saved region transform dùng route bảng, draft và text fields giữ xử lý riêng. Dừng timer layout/redraw đang chờ trước restore. Có status khi hết lịch sử hoặc ghi chú đang mở chặn đóng/lưu, tránh silent no-op.

31 kiểm thử Qt offscreen đạt: toggle/filter không tăng history, undo/redo sau idle 1.1s (timer save/history thật), menu popup thực, 16 lần edit xen kẽ toggle/filter và emit callback tự lưu, hủy draft, 4 bước undo/redo liên tiếp, hồi quy regions/levels/transform/insert và shortcut text/camera.


## Lọc tier ghi chú và toolbar gọn bằng icon — test.91

Combo cạnh kính lúp chọn Tất cả cấp hoặc đúng T1–T10 (màu theo tier). visible_tier lưu riêng trên .vlaw và validate 0–10; thuộc nhóm presentation, không chiếm bước undo và được giữ khi restore history. Ẩn Card theo tier, ẩn root Pipe nếu có đầu ẩn; nhánh chỉ hiện nếu hai endpoint (note/edge/branch) hiện, gồm nhánh lồng và marker. Cancel nối không bật lại nhánh đã lọc. Giữ đủ cards trong model/save_layout, không xóa note/edge/position. Card mới, đổi tier, reload và undo áp dụng filter; overview tile bỏ hình thẻ/ống ẩn; marquee không chọn thẻ ẩn. Finder hiện tất cả note trên bảng; nếu chọn thẻ đang ẩn sẽ trả filter về Tất cả để đến thẻ. Toàn cảnh tính các thẻ/ống đang hiện.

Toolbar bỏ breadcrumb dư và chữ ở các nút hành động, dùng outline icon 20px trong nút 30px với tooltip/accessibility name. Tìm kiếm, thêm nguồn, note mới, fit, chế độ xem, menu khu vực, tạo khu vực, zoom giữ nút riêng một click; combo tier 128px, zoom 74px. Nút mở/tạo bảng ở tabbar cũng dùng icon, checkbox view mode giữ trạng thái sáng khi bật. Đã xem ảnh render offscreen 1280px để kiểm tra bố cục.

51 kiểm thử Qt offscreen đạt: đóng/mở bảng khi không còn tab, filter note/edge/branch/cancel, model & file không mất dữ liệu, save/reload, readonly, undo giữ bộ lọc, selection, đổi tier, tìm hidden note, tile overview, icon/tooltip và hồi quy shortcuts/view/find/junctions/large board/regions/insert.


## Chọn khu vực trực tiếp để chỉnh sửa — test.92

Bỏ danh sách từng khu vực khỏi menu chung, chỉ giữ Hiện khu vực / Tạo / lọc cấp. Click trái nền/viền trống trong khu vực hoặc cờ để chọn: outline nét đứt và toolbar ngữ cảnh với icon chỉnh khung, tên/màu/cấp, chọn ghi chú, xóa (giữ note), bỏ chọn. Nền chồng lấn ưu tiên cấp sâu hơn rồi diện tích nhỏ hơn; cờ cho chọn trực tiếp vùng cha. Thả chuột chỉ chọn nếu dưới ngưỡng kéo, nên kéo trái nền vẫn pan; marquee/group drag, ghi chú và ống giữ ưu tiên tương tác riêng. Bỏ nút xóa trực tiếp trên cờ để quản lý qua trạng thái chọn; right-click cờ vẫn có menu ngữ cảnh. Read-only không cho sửa.

26 kiểm thử Qt offscreen đạt: click nền, chọn vùng con/cha bằng cờ, context toolbar, pan, menu gọn, readonly, xóa/undo và hồi quy transform/levels/regions/shortcuts. Đã xem ảnh render toolbar chọn khu vực ở 1280px.


## Sáng nhẹ thẻ khi hover — test.93

Hover vào Card làm nền sáng nhẹ 18%, viền sáng theo màu tier và halo alpha 55; rời chuột trả bình thường. Không đổi cơ chế mở/xem nhanh, chọn, tier hoặc history. Highlight đường nối giữ ưu tiên riêng. Overview raster khi zoom rất nhỏ vẽ overlay hover động, không rebuild texture/tile hay thêm timer. Kiểm tra mouse enter/leave và snapshot không đổi; hồi quy edge hover, large board, tier filter.


## Không hoàn tác trong lúc kéo — test.94

BoardHistory.step kiểm tra mouseGrabber Card đang _dragging, group moving và drag chỉnh khung khu vực trước khi commit/restore; Ctrl+Z/Y lúc giữ kéo chỉ báo thả chuột, không clear scene hay hủy mouse grab. Timer commit cũng hoãn khi kéo, không đưa vị trí giữa chừng vào history. Card bắt đầu kéo commit trạng thái trước đó; khi thả sau di chuyển save/commit trạng thái cuối, một bước undo cho lần kéo. Right mouse press không đặt _dragging cho card. Thả chuột hiện thông báo Ctrl+Z dùng lại.

20 kiểm thử đạt: giữ chuột thực, nhấn Ctrl+Z/Y giữa drag, ép callback timer lúc dừng giữa đường, tiếp tục kéo/thả, undo về vị trí trước kéo/redo về đích; group drag và hồi quy shortcuts/regions/transform.


## Highlight liên kết chỉ trong chế độ xem — test.95

Guard tại hover picking, set_hover_connection và branch highlight: mode chỉnh sửa không làm sáng cặp note/ống hoặc dim các phần khác. Tắt chế độ xem xóa trạng thái/opacity ngay qua luồng cancel hiện có. Card hover sáng nhẹ test.93 và tooltip note trên ống giữ nguyên. Áp dụng chung nhánh và overview raster. Bỏ khởi tạo thừa BoardTiers trong mỗi lần reset hover. Kiểm thử cập nhật theo mode, chuyển mode/opacity, branch và hồi quy pipe interactions/view/large board.


## Ổn định lịch sử bảng và Ctrl+Z/Y — test.96

Khôi phục tại chỗ thay cho đóng toàn bộ ghi chú / xóa toàn scene: giữ identity của Card còn tồn tại, chỉ thêm hoặc bỏ thẻ khác nhau; làm mới topology ống và quan hệ mà không thay nội dung, con trỏ hoặc bản nháp đang mở. Khởi tạo đủ trạng thái chuột của Card và phòng mouseMove không có drag, tránh AttributeError `_preview_press` từng xuất hiện trong log.

Chuẩn hóa các metadata rỗng khi so snapshot; bỏ sai số camera tối đa một pixel khỏi quyết định tạo bước mới. Khôi phục camera có hiệu chỉnh scrollbar để không tích lũy sai số do centerOn làm tròn. Timer autosave/refresh sau undo không được sinh bước giả và cắt redo. Chặn reentry, dừng timer cũ khi restore, giữ khóa khi đang kéo / Chế độ xem. Nếu ghi lưu thất bại trước khi đổi scene, trả lại model và giữ nguyên chỉ số history để thử lại.

Router nhận Ctrl+Z, Ctrl+Y và Ctrl+Shift+Z từ popup bộ lọc cấp cũng như menu/toolbar; trường tìm kiếm và trình soạn thảo vẫn có undo riêng. Tài liệu thu nhỏ không chặn phím của bảng. History vẫn giới hạn 100 trạng thái trong phiên, không phải lịch sử lưu vĩnh viễn.

Kiểm thử trên vault tạm, Qt offscreen: chuỗi 36 thao tác vị trí/zoom/tier/đường nối xen kẽ bật tắt khu vực và lọc cấp; undo toàn bộ rồi redo toàn bộ với callback timer sau từng bước; giữ bản nháp/cursor và identity Card; lỗi lưu và thử lại; popup cấp; kéo thực sau undo/redo; bỏ thẻ và khôi phục không xóa tệp. Hồi quy shortcuts, kéo nhóm, regions/transform/selection/levels, tiers/find, junctions/rewire/insert, rename/sidebar/view/hover.

Kết quả: 71 kiểm thử đạt, tiến trình kết thúc sạch; py_compile và git diff --check đạt. Chưa kiểm tra tương tác thủ công trên desktop trong lượt sửa này.


## Bộ lọc nhiều cấp ghi chú — test.97

Danh sách cấp có dấu tích, cho phép chọn kết hợp T1–T10 và giữ popup mở khi click/Space/Enter. Tất cả cấp chọn/bỏ chọn toàn bộ; không chọn cấp nào thì ẩn tất cả thẻ. Nhãn toolbar tóm tắt cấp đang chọn, tooltip cho biết đầy đủ. Lưu visible_tiers theo bảng, đọc được visible_tier của dữ liệu cũ; đổi bộ lọc không tạo bước undo. Đường nối và nhánh tiếp tục chỉ hiện khi các đầu tương ứng đang hiện.

32 kiểm thử Qt offscreen đạt: click tích nhiều cấp/popup giữ mở, lưu và mở lại, lọc thẻ/ống/nhánh/overview, history giữ bộ lọc và hồi quy Ctrl+Z/Y, view mode, bảng lớn. py_compile và git diff --check đạt.


## Ảnh nhúng trực tiếp trong ghi chú — test.98

Ảnh chèn/dán/kéo mới được mã hóa PNG data URI và lưu ngay trong Markdown, không tạo _attachments. Không phụ thuộc tệp gốc; giữ chức năng đổi kích thước, undo/redo, chế độ đọc, xem nhanh và di chuyển ghi chú. Ảnh đường dẫn cũ vẫn được đọc, không tự chuyển đổi hoặc xóa thư mục cũ. Tệp Markdown sẽ lớn hơn do chứa dữ liệu ảnh; chưa xác minh khả năng hiển thị data URI trong Obsidian.

Kiểm thử gồm xóa ảnh gốc rồi mở lại; chỉ sao chép tệp Markdown sang vault khác; đọc ảnh đính kèm cũ; hồi quy resize/paste/drop/toolbar/preview/rename/undo.


## Giữ Ctrl để căn thẻ — test.99

Chỉ hút căn khi giữ Ctrl trong lúc kéo thẻ; thả Ctrl kéo tự do. Vùng hút tăng lên 18 pixel màn hình, không đổi theo zoom. Căn x/y độc lập theo thẻ đang hiện: hàng ngang, hàng dọc hoặc cả hai; không căn chéo hoặc theo lưới. Giữ đường dẫn hướng mờ và cache tìm hàng; bỏ thẻ ẩn khỏi đích căn. Ctrl khi bắt đầu kéo không toggle bỏ chọn thẻ. Thả chuột xóa guide, save/commit một bước history như cũ; undo khi đang kéo vẫn bị khóa.

Kiểm thử kéo thật với Ctrl, thả Ctrl giữa kéo, độ hút ở nhiều zoom, căn từng/cả hai trục, kéo tự do và undo/redo; hồi quy bộ lọc cấp, phím tắt, low zoom và claims.


## Khôi phục Ctrl+Z khi trạng thái kéo bị kẹt — test.100

Tái hiện lỗi bằng mousePress/move trên bảng rồi mouseRelease ở bề mặt khác: mouseGrabberItem/_dragging vẫn còn, dù QApplication.mouseButtons không giữ nút trái. Guard cũ khóa mọi history.commit/step đến khi khởi động lại. Guard mới kiểm tra nút chuột thực: đang giữ trái vẫn khóa; không giữ trái thì kết thúc trạng thái kéo bị gián đoạn, giữ hình học đang hiển thị, giải phóng grab Card, xóa guide và cho commit/undo tiếp. Áp dụng cả group moving và saved region frame drag. Không hủy hình học trước khi chụp trạng thái cuối.

Router không khóa toolbar bảng chỉ vì có một cửa sổ ghi chú còn mở: xác định theo widget nhận phím; widget thuộc desk/editor giữ undo riêng. Log history ghi số bước/chỉ số để chẩn đoán nếu còn trường hợp khác, không ghi nội dung ghi chú.

Kiểm thử hồi quy mới tái hiện thất bại trước bản sửa, sau sửa đạt: thả chuột ngoài bảng, gián đoạn group/frame, Ctrl+Z ở zoom toolbar khi tài liệu mở. Kiểm tra giữ chuột thật vẫn chặn, thả chuột bình thường/gián đoạn đều undo và redo được.

Kết quả test.100: 77 kiểm thử Qt offscreen đạt; py_compile và git diff --check đạt. Chưa xác minh thủ công trên desktop của người dùng.


## Đổi tên không làm tắt lịch sử; xóa ống hoàn tác ngay — test.101

Tái hiện độc lập hai lỗi trước sửa: incremental note rename gán history.key=None để remap snapshots nhưng không activate lại (khác đường folder move vốn gọi Window.load); tạo/xóa ống chính dựa timer debounce nên hai thao tác nhanh có thể biến mất khỏi history.

relocate commit trạng thái chờ trước khi chuyển tệp; finally kích hoạt lại history nếu còn bảng active, sau khi đường dẫn snapshot đã remap. Tạo/xóa ống chính commit ranh giới trước và sau thay đổi. Giữ timer để gộp camera, không gộp mất create/delete. Nhánh vốn đã commit ranh giới nên không cần đổi cơ chế.

Kiểm thử mới: rename → xóa → Ctrl+Z/Y không reload; tạo rồi xóa ngay → hai bước undo riêng; đổi title qua trình soạn → xóa ống có metadata và nhánh → undo khôi phục cổng, nhãn, route gap, nhánh và [[...]]; xóa nhánh rồi undo. Hai kiểm thử đầu được chạy xác nhận thất bại trước sửa.

Kết quả test.101: 83 kiểm thử Qt offscreen đạt, py_compile và git diff --check đạt. Không sửa vault người dùng và không cập nhật bản phát hành.


## Hover liên kết dưới 60% không cần Chế độ xem — test.102

Điều kiện chung link_hover_enabled: có bảng và (Chế độ xem hoặc zoom <60%). Dùng cùng guard cho picking ống, highlight cặp note và nhánh, không thay view_only hay khóa thao tác chỉnh sửa. Zoom lên 60% trong mode edit xóa highlight/opacity ngay, kể cả nhánh; mode xem vẫn highlight ở mọi zoom. Đường hình dạng khác dùng chung Pipe.

Kiểm thử ngưỡng 59%, 59.9%, 60%, nhánh, picking chuột và mode xem 150%; hồi quy view mode/low zoom/pipe picking/large board.


## Ctrl+E bật/tắt Chế độ xem bảng — test.103

Board shortcut router nhận Ctrl+E trên bảng, toolbar/zoom/popup tương tự undo. Bật/tắt cùng luồng nút khóa, cập nhật nút và lưu trạng thái; giữ phím không lặp toggle. Không chuyển mode khi đang kéo. Phím trong note/editor, modal hoặc draft region vẫn thuộc bề mặt đó; Ctrl+E note giữ chức năng đọc/soạn. Tooltip nút xem có phím tắt.

15 kiểm thử Qt offscreen đạt cho shortcut/view mode/hover/drag; kiểm tra Ctrl+E từ bảng và zoom, trạng thái nút khóa, Ctrl+E trong note không đổi mode bảng.


## Giảm độ trễ đổi tên khi lịch sử bảng lớn — test.104

Đo cProfile trên vault tạm 300 note, 45 snapshot: relocate 2.299s, phần mapped/is_relative_to của các snapshot chiếm phần lớn (mapped 17.402 lần, 1.467s). Đổi sang path_mapper dùng chuỗi đường dẫn đã chuẩn hóa/kiểm tra bởi Vault, so exact hoặc prefix thư mục theo dấu / và memo mỗi tên duy nhất. Dùng chung trong storage transaction và UI/history remap; không bỏ kiểm tra revision, backup hay rollback. Không gọi processEvents trong transaction, tránh nhận thao tác mới khi đang đổi tên dở.

Cùng workload cProfile sau sửa: 0.563s (524.708 lời gọi so với 3.005.049 trước). Benchmark không profiler 1.000 note/91 trạng thái, 4 lần rename: 0.7628 / 0.8069 / 0.9126 / 0.7818 giây; đây là kết quả môi trường kiểm thử, không phải cam kết thời gian trên mọi vault/máy. Script benchmarks/rename_latency.py tự tạo/xóa vault tạm.

31 kiểm thử Qt offscreen đạt: burst 4 title rename với 160 note/90 snapshot, giữ draft/refs/history paths/undo, cùng rename/autosave/storage/no-flash/history reliability. Không sửa vault người dùng; chưa kiểm tra thủ công desktop.


## Giữ yên cây thư mục khi thao tác bảng/ghi chú — test.105

ExplorerState chụp current/selection, expanded, top visible item + offset và thanh cuộn ngang. Bọc same-vault load, tạo note, và rename/move (remap keys): chỉ cập nhật khi cùng root; đổi vault không áp trạng thái cũ. Phục hồi layout đồng bộ dưới updates disabled/animation off, không dùng timer restore trễ có thể giành thao tác người dùng. Giữ anchor theo nội dung khi số hàng phía trước thay đổi; scrollbar value có thể đổi tương ứng nhưng hàng nhìn thấy không nhảy.

Incremental rename sửa nhãn row tại chỗ, không sort toàn cây khi đang soạn title. Bỏ ép currentItem vào note vừa tạo từ bảng; thư mục cha mới không tự mở. User vẫn cuộn, đóng/mở, tìm/lọc và gọi sắp xếp bình thường. Drag-drop trực tiếp trong cây giữ hành vi user chủ động.

Kiểm thử mới dùng cây dài và viewport ngắn: cuộn giữa danh sách, chọn note ngoài phần đầu, đóng thư mục con; mở note khác/tạo note trong thư mục con/rename/reload/folder move không đổi selection, expanded và anchor+offset sau event loop.

Kết quả: 34 kiểm thử Qt offscreen đạt (stability, rename, sidebar, explorer, sort, drag, rename burst, history và empty board); py_compile/diff --check đạt. Chưa kiểm tra thủ công desktop.
