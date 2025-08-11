# tools.py
from class_export import export_classes_by_version

def greeting_and_ask_version():
    """
    Bước 1: Chào hỏi khách hàng và hỏi phiên bản MOS 2019 hay MOS 365.
    """
    return {
        "name": "greeting_and_ask_version",
        "description": "Chào khách và hỏi khách quan tâm phiên bản MOS nào (2019 hoặc 365).",
        "prompt": (
            "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. "
            "Bạn quan tâm đến phiên bản nào nhỉ?"
        ),
        "expected_true_answer": [
            "Câu trả lời chứa từ 2019 hoặc 365."
        ],
        "expected_false_answer": [
            "Nếu khách hàng gặp lỗi đánh máy, ví dụ: '2019' thành '201', '20019' hay '365' thành '36', '366', hãy hỏi lại: có phải bạn muốn nói đến phiên bản 2019 hay 365 không?",
            "Nếu câu trả lời không rõ ràng, hãy hỏi lại khách: TinZ dạy MOS miễn phí cho 2 phiên bản 2019 và 365. Bạn muốn học phiên bản nào?",
            "Nếu khách hỏi phiên bản nào dễ hơn, trả lời: 'Cả 2 giống nhau về nội dung thi, bạn có thể chọn theo nhu cầu học hoặc nơi thi.'"
        ],
        "save_value": "version_selected",
        "valid_values": ["2019", "365"]
    }


def record_version_and_provide_schedule(version):
    """
    Bước 2: Sau khi khách đã chọn phiên bản, cung cấp lịch học và yêu cầu chọn lớp.
    """
    schedule, class_id = export_classes_by_version(version)
    prompt = (
        f"Hiện tại TinZ có các lớp học sau cho phiên bản {version}:\n{schedule}\n\n"
        f"Bạn muốn đăng ký lớp nào trong số này?"
#         f"""Sau khi trả về danh sách lớp ({class_id}), bạn cần:
# - Chỉ chấp nhận câu trả lời chứa đúng mã lớp.
# - Nếu khách nhập môn học (Word, Excel, PPT) hoặc chữ khác với mã lớp, hãy nhắc lại: "Bạn vui lòng chọn mã lớp {class_id}" và KHÔNG gọi tool tiếp theo.

    )
    return {
        "name": "record_version_and_provide_schedule",
        "description": "Cung cấp danh sách lớp và lịch học theo phiên bản khách chọn.",
        "prompt": prompt,
        "expected_true_answer": [
            f"Lớp được chọn phải có trong danh sách: {class_id}."
        ],
        "expected_false_answer": [
            f"Nếu chọn lớp không tồn tại, hãy nhắc lại danh sách hợp lệ: {class_id} và hỏi khách hàng: hiện tại TinZ có các lớp học sau cho phiên bản {version}: {schedule}. Bạn muốn đăng ký lớp nào trong số này?"
        ],
        "save_value": "class_choices",
        "valid_values": class_id
    }


def record_class_choice(class_choices):
    """
    Bước 3: Hỏi môn học muốn đăng ký.
    """
    prompt = (
        f"Bạn đã chọn lớp {class_choices}. "
        "Bạn muốn đăng ký những môn nào Word, Excel, PowerPoint? "
    )
    return {
        "name": "record_class_choice",
        "description": "Hỏi khách muốn đăng ký môn nào: Word, Excel, PowerPoint.",
        "prompt": prompt,
        "expected_true_answer": [
            "Câu trả lời phải chứa ít nhất 1 trong các môn: Word, Excel, PowerPoint",
            "Nếu khách trả lời 'tất cả', lưu cả 3 môn."
        ],
        "expected_false_answer": [
            "Nếu khách nói 'tất cả' hãy lưu cả 3 môn.",
            "Nếu khách không trả lời rõ, hỏi lại: Bạn muốn đăng ký những môn nào (Word, Excel, PowerPoint)?"
        ],
        "save_value": "subjects_registered",
        "valid_values": ["word", "excel", "powerpoint"]
    }

# Các hàm còn lại giữ nguyên như bạn đã viết (give_promotion, ask_for_customer_info, explain_deposit, provide_payment_details, share_project, confirm_registration, finish_session)


# from class_export import export_classes_by_version

