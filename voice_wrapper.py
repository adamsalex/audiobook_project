import subprocess
import os


def generate_audio(text, filename="output.mp3", voice="ru-RU-DmitryNeural"):
    """
    Генерирует аудио, вызывая edge-tts как консольную утилиту.
    Это обходит ошибку SSL в Python 3.13.
    """
    print(f"🔄 Генерирую файл {filename}...")

    # Формируем команду, как будто пишем её в терминале
    # edge-tts --text "Привет" --write-media out.mp3 --voice ru-RU-DmitryNeural
    command = [
        "edge-tts",
        "--text", text,
        "--write-media", filename,
        "--voice", voice
    ]

    try:
        # Запускаем процесс и ждем завершения
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✅ Успешно! Файл сохранен: {filename}")
        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка генерации: {e.stderr}")
        return False


# --- ТЕСТ ---
if __name__ == "__main__":
    test_text = """
    Привет! Это обходной путь.
    Мы запускаем генерацию через системный вызов.
    Голос должен быть качественным, как у Дмитрия.
    """
    generate_audio(test_text, "test_wrapper.mp3", "ru-RU-DmitryNeural")