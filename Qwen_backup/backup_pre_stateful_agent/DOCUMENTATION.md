# TÀI LIỆU KỸ THUẬT - HỆ THỐNG CHATBOT CSKH TINZ

## 1. Tổng Quan

Dự án này xây dựng một chatbot Chăm sóc Khách hàng (CSKH) thông minh cho Trung tâm Tin học TinZ. Chatbot có khả năng tự hành (agentic), được thiết kế để hướng dẫn người dùng qua quy trình đăng ký khóa học Microsoft Office Specialist (MOS) một cách tự nhiên và hiệu quả. 

Hệ thống có khả năng ghi nhớ trạng thái cuộc trò chuyện, lưu trữ toàn bộ lịch sử chat và các thông tin đăng ký thành công vào cơ sở dữ liệu PostgreSQL.

## 2. Kiến Trúc Hệ Thống: Agentic RAG

Hệ thống được xây dựng dựa trên kiến trúc **Agentic RAG (Retrieval-Augmented Generation)**, một mô hình tiên tiến cho các ứng dụng LLM.

- **Agent (Tác tử):** Là bộ não của hệ thống, sử dụng mô hình ngôn ngữ lớn **Qwen3** (chạy qua Ollama). Agent có khả năng lý luận, lập kế hoạch, và đưa ra quyết định nên thực hiện hành động nào tiếp theo.
- **Retrieval (Truy xuất):** Thay vì chỉ truy xuất văn bản, agent có một bộ "công cụ" (tools) là các hàm Python. Các công cụ này cho phép agent truy xuất thông tin có cấu trúc từ cơ sở dữ liệu (như lịch học) hoặc thực hiện các hành động (như lưu trạng thái, kết thúc phiên đăng ký).
- **Generation (Tạo sinh):** Sau khi truy xuất thông tin từ các công cụ, agent sẽ tổng hợp và tạo ra một câu trả lời tự nhiên, đầy đủ thông tin bằng tiếng Việt cho người dùng.

## 3. Luồng Hoạt Động (Workflow)

Một lượt tương tác của người dùng được xử lý theo một vòng lặp trạng thái (stateful loop) như sau:

1.  **Khởi tạo Session:** Khi người dùng mới bắt đầu, hệ thống yêu cầu `customer_id` và tạo một `session_id` mới trong CSDL, đi kèm một "trạng thái" (state) ban đầu.
2.  **Nạp Trạng Thái:** Trước mỗi lượt trả lời, hệ thống tải trạng thái mới nhất của session từ CSDL. Trạng thái này chứa thông tin về bước hiện tại và các dữ liệu đã thu thập.
3.  **Bổ Sung Ngữ Cảnh cho Agent:** Trạng thái được định dạng thành văn bản và tiêm vào system prompt. Điều này giúp Agent "nhớ" được ngữ cảnh và không hỏi lại thông tin cũ.
4.  **Agent Ra Quyết Định:** LLM nhận lịch sử chat và prompt đã được bổ sung trạng thái. Dựa vào đó, nó quyết định:
    a.  **Trả lời trực tiếp:** Nếu đã đủ thông tin.
    b.  **Gọi Tool:** Nếu cần thêm thông tin hoặc cần thực hiện một hành động (ví dụ: `get_schedule_for_version` hoặc `update_conversation_state`).
5.  **Thực thi và Lặp lại:** Hệ thống thực thi tool được yêu cầu, kết quả được trả về cho Agent. Vòng lặp tiếp tục cho đến khi Agent đưa ra câu trả lời cuối cùng cho người dùng.
6.  **Ghi Log:** Toàn bộ tin nhắn (user, assistant, tool) và suy nghĩ của agent (`<think>`) đều được ghi lại vào file `chatbot_debug.log` và CSDL.

## 4. Thành Phần Cốt Lõi

