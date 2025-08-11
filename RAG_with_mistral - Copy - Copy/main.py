# main.py
from controller import handle_user_message

if __name__ == "__main__":
    customer_id = input("Nhập customer_id: ").strip()
    print("TinZBot sẵn sàng! Gõ 'exit' để thoát.")
    while True:
        msg = input("Bạn: ")
        if msg.lower() in ["exit", "quit"]:
            break
        print("TinZBot:", handle_user_message(customer_id, msg))
