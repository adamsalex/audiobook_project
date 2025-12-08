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
    print(f"🔄 [Converter] Начинаю обработку файла: {input_path}")

    # 1. Определяем папки
    base_dir = os.path.dirname(input_path)
    output_dir = os.path.join(base_dir, "audio_chapters")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 2. Парсим книгу
    try:
        book = FB2Book(input_path)
    except Exception as e:
        print(f"❌ [Converter] Критическая ошибка при парсинге: {e}")
        return

    print(f"📊 [Converter] Найдено глав: {len(book.chapters)}")

    if not book.chapters:
        print("⚠️ [Converter] В книге нет глав! Проверьте файл.")
        return

    # 3. Перебираем главы
    for index, chapter in enumerate(book.chapters):
        chapter_title = chapter['title']
        full_text = chapter['text']

        short_title = (chapter_title[:30] + '..') if len(chapter_title) > 30 else chapter_title
        print(f"   🎙️ Озвучиваю главу {index + 1}: {short_title}")

        full_chapter_audio = AudioSegment.empty()
        paragraphs = full_text.split('\n\n')

        # 4. Озвучиваем каждый параграф
        for i, p_text in enumerate(paragraphs):
            text_chunk = p_text.strip()
            if len(text_chunk) < 2: continue

            temp_file = os.path.join(output_dir, f"temp_{index}_{i}.mp3")

            # Попытки генерации (Retry logic)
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
                    # Пауза 0.6 сек между абзацами
                    silence = AudioSegment.silent(duration=600)
                    full_chapter_audio += segment + silence
                except Exception as e:
                    print(f"      ⚠️ Ошибка склейки: {e}")
                finally:
                    if os.path.exists(temp_file): os.remove(temp_file)
            else:
                print(f"      ❌ Параграф {i} пропущен (ошибка озвучки)")

        # 5. Сохраняем готовую главу
        safe_title = "".join([c for c in chapter_title if c.isalnum() or c in " -_."]).strip()
        if not safe_title: safe_title = f"Chapter_{index + 1}"

        filename = f"{index + 1:02d} - {safe_title}.mp3"
        out_path = os.path.join(output_dir, filename)

        print(f"   💾 Сохраняю файл главы: {filename}")

        try:
            full_chapter_audio.export(out_path, format="mp3")
            yield out_path  # Отдаем путь боту
        except Exception as e:
            print(f"❌ Ошибка сохранения MP3: {e}")

    print("✅ [Converter] Книга полностью обработана.")