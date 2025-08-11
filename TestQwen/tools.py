

from class_export import export_classes_by_version

#1
def greeting_and_ask_version():
    """
    Sử dụng hàm này khi khách hàng chào hỏi, bắt đầu cuộc trò chuyện.
    """
    prompt = "Chào hỏi khách hàng và hỏi khách hàng phiên bản khách hàng muốn lựa chọn bằng câu nói: Chào bạn! TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365. Bạn quan tâm đến phiên bản nào nhỉ?"
    expected_true_answer = {
        "Trong câu trả lời của khách hàng nên có từ khóa 2019 hoặc 365.",
        "Trong trường hợp khách hàng trả lời 20019, 201, 209 hoặc các lỗi chính tả khác liên quan đến 2019, hãy hỏi lại khách hàng với câu hỏi ví dụ: Bạn có ý định đăng ký phiên bản MOS 2019 phải không?",
        "Trong trường hợp khách hàng trả lời 365, 36, 63 hoặc các lỗi chính tả khác liên quan đến 365, hãy hỏi lại khách hàng với câu hỏi ví dụ: Bạn có ý định đăng ký phiên bản MOS 365 phải không?",
    }
    expected_false_answer = {
        "Nếu trong câu trả lời của khách hàng không có từ khóa 2019 hoặc 365, hãy hỏi lại khách hàng với câu hỏi ví dụ: TinZ hiện đang triển khai dạy MOS Miễn Phí cho 2 phiên bản MOS 2019 và MOS 365, bạn quan tâm đến phiên bản nào nhỉ?",

    }
    save_value = "version_selected"
    return {
        "name": "greeting_and_ask_version",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value,
        "valid_values": [2019, 365]
    }

# file: tools.py hoặc tools_class_flow.py


def record_version_and_provide_schedule(version: str) -> dict:
    """
    Tool step 2: Sau khi khách chọn phiên bản MOS, trích xuất thông tin lớp học và gửi prompt gợi ý lớp.
    Tham số:
        - version (str): phiên bản MOS khách chọn (VD: 'MOS 2019', 'MOS 365')
    Trả về:
        - dict có key 'prompt', 'tool_result' (có thể save class_id cho bước tiếp theo)
    """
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

        prompt = (
            f"Lịch học cho phiên bản {version} như sau:\n"
            f"{schedule_text}\n\n"
            f"Bạn muốn chọn lớp nào? Hãy trả lời bằng mã lớp (ví dụ: {class_ids[0]})."
        )

        return {
            "prompt": prompt,
            "tool_result": {
                "status": "success",
                "version": version,
                "available_class_ids": class_ids,
            }
        }

    except Exception as e:
        return {
            "prompt": f"Xin lỗi, có lỗi xảy ra khi lấy thông tin lớp học cho phiên bản {version}. Vui lòng thử lại sau.",
            "tool_result": {
                "status": "error",
                "version": version,
                "error": str(e),
            }
        }

