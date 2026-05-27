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
