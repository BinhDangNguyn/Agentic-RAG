from class_export import export_classes_by_version

def ask_version():
    """
    Bước 1: Hỏi khách chọn phiên bản MOS.
    """
    return {
        "name": "ask_version",
        "description": "Hỏi khách chọn phiên bản MOS (2019 hoặc 365).",
        "prompt": "Bạn muốn học MOS phiên bản 2019 hay 365?",
        "save_value": "version",
        "valid_values": ["2019", "365"]
    }


def ask_class(version):
    """
    Bước 2: Hỏi khách chọn lớp học theo phiên bản.
    Lấy dữ liệu lịch học và mã lớp từ database qua export_classes_by_version(version).
    """
    try:
        schedule, class_id = export_classes_by_version(version)
    except Exception as e:
        schedule, class_id = "Không thể tải lịch học. Vui lòng thử lại sau.", []

    return {
        "name": "ask_class",
        "description": "Hỏi khách chọn lớp học theo phiên bản đã chọn.",
        "prompt": f"Hiện tại TinZ có các lớp cho phiên bản {version}:\n{schedule}\nBạn muốn đăng ký lớp nào?",
        "save_value": "class_choice",
        "valid_values": class_id
    }


def ask_subject(class_choice):
    """
    Bước 3: Hỏi khách chọn môn học.
    """
    return {
        "name": "ask_subject",
        "description": "Hỏi khách muốn đăng ký môn học nào.",
        "prompt": f"Bạn đã chọn lớp {class_choice}. Bạn muốn học môn Word, Excel, PowerPoint hay tất cả?",
        "save_value": "subjects",
        "valid_values": ["word", "excel", "powerpoint", "all"]
    }


def give_promotion():
    """
    Bước 4: Giới thiệu chương trình miễn phí và ưu đãi.
    """
    return {
        "name": "give_promotion",
        "description": "Giới thiệu chương trình MOS miễn phí và ưu đãi thi.",
        "prompt": (
            "Hiện tại TinZ triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và 2019.\n"
            "- Hình thức học: Online\n"
            "- Đối tượng: Học sinh, Sinh viên, Người đi làm\n"
            "- Mục tiêu: Giúp 100.000 bạn trẻ có chứng chỉ MOS miễn phí\n"
            "* Khi đăng ký thi MOS tại TinZ, được giảm 50k/môn hoặc 200k/3 môn.\n"
            "TinZ là đối tác chính thức của IIG VIỆT NAM."
        )
    }


def ask_customer_info():
    """
    Bước 5: Hỏi thông tin cá nhân để đăng ký lớp học.
    Model phải yêu cầu khách trả JSON chuẩn với các trường:
    ho_ten, email, so_dien_thoai, ten_truong, ngay_sinh, so_cccd, dia_chi
    """
    return {
        "name": "ask_customer_info",
        "description": "Thu thập thông tin cá nhân. Model phải yêu cầu khách trả JSON chuẩn.",
        "prompt": (
            "Vui lòng cung cấp thông tin theo dạng JSON với các trường:\n"
            "{\n"
            "  \"ho_ten\": \"\",\n"
            "  \"email\": \"\",\n"
            "  \"so_dien_thoai\": \"\",\n"
            "  \"ten_truong\": \"\",\n"
            "  \"ngay_sinh\": \"\",\n"
            "  \"so_cccd\": \"\",\n"
            "  \"dia_chi\": \"\"\n"
            "}"
        ),
        "save_value": "customer_info"
    }


def ask_exam_register():
    """
    Bước 6: Hỏi khách có muốn đăng ký thi MOS không.
    """
    return {
        "name": "ask_exam_register",
        "description": "Hỏi khách có muốn đăng ký thi MOS luôn không.",
        "prompt": "Bạn có muốn đăng ký thi chứng chỉ MOS ngay sau khóa học không? (Có/Không)",
        "save_value": "exam_register",
        "valid_values": ["có", "không"]
    }


def share_project():
    """
    Bước 7: Yêu cầu khách chia sẻ bài viết.
    """
    return {
        "name": "share_project",
        "description": "Yêu cầu khách chia sẻ bài viết để hoàn tất đăng ký.",
        "prompt": (
            "Bạn vui lòng chia sẻ bài viết sau: https://www.facebook.com/tinzcenter.tinhocmos/posts/xxx\n"
            "- Share công khai bằng tài khoản thật (>=150 bạn bè)\n"
            "- Tag 3-5 bạn bè dưới bài post\n"
            "- Gắn hashtag #hocmosfreecungtinz\n"
            "Sau khi chia sẻ, vui lòng gửi ảnh minh chứng cho TinZ."
        ),
        "save_value": "project_share"
    }


def confirm_registration():
    """
    Bước 8: Xác nhận hoàn tất đăng ký.
    """
    return {
        "name": "confirm_registration",
        "description": "Xác nhận khách đã đăng ký thành công.",
        "prompt": "Cảm ơn bạn! Đăng ký thành công. TinZ sẽ liên hệ qua email trước buổi học 2-3 ngày."
    }


def finish_session(**kwargs):
    """
    Bước 9: Lưu toàn bộ dữ liệu cuối cùng vào hệ thống.
    """
    return {
        "status": "done",
        "message": "Phiên CSKH đã hoàn thành",
        "final_data": kwargs
    }
