def greeting_and_ask_version():
    return {
        "name": "greeting_and_ask_version",
        "type": "input_step",
        "prompt": (
            "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. "
            "Bạn quan tâm đến phiên bản nào nhỉ?"
        ),
        "llm_logic_prompts": [
            {
                "type": "true",
                "description": "Khách trả lời có từ 2019 hoặc 365.",
                "example": "Mình muốn học 2019."
            },
            {
                "type": "typo_correction",
                "description": "Khách trả lời 209, 20019, 201 hoặc lỗi chính tả của 2019.",
                "response": "Bạn có ý định đăng ký phiên bản MOS 2019 phải không?"
            },
            {
                "type": "typo_correction",
                "description": "Khách trả lời 36, 63 hoặc lỗi chính tả của 365.",
                "response": "Bạn có ý định đăng ký phiên bản MOS 365 phải không?"
            },
            {
                "type": "fallback",
                "description": "Không có từ khóa 2019/365 hoặc không hiểu.",
                "response": "TinZ hiện đang dạy miễn phí 2 phiên bản 2019 và 365. Bạn quan tâm đến phiên bản nào nhỉ?"
            }
        ],
        "save_value": "version_selected",
        "valid_values": ["2019", "365"]
    }

def record_version_and_provide_schedule(version: str) -> dict:
    from class_export import export_classes_by_version
    try:
        schedule_text, class_ids = export_classes_by_version(version)
        if not class_ids:
            return {
                "prompt": f"Hiện tại chưa có lớp nào cho phiên bản {version}. Bạn muốn chọn phiên bản khác không?",
                "tool_result": {
                    "status": "empty",
                    "version": version,
                }
            }

        return {
            "prompt": (
                f"Lịch học cho phiên bản {version} như sau:\n"
                f"{schedule_text}\n\n"
                f"Bạn muốn chọn lớp nào? Trả lời bằng mã lớp (VD: {class_ids[0]})."
            ),
            "tool_result": {
                "status": "success",
                "version": version,
                "available_class_ids": class_ids,
            },
            "llm_logic_prompts": [
                {
                    "type": "true",
                    "description": f"Khách chọn mã lớp có trong danh sách {class_ids}",
                },
                {
                    "type": "fallback",
                    "description": "Mã lớp không hợp lệ.",
                    "response": "Bạn kiểm tra lại giúp mình mã lớp bạn muốn tham gia nhé?"
                }
            ],
            "save_value": "class_choices",
            "valid_values": class_ids
        }

    except Exception as e:
        return {
            "prompt": f"Xin lỗi, có lỗi xảy ra khi lấy lớp học cho {version}.",
            "tool_result": {
                "status": "error",
                "error": str(e),
                "version": version,
            }
        }
    
def record_class_choice(class_choices):
    return {
        "name": "record_class_choice",
        "type": "input_step",
        "prompt": (
            f"Bạn đã chọn lớp {class_choices}. "
            "Bạn muốn đăng ký những môn học nào trong lớp này? "
            "Các môn có thể chọn là: Word, Excel, PowerPoint (PPT)."
        ),
        "llm_logic_prompts": [
            {
                "type": "true",
                "description": "Câu trả lời chứa ít nhất 1 trong 3 môn: Word, Excel, PowerPoint.",
                "example": "Mình học Word và Excel."
            },
            {
                "type": "fallback",
                "description": "Không nhắc đến môn nào hợp lệ.",
                "response": "Bạn muốn đăng ký những lớp học nào nhỉ? Có thể chọn Word, Excel hoặc PowerPoint."
            }
        ],
        "save_value": "subjects_registered",
        "valid_values": ["word", "excel", "powerpoint", "ppt"]
    }



# from class_export import export_classes_by_version
# import json

# # =================================================================
# # NGUYÊN TẮC THIẾT KẾ TOOL MỚI
# # - Mỗi hàm là một tool.
# # - Tên hàm phải rõ ràng, thể hiện đúng chức năng.
# # - Docstring (""") của hàm là MÔ TẢ DUY NHẤT để LLM hiểu tool này làm gì.
# # - Tham số của hàm là DỮ LIỆU ĐẦU VÀO mà tool cần.
# # - Giá trị trả về (return) của hàm là KẾT QUẢ TRỰC TIẾP mà tool cung cấp cho LLM.
# #   (Thường là một chuỗi để bot nói, hoặc JSON nếu cần cấu trúc)
# # =================================================================


# def greeting_and_ask_version():
#     """Bước 1: Bắt đầu cuộc trò chuyện bằng cách chào hỏi và hỏi khách hàng về phiên bản MOS họ quan tâm (2019 hoặc 365)."""
#     return "Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. Bạn quan tâm đến phiên bản nào nhỉ?"


# def record_version_and_provide_schedule(version: str):
#     """Bước 2: Ghi nhận phiên bản MOS khách hàng đã chọn, sau đó truy vấn và cung cấp lịch học tương ứng."""
#     try:
#         # export_classes_by_version trả về 2 giá trị: (schedule_text, class_ids_str)
#         schedule, class_ids = export_classes_by_version(version)

#         if not class_ids:
#             return f"Rất tiếc, hiện tại TinZ chưa có lớp học nào cho phiên bản MOS {version}. Bạn có muốn được thông báo khi có lớp mới không?"

