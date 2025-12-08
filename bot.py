import os
import asyncio
import shutil
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from converter import convert_book_to_audio

# --- ВАШ ТОКЕН ---
TOKEN = "8368556504:AAFHU4mE4fyFhYTyfGGtZKE2OcyNRc_k2n0"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Словарь для управления состоянием: {user_id: {"is_running": True}}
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
        await callback.message.edit_text("🛑 Процесс остановлен. Удаляю файлы...")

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

    # Если уже что-то делает
    if user_id in active_users:
        await message.answer("⚠️ Вы уже конвертируете книгу. Сначала нажмите Стоп.")
        return

    # Регистрируем юзера
    active_users[user_id] = {"is_running": True}

    user_dir = f"downloads/{user_id}"
    if not os.path.exists(user_dir):
        os.makedirs(user_dir)

    file_path = os.path.join(user_dir, doc.file_name)

    # Сообщение статуса
    status_msg = await message.answer("📥 Скачиваю...", reply_markup=get_stop_keyboard())

    # --- ИСПРАВЛЕННЫЙ БЛОК СКАЧИВАНИЯ ---
    try:
        file_info = await bot.get_file(doc.file_id)
        await bot.download_file(file_info.file_path, file_path)
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка скачивания: {e}")
        del active_users[user_id]
        return

    # ------------------------------------

    # Функция проверки отмены
    async def check_stop():
        return user_id not in active_users or not active_users[user_id]["is_running"]

    try:
        await status_msg.edit_text("⚙️ Анализирую книгу...", reply_markup=get_stop_keyboard())

        # Запуск конвертера
        async for audio_path, status_text in convert_book_to_audio(file_path, user_id, check_stop):

            # Обновляем статус (игнорируем ошибки, если текст не изменился)
            try:
                await status_msg.edit_text(status_text, parse_mode="HTML", reply_markup=get_stop_keyboard())
            except:
                pass

            # Отправляем аудио
            if os.path.exists(audio_path):
                audio_file = FSInputFile(audio_path)
                await message.answer_audio(audio_file, caption=os.path.basename(audio_path))
                # Удаляем файл сразу
                os.remove(audio_path)

        # Финал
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
    print("🤖 Бот запущен (версия 2.1 - Fix download)...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())