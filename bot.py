import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from db import init_db, increment_user_message, get_user_stats, get_status_by_messages


BOT_TOKEN = os.getenv("BOT_TOKEN")


async def on_startup():
    init_db()


async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я VerbaStatus бот.\n"
        "Я считаю сообщения в чате и присваиваю статус по активности.\n"
        "Напиши что‑нибудь в чате, а командой /me посмотри свой статус."
    )


async def cmd_me(message: Message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    row = get_user_stats(chat_id, user_id)
    if not row:
        await message.answer("Я ещё не видел твоих сообщений в этом чате.")
        return

    username, count = row
    status = get_status_by_messages(count)
    name = username or message.from_user.full_name

    await message.answer(
        f"{name}, у тебя {count} сообщений в этом чате.\n"
        f"Твой статус: {status}."
    )


async def count_messages(message: Message):
    # считаем только групповые чаты, чтобы не спамить в личке
    if message.chat.type not in ("group", "supergroup"):
        return

    chat_id = message.chat.id
    user_id = message.from_user.id
    username = message.from_user.username

    increment_user_message(chat_id, user_id, username)
    # здесь можно добавить уведомление при смене статуса, пока молчим


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан. Установи переменную окружения BOT_TOKEN.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    await on_startup()

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_me, Command("me"))
    dp.message.register(count_messages, F.text)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
