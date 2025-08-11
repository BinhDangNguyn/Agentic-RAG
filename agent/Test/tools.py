import os
import glob

def get_all_files_in_current_dir():
    return glob.glob("./*")

def read_file_content(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def get_schedule():
    files = get_all_files_in_current_dir()
    schedule_file = [f for f in files if "Quy_trinh_CSKH_FULL.txt" in f]
    if schedule_file:
        return read_file_content(schedule_file[0])
    return ""

def greeting_and_ask_version():
    return {
        "name": "greeting_and_ask_version",
        "prompt": "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. Bạn quan tâm đến phiên bản nào nhỉ?",
        "expected_true_answer": ["2019", "365"],
        "expected_false_answer": "TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365, bạn quan tâm đến phiên bản nào nhỉ?",
        "save_value": "version_selected"
    }

def record_version_and_provide_schedule(context):
    schedule_text = context.get("schedule_text", "")
    prompt = f"""Đây là lịch học cho phiên bản MOS {context.get('version_selected', '')}:
{schedule_text}

Bạn muốn tham gia lớp nào trong số các lớp học này?"""
    return {
        "name": "record_version_and_provide_schedule",
        "prompt": prompt,
        "expected_true_answer": ["LỚP 80A", "LỚP 80B", "LỚP 80C", "LỚP 80D"],
        "expected_false_answer": "Bạn vui lòng chọn lớp học có trong danh sách nhé.",
        "save_value": "class_choices"
    }

def record_class_choice(context):
    class_choices = context.get("class_choices", "")
    prompt = f"""Bạn đã chọn lớp {class_choices}.
Bạn muốn đăng ký học những môn nào? (WORD, EXCEL, PPT)"""
    return {
        "name": "record_class_choice",
        "prompt": prompt,
        "expected_true_answer": ["word", "excel", "ppt"],
        "expected_false_answer": "Bạn vui lòng chọn môn học có trong lịch học nhé.",
        "save_value": "subjects_registered"
    }

def give_promotion(context):
    subjects_registered = context.get("subjects_registered", "")
    prompt = f"""Bạn đã đăng ký các môn: {subjects_registered}.
Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và MOS 2019 bằng Tiếng Việt và Tiếng Anh.
- Hình thức học là Online
- Đối tượng là Học sinh, Sinh viên và người có nhu cầu học trên cả nước
- Mục tiêu của dự án là để đáp ứng nhu cầu ôn thi chứng chỉ MOS và thực hiện sứ mệnh giúp 100.000 bạn trẻ Việt Nam có chứng chỉ MOS mà không mất chi phí
* Đặc biệt: Khi đăng kí thi MOS tại TinZ học viên sẽ được giảm lệ phí thi 50k/môn và 200k/3 môn thi
💚 TinZ tự hào là đơn vị dạy MOS uy tín và là đối tác chính thức của IIG VIỆT NAM 💚

Nếu bạn đồng ý với các điều khoản trên, chúng ta sẽ chuyển sang bước tiếp theo."""
    return {
        "name": "give_promotion",
        "prompt": prompt,
        "expected_true_answer": ["đồng ý", "ok", "yes", "da", "vang"],
        "expected_false_answer": "Bạn có thắc mắc gì về chương trình ưu đãi không ạ?",
        "save_value": None
    }

def ask_for_customer_info(context):
    prompt = "Để hoàn tất đăng ký, mình cần bạn cung cấp một số thông tin cá nhân bao gồm: Họ và tên, Email, Số điện thoại, tên trường, ngày sinh, số CCCD, địa chỉ hiện tại nhé."
    return {
        "name": "ask_for_customer_info",
        "prompt": prompt,
        "expected_true_answer": [],
        "expected_false_answer": "Bạn vui lòng cung cấp đầy đủ thông tin nhé.",
        "save_value": "customer_info"
    }

def explain_deposit(context):
    customer_info = context.get("customer_info", {})
    prompt = "Cảm ơn bạn đã cung cấp thông tin. Để xác nhận đăng ký, bạn vui lòng đặt cọc 100.000đ/môn. Số tiền này sẽ được trừ vào lệ phí thi khi bạn đăng ký thi tại TinZ. Bạn có đồng ý với điều khoản này không?"
    return {
        "name": "explain_deposit",
        "prompt": prompt,
        "expected_true_answer": ["đồng ý", "ok", "yes", "da", "vang"],
        "expected_false_answer": "Nếu có thắc mắc gì về khoản đặt cọc, bạn cứ hỏi nhé.",
        "save_value": None
    }

def provide_payment_details(context):
    prompt = "Bạn vui lòng chuyển khoản theo thông tin sau:\nNgân hàng: VPBank\nSố tài khoản: 1396888686\nTên tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD\nNội dung chuyển khoản: CỌC <Họ tên> <SĐT>\nSau khi chuyển khoản, bạn vui lòng gửi lại bill để mình xác nhận nhé."
    return {
        "name": "provide_payment_details",
        "prompt": prompt,
        "expected_true_answer": [],
        "expected_false_answer": "",
        "save_value": "payment_bill"
    }

def confirm_registration(context):
    prompt = "Cảm ơn bạn! TinZ đã nhận được khoản cọc và xác nhận đăng ký thành công. TinZ sẽ liên hệ để gửi thông tin học tập chi tiết trong thời gian sớm nhất. Chúc bạn học tập hiệu quả và thi thật tốt nhé!"
    return {
        "name": "confirm_registration",
        "prompt": prompt,
        "expected_true_answer": [],
        "expected_false_answer": "",
        "save_value": None
    }

def fallback_response(context):
    return {
        "name": "fallback_response",
        "prompt": "Xin lỗi, mình chưa hiểu rõ yêu cầu của bạn. Bạn có thể nói rõ hơn được không?",
        "expected_true_answer": [],
        "expected_false_answer": "",
        "save_value": None
    }