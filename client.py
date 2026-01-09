import socketio
from dotenv import load_dotenv
import os
import threading

# Load biến môi trường
load_dotenv() 
SERVER_URL = os.getenv("SOCKET_URL")

sio = socketio.Client()

# Định nghĩa các sự kiện (Events)
@sio.event
def connect():
    print(f"Đã kết nối tới Server: {SERVER_URL}")


@sio.event
def disconnect():
    print(" Đã ngắt kết nối với Server!")

@sio.on("response")
def on_response(data):
    content = data.get("data") if isinstance(data, dict) else data
    print(content)

def send_message_loop():
    """Vòng lặp này chạy ngầm để đợi bạn nhập phím"""
    while True:
        msg = input("Bạn: ") # Lệnh này sẽ dừng lại đợi bạn gõ
        if msg.lower() == 'exit':
            sio.disconnect()
            break
        if msg.strip():
            # Gửi dữ liệu lên sự kiện 'message' của Server
            sio.emit("message", {"prompt": msg})

if __name__ == "__main__":
    if not SERVER_URL:
        print("Lỗi: SOCKET_URL chưa có trong file .env")
    else:
        try:
            # 1. Kết nối tới server
            sio.connect(SERVER_URL)

            # 2. Tạo một luồng (thread) riêng để nhập liệu từ bàn phím
            # Nếu không có cái này, sio.wait() sẽ chặn mất việc nhập input()
            thread = threading.Thread(target=send_message_loop, daemon=True)
            thread.start()

            # 3. Giữ chương trình luôn chạy để lắng nghe phản hồi
            sio.wait()
        except Exception as e:
            print(f"💥 Lỗi kết nối: {e}")