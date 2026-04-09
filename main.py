import asyncio
import logging
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from aiohttp import web

import database
from summarizer import generate_summary

# Загрузка переменных окружения
load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
# Извлекаем порт, который задает Render, по умолчанию 8000
PORT = int(os.getenv("PORT", 8000))

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dp = Dispatcher()

# HTTP обработчик для UptimeRobot, чтобы Render не усыплял нашего бота
async def handle_ping(request):
    return web.Response(text="Bot is alive!")

@dp.message(Command(commands=["start", "help"]))
async def command_start_handler(message: types.Message) -> None:
    text = (
        "Привет! Я бот-саммаризатор.\n"
        "Добавьте меня в группу и дайте права на чтение сообщений (или просто отключите Group Privacy Mode у @BotFather).\n\n"
        "Я буду тихо запоминать сообщения в группе.\n"
        "По команде <b>/summary &lt;число&gt;</b> (например, /summary 50) я пришлю краткий пересказ последних N сообщений."
    )
    await message.answer(text)

@dp.message(Command("summary", "retell"))
async def command_summary_handler(message: types.Message) -> None:
    args = message.text.split()
    limit = 50 # по умолчанию
    if len(args) > 1 and args[1].isdigit():
        limit = int(args[1])
        if limit > 500:
            limit = 500
            await message.answer("ℹ️ Максимальное количество сообщений для пересказа: 500. Будут обработаны последние 500.")
        elif limit < 1:
            limit = 50
    
    msg_wait = await message.answer(f"⏳ Готовлю пересказ последних {limit} сообщений... Пожалуйста, подождите.")
    
    chat_id = message.chat.id
    messages = database.get_last_messages(chat_id, limit)
    
    if not messages:
        await msg_wait.edit_text("В базе пока нет сообщений из этого чата. Возможно, я только что добавлен, сервер недавно перезагружался, или никто ничего не писал.")
        return
        
    summary = await asyncio.to_thread(generate_summary, messages)
    
    await msg_wait.edit_text(summary)

@dp.message(F.text & ~F.text.startswith('/'))
async def save_message_handler(message: types.Message) -> None:
    chat_id = message.chat.id
    message_id = message.message_id
    user_id = message.from_user.id
    username = message.from_user.username 
    if not username:
        username = message.from_user.full_name
        
    text = message.text
    database.save_message(chat_id, message_id, user_id, username, text)

async def start_bot():
    bot = Bot(
        token=TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    await dp.start_polling(bot)

async def main() -> None:
    if not TOKEN or TOKEN == 'your_telegram_bot_token':
        logger.error("TELEGRAM_TOKEN не найден в .env файле.")
        return

    database.init_db()

    # Настраиваем простенький веб-сервер aiohttp
    app = web.Application()
    app.router.add_route('GET', '/', handle_ping)
    
    # Запускаем сам веб-сервер aiohttp в фоне
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', PORT)
    await site.start()
    logger.info(f"Веб-сервер-обманка запущен на порту {PORT}")

    # Запускаем бота
    logger.info("Бот (polling) запущен!")
    await start_bot()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped!")
