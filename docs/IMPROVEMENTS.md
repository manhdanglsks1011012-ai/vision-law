# Ghi nhận cải tiến sau Vision law 1.0.0

Ngày 2026-11-24: chủ dự án đã yêu cầu triển khai đủ Claims 1–16 trên bản test. Đã triển khai vào nhánh `test/claims-1-16`, phiên bản `1.1.0-test.2`; xem TESTING-CLAIMS.md để chạy và kiểm tra. Chưa thay bản chính 1.0.0 hoặc đăng cập nhật GitHub. Nội dung dưới đây giữ yêu cầu và phân tích làm cơ sở đối chiếu; các mô tả “chưa chốt/chưa triển khai” trong phần thiết kế là ghi nhận ở thời điểm ban đầu.

## Claim 1 — Tooltip ngắn khi rê chuột, đọc nhanh khi bấm một lần

- Ngày ghi nhận: 2026-11-24; đã sửa theo yêu cầu mới nhất của người dùng.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Phạm vi: thẻ ghi chú trên bảng của bản chính 1.0.0.
- Ưu tiên dự kiến: trung bình (đọc nhanh và tính nhất quán).
- Bản sửa này thay yêu cầu cũ mở toàn bộ nội dung bằng hover; không triển khai hành vi hover mở nội dung đã bị thay thế.

### Hiện tượng tên cũ

Sau khi đổi tên/tiêu đề, chữ khi rê chuột vẫn hiện tên cũ. Ảnh ban đầu cho thấy tiêu đề thẻ “Chín biện pháp bảo đảm”, nhưng tooltip hiện đường dẫn kết thúc bằng “Thế chấp.md”. `Card.__init__` đặt tooltip bằng đường dẫn `name` một lần; `Card.reload_text` cập nhật tiêu đề/mô tả nhưng không cập nhật tooltip. Cần phân biệt đổi tiêu đề với đổi tên tệp; không mặc định ảnh chứng minh đường dẫn trên đĩa đã đổi. Nhãn chính phải lấy tiêu đề hiện tại, đầy đủ, không dùng đường dẫn cũ.

### Tương tác đã được người dùng sửa lại

1. **Rê chuột lên thẻ:** chỉ hiện tiêu đề đầy đủ và mô tả của ghi chú; không hiện toàn bộ nội dung.
2. **Bấm một lần vào thân thẻ:** mở phần xem nhanh nội dung ở **bên phải thẻ**. Giữ hộp chọn màu/bậc phía dưới thẻ như ảnh hiện tại, phối hợp với Claim 2; không thay hộp chọn màu bằng preview.
3. Khung đọc nhanh cho phép đưa chuột vào và cuộn đọc nội dung dài, không cần mở cửa sổ ghi chú đầy đủ hoặc click thêm để cuộn.
4. **Nhấp đúp:** tiếp tục mở ghi chú đầy đủ như cơ chế hiện tại.
5. Sửa/lưu tiêu đề hoặc mô tả, đổi tên tệp: tooltip và preview phải theo dữ liệu mới.

### Hướng triển khai đề xuất, chưa thực hiện

- Tooltip gọn cho tiêu đề/mô tả; preview nội dung là một khung tương tác riêng, mặc định neo bên phải thẻ được chọn.
- Trình bày nội dung theo chế độ đọc phù hợp; ẩn metadata và khối dẫn chiếu dự phòng theo cơ chế của vùng giữa.
- Khung có vùng cuộn, kích thước giới hạn theo màn hình; cuộn trên preview không pan/zoom bảng, không giành focus soạn thảo.
- Bấm cổng nối hoặc điều khiển màu/bậc không bị hiểu nhầm thành mở preview; kéo thẻ và nhấp đúp vẫn hoạt động ổn định.
- Hành vi đóng (ví dụ bấm nền/Esc), vị trí khi thẻ sát mép phải, tiêu đề trong đầu preview và cách đọc bản nháp chưa lưu sẽ được chốt khi triển khai. Không áp dụng quy tắc cũ tự đóng nội dung ngay khi chuột rời thẻ cho khung mở bằng click.

### Tiêu chí kiểm tra cho đợt triển khai

- Hover chỉ hiện tiêu đề đầy đủ/mô tả hiện tại, không mở nội dung và không hiện tên cũ làm nhãn chính.
- Một click mở nội dung bên phải thẻ, đồng thời giữ hộp màu/bậc bên dưới; ghi chú dài cuộn được trong preview.
- Di chuột vào preview không làm nó biến mất; chuyển chọn thẻ khác không hiển thị nhầm nội dung cũ.
- Không cản nối/kéo thẻ; double-click vẫn mở cửa sổ đầy đủ; cuộn preview không dịch chuyển bảng.
- Giữ định dạng/xuống dòng đọc phù hợp; ghi chú rỗng/không mô tả hiển thị gọn; chỉ xem không ghi dữ liệu.
- Nội dung dài, wikilink cũ và khối dự phòng không gây treo; không làm lộ phần dẫn chiếu vốn bị ẩn ở vùng giữa.

## Claim 2 — Đồng bộ hai chiều màu và bậc T1–T10

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (nhất quán phân cấp và thao tác).
- Yêu cầu giữ nguyên: giao diện hiện tại gồm danh sách chọn bậc và hàng 10 ô màu; không thiết kế lại bố cục.

### Kết quả mong muốn

Màu và bậc là hai cách chọn cùng một phân cấp, không còn là hai thuộc tính chỉnh độc lập:

| Bậc | Màu | Nhãn module hiện có |
| --- | --- | --- |
| T1 | Đỏ | Legendary |
| T2 | Hồng | Mythic |
| T3 | Cam | Ancient |
| T4 | Vàng kim | Exalted |
| T5 | Vàng nhạt | Exceptional |
| T6 | Tím | Epic |
| T7 | Xanh dương | Rare |
| T8 | Xanh ngọc | Refined |
| T9 | Xanh lá | Uncommon |
| T10 | Xám | Normal |

- Chọn một ô màu: cập nhật bậc, lựa chọn trong danh sách và nhãn module tương ứng ngay.
- Chọn một bậc: cập nhật màu thẻ và trạng thái chọn ô màu tương ứng ngay.
- T1 vẫn cao nhất, T10 thấp nhất; giữ bộ màu và nhãn đang có.
- Lưu/mở lại và hoàn tác/làm lại không được tạo trạng thái bậc và màu lệch nhau.

### Phân tích và hướng xử lý đề xuất

Cơ chế hiện tại cho chọn màu riêng ngoài bậc (đã mô tả trong hướng dẫn 1.0); Claim 2 thay cơ chế độc lập đó bằng ánh xạ một-một giữa 10 màu và 10 bậc. Khi triển khai nên dùng chung một thao tác cập nhật phân cấp cho cả danh sách bậc lẫn ô màu, bao gồm nhãn module và lưu trữ, tránh hai luồng cập nhật khác nhau.

Giữ phạm vi phân cấp theo cơ chế lưu trữ hiện tại của thẻ/bảng; yêu cầu này chưa đề nghị đồng bộ bậc của cùng một ghi chú giữa tất cả các bảng.

### Điểm cần chốt khi triển khai

Các bảng cũ có thể chứa màu tự chọn không khớp bậc. Cần thống nhất quy tắc chuẩn hóa, sao lưu và tránh tự đổi dữ liệu thật khi chỉ ghi nhận yêu cầu. Đề xuất giữ bậc cũ làm chuẩn rồi áp màu tương ứng khi chuyển đổi, nhưng chưa coi đây là quyết định của người dùng.

### Tiêu chí kiểm tra cho đợt triển khai

Kiểm tra đủ 10 màu/bậc theo cả hai chiều, cập nhật nhãn tức thời, lưu/mở lại, hoàn tác/làm lại và xử lý bảng cũ có màu/bậc không khớp. Bố cục chọn màu/bậc giữ nguyên như ảnh người dùng cung cấp.

## Claim 3 — Lược đồ đọc từ trái sang phải

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (định hướng đọc và liên tưởng).

