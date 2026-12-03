import asyncio
import hashlib
import logging
import os

from aiohttp import web
from aiogram import Bot
from aiogram.webhook.aiohttp_server import SimpleRequestHandler

from bot import dp
from config import TELEGRAM_BOT_TOKEN

# Render сам задаёт RENDER_EXTERNAL_URL (https://<сервис>.onrender.com) и PORT.
# Если адреса нет (локальный запуск), бот работает через polling, как раньше.
WEBHOOK_BASE = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
PORT = int(os.getenv("PORT", "10000"))

# Секрет стабилен между перезапусками и выводится из токена бота,
# так что отдельную переменную заводить не нужно.
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET") or hashlib.sha256(
    (TELEGRAM_BOT_TOKEN or "").encode()
).hexdigest()[:32]
WEBHOOK_PATH = f"/webhook/{WEBHOOK_SECRET[:16]}"


async def health_check(request):
    return web.Response(text="Bot is running! 🤖")


def build_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    return app


async def run_webhook(bot: Bot):
    app = build_app()
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(
        app, path=WEBHOOK_PATH
    )

    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    print(f"✅ Web server started on port {PORT}")

    # drop_pending_updates=False: сообщение, которое разбудило сервис, не теряется.
    # Webhook при остановке не удаляем: Render усыпляет сервис, и только webhook его будит.
    await bot.set_webhook(
        url=WEBHOOK_BASE + WEBHOOK_PATH,
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=False,
        allowed_updates=dp.resolve_used_update_types(),
    )
    print("✅ Бот запущен в режиме webhook")

    await dp.emit_startup(bot=bot)
    try:
        await asyncio.Event().wait()
    finally:
        await dp.emit_shutdown(bot=bot)
        await runner.cleanup()
        await bot.session.close()


async def run_polling(bot: Bot):
    runner = web.AppRunner(build_app())
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    print(f"✅ Web server started on port {PORT}")

    await bot.delete_webhook(drop_pending_updates=True)
    print("✅ Бот запущен в режиме polling")
    await dp.start_polling(bot)


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    bot = Bot(token=TELEGRAM_BOT_TOKEN)

    if WEBHOOK_BASE:
        await run_webhook(bot)
    else:
        await run_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
