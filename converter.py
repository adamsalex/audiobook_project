import os
import asyncio
import shutil
from pydub import AudioSegment
from fb2_parser import FB2Book
from tts_module import generate_audio

# Среднее время на генерацию 1 параграфа (сек)
AVG_TIME_PER_PARA = 3.5


async def convert_book_to_audio(input_path, user_id, check_cancel_func):
    """
    Генератор. Возвращает кортеж: (путь_к_файлу, текст_статуса, процент_выполнения)
    """
    print(f"🔄 [Converter] Анализ файла: {input_path}")

    base_dir = os.path.dirname(input_path)
    output_dir = os.path.join(base_dir, "audio_chapters")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 1. Парсинг
    try:
        book = FB2Book(input_path)
    except Exception as e:
        print(f"❌ Ошибка парсинга: {e}")
        return

    if not book.chapters:
        return

    # 2. Подсчет общей статистики для таймера
    total_chapters = len(book.chapters)
    total_paragraphs = 0
    for ch in book.chapters:
        total_paragraphs += len(ch['text'].split('\n\n'))

    print(f"📊 Статистика: Глав: {total_chapters}, Параграфов: {total_paragraphs}")

    processed_paragraphs = 0

    # 3. Перебор глав
    for index, chapter in enumerate(book.chapters):

        # ПРОВЕРКА ОТМЕНЫ
        if await check_cancel_func():
            print("🛑 [Converter] Процесс остановлен пользователем.")
            # Чистим за собой папку аудио
            shutil.rmtree(output_dir, ignore_errors=True)
            return

        chapter_title = chapter['title']
        full_text = chapter['text']
        paragraphs = full_text.split('\n\n')

        full_chapter_audio = AudioSegment.empty()

        # Озвучка параграфов
        for i, p_text in enumerate(paragraphs):
            # ПРОВЕРКА ОТМЕНЫ (внутри главы тоже проверяем)
            if await check_cancel_func():
                shutil.rmtree(output_dir, ignore_errors=True)
                return

            text_chunk = p_text.strip()
            if len(text_chunk) < 2:
                processed_paragraphs += 1
                continue

            temp_file = os.path.join(output_dir, f"temp_{index}_{i}.mp3")

            # Retry logic
            success = False
            for attempt in range(3):
                try:
                    success = await generate_audio(text_chunk, temp_file)
                    if success: break
                except Exception:
                    await asyncio.sleep(1)

            if success:
                try:
                    segment = AudioSegment.from_mp3(temp_file)
                    silence = AudioSegment.silent(duration=600)
                    full_chapter_audio += segment + silence
                except Exception:
                    pass
                finally:
                    if os.path.exists(temp_file): os.remove(temp_file)

            processed_paragraphs += 1

        # Расчет времени
        paragraphs_left = total_paragraphs - processed_paragraphs
        time_left_sec = paragraphs_left * AVG_TIME_PER_PARA
        time_left_min = int(time_left_sec / 60)

        percent = int((index + 1) / total_chapters * 100)

        status_text = (
            f"📖 <b>Глава {index + 1}/{total_chapters}</b>: {chapter_title[:20]}...\n"
            f"⏳ Осталось примерно: {time_left_min} мин.\n"
            f"📊 Общий прогресс: {percent}%"
        )

        # Сохранение главы
        safe_title = "".join([c for c in chapter_title if c.isalnum() or c in " -_."]).strip()
        if not safe_title: safe_title = f"Chapter_{index + 1}"
        filename = f"{index + 1:02d} - {safe_title}.mp3"
        out_path = os.path.join(output_dir, filename)

        full_chapter_audio.export(out_path, format="mp3")

        # Отдаем боту результат
        yield (out_path, status_text)

    # Удаляем пустую папку в конце
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir, ignore_errors=True)