### Vấn đề

Bản 1.0 hiển thị liên kết đi từ ghi chú hiện tại ở cột trái và liên kết đến ghi chú hiện tại ở cột phải. Người dùng thấy bố trí này ngược với thứ tự đọc mong muốn.

### Quy ước mong muốn

Với chuỗi có hướng A → B → C, khi đang xem B:

| Cột trái | Vùng giữa | Cột phải |
| --- | --- | --- |
| A: ghi chú phía trước, dẫn vào B | B: ghi chú đang xem | C: ghi chú phía sau, được B dẫn tới |

- Trái: các nguồn liên kết đến ghi chú hiện tại (incoming).
- Phải: các đích mà ghi chú hiện tại liên kết tới (outgoing).
- “Trước/sau” theo chiều liên kết, không phải ngày tạo hoặc vị trí thẻ trên bảng.
- Giữ cơ chế nhóm Giải thích, Ví dụ minh họa, Phản biện, Ngoại lệ và danh mục riêng; chỉ đổi phía trình bày cho đúng chiều đọc.

### Hướng xử lý đề xuất

Đổi vị trí hai cột và điều chỉnh tiêu đề/mũi tên cho nhất quán theo trái → giữa → phải. Không đảo nguồn/đích của quan hệ, không sửa hướng đường ống, danh mục hay dữ liệu dẫn chiếu dự phòng đã lưu. Rà lại nút thêm liên kết ở mỗi phía, chế độ Bảng hiện tại/Tất cả bảng và ẩn/hiện cột để thao tác vẫn đúng với vai trò cột mới.

### Tiêu chí kiểm tra cho đợt triển khai

Với A → B → C, mở B phải thấy A bên trái, C bên phải, đúng nhóm và số lượng. Thêm liên kết ở trái tạo nguồn → hiện tại; thêm ở phải tạo hiện tại → đích. Mở ghi chú từ mỗi phía vẫn hoạt động như trước. Hướng đường ống và dữ liệu đã lưu giữ nguyên sau đổi bố cục; mở lại vẫn nhất quán. Chia đôi chỉ nội dung tiếp tục không hiển thị hai cột lược đồ.

## Claim 4 — Xem định dạng trực tiếp theo vị trí con trỏ

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: cao về trải nghiệm soạn thảo; cần thận trọng vì editor từng có lỗi treo khi ẩn ký hiệu.
- Tham chiếu: ảnh Obsidian mặc định người dùng cung cấp, đối chiếu ảnh Vision law ở Claim 3. Không cần sao chép mã nguồn Obsidian.

### Vấn đề và kết quả mong muốn

Vision law còn lộ ký hiệu Markdown trong lúc viết (ảnh có dấu ** quanh dòng in đậm, dấu escape sau số danh sách). Người dùng phải nhấn Ctrl+E sang chế độ đọc để thấy văn bản sạch. Mong muốn định dạng hiển thị trực tiếp trong chế độ soạn thảo, phụ thuộc vị trí con trỏ, tương tự Live Preview:

- Dòng/vùng đang sửa cho phép thấy và sửa cú pháp Markdown cần thiết.
- Khi con trỏ rời dòng, cú pháp định dạng được ẩn và văn bản hiển thị như kết quả đọc; không cần chuyển chế độ hoặc click ra ngoài ứng dụng.
- Ví dụ: `**Tiêu đề**` hiện in đậm và không còn dấu ** khi không sửa dòng đó; `1\.` hiển thị `1.` khi dấu gạch chéo là escape Markdown hợp lệ.
- Dấu backslash có ý nghĩa nội dung thật (ví dụ mã, đường dẫn hoặc ký tự literal) không được xóa/ẩn hàng loạt.
- Giữ xuống dòng và dòng trắng theo cách ghi của người dùng. Chuỗi danh sách số trong ảnh phải dễ đọc như Obsidian.
- Ctrl+E có thể tiếp tục tồn tại như chế độ đọc riêng; không bắt buộc dùng nó để xem đúng định dạng khi đang viết.
- Quy tắc riêng của app vẫn giữ: wikilink và khối dẫn chiếu dự phòng không hiện giữa ghi chú, quan hệ trình bày ở hai bên.

### Phân tích ban đầu

`live_editor.py` hiện dùng QPlainTextEdit + QSyntaxHighlighter, biết dòng có con trỏ và tô định dạng một số cú pháp. Với heading/in đậm/gạch bỏ/tô sáng/gạch chân, ký hiệu trên dòng không hoạt động chỉ bị giảm xuống cỡ 2pt, chưa được ẩn đúng nghĩa. Các cú pháp khác xử lý không đồng nhất; chưa có xử lý escape đầy đủ. Vì vậy đã có một phần cơ chế theo dòng, nhưng chưa đạt trải nghiệm người dùng yêu cầu. Đây là cải thiện editor, không chỉ đổi mặc định sang chế độ đọc.

### Hướng xử lý đề xuất, chưa chốt giải pháp kỹ thuật

Thiết kế cơ chế trình bày cú pháp và ánh xạ vị trí con trỏ nhất quán, phân biệt Markdown gốc với phần được nhìn thấy. Khảo sát khả năng của editor hiện tại trước khi quyết định thay nền editor; không cam kết chỉ cần bổ sung regex. Tránh dựa vào font cực nhỏ để che ký hiệu vì từng gây lỗi Qt layout. Chỉ đổi cách hiển thị khi con trỏ di chuyển, không sửa nội dung tệp hoặc phát sinh trạng thái chưa lưu chỉ vì xem. Giới hạn trước vào các định dạng cơ bản người dùng thực sự dùng.

### Tiêu chí kiểm tra cho đợt triển khai

- Chuyển con trỏ giữa các dòng: hiện/ẩn cú pháp đúng, không cần Ctrl+E, không nhấp nháy hay nhảy cuộn ngoài ý muốn.
- Heading, đậm/nghiêng, gạch chân/gạch bỏ/tô sáng, danh sách số/gạch đầu dòng/checklist, trích dẫn và escape có hành vi nhất quán trong phạm vi được hỗ trợ.
- Chọn văn bản, gõ tiếng Việt có dấu/IME, copy/paste, phím định dạng, thụt dòng, undo/redo và lưu/mở lại vẫn giữ đúng Markdown.
- Code span/code block, dấu escape và ký tự literal không bị diễn giải sai; không xóa ký tự chỉ để đạt giao diện.
- Giữ khoảng trắng/dòng trắng; nội dung dài, xuống dòng tự động, liên kết cũ và khối dẫn chiếu dự phòng không gây treo.
- Kiểm tra hồi quy lỗi mở ghi chú từng gặp; chỉ thay đổi trình bày không tự ghi tệp.

## Claim 5 — Quan hệ một chiều từ bảng vào ghi chú

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: cao về nguyên tắc dữ liệu và quyền kiểm soát bố cục.

### Nguyên tắc người dùng yêu cầu

1. Quan hệ người dùng chủ động tạo trên bảng (kéo nối giữa các thẻ) phải cập nhật vào ghi chú tương ứng, gồm dẫn chiếu Markdown theo cơ chế dự phòng đang có.
2. Quan hệ có trong ghi chú không tự tạo đường nối hoặc đưa thêm thẻ lên bảng.
3. Chỉ khi người dùng chủ động bấm hoặc thiết lập lựa chọn tùy chỉnh cho từng note trên bảng thì các quan hệ từ ghi chú mới được đưa vào bảng theo lựa chọn đó.
4. Đây là đồng bộ tự động một chiều: bảng → ghi chú. Chiều ghi chú → bảng là thao tác có chủ đích, không phải tự động đồng bộ hai chiều.

### Diễn giải phạm vi

Một ghi chú có thể có nhiều dẫn chiếu, nhưng mỗi bảng chỉ thể hiện các quan hệ được người dùng chọn cho bảng đó. Mở ghi chú, mở lại bảng, tải lại vault hoặc phát hiện wikilink không phải là sự cho phép tự thêm quan hệ lên bảng. Cùng một ghi chú trên nhiều bảng có thể có các tập quan hệ hiển thị khác nhau.

