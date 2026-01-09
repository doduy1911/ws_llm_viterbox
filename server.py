import eventlet
eventlet.monkey_patch() # Quan trọng: Phải để dòng này đầu tiên để requests không chặn luồng

import json
import requests
from flask import Flask
from flask_socketio import SocketIO, emit
import os 
from dotenv import load_dotenv

# Load biến môi trường
load_dotenv()
API_LLM = os.getenv("API_LLM")

# Khởi tạo App
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

@socketio.on("connect")
def handle_connect():
    print("✅ Một client đã kết nối!")

@socketio.on("message")
def handle_message(data):
    # 1. Xử lý Input đầu vào an toàn
    if isinstance(data, dict):
        prompt_text = data.get("prompt", "")
    else:
        prompt_text = str(data)

    print(f"📩 Nhận prompt: {prompt_text}")

    if not prompt_text:
        emit("response", {"data": "Lỗi: Không có nội dung chat."})
        return
    
    # 2. Gọi API LLM (Streaming)
    try:
        with requests.post(
            API_LLM, 
            json={"prompt": prompt_text}, 
            stream=True,  # Bắt buộc để nhận dữ liệu liên tục
            timeout=30    # Nên có timeout để tránh treo server
        ) as r:
            
            if r.status_code == 200:
                for chunk in r.iter_content(chunk_size=None, decode_unicode=True):
                    if chunk:
                        print(chunk, end="", flush=True) # Log server
                        emit("response", {"data": chunk, "is_stream": True})
                
                # Gửi tín hiệu kết thúc
                emit("response", {"data": "", "is_stream": False, "done": True})
                print("\nHoàn tất trả lời.")
            else:
                print(f"API trả về lỗi: {r.status_code}")
                emit("response", {"data": f"Lỗi kết nối LLM: {r.status_code}"})

    except Exception as e:
        # SỬA LỖI 2: Thêm f-string để in ra nội dung lỗi thực tế
        print(f"Lỗi ngoại lệ: {e}")
        emit("response", {"data": f"Lỗi server: {str(e)}"})

if __name__ == '__main__':
    # Chạy server
    print(f"Server đang chạy tại port 5000. API LLM: {API_LLM}")
    socketio.run(app, host="0.0.0.0", port=5000)