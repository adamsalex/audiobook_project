import edge_tts
import os

# Используем качественный голос (Дмитрий)
VOICE = "ru-RU-DmitryNeural"

async def generate_audio(text, filename="output.mp3"):
    """
    Генерирует аудио с помощью движка Microsoft Edge TTS.
    """
    try:
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(filename)
        return True
    except Exception as e:
        print(f"❌ Ошибка TTS: {e}")
        return False