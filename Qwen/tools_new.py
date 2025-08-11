import json
from database_utils import (
    save_registration, 
    export_classes_by_version,
    get_session_state,
    update_session_state
)

# --- Tool Quản lý State ---
def update_conversation_state(session_id: int, current_step: str, new_data_json: str):
    """
    Sử dụng công cụ này NGAY LẬP TỨC sau khi bạn thu thập được thông tin mới từ người dùng.
    Việc này giúp hệ thống ghi nhớ tiến trình của cuộc trò chuyện.
    Args:
        session_id (int): ID của phiên chat hiện tại.
        current_step (str): Tên của bước bạn vừa hoàn thành (ví dụ: 'chose_version', 'chose_class').
        new_data_json (str): Một chuỗi JSON chứa dữ liệu MỚI vừa thu thập được (ví dụ: '{"mos_version": "2019"}').
    """
    try:
        current_state = get_session_state(session_id)
        current_state['current_step'] = current_step
        
        new_data = json.loads(new_data_json)
        current_state['collected_data'].update(new_data)
        
        update_session_state(session_id, current_state)
        
        return json.dumps({"status": "success", "message": f"State updated. Current step is now {current_step}."}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Lỗi khi cập nhật state: {e}"}, ensure_ascii=False)


# --- Tools cho Quy trình Đăng ký ---

def get_available_mos_versions():
    """Lấy các phiên bản MOS có sẵn."""
    return json.dumps(["2019", "365"], ensure_ascii=False)

def get_schedule_for_version(version: str):
    """Lấy lịch học chi tiết cho một phiên bản MOS cụ thể."""
    if version not in ["2019", "365"]:
        return json.dumps({"error": f"Phiên bản '{version}' không hợp lệ."}, ensure_ascii=False)
    schedule_text, all_class_ids_str = export_classes_by_version(version)
    if not schedule_text:
        return json.dumps({"error": f"Không tìm thấy lịch học cho phiên bản {version}."}, ensure_ascii=False)
    return json.dumps({"schedule_text": schedule_text, "available_classes_summary": all_class_ids_str}, ensure_ascii=False)

def get_available_subjects():
    """Lấy danh sách các môn học có sẵn."""
    return json.dumps(["Word", "Excel", "PowerPoint"], ensure_ascii=False)

def submit_chosen_subjects(subjects: list):
    """
    Sử dụng công cụ này sau khi người dùng đã chọn các môn học muốn đăng ký.
    Args:
        subjects (list): Danh sách các môn học mà người dùng đã chọn (ví dụ: ["Word", "Excel"]).
    """
    # This tool's primary job is to trigger update_conversation_state
    # The LLM will call update_conversation_state with the correct current_step and new_data_json
    # This tool just acts as a clear signal for the LLM to report subjects.
    return json.dumps({"status": "info", "message": "Subjects received. Please call update_conversation_state to save them."}, ensure_ascii=False)

def get_program_information():
    """Lấy thông tin chung về chương trình MOS (khuyến mãi, cọc, thanh toán)."""
    info = {
        "promotion": "* TinZ dạy miễn phí MOS 2019 và 365\n* Hình thức: Online\n* Đối tượng: Học sinh, Sinh viên, Người đi làm\n* Mục tiêu: giúp 100.000 bạn trẻ Việt Nam đạt chứng chỉ MOS miễn phí\n* Ưu đãi: giảm lệ phí thi 50k/môn và 200k/3 môn khi thi tại TinZ\n* TinZ là đối tác chính thức của IIG Việt Nam",
        "deposit_rule": "Cần đặt cọc 100.000đ/môn",
        "payment_details": {"bank": "VPBank", "account_number": "1396888686", "account_name": "CÔNG TY TNHH TIN HỌC THẾ HỆ Z VÀ GIÁO DỤC", "required_memo": "CỌC + HỌ TÊN KHÁCH HÀNG + SĐT KHÁCH HÀNG"}
    }
    return json.dumps(info, ensure_ascii=False)

def ask_for_customer_info():
    """
    Sử dụng công cụ này để lấy câu hỏi yêu cầu thông tin cá nhân của người dùng.
    Gọi công cụ này sau khi người dùng đã chọn xong môn học và trước khi đề cập đến thanh toán.
    """
    question = ("Để hoàn tất đăng ký, bạn vui lòng cho mình xin một vài thông tin nhé:\n" 
                "- Họ và tên\n" 
                "- Email\n" 
                "- Số điện thoại\n" 
                "- Tên trường đang học/công tác\n" 
                "- Ngày sinh\n" 
                "- Số CCCD/CMND\n" 
                "- Địa chỉ hiện tại\n\n" 
                )
    return json.dumps({"question_text": question}, ensure_ascii=False)

def complete_registration(session_id: int, full_name: str, email: str, phone_number: str, school: str, dob: str, id_number: str, address: str, mos_version: str, class_id: str, subjects: list):
    """Lưu thông tin đăng ký của người dùng vào CSDL và kết thúc cuộc trò chuyện."""
    try:
        registration_data = locals()
        del registration_data['session_id']
        save_registration(session_id, **registration_data)
        return json.dumps({"status": "success", "message": "Đăng ký đã được lưu thành công."}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Lỗi khi lưu đăng ký: {e}"}, ensure_ascii=False)
