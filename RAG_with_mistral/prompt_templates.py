# prompt_templates.py
# This file will now contain only static response templates, not LLM prompts.
# LLM prompts for intent recognition are now in controller.py

# --- Static Response Templates ---

# Initial greeting and version selection
GREET_AND_ASK_VERSION_RESPONSE = "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. Bạn quan tâm đến phiên bản nào em nhỉ?"

# Response after MOS version selection, before class selection
RECORD_VERSION_AND_PROVIDE_SCHEDULE_INTRO = "Dưới đây là lịch học cho phiên bản MOS {version_selected}:\n"
RECORD_VERSION_AND_PROVIDE_SCHEDULE_SINGLE_CLASS_SUFFIX = "\n\nHiện tại đối với phiên bản MOS {version_selected} bên trung tâm chỉ còn 1 lớp này thôi ạ."
RECORD_VERSION_AND_PROVIDE_SCHEDULE_MULTIPLE_CLASSES_SUFFIX = "\n\nHiện trung tâm có các lịch học này, mình muốn tham gia lớp nào em nè?"
RECORD_VERSION_AND_PROVIDE_SCHEDULE_NO_CLASS_FOUND = "Rất tiếc, hiện tại TinZ chưa có lớp cho phiên bản MOS {version_selected}."

# Response after class selection, asking for subjects
RECORD_CLASS_CHOICE_RESPONSE = "Bạn vừa chọn lớp {class_choice}. Bạn muốn đăng ký mấy môn (Word, Excel, PowerPoint)?"

# Response after subject selection, explaining promo
ASK_WHICH_SUBJECTS_RESPONSE = """
Bạn đã chọn học các môn: {subjects_registered}.\n\nĐào tạo MOS MIỄN PHÍ (MOS 2019 & MOS 365, Tiếng Việt & Anh)\nHình thức học: Online\nĐối tượng: Học sinh, sinh viên và người đi làm toàn quốc\nMục tiêu: Giúp 100.000 người Việt có chứng chỉ MOS\n\nƯu đãi khi đăng ký thi tại TinZ:\n- Giảm 50k cho mỗi môn thi\n- Giảm 200k nếu đăng ký đủ 3 môn\n\nTinZ là đối tác chính thức của IIG Việt Nam
"""

# Response requesting customer info
REQUEST_CUSTOMER_INFO_RESPONSE = """
Để hoàn tất đăng ký, mình cho admin xin các thông tin sau nhé: Họ và tên + Email + Sđt + tên trường + ngày/tháng/năm sinh + Số CCCD + Địa chỉ đang ở (Xã+Thành phố mới sáp nhập). Bạn có thể cung cấp thông tin theo cách tự nhiên nhất, mình sẽ tự động trích xuất nhé!
"""

CUSTOMER_INFO_CONFIRMATION_RESPONSE = "Cảm ơn bạn đã cung cấp thông tin! Chúng tôi đã ghi nhận. Bây giờ, bạn có muốn tìm hiểu về quy định đặt cọc không?"

# Response explaining deposit
EXPLAIN_DEPOSIT_RESPONSE = "Theo quy định của Trung tâm thì mình cọc mỗi môn 100k. Ví dụ, em học 3 môn sẽ cọc 300k. Tiền cọc sẽ được trừ thẳng vào lệ phí thi khi em đăng ký thi 3 môn em nhé. Ngoài ra em sẽ được nhận thêm ưu đãi giảm lệ phí thi 200k/3 môn khi đăng ký thi qua trung tâm em nhé."

# Response providing payment details
PROVIDE_PAYMENT_DETAILS_RESPONSE = """
Ad gửi em thông tin chuyển khoản cọc nhé:\n- STK: 1396888686\n- Ngân hàng: VPBank\n- Tên tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD\n- Nội dung: CỌC + HỌ TÊN + SĐT\nSau khi chuyển khoản thành công, bạn vui lòng nhấn xác nhận ở đây. Sau đó gửi bill chuyển khoản kèm nội dung "Họ và tên + Số điện thoại" về Page TinZ - Tin học MOS để trung tâm xác nhận tham gia học cho bạn nhé!
"""

# Response requesting sharing proof
REQUEST_SHARING_PROOF_RESPONSE = """
Em share giúp ad dự án để ad hoàn thiện đăng kí học cho em nha.\nBài share và tag dưới bài viết này của Page: https://www.facebook.com/tinzcenter.tinhocmos/posts/pfbid02o2tas9TwtUrEEacT2qDT8L4Y7y8YBYUjkvMG4iPDudARnTQBeAqxyCUFG63nCjQl\n- Share bài viết ở chế độ công khai "Share bằng nick thật trên Facebook( nick có tối thiểu 150 bạn bè) hoặc Threads mosfree.tinz"\n- Tag 3-5 bạn bè dưới bài mở đơn của Page\nXong cap ảnh màn hình gửi ad 2 ảnh minh chứng để ad xác nhận giúp em nhé.\n-> Lưu ý: Share bài đúng quy định: Share công khai, gắn hatag #hocmosfreecungtinz (Nhớ giữ không xoá bài share để được gửi mail và duyệt vào nhóm lớp)\nCảm ơn em đã tin tưởng và đồng hành cùng TinZ
"""

# Response confirming registration
CONFIRM_REGISTRATION_RESPONSE = "Cảm ơn em. Trung tâm đã nhận được chuyển khoản của em rồi. Trước buổi học từ 2- 3 ngày em sẽ nhận được mail kèm link vào nhóm lớp. Mình lưu ý check kỹ các mục spam, quảng cáo nếu không thấy mail mình nhắn tin lại qua page để trung tâm hỗ trợ mình ngay nhé."

# Fallback response for off-topic/unknown intent
OFF_TOPIC_FALLBACK_RESPONSE = "Xin lỗi, tôi chỉ có thể hỗ trợ về các khóa học MOS. Bạn có muốn tiếp tục với quy trình đăng ký không?"

# Fallback response if no specific intent is handled
GENERIC_FALLBACK_RESPONSE = "Xin lỗi, tôi chưa hiểu yêu cầu của bạn. Bạn có thể nói rõ hơn không?"