Ví dụ A liên kết B trong Markdown: bảng đang có thẻ A không tự thêm thẻ B hoặc đường A → B. Nếu người dùng chọn đưa quan hệ A → B lên bảng hiện tại, bảng mới thể hiện quan hệ đó. Ngược lại, kéo A → C trên bảng phải bổ sung dẫn chiếu C vào ghi chú A mà không yêu cầu người dùng gõ lại wikilink.

### Hướng xử lý đề xuất

Phân biệt rõ quan hệ được lưu trong Markdown và tập quan hệ được chọn trong từng tệp bảng .vlaw. Chức năng đưa quan hệ từ note lên bảng cần thao tác/chọn lựa rõ ràng theo từng note, không quét và nhập toàn vault mặc định. Rà soát cả khởi tạo bảng, thêm note/thư mục, mở lại, tải lại và chế độ xem quan hệ để không vô tình tạo đường nối từ Markdown.

Việc lược đồ hai bên liệt kê dẫn chiếu để đọc không tự đồng nghĩa các quan hệ đó đã có đường ống trên bảng. Chiều cập nhật bảng → ghi chú vẫn phải giữ phân loại, hướng và cơ chế dự phòng tương thích Obsidian, không nhân đôi dẫn chiếu đã có.

### Các điểm chưa chốt

Giao diện/nội dung lựa chọn theo từng note (chọn từng quan hệ hay tất cả, cách xử lý đích chưa có thẻ trên bảng, và có ghi nhớ lựa chọn cho quan hệ mới về sau hay không) sẽ được xác định khi triển khai. Không suy diễn yêu cầu này thành bật đồng bộ ngược thường trực.

### Bổ sung đã chốt — Xóa quan hệ do bảng tạo

Người dùng yêu cầu: khi liên kết được tạo từ bảng, xóa liên kết trên bảng phải xóa liên kết tương ứng mà bảng đã cập nhật vào ghi chú. Đây là thay đổi so với 1.0 vốn luôn giữ dẫn chiếu dự phòng sau khi bỏ đường nối. Chiều tự động bảng → ghi chú bao gồm cả tạo/cập nhật và xóa, không chỉ thêm.

Cần theo dõi nguồn gốc/đóng góp của quan hệ. Trường hợp đơn giản: kéo A → B trên một bảng, app thêm dẫn chiếu B vào A; xóa đường nối đó thì dẫn chiếu do quan hệ đó tạo cũng được gỡ khỏi A.

Các tình huống cần bảo vệ và xác định chi tiết khi triển khai: cùng cặp A → B còn ở bảng khác, hoặc dẫn chiếu A → B đã được người dùng viết độc lập từ trước. Đề xuất chỉ gỡ phần tham chiếu/metadata do quan hệ bị xóa tạo ra, không xóa dẫn chiếu độc lập hoặc phần còn được quan hệ khác sử dụng. Đây là hướng xử lý kỹ thuật đề xuất cho trường hợp dùng chung, chưa phải người dùng đã quyết định xóa toàn cục ở mọi bảng. Không suy diễn việc xóa đường nối thành xóa ghi chú đích hoặc xóa nội dung văn bản dẫn chiếu.

### Tiêu chí kiểm tra cho đợt triển khai

- Kéo nối trên bảng cập nhật dẫn chiếu vào đúng ghi chú nguồn, không tạo mục trùng; lưu/mở lại vẫn đúng.
- Thêm/sửa wikilink trong note không tự thêm thẻ/đường nối trên bất kỳ bảng nào.
- Thêm note/thư mục, mở lại bảng, reload vault không tự nhập quan hệ ngoài lựa chọn người dùng.
- Thao tác đưa quan hệ từ note lên bảng chỉ ảnh hưởng đúng note và bảng đã chọn, không làm thay đổi bố cục các bảng khác.
- Quan hệ đã xuất từ bảng sang Markdown không bị nhập ngược thành quan hệ mới ở các bảng khác.
- Giữ nguyên văn bản ghi chú, phân loại và hướng liên kết; kiểm tra vòng lặp đồng bộ, trùng lặp và hồi quy dự phòng Obsidian.

### Kiểm tra bổ sung cho thao tác xóa

- Một đường nối là nguồn duy nhất của dẫn chiếu: xóa đường nối phải gỡ dẫn chiếu tương ứng khỏi ghi chú nguồn và cập nhật hai bên lược đồ.
- Undo/redo việc xóa phải khôi phục/gỡ nhất quán cả quan hệ trên bảng và dẫn chiếu do nó quản lý.
- Không xóa note đích, dẫn chiếu người dùng viết độc lập hoặc tham chiếu còn được bảng khác sử dụng; kiểm tra nguồn gốc và trường hợp trùng cặp trước khi chuyển dữ liệu cũ.

## Claim 6 — Màu đường ống theo ghi chú đích

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (nhất quán thị giác và nhận diện đích).

### Quy tắc mong muốn

Với quan hệ có hướng A → B, màu đường ống lấy theo màu thẻ B (ghi chú được kết nối đến), không lấy theo A. Khi B đổi màu/bậc theo Claim 2, tất cả đường ống dẫn vào B phải cập nhật màu tương ứng. Các đường B → C lấy theo C. Quan hệ ngược chiều B → A lấy theo A, nên hai chiều có thể khác màu.

### Phạm vi và hướng xử lý đề xuất

Màu ống là thuộc tính phụ thuộc màu thẻ đích trên bảng hiện tại. Giữ nguyên nguồn/đích, cổng nối, chiều mũi tên, phân loại và chú giải. Không đồng nhất màu danh mục quan hệ với màu đích: danh mục vẫn giữ ý nghĩa phân loại riêng. Rà lại cơ chế chọn màu ống thủ công đang có để tránh ghi đè quy tắc mới; đề xuất không còn lưu màu ống độc lập làm nguồn quyết định màu hiển thị. Cách chuyển các màu ống tùy chỉnh trong dữ liệu 1.0 sẽ được xử lý khi triển khai, có sao lưu.

### Tiêu chí kiểm tra cho đợt triển khai

- A → B lấy đúng màu B ở đủ 10 bậc; nhiều nguồn cùng dẫn vào B có cùng màu ống.
- Đổi màu hoặc bậc B cập nhật ngay các đường vào B, không đổi sai các đường từ B đến đích khác.
- Lưu/mở lại, undo/redo thay đổi bậc/màu, thêm/xóa/đổi cổng và khôi phục đường nối vẫn đúng màu đích.
- Cùng ghi chú có màu khác nhau trên các bảng (theo cơ chế hiện tại) thì từng đường ống lấy màu thẻ đích trong đúng bảng, không làm đổi bảng khác.

## Claim 7 — Tự động lưu ghi chú mặc định

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Người dùng gọi yêu cầu này là Claim 6; ghi thành Claim 7 để không ghi đè Claim 6 về màu ống theo ghi chú đích.
- Ưu tiên dự kiến: cao (lưu nội dung và giảm thao tác).

### Kết quả mong muốn

Ghi chú tự động lưu trong quá trình sử dụng, không yêu cầu người dùng nhấn Ctrl+S. Áp dụng nội dung, tiêu đề và mô tả của ghi chú, bao gồm khi mở nhiều ghi chú hoặc chia đôi nội dung. Ctrl+S có thể giữ như thao tác lưu ngay, không phải điều kiện để nội dung được ghi xuống tệp.

### Phân tích và hướng xử lý đề xuất

Bản 1.0 có tùy chọn tự lưu sau khoảng nghỉ 2 giây, mặc định tắt. Cần chuyển sang tự lưu mặc định và kiểm tra toàn bộ luồng lưu, thay vì chỉ dựa vào phím tắt. Giá trị trễ chính xác chưa được người dùng chốt; đề xuất lưu sau khoảng nghỉ ngắn, gộp thao tác để không ghi đĩa mỗi phím. Khi đóng/chuyển vault/thoát app, hoàn tất phần thay đổi còn chờ lưu hoặc giữ bản nháp và thông báo rõ nếu không thể lưu.

