# Файл: bot.py
import os
import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile
from converter import convert_book_to_audio  # Наш модуль

# --- НАСТРОЙКИ ---
TOKEN = "8368556504:AAFHU4mE4fyFhYTyfGGtZKE2OcyNRc_k2n0"
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Создаем папку для скачанных книг
if not os.path.exists("downloads"):
    os.makedirs("downloads")


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Я твой персональный чтец книг.\n\n"
        "Просто **пришли мне файл .fb2**, и я начну его озвучивать.\n"
        "Я буду присылать аудиофайлы по главам, по мере готовности."
    )


@dp.message(F.document)
async def handle_document(message: types.Message):
    doc = message.document

    # Проверка формата
    if not doc.file_name.lower().endswith('.fb2'):
        await message.answer("❌ Пожалуйста, пришли файл формата .fb2")
        return

    user_id = message.from_user.id
    user_dir = f"downloads/{user_id}"
    if not os.path.exists(user_dir):
        os.makedirs(user_dir)

    await message.answer("📥 Скачиваю книгу...")

    # Скачиваем файл с серверов Telegram
    file_path = os.path.join(user_dir, doc.file_name)
    file = await bot.get_file(doc.file_id)
    await bot.download_file(file.file_path, file_path)

    await message.answer("⚙️ Начинаю озвучку! Это займет время.\nЯ буду присылать главы по одной.")

    try:
        # Запускаем конвертер и ждем файлы
        async for audio_path in convert_book_to_audio(file_path, user_id):
            # Отправляем аудиофайл пользователю
            audio_file = FSInputFile(audio_path)
            await message.answer_audio(audio_file, caption=os.path.basename(audio_path))

            # Удаляем файл с диска сервера, чтобы не забивать память
            os.remove(audio_path)

        await message.answer("🎉 Книга полностью озвучена!")

        # Удаляем исходный fb2
        os.remove(file_path)

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка: {e}")
        print(f"Error: {e}")


async def main():
    print("🤖 Бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())