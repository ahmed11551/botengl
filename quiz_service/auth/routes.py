from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from utils.database.engine import get_session
from ..core.security import create_access_token
from ..utils.telegram import verify_telegram_auth, BOT_TOKEN
from utils.database.models import User
from sqlalchemy.future import select
from ..utils.logger import get_logger
import datetime
import json
import time
import base64
import hashlib
import hmac
from hashlib import sha256
from urllib.parse import urlencode

router = APIRouter(prefix="/auth", tags=["Auth"])
logger = get_logger()


@router.post("/telegram-login")
async def telegram_login(
    request: Request, session: AsyncSession = Depends(get_session)
):
    logger.info("📱 Telegram login endpoint called")
    init_data = await request.body()
    init_data = init_data.decode('utf-8')  # Convert bytes to string
    logger.debug("📥 Received init_data", extra={"init_data": init_data})

    result = verify_telegram_auth(init_data=init_data)
    if result is None:
        logger.error("❌ Telegram auth returned None", extra={"init_data": init_data})
        raise HTTPException(
            status_code=400, detail="Неверные данные авторизации Telegram"
        )

    is_valid, telegram_data = result
    if not is_valid:
        logger.error("❌ Telegram auth validation failed", extra={
            "telegram_data": telegram_data,
            "init_data": init_data
        })
        raise HTTPException(
            status_code=400, detail="Telegram авторизация не прошла проверку"
        )

    telegram_user_id = telegram_data["id"]
    username = telegram_data.get("username")
    logger.info("👤 Processing user data", extra={
        "user_id": telegram_user_id,
        "username": username,
        "telegram_data": telegram_data
    })

    result = await session.execute(select(User).where(User.user_id == telegram_user_id))
    user = result.scalars().first()

    if user is None:
        logger.info("➕ Creating new user in database", extra={
            "telegram_id": telegram_user_id,
            "username": username,
            "creation_time": datetime.datetime.now().isoformat()
        })
        user = User(user_id=telegram_user_id, username=username)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        logger.debug("✅ New user created successfully", extra={"user_id": user.user_id})
    else:
        logger.info("📝 Found existing user", extra={
            "telegram_id": telegram_user_id,
            "username": username,
            "user_data": {
                "user_id": user.user_id,
                "username": user.username
            }
        })

    token = create_access_token(user.user_id)
    logger.success("🎉 Login successful and token generated", extra={
        "user_id": user.user_id,
        "username": username,
        "token_type": "bearer"
    })
    return {"access_token": token, "token_type": "bearer"}


@router.post("/test_login")
async def user_login(user_id: int, session: AsyncSession = Depends(get_session)):
    logger.info("🔍 Test login endpoint called", extra={"user_id": user_id})
    
    # Create test data
    test_data = {
        "auth_date": int(time.time()),
        "query_id": "test_query",  # Добавляем query_id как в реальных данных
        "user": {
            "id": user_id,
            "first_name": f"Test User {user_id}",
            "username": f"test_user_{user_id}",
            "language_code": "en"
        }
    }
    logger.debug("📋 Created test user data", extra={"test_data": test_data})
    
    # Generate data-check-string
    logger.debug("🔐 Generating auth signature")
    check_arr = []
    for key, value in sorted(test_data.items()):
        if isinstance(value, dict):
            value = json.dumps(value)
        check_arr.append(f"{key}={value}")
    
    data_check_string = '\n'.join(check_arr)
    
    # Calculate secret key using new method
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=BOT_TOKEN.encode(),
        digestmod=sha256
    ).digest()
    
    # Calculate hash
    test_data["hash"] = hmac.new(
        key=secret_key,
        msg=data_check_string.encode(),
        digestmod=sha256
    ).hexdigest()
    
    logger.debug("📤 Test data prepared", extra={
        "user_id": user_id,
        "test_data": test_data,
        "hash": test_data["hash"],
        "data_check_string": data_check_string
    })
    
    # Convert to URL-encoded string
    init_data = urlencode(test_data)
    
    logger.info("➡️ Forwarding to telegram login handler", extra={
        "user_id": user_id,
        "init_data": init_data
    })
    
    # Create Request object with the encoded data
    class MockRequest:
        async def body(self):
            return init_data.encode('utf-8')
    
    return await telegram_login(MockRequest(), session)
