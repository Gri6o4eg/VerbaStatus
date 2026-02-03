import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ChatType
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, BotCommand

from db import (
    init_db,
    increment_user_message,
    get_user_stats,
    get_status_by_messages,
    update_user_status,
    get_top_users,
    get_current_ranks,
)


BOT_TOKEN = os.getenv("BOT_TOKEN")


async def on_startup():
    init_db()


async def set_bot_commands(bot: Bot):
    """
    Регистрируем команды, чтобы они появились в меню Telegram.
    """
    commands = [
        BotCommand(command="start", description="Справка и возможности бота"),
        BotCommand(command="me", description="Мой статус в чате"),
        BotCommand(command="top", description="Топ активных участников"),
        BotCommand(command="ranks", description="Текущие ранги"),
    ]
    await bot.set_my_commands(commands)


async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я VerbaStatus бот.\n"
        "Я считаю сообщения в чате и присваиваю статус по активности.\n\n"
        "Команды:\n"
        "/me — показать твой статус\n"
        "/top — топ активных участников\n"
        "/ranks — текущая таблица рангов."
    )


async def cmd_me(message: Message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    row = get_user_stats(chat_id, user_id)
    if not row:
        await message.answer("Я ещё не видел твоих сообщений в этом чате.")
        return

    username, count, _last_status = row
    status = get_status_by_messages(count)
    name = username or message.from_user.full_name

    await message.answer(
        f"{name}, у тебя {count} сообщений в этом чате.\n"
        f"Твой статус: {status}."
    )


async def cmd_top(message: Message):
    chat_id = message.chat.id
    top = get_top_users(chat_id, limit=10)

    if not top:
        await message.answer("Пока ещё никто не написал ни одного сообщения.")
        return

    lines = []
    for idx, (username, count) in enumerate(top, start=1):
        # Если нет username, показываем просто порядковый номер
        name = username or f"Пользователь #{idx}"
        lines.append(f"{idx}. {name} — {count} сообщений")

    text = "Топ активных участников:\n" + "\n".join(lines)
    await message.answer(text)


async def cmd_ranks(message: Message):
    ranks = get_current_ranks()
    if not ranks:
        await message.answer("Ранги ещё не настроены.")
        return

    lines = [f"{min_msg}+ сообщений — {name}" for min_msg, name in ranks]
    text = "Текущие ранги:\n" + "\n".join(lines)
    await message.answer(text)


async def count_messages(message: Message):
    # Считаем только групповые чаты
    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    chat_id = message.chat.id
    user_id = message.from_user.id
    username = message.from_user.username

    count, last_status = increment_user_message(chat_id, user_id, username)
    new_status = get_status_by_messages(count)

    # Уведомляем только при смене статуса
    if new_status != last_status:
        update_user_status(chat_id, user_id, new_status)
        name = username or message.from_user.full_name
        await message.reply(
            f"{name}, поздравляю! Твой новый статус: {new_status}"
        )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан. Установи переменную окружения BOT_TOKEN.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    await on_startup()
    await set_bot_commands(bot)

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_me, Command("me"))
    dp.message.register(cmd_top, Command("top"))
    dp.message.register(cmd_ranks, Command("ranks"))
    dp.message.register(count_messages, F.text)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