Giữ lưu nguyên tử, sao lưu và phát hiện xung đột thay đổi bên ngoài. Khi lỗi quyền ghi/ổ đĩa/xung đột, không thông báo đã lưu giả, không ghi đè mù hoặc loại bỏ bản nháp. Phục hồi bản nháp vẫn cần cho trường hợp app/máy bị dừng trước lần tự lưu tiếp theo. Phải cân nhắc sao lưu không gây quá nhiều lần ghi ở tệp dài.

### Các điểm cần chốt khi triển khai

Khoảng trễ, trạng thái hiển thị đang lưu/đã lưu/lỗi và việc giữ hay bỏ tùy chọn tắt tự lưu. Cần áp dụng mong muốn mới cho bản nâng cấp ngay cả khi cấu hình 1.0 đang ở mặc định tắt, nhưng không tự ý thay cấu hình máy ở giai đoạn ghi nhận.

### Tiêu chí kiểm tra cho đợt triển khai

- Sửa nội dung/tiêu đề/mô tả, ngừng gõ một khoảng ngắn: tệp được lưu, mở lại đúng dữ liệu mà không Ctrl+S.
- Nhiều ghi chú, chia đôi, chuyển tài liệu, đóng cửa sổ, đổi vault và thoát app không bỏ sót thay đổi đang chờ.
- Định dạng hiển thị hoặc di chuyển con trỏ không tạo vòng lặp tự lưu.
- Xử lý xung đột, lỗi ghi và bản nháp phục hồi mà không mất nội dung hoặc báo đã lưu sai.
- Đồng bộ dẫn chiếu từ bảng và các thay đổi liên kết không ghi đè nội dung đang gõ; kiểm tra cùng Claims 4 và 5.

## Claim 8 — Đường căn mờ và lực hút nhẹ khi căn thẻ

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (bố trí bảng chính xác nhưng vẫn tự do).

### Kết quả mong muốn

Khi kéo ghi chú để căn thẳng hàng với ghi chú khác, hiện đường hướng dẫn mờ theo phương ngang hoặc dọc và có lực hút nhỏ hỗ trợ vào vị trí thẳng hàng. Hỗ trợ chỉ nên tác động khi người dùng đưa thẻ rất gần vị trí căn; không kéo thẻ từ xa, không ép bố cục và không gây cản trở các nhánh song song, ngã hai/ngã ba hoặc bố trí lệch có chủ ý.

### Hướng xử lý đề xuất, chưa chốt thông số

- Dùng guide động theo thẻ liên quan, không phải bật lưới hút cứng cho toàn bảng. Chỉ hiện guide trong quá trình kéo gần ứng viên căn, kết thúc kéo thì ẩn.
- Cân nhắc căn theo tâm/cổng nối cho đường ống ngang dọc; căn mép thẻ có thể hỗ trợ thêm nếu không gây quá nhiều ứng viên. Người dùng chưa chốt tập điểm căn cụ thể.
- Ngưỡng hút hẹp và lực giữ nhỏ; tính khoảng cách theo pixel màn hình để cảm giác nhất quán khi zoom. Cho phép thoát hút bằng chuyển động nhỏ, không bị khóa vào hàng/cột.
- Chọn ứng viên gần và ổn định, tránh nhảy giữa nhiều hàng/cột khi có nhiều thẻ. Không suy diễn hướng liên kết hoặc buộc thẻ cùng nhánh phải thẳng hàng.
- Guide chỉ là lớp hỗ trợ tạm thời, không trở thành đường nối, đối tượng lưu hoặc nội dung ghi chú.
- Có thể cân nhắc phím tạm bỏ hút/cài đặt sau khi thử cảm giác kéo, nhưng chưa coi đó là yêu cầu đã chốt và không dùng nó thay cho mặc định hút nhẹ.

### Điều cần xác định qua bản thử

App không thể biết trực tiếp ý định “muốn căn” hay “muốn bố trí song song”. Cần kiểm chứng vùng kích hoạt nhỏ/cách thoát hút qua đúng các ví dụ ngã hai/ngã ba người dùng nêu; không cam kết dự đoán ý định chỉ từ việc hai thẻ ở gần nhau. Chốt ngưỡng căn/hút bằng thao tác thực tế thay vì tự chọn lực hút mạnh.

### Tiêu chí kiểm tra cho đợt triển khai

- Kéo hai thẻ gần cùng hàng hoặc cột: guide mờ rõ vừa đủ, hỗ trợ căn chính xác với lực hút nhẹ.
- Kéo lệch khỏi vị trí căn: thoát dễ, không giật/nhảy lại; đặt thẻ tự do vẫn được.
- Các nhánh song song/ngã hai/ngã ba không bị ép về cùng hàng/cột hoặc làm mất khoảng lệch mong muốn.
- Ở nhiều mức zoom, lực hút/ngưỡng vẫn nhất quán theo cảm giác màn hình; nhiều ứng viên không làm thẻ rung.
- Khi thả/huỷ kéo, guide biến mất; undo/redo và lưu/mở lại chỉ giữ vị trí kết quả đúng, không giữ guide.
- Không cản cổng nối, đổi đầu ống, pan/zoom và chọn nhiều thẻ; đường ống cập nhật theo vị trí thực tế.

### Bổ sung Claim 8 — Thẻ xếp theo chiều dọc

Người dùng xác nhận cơ chế tương tự phải áp dụng cho các thẻ xếp trên–dưới như ảnh bổ sung: khi kéo gần cùng một trục dọc, hiện guide dọc mờ và lực hút nhẹ để căn cột. Không phải yêu cầu xoay thẻ hay thay đổi hình dáng thẻ. Hỗ trợ ngang và dọc có mức tác động tương đương; căn cột không ép khoảng cách giữa các thẻ hoặc cản bố trí các nhánh lệch/song song. Kiểm tra cả nhiều thẻ trong một cột, không chỉ một cặp thẻ nằm ngang.

## Bổ sung Claim 4 — Hiển thị bảng khi đang soạn thảo

Người dùng cung cấp hai ảnh cùng một ghi chú: một ảnh hiện cú pháp bảng Markdown (`|`, hàng dấu gạch, văn bản xuống dòng theo mã nguồn), ảnh kia hiện bảng có ô/cột rõ ràng. Người dùng mô tả hai trạng thái liên quan việc chưa nhấn Ctrl+E; chỉ từ ảnh chưa xác định được chính xác chuỗi thao tác gây khác biệt, không khẳng định đây là lỗi ngẫu nhiên đã tái hiện.

Trường hợp này thuộc mục tiêu Live Preview của Claim 4 nhưng cần hỗ trợ bảng thực sự, không chỉ ẩn ký hiệu inline. Mong muốn khi đang viết cũng đọc được cấu trúc bảng, không buộc chuyển Ctrl+E để có bảng rõ ràng. Giữ khả năng sửa nội dung từng ô và Markdown gốc. Khi triển khai phải kiểm tra cả bảng đã có trong note, không chỉ bảng mới, và đối chiếu chế độ đọc/viết để không làm mất cột, hàng hoặc nội dung dài.

## Claim 9 — Tạo và điều chỉnh kích thước bảng trong ghi chú

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: cao về editor, phối hợp với Claim 4.
- “Bảng” ở đây là bảng hàng/cột trong phần nội dung ghi chú, không phải bảng bo mạch .vlaw.

### Yêu cầu đã ghi nhận

Bổ sung chức năng tạo bảng và căn chỉnh kích thước bảng trong ghi chú. Nội dung dài trong ví dụ cần được phân bố thành cột/ô rõ ràng, không buộc người dùng chỉnh chuỗi dấu | hoặc dấu cách để thay đổi bố cục.

### Hướng thiết kế đề xuất, chưa coi là yêu cầu đã chốt

