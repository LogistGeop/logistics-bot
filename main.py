import os, base64, json
if os.getenv("GOOGLE_CREDENTIALS_BASE64"):
    with open("credentials.json", "w") as f:
        f.write(base64.b64decode(os.getenv("GOOGLE_CREDENTIALS_BASE64")).decode())

# Отключаем бота на Railway если задана переменная
if os.getenv("RAILWAY_DISABLED"):
    print("Бот отключён через RAILWAY_DISABLED")
    exit(0)
import asyncio
from vkbottle.bot import Bot
from config import VK_TOKEN
from scheduler import setup_scheduler
from handlers.all_handlers import labeler as main_labeler

bot = Bot(token=VK_TOKEN)
bot.labeler.load(main_labeler)


async def main():
    print("🚀 Бот Логистика запускается...")
    setup_scheduler(bot)
    print("✅ Бот запущен!")
    await bot.run_polling()


if __name__ == "__main__":
    asyncio.run(main())
