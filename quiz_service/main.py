from fastapi import FastAPI
from .quizzes.routes import router as quiz_router
from .users.routes import router as user_router
from .auth.routes import router as auth_router
from .commons.routes import router as commons_router
from .topics.routes import router as topics_router
from .generate.routes import router as generate_router

from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешаем все источники
    allow_credentials=True,
    allow_methods=["*"],  # Разрешаем все методы (GET, POST, и т.д.)
    allow_headers=["*"],  # Разрешаем все заголовки
)


app.include_router(quiz_router)
app.include_router(user_router)
app.include_router(auth_router)
app.include_router(commons_router)
app.include_router(topics_router)
app.include_router(generate_router)
