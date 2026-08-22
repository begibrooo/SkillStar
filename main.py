import asyncio
import sys
import argparse
from utils.logger import logger

def run_migrations():
    """Runs Alembic migrations programmatically on startup."""
    import subprocess
    logger.info("Running database migrations via Alembic...")
    try:
        result = subprocess.run(
            ["python3", "-m", "alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"Database migration completed successfully: {result.stdout.strip()}")
    except subprocess.CalledProcessError as e:
        logger.error(f"Database migration failed: {e.stderr.strip()}")

def run_api():
    try:
        import uvicorn
    except ImportError:
        logger.error("Uvicorn is not installed. Unable to run API.")
        sys.exit(1)
    import os
    port = int(os.environ.get("PORT", 8000))
    logger.info(f"Starting API server on http://0.0.0.0:{port} ...")
    uvicorn.run("api.main:app", host="0.0.0.0", port=port, reload=False)

def run_bot():
    from bot.main import start_bot
    logger.info("Starting Telegram Bot listener...")
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        logger.info("Bot execution stopped by user request.")

def main():
    run_migrations()
    parser = argparse.ArgumentParser(description="SkillStar Application Controller")
    parser.add_argument(
        "mode", 
        choices=["api", "bot", "all"], 
        help="Service type to launch (api, bot, or all concurrently)"
    )
    args = parser.parse_args()

    if args.mode == "api":
        run_api()
    elif args.mode == "bot":
        run_bot()
    elif args.mode == "all":
        logger.info("Starting both API and Telegram Bot listener...")
        import threading
        
        # Start bot polling in a daemon thread
        bot_thread = threading.Thread(target=run_bot, daemon=True)
        bot_thread.start()
        
        # Start FastAPI on the main thread (blocking)
        run_api()

if __name__ == "__main__":
    main()