- Tạo bảng bằng lựa chọn số hàng/cột; hỗ trợ sửa ô, thêm/xóa hàng/cột.
- Điều chỉnh độ rộng cột bằng kéo đường biên, phân bổ độ rộng toàn bảng theo vùng nội dung. Chiều cao hàng tự giãn theo nội dung và xuống dòng để không che chữ.
- Cân nhắc các lựa chọn vừa vùng viết/chia đều cột và căn lề chữ trong ô khi thiết kế giao diện; chưa mặc định người dùng đã yêu cầu đầy đủ các tùy chọn này.
- Bảng dài cuộn cùng nội dung; bảng rộng cần xử lý hợp lý khi cửa sổ nhỏ/chia đôi/preview, không ép toàn giao diện tràn ngang.

### Tương thích lưu trữ và điểm cần chốt

Bảng dữ liệu vẫn cần lưu dưới dạng Markdown thông thường để mang sang Obsidian đọc được. Markdown dạng pipe không có quy ước độ rộng cột hay chiều cao hàng chuẩn. Khi triển khai cần tách nội dung bảng khỏi metadata trình bày kích thước riêng (nếu có), kiểm chứng cách Obsidian đọc và không hứa giữ chính xác kích thước tùy chỉnh trong Obsidian. Không chuyển toàn ghi chú sang định dạng độc quyền chỉ để lưu kích thước.

Chốt thêm ở giai đoạn thiết kế: điều chỉnh kích thước toàn bảng/độ rộng từng cột, có cần chiều cao hàng thủ công hay không, cách thao tác và mức tùy biến. Không suy diễn yêu cầu thành hỗ trợ gộp ô, công thức hoặc tính năng spreadsheet đầy đủ.

### Tiêu chí kiểm tra cho đợt triển khai

- Tạo bảng mới, nhập/sửa ô, lưu và mở lại giữ nguyên nội dung/hàng/cột.
- Bảng Markdown hiện có hiển thị thành bảng đọc được trong luồng Live Preview; không cần Ctrl+E chỉ để đọc cấu trúc.
- Điều chỉnh cột/bảng không mất chữ, không thay đổi nội dung bằng cách chèn khoảng trắng giả; undo/redo hoạt động.
- Ô có tiếng Việt, nội dung dài, định dạng đậm/nghiêng và ký tự |/escape được bảo toàn.
- Kiểm tra chế độ đọc/viết, chia đôi, preview (Claim 1) và tự lưu (Claim 7).
- Mở tệp trong Obsidian vẫn đọc được bảng; ghi rõ phạm vi giữ kích thước và phương án metadata sau khi chốt kỹ thuật.

## Claim 10 — Điều khiển cửa sổ ghi chú quen thuộc

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (tính quen thuộc của giao diện).

### Yêu cầu

Cụm điều khiển khi mở ghi chú hiện tại gây cảm giác lạ. Góc trên bên phải cần có ba nút cửa sổ thông dụng: thu nhỏ, phóng to/khôi phục và đóng. Chuyển dấu + mở thêm ghi chú về ngay cạnh tab ghi chú đang mở. Giữ nút chia đôi ghi chú ở vị trí hiện tại, không gộp hoặc thay thế bằng ba nút cửa sổ.

### Phạm vi và phân tích

Đây là cửa sổ ghi chú nội bộ trong app, không yêu cầu chuyển thành cửa sổ độc lập của hệ điều hành. Ba nút điều khiển áp dụng cho cửa sổ/nhóm tab ghi chú tương ứng, không đóng/thu nhỏ toàn app. Đóng một tab riêng và đóng cả cửa sổ cần được phân biệt để không mất các tài liệu khác ngoài ý muốn.

Khi thiết kế cụm nút mới, giữ vị trí thao tác chia đôi như yêu cầu, bố trí để không chồng lấn. Chức năng của tay nắm/menu quản lý cửa sổ đang có cần được bảo toàn ở vị trí phù hợp nếu phải dời; người dùng chưa yêu cầu xóa các chức năng bên trong menu. Chưa chốt chi tiết vị trí thay thế này.

### Tiêu chí kiểm tra cho đợt triển khai

- Góc phải hiển thị ba biểu tượng quen thuộc với tooltip đúng chức năng; maximize có thể restore trong phạm vi bàn làm việc của app.
- Thu nhỏ ghi chú không đóng tài liệu hay mất bản nháp; có cách mở lại theo cơ chế quản lý cửa sổ hiện có.
- Dấu + nằm cạnh khu vực tab ghi chú và tiếp tục mở thêm ghi chú như trước; kiểm tra nhiều tab và thanh tab bị tràn.
- Nút chia đôi giữ vị trí và hành vi, chế độ chia đôi vẫn chỉ hiện nội dung.
- Kéo cửa sổ, sắp xếp/chuyển/tách tab và Tab+Space không bị cản bởi cụm nút mới.
- Đóng cửa sổ/tab tuân thủ tự lưu hoặc xử lý lỗi lưu, không mất thay đổi (Claim 7).

## Claim 11 — Thanh công cụ định dạng trên hàng “Bảng hiện tại”

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình/cao về thao tác soạn thảo, phối hợp Claims 4 và 9.

### Yêu cầu người dùng

Trong cửa sổ ghi chú, thêm thanh công cụ có biểu tượng định dạng ngay trên cùng hàng với lựa chọn “Bảng hiện tại”. Ví dụ người dùng nêu: highlight/tô sáng, in đậm, heading/tiêu đề và các chức năng tương tự trình soạn thảo Word. Mỗi biểu tượng phải có chức năng thực tế tương ứng, không chỉ trang trí hoặc hướng dẫn phím tắt.

### Hướng thiết kế đề xuất

Giữ dropdown phạm vi “Bảng hiện tại” và các điều khiển hai cột hiện có. Toolbar nằm cùng hàng, gọn để không chiếm nhiều diện tích nội dung. Không diễn giải “như Word” thành yêu cầu sao chép toàn bộ ribbon hoặc bộ định dạng của Word.

Các chức năng cốt lõi đã yêu cầu rõ: đậm, tô sáng và chọn cấp tiêu đề. Đề xuất bổ sung nghiêng, gạch chân, gạch bỏ, danh sách gạch đầu dòng/đánh số/checklist, trích dẫn, tăng/giảm thụt dòng và tạo bảng (Claim 9). Tập nút cuối cùng, thứ tự, menu tràn và lựa chọn màu highlight sẽ được chốt khi thiết kế; không mặc định tất cả tính năng Word đều thuộc phạm vi.

Các nút tác động vào vùng chọn hoặc vị trí con trỏ trong phần nội dung giữa. Bấm toolbar không được làm mất vùng chọn; trạng thái bật/tắt phản ánh định dạng tại vị trí hiện tại khi có thể. Heading áp dụng cho dòng/đoạn; các lệnh dùng cùng cơ chế với phím tắt để không tạo kết quả khác nhau. Tooltip ngắn nêu tên thao tác và phím tắt nếu có. Khi chia đôi, thao tác áp dụng đúng pane đang soạn, không nhầm ghi chú còn lại.

### Lưu trữ và tương thích

Ưu tiên các định dạng Markdown đã hỗ trợ và cú pháp gạch chân đang dùng, giữ khả năng mở bằng Obsidian. Chức năng mới cần có lưu/đọc/Live Preview tương ứng, không chỉ chèn ký hiệu rồi bỏ nguyên dạng hiển thị. Tự lưu (Claim 7), undo/redo và khôi phục vùng chọn phải hoạt động khi định dạng qua nút. Quy tắc wikilink chỉ quản lý ở hai bên không bị thay đổi bởi toolbar này.

### Tiêu chí kiểm tra cho đợt triển khai

- Toolbar xuất hiện đúng hàng dropdown “Bảng hiện tại”, biểu tượng dễ nhận biết, có tooltip và không che nội dung ở cửa sổ nhỏ.
- Đậm, tô sáng và heading có thao tác thực tế; các nút được thêm khác đều có chức năng và round-trip lưu/mở lại đúng.
- Bật/tắt định dạng cho văn bản được chọn và khi chưa có vùng chọn; heading tác động đúng dòng; nhấn nút không mất lựa chọn hoặc định dạng nhầm note.
- Phím tắt và nút cho kết quả nhất quán; undo/redo, gõ tiếng Việt, chia đôi và chuyển tab không bị ảnh hưởng.
- Chế độ đọc, Live Preview và tự lưu giữ đúng nội dung/định dạng; kiểm tra bảng nếu được thêm vào toolbar.

