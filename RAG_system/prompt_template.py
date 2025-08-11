# prompt_templates.py
from config import CLASS_TEXT

PROMPT_TEMPLATES: dict[str, callable] = {
    "greet_customer": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
💬 Hãy chào hỏi khách hàng một cách lịch sự và hỏi xem họ cần hỗ trợ gì.
Chỉ thực hiện CHÀO HỎI, KHÔNG nhảy sang bước khác.
""".strip(),

    "ask_for_mos_version": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
🔥 Hãy hỏi khách hàng quan tâm phiên bản MOS 2019 hay MOS 365?
Chỉ hỏi về phiên bản, không thêm thông tin khác.
""".strip(),

    "record_version_choice": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
✅ Cảm ơn! Hãy xác nhận bạn chọn MOS 2019 hay MOS 365.
""".strip(),

    "provide_class_schedule": lambda inp, class_text: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
📅 Đây là lịch học MOS hiện tại:
{CLASS_TEXT}
""".strip(),

    "explain_promo": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
🎁 TinZ miễn phí MOS, giảm lệ phí 50k/môn và 200k/3 môn.
""".strip(),

    "ask_which_class": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
📍 Bạn muốn tham gia lớp nào (80A/80B/80C/80D)?
""".strip(),

    "ask_which_subjects": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
📚 Bạn muốn đăng ký bao nhiêu môn?
""".strip(),

    "request_customer_info": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
📝 Vui lòng cung cấp: Họ tên, Email, SĐT, Trường, Ngày sinh, CCCD, Địa chỉ.
""".strip(),

    "explain_deposit": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
💰 Theo quy định, mỗi môn cọc 100k; ví dụ 3 môn cọc 300k, sẽ trừ vào lệ phí thi.
""".strip(),

    "provide_payment_details": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
🏦 STK: 1396888686 | VPBank | CÔNG TY TNHH TIN HỌC THẾ HỆ Z & GD
Nội dung: CỌC + HỌ TÊN + SĐT
""".strip(),

    "request_sharing_proof": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
🔗 Vui lòng share công khai, tag 3-5 bạn, gửi ảnh minh chứng cho ad.
""".strip(),

    "confirm_registration": lambda inp: f"""
Bạn là NV CSKH TinZ.
Khách hàng vừa nói: "{inp}"
✅ Đăng ký của bạn đã hoàn tất! Cảm ơn bạn đã đồng hành cùng TinZ.
""".strip(),
}
