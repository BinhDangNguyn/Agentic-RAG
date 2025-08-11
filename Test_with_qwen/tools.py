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
        "save_value": "version_selected",
        # "valid_values": ["2019", "365"]
    }


def record_version_and_provide_schedule(version):
    """
    Bước 2: Sau khi khách đã chọn phiên bản, cung cấp lịch học và yêu cầu chọn lớp.
    """
    schedule, class_id = export_classes_by_version(version)
    prompt = (
        f"Hiện tại TinZ có các lớp học sau cho phiên bản {version}:\n{schedule}\n\n"
        "Bạn muốn đăng ký lớp nào trong số này?"
    )
    return {
        "name": "record_version_and_provide_schedule",
        "description": "Cung cấp danh sách lớp và lịch học theo phiên bản khách chọn.",
        "prompt": prompt,
        "save_value": "class_choices",
        # "valid_values": class_id
    }


def ask_subject_choice(class_choices):
    """
    Bước 3: Sau khi khách chọn lớp, hỏi môn học muốn đăng ký.
    """
    prompt = (
        f"Bạn đã chọn lớp {class_choices}. "
        "Bạn muốn đăng ký những môn nào: Word, Excel, PowerPoint?"
    )
    return {
        "name": "ask_subject_choice",
        "description": "Hỏi khách muốn đăng ký môn nào sau khi đã chọn lớp.",
        "prompt": prompt,
        "save_value": None
    }


def record_subject_choice(subjects_registered):
    """
    Bước 4: Ghi nhận môn học khách đăng ký.
    """
    return {
        "name": "record_subject_choice",
        "description": "Ghi nhận môn học đã chọn và chuyển sang bước ưu đãi.",
        "prompt": f"Đã ghi nhận bạn đăng ký môn: {subjects_registered}. Tiếp theo, TinZ xin giới thiệu chương trình miễn phí và ưu đãi.",
        "save_value": "subjects_registered",
        "valid_values": ["word", "excel", "powerpoint"]
    }


def give_promotion():
    """
    Bước 5: Giới thiệu chương trình miễn phí và ưu đãi.
    """
    return {
        "name": "give_promotion",
        "description": "Giới thiệu chương trình miễn phí và ưu đãi giảm phí thi.",
        "prompt": (
            "Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và MOS 2019.\n"
            "- Hình thức học: Online\n"
            "- Đối tượng: Học sinh, Sinh viên, người đi làm\n"
            "- Mục tiêu: Giúp 100.000 bạn trẻ có chứng chỉ MOS miễn phí\n"
            "* Đặc biệt: Khi đăng ký thi MOS tại TinZ, được giảm lệ phí 50k/môn hoặc 200k/3 môn.\n"
            "TinZ là đối tác chính thức của IIG VIỆT NAM."
        ),
        "save_value": None
    }



def ask_for_customer_info():
    """
    Bước 6: Thu thập thông tin cá nhân.
    """
    prompt = (
        "Để hoàn tất đăng ký, bạn vui lòng cung cấp các thông tin sau:\n"
        "- Họ và tên\n- Email\n- Số điện thoại\n- Tên trường\n- Ngày sinh\n- Số CCCD\n- Địa chỉ hiện tại"
    )
    return {
        "name": "ask_for_customer_info",
        "description": "Thu thập thông tin cá nhân để hoàn tất đăng ký.",
        "prompt": prompt,
        "save_value": "customer_info"
    }


def explain_deposit():
    """
    Bước 7: Giải thích quy định đặt cọc.
    """
    return {
        "name": "explain_deposit",
        "description": "Giải thích quy định đặt cọc và quyền lợi.",
        "prompt": (
            "Theo quy định, cọc mỗi môn 100.000đ. Ví dụ học 3 môn = 300.000đ. "
            "Khoản cọc sẽ được trừ vào lệ phí thi. Đăng ký thi tại TinZ còn được giảm thêm 200k/3 môn."
        ),
        "save_value": None
    }


def provide_payment_details():
    """
    Bước 8: Cung cấp thông tin chuyển khoản.
    """
    return {
        "name": "provide_payment_details",
        "description": "Cung cấp thông tin chuyển khoản đặt cọc.",
        "prompt": (
            "Thông tin chuyển khoản:\n"
            "- Ngân hàng: VPBank\n"
            "- Số tài khoản: 1396888686\n"
            "- Chủ tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD\n"
            "- Nội dung CK: COC + HọTên + SĐT (không dấu)\n"
            "Sau khi CK, vui lòng gửi bill xác nhận cho TinZ."
        ),
        "save_value": "payment_details"
    }


def share_project():
    """
    Bước 9: Yêu cầu khách chia sẻ bài viết.
    """
    return {
        "name": "share_project",
        "description": "Yêu cầu khách chia sẻ bài viết để hoàn tất đăng ký.",
        "prompt": (
            "Em vui lòng share bài viết: https://www.facebook.com/tinzcenter.tinhocmos/posts/xxx\n"
            "- Share công khai bằng tài khoản thật (>=150 bạn bè)\n"
            "- Tag 3-5 bạn bè dưới bài post\n"
            "- Gắn hashtag #hocmosfreecungtinz\n"
            "Sau khi share, gửi 2 ảnh minh chứng để TinZ xác nhận."
        ),
        "save_value": None
    }


def confirm_registration():
    """
    Bước 10: Xác nhận hoàn tất đăng ký.
    """
    return {
        "name": "confirm_registration",
        "description": "Xác nhận hoàn tất đăng ký học.",
        "prompt": (
            "Cảm ơn bạn! Đăng ký đã hoàn tất. TinZ sẽ liên hệ và gửi thông tin học trong 2-3 ngày tới. "
            "Bạn nhớ kiểm tra email (kể cả Spam/Quảng cáo)."
        ),
        "save_value": None
    }


def finish_session(**kwargs):
    """
    Kết thúc phiên CSKH.
    """
    return {
        "status": "done",
        "message": "Phiên CSKH đã hoàn thành",
        "final_data": kwargs
    }
