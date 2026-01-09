from elevenlabs.client import ElevenLabs
from elevenlabs import stream
from dotenv import load_dotenv
import os

load_dotenv()

# Kiểm tra Key
api_key = os.getenv("ID_EVENLAB")
voice_id = os.getenv("ID_VOICE_LAB")

if not api_key:
    print("❌ Chưa có API Key trong file .env")
    exit()

print("⏳ Đang thử kết nối ElevenLabs...")
client = ElevenLabs(api_key=api_key)

try:
    # Thử convert một câu ngắn
    audio_stream = client.text_to_speech.convert(
        text="Xin chào, đây là kiểm tra âm thanh.",
        voice_id=voice_id if voice_id else "JBFqnCBsd6RMkjVDRZzb",
        model_id="eleven_multilingual_v2",
        output_format="mp3_44100_128"
    )
    
    print("🔊 Đang phát (Nếu im lặng là do chưa cài MPV)...")
    stream(audio_stream)
    print("✅ Đã phát xong!")

except Exception as e:
    print(f"❌ Lỗi: {e}")