### Làm rõ mới nhất cho Claims 9 và 11 — Cơ chế thao tác bảng tương tự Word

Người dùng sửa cách hiểu: không chỉ đưa vài lệnh vào nút/menu “Bảng”, mà muốn bắt chước cách thao tác bảng của Word trong trình soạn thảo. Yêu cầu trước về điểm truy cập trên toolbar vẫn giữ, nhưng không đủ nếu thiếu thao tác trực tiếp trên bảng.

Diễn giải thiết kế để triển khai: tạo bảng bằng lựa chọn lưới hàng/cột; bấm ô để nhập và chọn ô/hàng/cột; kéo đường biên để chỉnh độ rộng cột/kích thước bảng, nội dung được bố trí trong ô thực sự; khi con trỏ trong bảng thì hiện công cụ bảng theo ngữ cảnh trên toolbar, khi rời bảng trở về công cụ văn bản. Thêm/xóa hàng/cột và các thao tác bố trí cơ bản phải dễ truy cập trong ngữ cảnh đang sửa. Không buộc người dùng sửa ký tự | hoặc chèn khoảng trắng để bố trí.

Các ví dụ trên làm rõ trải nghiệm mong muốn, chưa coi là người dùng đã duyệt mọi chức năng bảng trong Word. Gộp/tách ô, độ cao hàng thủ công, định dạng viền/nền, bộ căn lề ô đầy đủ và các tính năng nâng cao cần chốt phạm vi riêng; không tự cam kết hỗ trợ toàn bộ Word. Lưu ý bảng Markdown pipe không biểu diễn đầy đủ các chức năng đó và kích thước, nên cần thiết kế tương thích Obsidian trước khi triển khai.

Các điều khiển phải áp dụng đúng bảng/ô ở pane đang hoạt động, giữ vùng chọn, undo/redo và tự lưu. Tiêu chí nghiệm thu phải kiểm tra thao tác trực tiếp cùng công cụ ngữ cảnh; một menu chứa lệnh đơn thuần không đáp ứng cách hiểu đã sửa này.

## Claim 12 — Menu ngữ cảnh trình soạn thảo theo mẫu Obsidian

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (thống nhất cách truy cập thao tác soạn thảo).
- Người dùng gọi “menu chuột trái”; hai ảnh thể hiện menu ngữ cảnh trong vùng soạn thảo. Tạm hiểu là menu ngữ cảnh thường mở bằng chuột phải, không tự thay thao tác bấm trái đặt con trỏ/chọn chữ. Nếu người dùng thực sự muốn bấm trái để mở thì cần làm rõ trước triển khai.

### Yêu cầu

Bắt chước bố cục và nội dung menu Obsidian trong ảnh thứ nhất, thay menu Qt mặc định ở ảnh thứ hai; triển khai đầy đủ chức năng tương ứng cho các mục được đưa vào. Menu tiếng Việt, nền tối, biểu tượng nét đồng nhất, khoảng cách/padding gọn, đường phân nhóm và mũi tên submenu như mẫu.

### Bố cục thể hiện trong ảnh Obsidian

1. Định dạng — submenu.
2. Đoạn văn — submenu.
3. Chèn — submenu.
4. Đường ngăn nhóm.
5. Cắt.
6. Sao chép.
7. Dán.
8. Dán dưới dạng văn bản thuần.
9. Chọn tất cả.

Cắt/Sao chép vô hiệu hóa khi không có vùng chọn như ảnh; trạng thái Dán phù hợp khả năng clipboard/chế độ sửa. Giữ vị trí con trỏ/vùng chọn khi mở menu; có biểu tượng bên trái và phím tắt khi phù hợp, không hiển thị mục hoạt động giả.

### Phân tích và liên hệ các claim

Menu Định dạng/Đoạn văn/Chèn phải dùng chung lệnh với toolbar (Claim 11), editor Live Preview (Claim 4) và thao tác bảng theo Word (Claim 9), tránh hai cơ chế cho kết quả khác nhau. Hỗ trợ phím tắt/undo/redo hiện có dù các lệnh đó không nằm trong phần menu Obsidian nhìn thấy ở ảnh. Không tự suy diễn cần giữ nguyên thứ tự menu Qt cũ (Undo/Redo/Cut/Copy/Paste/Delete/Select All).

Ảnh chưa mở ba submenu nên chưa đủ thông tin để sao chép chính xác nội dung bên trong. Đến giai đoạn triển khai cần đối chiếu thêm menu Obsidian thực tế hoặc ảnh submenu của người dùng; không tự nhận đã biết toàn bộ nội dung từ ảnh hiện tại. Cũng cần tôn trọng quy tắc riêng: liên kết [[...]] quản lý ở hai bên, không tự thêm chức năng tạo wikilink giữa note nếu trái nguyên tắc đã chốt. Không sao chép mã nguồn/asset độc quyền của Obsidian; tái tạo giao diện bằng thành phần dự án.

### Tiêu chí kiểm tra cho đợt triển khai

- Menu vùng soạn thảo có đúng nhóm/thứ tự/phân cách như ảnh mẫu, nhãn tiếng Việt, icon đồng nhất và submenu dễ sử dụng.
- Mỗi mục/submenu đưa vào có chức năng thật; vô hiệu hóa đúng trạng thái chọn chữ/clipboard/chế độ đọc.
- Cắt, sao chép, dán, dán thuần và chọn tất cả đúng nội dung; dán thuần loại định dạng, không làm sai tiếng Việt hoặc xuống dòng.
- Không mất vùng chọn hoặc áp dụng nhầm note/pane; phím tắt, undo/redo và tự lưu giữ đúng kết quả.
- Các lệnh định dạng/bảng nhất quán với toolbar, lưu/mở lại đúng Markdown và không tự lộ phần dẫn chiếu ẩn.

## Claim 13 — Sắp xếp và lọc cây ghi chú/bảng

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (tìm và tổ chức tệp ở sidebar).
- Phạm vi: cây tệp cột trái, không phải danh mục quan hệ trong lược đồ.

### Sắp xếp theo ảnh Obsidian

Bổ sung nút/menu sắp xếp trên thanh công cụ cây tệp, có đánh dấu lựa chọn hiện hành:

1. Tên tệp A → Z.
2. Tên tệp Z → A.
3. Thời gian chỉnh sửa mới → cũ.
4. Thời gian chỉnh sửa cũ → mới.
5. Thời gian tạo mới → cũ.
6. Thời gian tạo cũ → mới.

Tham khảo phân nhóm và bố cục menu trong ảnh. Áp dụng cho các tệp tương ứng trong từng cấp thư mục, giữ cây phân cấp thay vì trộn tất cả thành danh sách phẳng. Tên tệp và tiêu đề thẻ có thể khác nhau; ảnh dùng tiêu chí tên tệp, không âm thầm thay bằng tiêu đề nội dung.

### Bộ lọc loại tệp

- Tất cả: ghi chú .md và bảng .vlaw.
- Chỉ ghi chú: ẩn tệp bảng.
- Chỉ bảng: ẩn tệp ghi chú.

Bộ lọc chỉ thay đổi hiển thị cây tệp; không xóa/di chuyển tệp, không đóng tài liệu hoặc bỏ thẻ/quan hệ khỏi bảng. Phối hợp với ô tìm kiếm và cách sắp xếp. Đề xuất giữ các thư mục tổ tiên để vẫn thấy vị trí tệp khớp bộ lọc, không làm tệp mất cấu trúc đường dẫn. Quy tắc ẩn thư mục rỗng và vị trí bộ lọc cụ thể sẽ được chốt khi thiết kế.

### Phân tích và hướng xử lý đề xuất

