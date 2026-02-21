import asyncio
import uvicorn
from quiz_service.main import app


async def start_api():
    # параметры нужно добавить свои
    config = uvicorn.Config(app=app, host="127.0.0.1", port=8010)
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    try:
        asyncio.run(start_api())
    except (KeyboardInterrupt, SystemExit):
        print("API сервер остановлен")
    except Exception as e:
        print(f"Ошибка при запуске API: {e}")