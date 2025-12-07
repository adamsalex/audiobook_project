import os
import asyncio
from pydub import AudioSegment
from fb2_parser import FB2Book
from tts_module import generate_audio

# Настройки
BOOK_FILE = "book.fb2"
OUTPUT_DIR = "audio_books"


async def process_book():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    print("📖 [Linux Server] Начинаю обработку книги...")
    book = FB2Book(BOOK_FILE)

    if not book.chapters:
        print("❌ Главы не найдены.")
        return

    # Обрабатываем ВСЕ главы
    print(f"Найдено глав: {len(book.chapters)}")

    for index, chapter in enumerate(book.chapters):
        chapter_title = chapter['title']
        full_text = chapter['text']

        print(f"\n🎧 Глава {index + 1}: {chapter_title}")
        print("   ⏳ Генерирую аудио...")

        full_chapter_audio = AudioSegment.empty()
        paragraphs = full_text.split('\n\n')

        # Индикатор прогресса
        total = len(paragraphs)

        for i, p_text in enumerate(paragraphs):
            text_chunk = p_text.strip()
            if len(text_chunk) < 2: continue

            # Временный файл
            temp_file = f"temp_{index}_{i}.mp3"

            # Генерируем
            success = await generate_audio(text_chunk, temp_file)

            if success:
                segment = AudioSegment.from_mp3(temp_file)
                # Пауза 0.5 сек между абзацами
                silence = AudioSegment.silent(duration=500)
                full_chapter_audio += segment + silence

                # Чистим мусор
                os.remove(temp_file)

            # Простой прогресс-бар в консоль
            if i % 5 == 0:
                print(f"      Прогресс: {i}/{total} параграфов", end="\r")

        # Сохранение итогового файла
        safe_name = f"Chapter_{index + 1:02d}.mp3"
        out_path = os.path.join(OUTPUT_DIR, safe_name)

        full_chapter_audio.export(out_path, format="mp3")
        print(f"\n   ✅ ГЛАВА ГОТОВА: {out_path}")

    print("\n🎉 Книга полностью озвучена!")


if __name__ == "__main__":
    asyncio.run(process_book())