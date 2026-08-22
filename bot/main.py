from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent
from config.settings import settings
from bot.handlers import base, admin, courses, balance, referral, profile, fallback
from bot.middlewares import BlockCheckMiddleware, SubscriptionCheckMiddleware
from utils.logger import logger

async def start_bot():
    """Initializes and starts the Telegram bot long polling."""
    logger.info("Initializing Telegram Bot...")
    
    proxy = settings.TELEGRAM_PROXY
    if proxy:
        from aiogram.client.session.aiohttp import AiohttpSession
        logger.info(f"Using proxy for bot session: {proxy}")
        session = AiohttpSession(proxy=proxy)
        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN, session=session)
    else:
        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
        
    dp = Dispatcher()

    # Register outer middlewares
    dp.message.outer_middleware(BlockCheckMiddleware())
    dp.message.outer_middleware(SubscriptionCheckMiddleware())
    dp.callback_query.outer_middleware(BlockCheckMiddleware())
    dp.callback_query.outer_middleware(SubscriptionCheckMiddleware())

    # Register global error handler
    @dp.errors()
    async def global_error_handler(event: ErrorEvent):
        from aiogram.exceptions import TelegramBadRequest
        if isinstance(event.exception, TelegramBadRequest) and "message is not modified" in str(event.exception):
            if event.update.callback_query:
                try:
                    await event.update.callback_query.answer()
                except Exception:
                    pass
            return True

        logger.error(f"Unhandled exception: {str(event.exception)}", exc_info=event.exception)
        
        user_message = "⚠️ Hozircha xizmatda texnik muammo bor. Iltimos, birozdan keyin qayta urinib ko'ring."
        
        try:
            if event.update.callback_query:
                try:
                    await event.update.callback_query.answer(user_message, show_alert=True)
                except Exception:
                    pass
                try:
                    await event.update.callback_query.message.answer(user_message)
                except Exception:
                    pass
            elif event.update.message:
                try:
                    await event.update.message.answer(user_message)
                except Exception:
                    pass
        except Exception as msg_err:
            logger.error(f"Failed to send global error response: {str(msg_err)}")

    # Register modular routers in order of matching precedence
    dp.include_router(base.router)
    dp.include_router(admin.router)
    dp.include_router(courses.router)
    dp.include_router(balance.router)
    dp.include_router(referral.router)
    dp.include_router(profile.router)
    
    # Fallback handler must be registered last to catch all unmatched messages
    dp.include_router(fallback.router)

    logger.info("Starting Telegram Bot listener...")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error starting Telegram bot process: {str(e)}")
        raise
