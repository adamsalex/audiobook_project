# Файл: converter.py
import os
import asyncio
from pydub import AudioSegment
from fb2_parser import FB2Book
from tts_module import generate_audio


async def convert_book_to_audio(input_path, user_id):
    """
    Принимает путь к fb2 файлу.
    Возвращает (yield) пути к готовым mp3 файлам по мере готовности.
    """
    # Создаем уникальную папку для пользователя, чтобы файлы не смешивались
    output_dir = f"downloads/{user_id}/audio"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    book = FB2Book(input_path)

    if not book.chapters:
        return

    # Перебираем главы
    for index, chapter in enumerate(book.chapters):
        chapter_title = chapter['title']
        full_text = chapter['text']

        # 1. Создаем пустой контейнер для звука
        full_chapter_audio = AudioSegment.empty()
        paragraphs = full_text.split('\n\n')

        # 2. Озвучиваем каждый параграф
        for i, p_text in enumerate(paragraphs):
            text_chunk = p_text.strip()
            if len(text_chunk) < 2: continue

            temp_file = f"{output_dir}/temp_{index}_{i}.mp3"

            # Вызываем TTS
            success = await generate_audio(text_chunk, temp_file)

            if success:
                segment = AudioSegment.from_mp3(temp_file)
                # Добавляем паузу 0.6 сек между абзацами
                silence = AudioSegment.silent(duration=600)
                full_chapter_audio += segment + silence

                # Удаляем временный кусок
                if os.path.exists(temp_file):
                    os.remove(temp_file)

        # 3. Сохраняем готовую главу
        # Имя файла: "01 - Название главы.mp3"
        safe_title = f"{index + 1:02d} - {chapter_title[:30]}.mp3"
        # Убираем плохие символы из названия файла
        safe_title = "".join([c for c in safe_title if c.isalnum() or c in " -_."]).strip()

        out_path = os.path.join(output_dir, safe_title)
        full_chapter_audio.export(out_path, format="mp3")

        # ! ГЛАВНЫЙ МОМЕНТ: Отдаем боту путь к файлу сразу
        yield out_path