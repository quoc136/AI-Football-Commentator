# AIFC V381 Beta — Hướng dẫn sử dụng / User guide

## 1. Cài đặt
Giải nén toàn bộ thư mục AIFC vào nơi có quyền ghi. Không di chuyển riêng AIFC.exe. Mở ứng dụng. Không cần Python hoặc Ollama cho bản EXE.

## 2. Game và dữ liệu
Trong Game, chọn Import decoded database và chọn thư mục chứa sáu file RAW (Coach, Player, Team, PlayerAssignment, Tactics, TacticsFormation). Chọn Import player profiles và chọn player_profiles.json đã tạo từ cùng bản game. Đây là chức năng nhập dữ liệu, chưa tự trích xuất CPK. Không phân phối dữ liệu game khi chưa có quyền.
Chọn Choose runtime directory: mặc định là runtime cạnh EXE, nhưng phải trùng đường dẫn ghi của Lua Native Capture trong Sider. Kiểm tra cấu hình ROOT của module đang dùng; đóng game trước khi chỉnh đường dẫn. Không thay đổi hook. Check environment kiểm tra dữ liệu cục bộ, không chứng minh capture đang chạy. Với bản Beta, người dùng phải có Sider và module capture tương thích đã cài đặt.

## 3. AI Engine
Chọn provider được hỗ trợ, nhập API key của chính bạn, model Native Audio hợp lệ và voice. Chọn Vietnamese hoặc English. Để trống Custom Prompt để dùng mặc định. Test Connection rồi Save Settings. API key chỉ giữ trong phiên; yêu cầu AI có thể phát sinh phí.

## 4. Audio và trận đấu
Chọn Output Device, Volume, Mute. Mở game cùng Sider, tại Dashboard nhấn Start Commentary và xác nhận. Bắt đầu trận mới. Stop Commentary để dừng. Cache có thể chuẩn bị khi chờ trận; không xóa cache nếu không cần. Apply prompt/language cho lượt tiếp theo.

## 5. Kiểm tra và xử lý lỗi
Game: Check environment và Run offline demo chỉ chạy khi commentary dừng. Performance: CPU/RAM và độ trễ nếu đo được; FPS/GPU chưa có nguồn đo. Logs: xem lỗi, xuất log đã che khóa API. Nếu không có capture, kiểm tra runtime và Sider. Nếu tỷ số sai, lưu runtime và log ngay sau trận. Không gửi API key. Bản V381 tạm không đọc tỷ số trong lời bình bàn thắng tức thời để tránh tỷ số cũ; chưa xác minh sửa nguyên nhân gốc.
