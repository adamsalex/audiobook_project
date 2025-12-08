import os
import asyncio
import shutil
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from converter import convert_book_to_audio

# --- ВАШ ТОКЕН ---
TOKEN = "ВСТАВЬТЕ_ВАШ_ТОКЕН_ЗДЕСЬ"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Словарь для управления состоянием: {user_id: {"is_running": True, "task": ...}}
active_users = {}

if not os.path.exists("downloads"):
    os.makedirs("downloads")


# Клавиатура "СТОП"
def get_stop_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⛔ Стоп / Удалить книгу", callback_data="stop_process")]
    ])


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Пришли мне FB2 файл.\n"
        "Я буду показывать время до конца и удалять файлы после отправки."
    )


@dp.callback_query(F.data == "stop_process")
async def stop_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in active_users:
        # Ставим флаг остановки
        active_users[user_id]["is_running"] = False
        await callback.message.edit_text("🛑 Процесс остановлен. Файлы удаляются...")

        # Удаляем папку пользователя
        user_dir = f"downloads/{user_id}"
        if os.path.exists(user_dir):
            shutil.rmtree(user_dir, ignore_errors=True)

        await callback.message.answer("🗑 Все ваши файлы удалены с сервера.")
        del active_users[user_id]
    else:
        await callback.answer("Нет активных процессов.")


@dp.message(F.document)
async def handle_document(message: types.Message):
    doc = message.document
    if not doc.file_name.lower().endswith('.fb2'):
        await message.answer("❌ Только файлы .fb2")
        return

    user_id = message.from_user.id

    # Если уже что-то делает - не даем запустить второе
    if user_id in active_users:
        await message.answer("⚠️ Вы уже конвертируете книгу. Сначала нажмите Стоп.")
        return

    # Регистрируем юзера
    active_users[user_id] = {"is_running": True}

    user_dir = f"downloads/{user_id}"
    if not os.path.exists(user_dir):
        os.makedirs(user_dir)

    file_path = os.path.join(user_dir, doc.file_name)

    # Сообщение статуса (будем его обновлять)
    status_msg = await message.answer("📥 Скачиваю...", reply_markup=get_stop_keyboard())

    await bot.download_file(await bot.get_file(doc.file_id).file_path, file_path)

    # Функция проверки отмены (передаем её в конвертер)
    async def check_stop():
        return user_id not in active_users or not active_users[user_id]["is_running"]

    try:
        await status_msg.edit_text("⚙️ Анализирую книгу и считаю время...", reply_markup=get_stop_keyboard())

        # Запуск конвертера
        async for audio_path, status_text in convert_book_to_audio(file_path, user_id, check_stop):

            # 1. Обновляем статус (время, прогресс)
            # try-except чтобы не падало, если сообщение не изменилось
            try:
                await status_msg.edit_text(status_text, parse_mode="HTML", reply_markup=get_stop_keyboard())
            except:
                pass

            # 2. Отправляем аудио
            audio_file = FSInputFile(audio_path)
            await message.answer_audio(audio_file, caption=os.path.basename(audio_path))

            # 3. УДАЛЯЕМ ФАЙЛ СРАЗУ ПОСЛЕ ОТПРАВКИ
            if os.path.exists(audio_path):
                os.remove(audio_path)

        # Если дошли до конца и не отменили
        if user_id in active_users and active_users[user_id]["is_running"]:
            await status_msg.edit_text("🎉 Готово! Приятного прослушивания.")
            # Чистим исходник
            if os.path.exists(file_path):
                os.remove(file_path)
            del active_users[user_id]

    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")
        print(f"ERROR: {e}")
        if user_id in active_users:
            del active_users[user_id]


async def main():
    print("🤖 Бот запущен (версия 2.0 с таймером и очисткой)...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())