import edge_tts
import os
from gtts import gTTS

# Основной голос (Microsoft) - Дмитрий
EDGE_VOICE = "ru-RU-DmitryNeural"


async def generate_audio(text, filename="output.mp3"):
    """
    Пытается озвучить через Edge TTS (качественно).
    Если не выходит (бан IP или сбой) — переключается на Google TTS (надежно).
    """
    # 1. Попытка через Microsoft Edge
    try:
        communicate = edge_tts.Communicate(text, EDGE_VOICE)
        await communicate.save(filename)

        # Проверяем, что файл создался и не пустой
        if os.path.exists(filename) and os.path.getsize(filename) > 0:
            return True
    except Exception as e:
        print(f"⚠️ [TTS Module] Edge TTS не сработал: {e}")

    # 2. ПЛАН Б: Google TTS (Fallback)
    print(f"🔄 [TTS Module] Переключаюсь на Google TTS для файла {filename}...")
    try:
        # gTTS работает синхронно, но это допустимо для спасения ситуации
        tts = gTTS(text=text, lang='ru')
        tts.save(filename)
        return True
    except Exception as e:
        print(f"❌ [TTS Module] Google тоже не смог: {e}")
        return False