#         prompt = (
#             f"Tuyệt vời! Dưới đây là lịch học cho phiên bản MOS {version}:\n{schedule}\n"
#             f"Bạn muốn đăng ký lớp nào trong các mã lớp sau: {class_ids}?"
#         )
#         return prompt
#     except Exception as e:
#         # Ghi lại lỗi và trả về thông báo thân thiện
#         # logger.error(f"Lỗi trong record_version_and_provide_schedule: {e}")
#         return "Xin lỗi, đã có lỗi xảy ra khi tải lịch học. Vui lòng thử lại sau."


# def record_class_choice(class_choice: str):
#     """Bước 3: Ghi nhận lớp học khách đã chọn và hỏi họ muốn đăng ký những môn nào."""
#     return (
#         f"Xác nhận bạn đã chọn lớp {class_choice}. "
#         "Bạn muốn đăng ký những môn nào (Word, Excel, PowerPoint)? "
#         "Nếu muốn học cả 3 môn, bạn chỉ cần nói 'tất cả'."
#     )


# def give_promotion():
#     """Bước 4: Giới thiệu về chương trình học MOS miễn phí và các ưu đãi đi kèm khi thi tại trung tâm."""
#     return (
#         "Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho cả 2 phiên bản MOS 365 và 2019.\n"
#         "- Hình thức học: Online\n"
#         "- Đối tượng: Học sinh, Sinh viên, người đi làm\n"
#         "- Mục tiêu: Giúp 100.000 bạn trẻ có chứng chỉ MOS miễn phí\n"
#         "* Đặc biệt: Khi đăng ký thi MOS tại TinZ, bạn sẽ được giảm lệ phí 50k/môn hoặc 200k/3 môn.\n"
#         "TinZ là đối tác chính thức của IIG VIỆT NAM. Bạn có muốn tiếp tục đăng ký không?"
#     )


# def ask_for_customer_info():
#     """Bước 5: Yêu cầu khách hàng cung cấp thông tin cá nhân cần thiết để hoàn tất đăng ký."""
#     return (
#         "Để hoàn tất đăng ký, bạn vui lòng cung cấp các thông tin sau theo từng dòng riêng biệt nhé:\n"
#         "- Họ và tên\n"
#         "- Email\n"
#         "- Số điện thoại\n"
#         "- Tên trường\n"
#         "- Ngày sinh\n"
#         "- Số CCCD\n"
#         "- Địa chỉ hiện tại"
#     )


# def explain_deposit():
#     """Bước 6: Giải thích về quy định đặt cọc để đảm bảo cam kết tham gia khóa học."""
#     return (
#         "Cảm ơn bạn. Theo quy định của trung tâm, bạn vui lòng đặt cọc 100.000đ cho mỗi môn học để đảm bảo việc tham gia. "
#         "Ví dụ, nếu học 3 môn, bạn sẽ cọc 300.000đ. "
#         "Khoản cọc này sẽ được trừ trực tiếp vào lệ phí thi, và bạn vẫn được hưởng ưu đãi giảm 200k/3 môn khi thi tại TinZ. "
#         "Bạn có đồng ý với quy định này không?"
#     )


# def provide_payment_details():
#     """Bước 7: Cung cấp thông tin chuyển khoản ngân hàng để khách hàng đặt cọc."""
#     return (
#         "Bạn vui lòng chuyển khoản đặt cọc vào thông tin sau:\n"
#         "- Ngân hàng: VPBank\n"
#         "- Số tài khoản: 1396888686\n"
#         "- Chủ tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD\n"
#         "- Nội dung chuyển khoản: COC + HoTen + SoDienThoai (viết không dấu)\n"
#         "Sau khi chuyển khoản thành công, bạn vui lòng gửi lại bill xác nhận cho mình nhé."
#     )


# def share_project():
#     """Bước 8: Yêu cầu khách hàng chia sẻ bài viết của trung tâm trên mạng xã hội để nhận được ưu đãi."""
#     return (
#         "Để hoàn tất thủ tục và nhận ưu đãi, bạn vui lòng thực hiện bước cuối cùng là chia sẻ bài viết này ở chế độ công khai và tag 3-5 người bạn:\n"
#         "https://www.facebook.com/tinzcenter.tinhocmos/posts/pfbid02o2tas9TwtUrEEacT2qDT8L94Y7y8YBYUjkvMG4iPDudARnTQBeAqxyCUFG63nCjQl\n"
#         "Sau khi chia sẻ, bạn chụp ảnh màn hình và gửi lại cho mình nhé!"
#     )


# def confirm_registration():
#     """Bước 9: Xác nhận lại lần cuối rằng việc đăng ký đã hoàn tất và thông báo các bước tiếp theo."""
#     return (
#         "Cảm ơn bạn đã xác nhận! Mọi thủ tục đã hoàn tất. "
#         "TinZ sẽ liên hệ và gửi thông tin chi tiết về lớp học qua email cho bạn trước buổi học 2-3 ngày. "
#         "Bạn nhớ kiểm tra email, kể cả trong mục Spam hoặc Quảng cáo nhé!"
#     )


# def finish_session(**kwargs):
#     """Công cụ đặc biệt: Kết thúc phiên tư vấn sau khi đã thu thập đủ thông tin. Trả về toàn bộ dữ liệu khách hàng đã lưu."""
#     # kwargs sẽ chứa tất cả các giá trị đã được lưu trong `save_values` của ChatBot
#     final_data = {
#         "status": "completed",
#         "message": "Phiên CSKH đã được hoàn thành và dữ liệu đã được tổng hợp.",
#         "customer_data": kwargs
#     }
#     # Trả về một chuỗi JSON để LLM có thể xử lý và hiển thị.
#     return json.dumps(final_data, ensure_ascii=False, indent=2)