import asyncio
import subprocess
import sys
from pathlib import Path

async def run_bot():
    """Запуск бота (main.py)"""
    try:
        from main import start as bot_start
        await bot_start()
    except Exception as e:
        print(f"Error in bot: {e}")

async def run_tasks():
    """Запуск tasks scheduler (tasks.py)"""
    try:
        from tasks import start as tasks_start
        await tasks_start()
    except Exception as e:
        print(f"Error in tasks: {e}")

async def run_slovobot():
    """Запуск API сервера (slovobot.py)"""
    try:
        import uvicorn
        from slovobot import app
        config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, log_level="info")
        server = uvicorn.Server(config)
        await server.serve()
    except Exception as e:
        print(f"Error in slovobot: {e}")

async def main():
    """Запуск всех сервисов одновременно"""
    print("Starting all services...")
    
    try:
        await asyncio.gather(
            run_bot(),
            run_tasks(),
            run_slovobot(),
            return_exceptions=True
        )
    except KeyboardInterrupt:
        print("\nShutting down all services...")
    except Exception as e:
        print(f"Fatal error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