# def greeting_and_ask_version():
#     """
#     Bước 1: Chào hỏi khách hàng và hỏi phiên bản MOS 2019 hay MOS 365.
#     """
#     return {
#         "name": "greeting_and_ask_version",
#         "description": "Chào khách và hỏi khách quan tâm phiên bản MOS nào (2019 hoặc 365).",
#         "prompt": (
#             "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. "
#             "Bạn quan tâm đến phiên bản nào nhỉ?"
#         ),
#         "expected_true_answer": [
#             "Câu trả lời chứa từ 2019 hoặc 365."
#         ],
#         "expected_false_answer": [
#             "Nếu khách hàng gặp lỗi đánh máy, ví dụ: '2019' thành '201', '20019' hay '365' thành '36', '366', hãy hỏi lại: có phải bạn muốn nói đến phiên bản 2019 hay 365 không?",
#             "Nếu câu trả lời không rõ ràng, hãy hỏi lại khách: TinZ dạy MOS miễn phí cho 2 phiên bản 2019 và 365. Bạn muốn học phiên bản nào?",
#             "Nếu khách hỏi phiên bản nào dễ hơn, trả lời: 'Cả 2 giống nhau về nội dung thi, bạn có thể chọn theo nhu cầu học hoặc nơi thi.'"
#         ],
#         "save_value": "version_selected",
#         "valid_values": ["2019", "365"]
#     }


# def record_version_and_provide_schedule(version):
#     """
#     Bước 2: Sau khi khách đã chọn phiên bản, cung cấp lịch học và yêu cầu chọn lớp.
#     """
#     schedule, class_id = export_classes_by_version(version)
#     prompt = (
#         f"Hiện tại TinZ có các lớp học sau cho phiên bản {version}:\n{schedule}\n\n"
#         f"Bạn muốn đăng ký lớp nào trong số này?"
#     )
#     return {
#         "name": "record_version_and_provide_schedule",
#         "description": "Cung cấp danh sách lớp và lịch học theo phiên bản khách chọn.",
#         "prompt": prompt,
#         "expected_true_answer": [
#             f"Lớp được chọn phải có trong danh sách: {class_id}."
#         ],
#         "expected_false_answer": [
#             f"Nếu chọn lớp không tồn tại, hãy nhắc lại danh sách hợp lệ: {class_id} và hỏi khách hàng: hiện tại TinZ có các lớp học sau cho phiên bản {version}: {schedule}. Bạn muốn đăng ký lớp nào trong số này?"
#         ],
#         "save_value": "class_choices",
#         "valid_values": class_id
#     }


# def record_class_choice(class_choices):
#     """
#     Bước 3: Hỏi môn học muốn đăng ký.
#     """
#     prompt = (
#         f"Bạn đã chọn lớp {class_choices}. "
#         "Bạn muốn đăng ký những môn nào Word, Excel, PowerPoint? "
#     )
#     return {
#         "name": "record_class_choice",
#         "description": "Hỏi khách muốn đăng ký môn nào: Word, Excel, PowerPoint.",
#         "prompt": prompt,
#         "expected_true_answer": [
#             "Câu trả lời phải chứa ít nhất 1 trong các môn: Word, Excel, PowerPoint",
#             "Nếu khách trả lời 'tất cả', lưu cả 3 môn."
#         ],
#         "expected_false_answer": [
#             "Nếu khách nói 'tất cả' hãy lưu cả 3 môn.",
#             "Nếu khách không trả lời rõ, hỏi lại: Bạn muốn đăng ký những môn nào (Word, Excel, PowerPoint)?"
#         ],
#         "save_value": "subjects_registered",
#         "valid_values": ["word", "excel", "powerpoint"]
#     }


def give_promotion():
    """
    Bước 4: Giới thiệu chương trình miễn phí và ưu đãi.
    """
    return {
        "name": "give_promotion",
        "description": "Giới thiệu chương trình miễn phí và ưu đãi giảm phí thi.",
        "prompt": (
            "Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và MOS 2019 bằng Tiếng Việt và Tiếng Anh.\n"
            "- Hình thức học: Online\n"
            "- Đối tượng: Học sinh, Sinh viên, người đi làm\n"
            "- Mục tiêu: Giúp 100.000 bạn trẻ có chứng chỉ MOS miễn phí\n"
            "* Đặc biệt: Khi đăng ký thi MOS tại TinZ, được giảm lệ phí 50k/môn hoặc 200k/3 môn.\n"
            "TinZ là đối tác chính thức của IIG VIỆT NAM."
        ),
        "expected_true_answer": [],
        "expected_false_answer": [
            "Nếu khách hỏi 'có mất phí không', trả lời: 'Học miễn phí, chỉ cần đặt cọc để đảm bảo cam kết học.'",
            "Nếu khách hỏi 'giảm giá áp dụng khi nào', trả lời: 'Giảm giá áp dụng khi đăng ký thi qua TinZ.'"
        ],
        "save_value": None
    }


def ask_for_customer_info():
    """
    Bước 5: Thu thập thông tin cá nhân.
    """
    prompt = (
        """Để hoàn tất đăng ký, bạn vui lòng cung cấp các thông tin sau:
        - Họ và tên
        - Email
        - Số điện thoại
        - Tên trường
        - Ngày sinh
        - Số CCCD
        - Địa chỉ hiện tại"""
    )
    return {
        "name": "ask_for_customer_info",
        "description": "Thu thập các thông tin cá nhân để hoàn tất đăng ký.",
        "prompt": prompt,
        "expected_true_answer": [
            "Khách hàng cung cấp đủ 7 thông tin: Họ tên, Email, SĐT, Tên trường, Ngày sinh, CCCD, Địa chỉ."
        ],
        "expected_false_answer": [
            "Nếu thiếu thông tin, nhắc phần còn thiếu cụ thể.",
            "Nếu khách không muốn cung cấp, giải thích lý do cần thông tin."
        ],
        "save_value": "customer_info"
    }