#2
def record_version_and_provide_schedule(version):
    """
    Sử dụng hàm này khi khách hàng đã chọn phiên bản MOS 2019 hoặc 365.
    """
    schedule,class_id = export_classes_by_version(version)
    prompt = f"""

                Hỏi khách hàng lớp học mà họ muốn đăng ký với phiên bản {version} và cung cấp lịch học cho khách hàng bằng câu hỏi: "Hiện tại TinZ có các lớp học sau cho phiên bản MOS {version} là:\n{schedule}\nBạn muốn đăng ký lớp nào trong số này?"
                Chú ý: phải in ra toàn bộ thông tin lịch học, bao gồm cả tên lớp đầu tiên, không được thay đổi thứ tự, không được cắt bớt thông tin nào.
                """
    expected_true_answer = {
        f"Lớp học khách hàng chọn phải là lớp học có trong danh sách lớp cung cấp cho khách hàng:\n{class_id}.",
    }
    expected_false_answer = {
        f"Nếu khách hàng chọn lớp học không có trong danh sách {class_id}, hãy hỏi lại khách hàng với câu hỏi ví dụ: Bạn kiểm tra lại giúp mình lớp học bạn muốn tham gia nhé?",
    }
    save_value = "class_choices"
    return {
        "name": "record_version_and_provide_schedule",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#3
def record_class_choice(class_choices):
    """
    Sử dụng hàm này khi khách hàng đã chọn lớp học.
    """
    prompt = f"""Sử dụng thông tin lớp học khách hàng chọn là: {class_choices} 
                và hỏi số môn muốn đăng ký trong đó các môn khách hàng cần trả lời là word hoặc excel hoặc powerpoint (PPT).
                """
    expected_true_answer = {
        "Trong câu trả lời của khách hàng nên có ít nhất một trong các lớp word, excel hoặc powerpoint (PPT), hoặc hai lớp hoọ cả ba lớp.",
    }
    expected_false_answer = {
        "Nếu trong câu trả lời của khách hàng không có một trong các lớp word, excel hoặc powerpoint (PPT), hãy hỏi lại khách hàng với câu hỏi ví dụ: Bạn muốn đăng ký những lớp học nào nhỉ?",
    }
    save_value = "subjects_registered"
    return {
        "name": "record_class_choice",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#4
def  give_promotion():
    """
    Sử dụng hàm này khi khách hàng đã chọn các môn học.
    """
    prompt = """Cung cấp thông tin về chương trình ưu đãi hiện tại của TinZ cho khách hàng:
            Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và MOS 2019 bằng Tiếng Việt và Tiếng Anh
        - Hình thức học là Online
        - Đối tượng là Học sinh, Sinh viên và người có nhu cầu học trên cả nước
        - Mục tiêu của dự án là để đáp ứng nhu cầu ôn thi chứng chỉ MOS và thực hiện sứ mệnh giúp 100.000 bạn trẻ Việt Nam có chứng chỉ MOS mà không mất chi phí
        * Đặc biệt: Khi đăng kí thi MOS tại TinZ học viên sẽ được giảm lệ phí thi 50k/môn hoặc 200k/3 môn thi 
        💚 TinZ tự hào là đơn vị dạy MOS uy tín và là đối tác chính thức của IIG VIỆT NAM 💚
                """
    expected_true_answer = {
        "Khách hàng có thể trả lời bất kỳ thông tin nào liên quan đến chương trình ưu đãi hiện tại của TinZ hoặc cảm ơn về chương trình ưu đãi.",
    }
    expected_false_answer = {
        "",
    }
    save_value = None
    return {
        "name": "give_promotion",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#5
def ask_for_customer_info():
    """
    Sử dụng hàm này khi khách hàng đã chọn các môn học và muốn đăng ký và đã cung cấp thông tin ưu đãi cho khách hàng.
    """
    prompt = """Hãy lịch sự yêu cầu các thông tin sau để hoàn tất đăng ký:
    - Họ và tên
    - Email
    - Số điện thoại
    - Tên trường
    - Ngày sinh
    - Số CCCD
    - Địa chỉ hiện tại

    Bạn có thể cung cấp thông tin theo cách tự nhiên nhất, ví dụ: "Để đăng ký khóa học, mình cần bạn cung cấp một số thông tin cá nhân bao gồm
    Họ và tên, Email, Số điện thoại, tên trường, ngày sinh, số CCCD, địa chỉ hiện tại nhé".
        """
    expected_true_answer = {
        "Đảm bảo khách hang cung cấp đủ các mục thông tin: Họ và tên, Email, Số điện thoại, Tên trường, Ngày sinh, Số CCCD, Địa chỉ hiện tại.",
    }
    expected_false_answer = {
        "Nếu khách hàng không cung cấp đầy đủ thông tin, hãy nhắc nhở họ cung cấp các thông tin còn thiếu một cách lịch sự và rõ ràng.",
    }
    save_value = "customer_info"
    return {
        "name": "ask_for_customer_info",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#6
def explain_deposit():
    """
    Sử dụng hàm này khi khách hàng đã cung cấp đầy đủ thông tin cá nhân và cần giải thích về khoản đặt cọc.
    """
    prompt = """Theo quy định của Trung tâm thì mình cọc mỗi một môn học là 100.000 VNĐ, 2 môn là 200.000 VNĐ, 3 môn là 300.000 VNĐ.
Số tiền cọc này sẽ được trừ trực tiếp vào lệ phí thi khi khách hàng đi thi. Hãy sử dụng thông tin này để giải thích rõ ràng cho khách hàng về khoản đặt cọc.
    """
    expected_true_answer = {
        "Khách hàng hiểu rõ về khoản đặt cọc và đồng ý với điều kiện này.",
    }
    expected_false_answer = {
        "Nếu khách hàng không hiểu hoặc không đồng ý, hãy giải thích lại một cách rõ ràng hơn.",
    }
    save_value = None
    return {
        "name": "explain_deposit",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#7
def provide_payment_details():
    """
    Sử dụng hàm này khi khách hàng đã đồng ý với khoản đặt cọc và cần thông tin chuyển khoản.
    """
    prompt = """Hãy cung cấp thông tin chuyển khoản cho khách hàng, bao gồm:
        Ngân hàng: VPBank  
        Số tài khoản: 1396888686  
        Tên tài khoản: Công ty TNHH Tin Học THẾ HỆ Z & GD  
        Nội dung chuyển khoản: `CỌC + HỌ TÊN + SĐT` (viết không dấu, ví dụ: COC NguyenVanA 0912345678)
        Hãy sử dụng thông tin này để hướng dẫn khách hàng cách chuyển khoản một cách rõ ràng và chi tiết.
"""
    expected_true_answer = {
        "Khách hàng nhận được thông tin chuyển khoản đầy đủ và rõ ràng.",
    }
    expected_false_answer = {
        "Nếu khách hàng không hiểu hoặc cần thêm thông tin, hãy cung cấp thêm chi tiết hoặc hướng dẫn cụ thể.",
    }
    save_value = "payment_details"
    return {
        "name": "provide_payment_details",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#8
def share_project():
    """
    Sử dụng hàm này khi khách hàng đã hoàn tất quá trình chuyển khoản.
    """
    prompt = """
     nhắn cho khách hàng, không được thay đổi thông tin: Em share giúp ad dự án để ad hoàn thiện đăng kí học cho em nha 
    Bài share và tag dưới bài viết này của Page: https://www.facebook.com/tinzcenter.tinhocmos/posts/pfbid02o2tas9TwtUrEEacT2qDT8L94Y7y8YBYUjkvMG4iPDudARnTQBeAqxyCUFG63nCjQl
    - Share bài viết ở chế độ công khai "Share bằng nick thật trên Facebook( nick có tối thiểu 150 bạn bè) hoặc Threads mosfree.tinz"
    - Tag 3-5 bạn bè dưới bài mở đơn của Page
    Xong cap ảnh màn hình gửi ad 2 ảnh minh chứng để ad xác nhận giúp em nhé. 
    -> Lưu ý: Share bài đúng quy định: Share công khai, gắn hatag #hocmosfreecungtinz (Nhớ giữ không xoá bài share để được gửi mail và duyệt vào nhóm lớp)

    """
    expected_true_answer = {
        "Khách hàng đã hoàn thành việc chia sẻ bài viết và gửi ảnh minh chứng.",
    }
    expected_false_answer = {
        "Nếu khách hàng có câu hỏi hoặc cần thêm thông tin, hãy sẵn sàng trả lời và cung cấp thêm chi tiết.",
        "Nếu khách hàng không thực hiện đúng các bước chia sẻ, hãy nhắc nhở họ làm lại.",

    }
    save_value = None
    return {
        "name": "share_project",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }
#9
def confirm_registration():
    """
    Sử dụng hàm này khi khách hàng đã hoàn tất việc chia sẻ bài viết và gửi ảnh minh chứng.
    """
    prompt = """
    Cảm ơn bạn! Đăng ký của bạn đã hoàn tất.
    TinZ sẽ liên hệ để gửi thông tin học tập chi tiết trong thời gian sớm nhất.
    Chúc bạn học tập hiệu quả và thi thật tốt nhé!
    """
    expected_true_answer = {
        "Khách hàng cảm thấy hài lòng và vui mừng với quá trình đăng ký.",
    }
    expected_false_answer = {
        "Nếu khách hàng có câu hỏi hoặc cần thêm thông tin, hãy sẵn sàng trả lời và cung cấp thêm chi tiết.",
    }
    save_value = None
    return {
        "name": "confirm_registration",
        "prompt": prompt,
        "expected_true_answer": list(expected_true_answer),
        "expected_false_answer": list(expected_false_answer),
        "save_value": save_value
    }