Giữ thư mục đứng trước như cây hiện tại trừ khi người dùng đổi yêu cầu; chỉ đổi thứ tự hiển thị, không di chuyển dữ liệu. Khi trùng tên/thời gian cần thứ tự phụ ổn định để tránh nhảy danh sách. Đề xuất nhớ lựa chọn sắp xếp/lọc theo vault và giữ trạng thái mở rộng/vùng chọn qua reload.

Thời gian tạo cần xử lý đúng trên Linux: không dùng ctime thay birth time, vì ctime là thời điểm metadata thay đổi. Kiểm tra birth time thật từ hệ thống tệp hoặc thiết kế metadata ngày tạo có giới hạn rõ ràng; tệp cũ thiếu thông tin không được gán ngày giả mà không giải thích. Lựa chọn fallback và ý nghĩa ngày tạo khi copy/import tệp cần chốt khi triển khai.

### Tiêu chí kiểm tra cho đợt triển khai

- Đủ sáu cách sắp xếp theo ảnh, menu đánh dấu đúng lựa chọn; thứ tự nhất quán ở nhiều cấp thư mục.
- Chỉ ghi chú/chỉ bảng/tất cả hiển thị đúng cả tệp ở thư mục con và gốc; tìm kiếm kết hợp bộ lọc vẫn chính xác.
- Đổi bộ lọc không thay dữ liệu, quan hệ hoặc tài liệu đang mở; tạo/đổi tên/di chuyển/tự lưu cập nhật danh sách theo tiêu chí hiện tại.
- Tên tiếng Việt, trùng thời gian và dữ liệu thiếu ngày tạo có hành vi xác định; không diễn giải ctime thành ngày tạo.
- Nhớ lựa chọn nếu triển khai persistence, không làm mất trạng thái thư mục/vùng chọn hay nhảy cuộn không cần thiết.

## Claim 14 — Tạo ngay ghi chú “Chưa đặt tên”

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (giảm bước khi tạo ghi chú).

### Yêu cầu

Khi tạo ghi chú mới, app tạo sẵn ghi chú có tên mặc định “Chưa đặt tên”, theo trải nghiệm tạo note của Obsidian, thay vì bắt buộc nhập tên trước. Người dùng có thể đặt tên sau.

### Hướng xử lý đề xuất

Tạo tệp “Chưa đặt tên.md” tại thư mục tương ứng với thao tác/cài đặt nơi tạo ghi chú. Nếu đã có thì chọn tên chưa dùng bằng hậu tố số (ví dụ “Chưa đặt tên 1.md”, “Chưa đặt tên 2.md”), không ghi đè. Mở ghi chú mới để bắt đầu sử dụng; cách focus vào tên hay nội dung cần phối hợp yêu cầu trước về không tự đặt con trỏ nội dung khi chuyển tài liệu, không tự áp dụng focus gõ cho mọi lần chuyển tab.

Áp dụng nhất quán các điểm tạo ghi chú (nút, phím tắt, menu cây tệp, tạo từ bảng) theo đúng ngữ cảnh; không mặc định bỏ tên đích người dùng đã gõ rõ khi tạo từ gợi ý [[...]]. Thao tác từ bảng vẫn tuân thủ quy tắc thêm thẻ của ngữ cảnh đó; tạo ở cây tệp không tự thêm thẻ/quan hệ ngoài ý muốn (Claim 5).

Giữ Markdown và cơ chế dẫn chiếu, metadata/tự lưu hiện có. Không chèn câu placeholder thành nội dung thật hoặc ghi đè ghi chú đã có. Phân biệt tên tệp với tiêu đề hiển thị và chốt cách đổi tên sau khi tạo để tránh lặp lại lỗi tên cũ của Claim 1.

### Tiêu chí kiểm tra cho đợt triển khai

- Tạo mới không yêu cầu hộp nhập tên trước; xuất hiện tệp/note “Chưa đặt tên” đúng thư mục.
- Tạo liên tiếp hoặc khi có tên trùng sinh tên an toàn, không ghi đè.
- Có thể đổi tên sau, cập nhật cây tệp/thẻ/tooltip/tham chiếu đúng theo các claim liên quan.
- Kiểm tra phím tắt, menu, nút tạo và ngữ cảnh bảng/thư mục; giữ tên người dùng đã chỉ định rõ trong luồng tạo theo dẫn chiếu.
- Ghi chú mới đọc/lưu/mở lại đúng, tự lưu hoạt động; xử lý lỗi quyền ghi không tạo trạng thái note giả.

## Claim 15 — Nhấp đúp vùng trống trên bảng để tạo ghi chú

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã triển khai trên nhánh test; chờ người dùng kiểm tra sử dụng.
- Ưu tiên dự kiến: trung bình (tạo nhanh khi bố trí bảng).

### Yêu cầu

Nhấp đúp chuột vào phần nền trống của bảng kiến thức để tạo ghi chú mới. Kết hợp Claim 14: tạo ngay ghi chú “Chưa đặt tên” (thêm hậu tố khi trùng), không hỏi tên trước; đặt thẻ mới tại vị trí nhấp theo tọa độ bảng, tính đúng pan/zoom.

### Phạm vi và hướng xử lý đề xuất

Chỉ kích hoạt trên nền trống, không phải thẻ, cổng nối, đường ống/nhãn, preview, toolbar hoặc cửa sổ ghi chú. Nhấp đúp thẻ vẫn mở ghi chú hiện có. Tạo tệp thật trong vault theo quy tắc thư mục tạo mới, thêm thẻ vào đúng bảng đang thao tác; không tự tạo đường nối từ thẻ khác. Trạng thái đang nối dây/đổi đầu nối cần được xử lý để thao tác hủy trên nền không vô tình tạo note; chốt chi tiết khi triển khai.

### Tiêu chí kiểm tra cho đợt triển khai

- Một nhấp đúp nền tạo đúng một ghi chú và một thẻ ở vị trí tương ứng, tên không trùng, không hỏi tên.
- Thử các mức zoom và pan; lưu/mở lại giữ đúng tệp và vị trí.
- Click đơn nền, kéo pan, touchpad, nhấp đúp thẻ và thao tác trên đường ống/cổng không tạo ghi chú ngoài ý muốn.
- Kiểm tra undo/redo theo chính sách thêm thẻ hiện tại (không âm thầm xóa tệp nội dung), lỗi ghi tệp và trạng thái nối dây đang chờ.

## Claim 16 — Chuyển đầu ống sang cổng khác trên cùng ghi chú khó hoặc không dùng được

- Ngày ghi nhận: 2026-11-24.
- Trạng thái: đã cải thiện chọn/chuyển cổng và kiểm tra tự động; chờ người dùng xác nhận thao tác thực tế.
- Ưu tiên dự kiến: cao về thao tác đường nối (chức năng hiện có không dùng được hoặc rất khó dùng); chưa ghi nhận mất dữ liệu.

### Phản ánh

Người dùng báo thao tác nối/chuyển ống từ một dấu + sang dấu + khác trên cùng một ghi chú đang không hoạt động hoặc rất khó sử dụng.

Theo ngữ cảnh tính năng đã có, tạm hiểu là đổi cổng của đầu ống hiện đang gắn vào một thẻ (ví dụ từ cổng trái sang cổng dưới của cùng thẻ), giữ ghi chú ở đầu còn lại. Không mặc định diễn giải thành yêu cầu tạo liên kết tự trỏ A → A; nếu người dùng muốn trường hợp đó thì cần làm rõ riêng.

### Kết quả cần đạt

Có cách chuyển đầu ống giữa bốn cổng của cùng thẻ rõ ràng, dễ chọn và dễ hoàn tất. Giữ nguồn/đích, chiều mũi tên, phân loại và chú giải; chỉ đổi cổng và đường đi. Màu theo đích sau khi áp dụng Claim 6. Nhiều ống chung cổng phải chọn được đúng ống để chuyển.

### Hướng kiểm tra và cải thiện đề xuất