- **`main.py` (Orchestrator - Bộ điều phối):**
    - Chứa logic chính của ứng dụng, bao gồm vòng lặp chat.
    - Quản lý việc gọi API đến Ollama.
    - Điều phối việc thực thi tool và quản lý trạng thái của session.
    - Xử lý logic đặc biệt như tách thẻ `<think>` và đảm bảo session kết thúc đúng cách.

- **`database_utils.py` (Tương tác CSDL):**
    - Chứa tất cả các hàm để tương tác với CSDL PostgreSQL.
    - Bao gồm các hàm để: thiết lập bảng, tạo/cập nhật session, đọc/ghi state, ghi log tin nhắn, và lưu thông tin đăng ký.
    - Trừu tượng hóa logic truy vấn khỏi ứng dụng chính.

- **`tools_new.py` (Định nghĩa Tools cho Agent):**
    - Định nghĩa tất cả các "năng lực" mà Agent có thể sử dụng.
    - Mỗi hàm là một tool. **Phần docstring của hàm cực kỳ quan trọng**, vì đây là phần mô tả mà LLM đọc để quyết định có nên dùng tool đó hay không.
    - Chứa cả các tool nghiệp vụ (lấy lịch học, lưu đăng ký) và tool quản lý state (`update_conversation_state`).

- **`New_CSKH.txt` (System Prompt - "Linh hồn" của Agent):**
    - Cung cấp cho Agent vai trò, mục tiêu cuối cùng, các quy tắc hành vi và hướng dẫn sử dụng tool.
    - Được viết bằng tiếng Việt để đảm bảo Agent tương tác tự nhiên nhất với người dùng Việt Nam.

- **`chatbot_debug.log`:**
    - File log chi tiết, ghi lại toàn bộ hoạt động của hệ thống, giúp cho việc debug và theo dõi.

## 5. Cơ Sở Dữ Liệu (Database Schema)

- **CSDL:** PostgreSQL
- **Tên DB:** `tinz`
- **Các bảng chính:**
    - `chat_sessions`: Lưu thông tin mỗi phiên chat, bao gồm `customer_id`, `session_id`, và `current_state` (dạng JSONB).
    - `chat_messages`: Lưu toàn bộ lịch sử tin nhắn của tất cả các session.
    - `registrations`: Lưu dữ liệu có cấu trúc của các lượt đăng ký thành công.
    - `class_schedule`: (Bảng có sẵn) Chứa thông tin lịch học.

## 6. Hướng Dẫn Cài Đặt và Chạy

1.  **Cài đặt Dependencies:** Đảm bảo bạn đã cài đặt thư viện `psycopg2` cho Python:
    ```bash
    pip install psycopg2-binary
    ```
2.  **Cấu hình CSDL:** Mở file `database_utils.py` và đảm bảo thông tin kết nối (dbname, user, password, host, port) là chính xác.
3.  **Chạy ứng dụng:**
    ```bash
    python main.py
    ```
4.  Chương trình sẽ yêu cầu nhập `Customer ID` để bắt đầu một phiên làm việc.

## 7. Các Repo GitHub Tham Khảo

- **Ollama (Chạy LLM cục bộ):**
    - *Link:* https://github.com/ollama/ollama
    - *Lý do:* Đây là công cụ nền tảng để chạy mô hình Qwen3 trên máy của bạn.

- **Psycopg2 (PostgreSQL Adapter for Python):**
    - *Link:* https://github.com/psycopg/psycopg2
    - *Lý do:* Thư viện cầu nối giữa ứng dụng Python và CSDL PostgreSQL.

- **LangChain / LlamaIndex (Frameworks cho Agentic RAG):**
    - *LangChain:* https://github.com/langchain-ai/langchain
    - *LlamaIndex:* https://github.com/run-llama/llama_index
    - *Lý do:* Mặc dù dự án này không dùng trực tiếp, nhưng đây là hai framework hàng đầu minh họa cho kiến trúc Agentic RAG và quản lý tool, rất hữu ích để tìm hiểu sâu hơn.
