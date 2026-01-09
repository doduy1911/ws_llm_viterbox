import socketio
from dotenv import load_dotenv
import os
import threading
import queue
import re
import requests
import subprocess # Dùng để gọi MPV phát nhạc trực tiếp
import shutil

# --- CẤU HÌNH ---
load_dotenv() 
SERVER_URL = os.getenv("SOCKET_URL")
ELEVEN_API_KEY = os.getenv("ID_EVENLAB")
VOICE_ID = os.getenv("ID_VOICE_LAB")

# Kiểm tra xem máy đã cài mpv chưa
if not shutil.which("mpv"):
    print("Lỗi: Máy chưa cài 'mpv'. Hãy chạy: sudo apt install mpv")
    exit()

if not all([SERVER_URL, ELEVEN_API_KEY, VOICE_ID]):
    print("Lỗi: Thiếu biến môi trường.")
    exit()

sio = socketio.Client()
sentence_queue = queue.Queue()
text_buffer = ""

# --- PHẦN XỬ LÝ SOCKET ---
@sio.event
def connect():
    print(f"Đã kết nối tới Server: {SERVER_URL}")

@sio.event
def disconnect():
    print("Mất kết nối!")

@sio.on("response")
def on_response(data):
    global text_buffer
    content = data.get("data") if isinstance(data, dict) else data
    is_done = data.get("done", False) if isinstance(data, dict) else False

    if content:
        print(content, end="", flush=True)
        text_buffer += content
        
        # Gom câu: Gặp dấu chấm câu hoặc buffer quá dài thì cắt
        if re.search(r'[.!?;:\n]', text_buffer) or len(text_buffer) > 150:
            sentence_queue.put(text_buffer)
            text_buffer = ""

    if is_done and text_buffer.strip():
        sentence_queue.put(text_buffer)
        text_buffer = ""
        print("\n[Bot xong]")

# --- PHẦN GỌI API & PHÁT ÂM THANH (QUAN TRỌNG) ---
def play_audio_stream(text):
    """
    Hàm này dùng requests để gọi API và pipe dữ liệu thẳng vào MPV
    """
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/stream"
    
    headers = {
        "xi-api-key": ELEVEN_API_KEY,
        "Content-Type": "application/json"
    }
    
    data = {
        "text": text,
        "model_id": "eleven_turbo_v2_5", # Dùng Turbo cho rẻ và nhanh
        "output_format": "mp3_44100_128",
        "latency": 2 # Mức tối ưu cho streaming (0-4)
    }

    try:
        # stream=True là BẮT BUỘC để nhận dữ liệu từng chút một
        response = requests.post(url, json=data, headers=headers, stream=True)
        
        if response.status_code == 200:
            # Mở trình phát nhạc MPV ở chế độ nhận dữ liệu từ stdin (-)
            process = subprocess.Popen(
                ["mpv", "--no-cache", "--no-terminal", "--", "-"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            # Đọc từng chunk từ API và đút vào mồm MPV
            for chunk in response.iter_content(chunk_size=1024):
                if chunk:
                    if process.stdin:
                        process.stdin.write(chunk)
                        process.stdin.flush()

            # Đóng luồng để MPV biết là hết bài
            if process.stdin:
                process.stdin.close()
            process.wait() # Chờ đọc xong mới quay lại vòng lặp
            
        else:
            print(f"\nLỗi API: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"\nLỗi Play: {e}")

def tts_worker_loop():
    print("🎧 Worker TTS sẵn sàng...")
    while True:
        text = sentence_queue.get()
        if text is None: break
        if not text.strip(): continue
        
        # Gọi hàm phát âm thanh tự viết
        play_audio_stream(text)

# --- PHẦN NHẬP LIỆU ---
def input_loop():
    print("Nhập tin nhắn ('exit' để thoát):")
    while True:
        try:
            msg = input("Bạn: ")
            if msg.lower() == 'exit':
                sio.disconnect()
                sentence_queue.put(None)
                break
            if msg.strip():
                sio.emit("message", {"prompt": msg})
        except:
            break

# --- MAIN ---
if __name__ == "__main__":
    try:
        sio.connect(SERVER_URL)
        t_input = threading.Thread(target=input_loop, daemon=True)
        t_input.start()
        
        # Chạy worker đọc
        tts_worker_loop()

    except Exception as e:
        print(f"💥 Lỗi: {e}")