Tái hiện trên bản sao dữ liệu ở mức zoom thường dùng, với một ống và nhiều ống cùng cổng. Kiểm tra vùng bắt chuột đầu ống/cổng, thứ tự ưu tiên giữa kéo thẻ, tạo ống mới và đổi cổng; xác định thao tác click-chọn/click-đặt hoặc kéo-thả có điểm nào gây khó. Chưa chốt cơ chế mới trước khi tái hiện. Tăng khả năng nhận biết đầu ống được chọn và cổng có thể đặt, tránh yêu cầu bấm chính xác một đoạn ống quá nhỏ.

Giữ hủy bằng click nền hoặc Esc như cơ chế đã yêu cầu; khi hủy phải phục hồi kết nối cũ. Không để click hủy hoặc thao tác đổi cổng gây tạo ghi chú qua Claim 15, tạo quan hệ mới/trùng hoặc vô tình xóa quan hệ do triple-click.

### Tiêu chí kiểm tra cho đợt triển khai

- Chuyển cả đầu nguồn và đầu đích qua các cổng khác của chính thẻ đó dễ và ổn định, ở nhiều mức zoom.
- Thử nhiều đường chung một cổng, chọn đúng đường cần chuyển; không kéo nhầm cả thẻ.
- Hủy bằng nền/Esc trả về trạng thái trước khi chuyển, không mất ống hay tạo quan hệ mới.
- Giữ chiều, danh mục, chú giải và màu đúng; lưu/mở lại, undo/redo giữ đúng cổng.
- Chỉ đổi cổng không thêm/xóa dẫn chiếu Markdown vì quan hệ nguồn–đích không đổi (Claim 5).


## Claim 17 — Bộ lọc trong hộp thêm ghi chú vào bảng

- Ngày: 2026-11-24. Trạng thái: đã triển khai trên bản test, chưa thay bản chính/GitHub.
- Tìm tiêu đề, tên tệp hoặc đường dẫn; chọn toàn vault, gốc vault hoặc một thư mục, bật/tắt gồm thư mục con.
- Danh sách có cột Ghi chú / Thư mục / Trạng thái đã có trên bảng; có bộ lọc chỉ ghi chú chưa thêm.
- Chọn nhiều bằng Ctrl/Shift hoặc chọn tất cả kết quả. Đếm kết quả và số mục chọn; không thêm nếu chưa chọn.
- Mục không còn khớp bộ lọc bị bỏ chọn, không thêm các ghi chú bị ẩn ngoài ý muốn. Không tạo quan hệ từ wikilink khi chỉ thêm thẻ.
- Thêm toàn thư mục bằng cách chọn thư mục, chọn tất cả kết quả và thêm; vẫn có thể chọn ghi chú thuộc nhiều thư mục trong phạm vi toàn vault.
- Kiểm thử riêng đã qua: thư mục con/gốc, tìm theo tiêu đề metadata, loại ghi chú đã có, số chọn và bỏ chọn mục ẩn.


## Claim 18 — Đổi tên ghi chú đồng bộ toàn hệ thống

- Ngày: 2026-11-24. Trạng thái: đã triển khai trên bản test 1.1.0-test.2, chưa thay bản chính/GitHub.
- Bỏ cơ chế tiêu đề và tên tệp thay đổi độc lập: sửa tiêu đề ở đầu ghi chú và xác nhận hoặc tự lưu sẽ đổi tên tệp trong cùng thư mục.
- Cập nhật cây tệp, tab, cửa sổ, thẻ/tooltip/preview, quan hệ và vị trí/màu/cổng trên tất cả bảng, dẫn chiếu [[...]] và liên kết Markdown tương đối xác định được.
- Đổi tên từ cây tệp cũng cập nhật tiêu đề, giữ các editor/nhóm tab đang mở và bản nháp (lưu phần đang chờ trước khi di chuyển).
- Giữ alias chủ đích và đoạn mã literal; không thay chuỗi tên trong mọi văn bản thông thường. Lịch sử bảng được đổi sang định danh mới để undo không phục hồi đường dẫn cũ.
- Hộp thêm ghi chú và bảng chọn cửa sổ đang mở được làm mới theo tên mới.
- Tên trùng/không hợp lệ bị từ chối; giao dịch di chuyển có rollback, giữ nội dung và cho phép thử lại khi lỗi.
- Các ghi chú cũ đã có tiêu đề khác tên tệp: xác nhận tiêu đề bằng Enter hoặc lưu một lần để đồng bộ; không quét đổi tên hàng loạt khi chỉ mở vault.
- Sáu kiểm thử tích hợp riêng: đổi từ tiêu đề, từ cây tệp, nhiều bảng/editor và hộp chọn, trùng tên, lỗi ghi/khôi phục, đường dẫn tương đối/code, undo sau đổi tên.


## Claim 19 — Liên kết Markdown trực quan và màu tím thống nhất

- Ngày: 2026-11-24. Đã triển khai trong working tree bản TEST 1.1.0-test.3; giữ nguyên các sửa đổi bàn giao từ chat khác, chưa đăng GitHub/thay bản chính.
- Liên kết, URL và ký hiệu Markdown dùng accent tím #a88bfa. Chỉ đổi cách hiển thị, không lưu mã màu vào nội dung note. Tiêu đề/chữ thường vẫn theo theme.
- Gõ/dán [tên](URL) được nhận diện và hiển thị tên khi rời dòng; thêm Ctrl+K, nút toolbar và Chèn → Liên kết. Có sửa liên kết và dán URL lên vùng chữ đang chọn.
- Soạn thảo dùng Ctrl+click mở liên kết; chế độ đọc/preview bấm link để mở. Chỉ mở http/https/mailto hoặc note .md; không thực thi scheme tùy ý.
- Sửa riêng dạng link lồng bị đường dán rich text trước đây tạo ra: \[tên\]([URL](URL)), với hai URL giống nhau. Không sửa trong code. Khi note đó được mở lại, editor chuẩn hóa và tự lưu theo cấu hình, có backup/conflict check như bình thường. Không sửa hàng loạt tệp vault trong lượt này.
- Quy tắc [[...]] ở hai bên giữ nguyên. Liên kết Markdown/URL không bị coi là đường ống tự động.
- Bộ kiểm thử toàn working tree (gồm thay đổi bàn giao) đã đạt 80 tests; 8 kiểm thử mới cho chèn/hiển thị/dán/mở link, màu, bảng/danh sách, sửa link cũ và Ctrl+K.


## Claim 20 — Footnote Markdown và Ctrl+Alt+F

- Ngày: 2026-11-24. Đã triển khai trên working tree TEST 1.1.0-test.4, không thay bản chính/GitHub.
- Ctrl+Alt+F, nút x¹ trên toolbar hoặc Chèn → Chú thích cuối trang tạo dấu chú thích tại con trỏ và đưa con trỏ xuống dòng định nghĩa ở cuối ghi chú. Dùng số kế tiếp sau các ID số đã có; không đổi các ID hiện hữu.
- Nhận cú pháp [^id] và [^id]: Nội dung; hỗ trợ nhiều dòng có thụt 4 dấu cách, tên ID tùy chỉnh và nhiều tham chiếu cùng ID.
- Số tham chiếu hiển thị nhỏ trên dòng và màu tím; footer có nhãn và ↩ quay lại. Soạn thảo dùng Ctrl+click, chế độ đọc/preview dùng click. Khi sửa dòng có thể thấy cú pháp gốc như Live Preview.
- Markdown lưu giữ nguyên ký hiệu footnote, không lưu URL nội bộ dùng để điều hướng; không chuyển footnote thành quan hệ giữa các ghi chú.
- Không diễn giải marker trong code hoặc marker được escape chỉ để minh họa. Dạng escape do editor cũ tạo được sửa hẹp khi có cả cặp tham chiếu và định nghĩa trùng ID, không có định nghĩa thường trùng; lưu qua backup/conflict check hiện có. Không sửa hàng loạt vault trong lượt này.
- Kiểm tra số không trùng, sửa/lưu/mở lại, undo/redo, nội dung nhiều dòng, điều hướng và gõ cạnh số tham chiếu không mất chữ.
