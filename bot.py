import os
import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile
from converter import convert_book_to_audio

# --- ВСТАВЬТЕ СЮДА ВАШ ТОКЕН ---
TOKEN = "8368556504:AAFHU4mE4fyFhYTyfGGtZKE2OcyNRc_k2n0"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Создаем папку для скачанных книг
if not os.path.exists("downloads"):
    os.makedirs("downloads")


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Я превращаю книги (.fb2) в аудиокниги.\n\n"
        "Просто **пришли мне файл .fb2**, и я начну работу.\n"
        "Если не сработает Microsoft голос, я переключусь на Google."
    )


@dp.message(F.document)
async def handle_document(message: types.Message):
    doc = message.document

    if not doc.file_name.lower().endswith('.fb2'):
        await message.answer("❌ Я понимаю только файлы формата .fb2")
        return

    user_id = message.from_user.id
    user_dir = f"downloads/{user_id}"
    if not os.path.exists(user_dir):
        os.makedirs(user_dir)

    await message.answer("📥 Скачиваю книгу...")

    file_path = os.path.join(user_dir, doc.file_name)
    file = await bot.get_file(doc.file_id)
    await bot.download_file(file.file_path, file_path)

    await message.answer("⚙️ Начинаю озвучку! Я буду присылать главы по одной по мере готовности.")

    try:
        # Запускаем конвертер и ждем файлы
        async for audio_path in convert_book_to_audio(file_path, user_id):

            # Отправляем аудиофайл
            audio_file = FSInputFile(audio_path)
            await message.answer_audio(audio_file, caption=os.path.basename(audio_path))

            # Удаляем файл с диска сервера
            if os.path.exists(audio_path):
                os.remove(audio_path)

        await message.answer("🎉 Книга полностью озвучена!")

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка: {e}")
        print(f"BOT ERROR: {e}")
    finally:
        # Удаляем исходный fb2
        if os.path.exists(file_path):
            os.remove(file_path)


async def main():
    print("🤖 Бот запущен и готов к работе...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())