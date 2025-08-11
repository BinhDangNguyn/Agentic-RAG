import logging
from flask import Flask, request, jsonify
from agent import ChatBot
from database_utils import (
    setup_database, 
    create_chat_session, 
    log_message,
    get_session_state,
    get_chat_history
)

# --- Cấu hình Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("D:/Python3.10/Code/Qwen/chatbot_debug.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logging.getLogger("werkzeug").setLevel(logging.WARNING) # Giảm log từ Flask

# --- Khởi tạo ---
app = Flask(__name__)
setup_database()
chatbot = ChatBot() # Khởi tạo agent một lần khi server bắt đầu

# --- Định nghĩa API Endpoints ---

@app.route('/chat/session', methods=['POST'])
def create_session():
    """Tạo một session chat mới."""
    data = request.get_json()
    if not data or 'customer_id' not in data:
        return jsonify({"error": "customer_id is required"}), 400
    
    try:
        customer_id = data['customer_id']
        session_id = create_chat_session(customer_id)
        logging.info(f"API: Created new session {session_id} for customer {customer_id}")
        return jsonify({"session_id": session_id}), 201
    except Exception as e:
        logging.error(f"API Error in /chat/session: {e}", exc_info=True)
        return jsonify({"error": "Could not create session"}), 500

@app.route('/chat/message', methods=['POST'])
def handle_message():
    """Xử lý một tin nhắn mới từ người dùng và trả về câu trả lời của bot."""
    data = request.get_json()
    if not data or 'session_id' not in data or 'message' not in data:
        return jsonify({"error": "session_id and message are required"}), 400

    session_id = data['session_id']
    user_message = data['message']

    try:
        # 1. Log tin nhắn của người dùng
        log_message(session_id, "user", user_message)

        # 2. Lấy state và lịch sử hội thoại từ CSDL
        current_state = get_session_state(session_id)
        history = get_chat_history(session_id)

        # 3. Thực thi lượt của agent
        response_message, last_tool_name = chatbot.execute_turn(session_id, current_state, history)

        # 4. Log câu trả lời của bot
        raw_content = response_message.get("content", "(Lỗi: Không có nội dung trả lời)")
        log_message(session_id, "assistant", raw_content)

        # 5. Tách <think> tag và trả về kết quả cho client
        clean_content = chatbot._parse_llm_response(raw_content)
        
        return jsonify({
            "response": clean_content,
            "session_id": session_id,
            "last_tool_called": last_tool_name
        })

    except Exception as e:
        logging.error(f"API Error in /chat/message for session {session_id}: {e}", exc_info=True)
        return jsonify({"error": "An internal error occurred"}), 500

# --- Chạy Server ---
if __name__ == '__main__':
    # Chạy server ở chế độ debug. Trong production, hãy dùng một WSGI server như Gunicorn.
    app.run(host='0.0.0.0', port=5000, debug=True)