def explain_deposit():
    """
    Bước 6: Giải thích quy định đặt cọc.
    """
    return {
        "name": "explain_deposit",
        "description": "Giải thích quy định đặt cọc và quyền lợi.",
        "prompt": (
            "Theo quy định, cọc mỗi môn 100.000đ. Ví dụ học 3 môn = 300.000đ. "
            "Khoản cọc sẽ được trừ vào lệ phí thi. Đăng ký thi tại TinZ còn được giảm thêm 200k/3 môn."
        ),
        "expected_true_answer": [],
        "expected_false_answer": [
            "Nếu khách hỏi 'có hoàn cọc không', trả lời: 'Khoản cọc không hoàn, nhưng được trừ vào phí thi.'",
            "Nếu khách hỏi 'chỉ học không thi được không', trả lời: 'Có thể học miễn phí nhưng ưu đãi áp dụng khi thi qua TinZ.'"
        ],
        "save_value": None
    }


def provide_payment_details():
    """
    Bước 7: Cung cấp thông tin chuyển khoản.
    """
    prompt = (
        "Thông tin chuyển khoản:\n"
        "- Ngân hàng: VPBank\n"
        "- Số tài khoản: 1396888686\n"
        "- Chủ tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD\n"
        "- Nội dung chuyển khoản: COC + HọTên + SĐT (không dấu)\n"
        "Sau khi chuyển khoản, vui lòng gửi bill xác nhận cho TinZ."
    )
    return {
        "name": "provide_payment_details",
        "description": "Cung cấp thông tin chuyển khoản đặt cọc.",
        "prompt": prompt,
        "expected_true_answer": [],
        "expected_false_answer": [
            "Nếu khách hỏi 'có cách nào khác ngoài chuyển khoản không', trả lời: 'Hiện tại trung tâm chỉ nhận chuyển khoản ngân hàng.'"
        ],
        "save_value": "payment_details"
    }


def share_project():
    """
    Bước 8: Yêu cầu khách chia sẻ bài viết.
    """
    prompt = (
        "Em vui lòng share bài viết sau: "
        "https://www.facebook.com/tinzcenter.tinhocmos/posts/pfbid02o2tas9TwtUrEEacT2qDT8L94Y7y8YBYUjkvMG4iPDudARnTQBeAqxyCUFG63nCjQl\n"
        "- Share công khai bằng tài khoản thật (>=150 bạn bè)\n"
        "- Tag 3-5 bạn bè dưới bài post\n"
        "- Gắn hashtag #hocmosfreecungtinz\n"
        "Sau khi share xong, gửi 2 ảnh minh chứng để TinZ xác nhận."
    )
    return {
        "name": "share_project",
        "description": "Yêu cầu khách chia sẻ bài viết để hoàn tất đăng ký.",
        "prompt": prompt,
        "expected_true_answer": [],
        "expected_false_answer": [
            "Nếu khách hỏi 'bắt buộc phải share à', trả lời: 'Việc share là điều kiện để trung tâm duy trì chương trình miễn phí cho nhiều bạn hơn.'"
        ],
        "save_value": None
    }


def confirm_registration():
    """
    Bước 9: Xác nhận hoàn tất đăng ký.
    """
    return {
        "name": "confirm_registration",
        "description": "Xác nhận hoàn tất đăng ký học.",
        "prompt": (
            "Cảm ơn bạn! Đăng ký đã hoàn tất. TinZ sẽ liên hệ và gửi thông tin học trong 2-3 ngày tới. "
            "Bạn nhớ kiểm tra email (kể cả Spam/Quảng cáo). Nếu chưa nhận được, inbox lại cho page để được hỗ trợ nhé!"
        ),
        "expected_true_answer": [],
        "expected_false_answer": [
            "Nếu khách hỏi 'bao lâu nhận được thông tin học', trả lời: 'TinZ sẽ gửi trước buổi học 2-3 ngày qua email.'"
        ],
        "save_value": None
    }

def finish_session(**kwargs):
    """
    Kết thúc phiên CSKH.
    Nhận tất cả thông tin save_value mà mô hình đã thu thập.
    """
    # kwargs chứa tất cả thông tin cuối cùng
    # Có thể lưu vào DB, file, hoặc chỉ trả về cho người vận hành
    return {
        "status": "done",
        "message": "Phiên CSKH đã hoàn thành",
        "final_data": kwargs
    }
