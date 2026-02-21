import hmac
from hashlib import sha256
import json
from typing import Optional, Tuple
import time
from urllib.parse import parse_qsl, unquote, urlencode
from .logger import get_logger
from settings import settings

logger = get_logger()

# BOT_TOKEN = "7577875972:AAGZPFcNsM7GjFCljMiuNSkEVWMAFSXnCfE"
# BOT_TOKEN = "6785834628:AAEtvSi3OfZ28x2aJmBacU-PXGS_GtoUSQA"
BOT_TOKEN = "8078895382:AAHb2cMYY-T59i_9AeOkWdvc-E0tx5AqzZs"

# Старая версия функции
"""
def verify_telegram_auth(init_data: str):
    try:
        data = dict(parse_qsl(init_data))
        received_hash = data.pop("hash")

        data_check_string = "\n".join(sorted([f"{k}={v}" for k, v in data.items()]))
        secret_key = sha256(BOT_TOKEN.encode()).digest()
        calculated_hash = hmac.new(
            secret_key, data_check_string.encode(), sha256
        ).hexdigest()

        if calculated_hash != received_hash:
            return False, None

        user_data = json.loads(data.get("user", "{}"))
        return True, user_data
    except Exception as e:
        # логгируй ошибки!
        print("Ошибка верификации Telegram данных:", e)
        return False, None  # гарантия возврата кортежа, даже при ошибке
"""

# Новая версия для Mini Apps
def verify_telegram_auth(init_data: str) -> Tuple[bool, Optional[dict]]:
    """
    Verify Telegram Mini App authentication data
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    
    Args:
        init_data (str): Data string from Telegram (URL-encoded)
        
    Returns:
        Tuple[bool, Optional[dict]]: (is_valid, user_data)
    """
    try:
        logger.info("🔐 Starting Telegram auth verification")
        logger.debug("📥 Received init_data", extra={
            "init_data": init_data,
            "data_type": type(init_data).__name__
        })

        # Parse the data
        try:
            # Parse URL-encoded data
            data_dict = dict(parse_qsl(init_data))
            logger.debug("📋 Parsed URL-encoded data", extra={"parsed_data": data_dict})
        except Exception as e:
            logger.error("❌ Failed to parse URL-encoded data", extra={
                "error": str(e),
                "init_data": init_data
            })
            return False, None

        # Get hash from data
        received_hash = data_dict.get('hash', '')
        if not received_hash:
            logger.error("❌ No hash in data", extra={"data": data_dict})
            return False, None

        # Remove hash from data
        data_dict.pop('hash')

        # Sort data by key
        sorted_data = dict(sorted(data_dict.items()))
        logger.debug("📋 Sorted data", extra={"sorted_data": sorted_data})

        # Create data-check-string
        data_check_arr = []
        for key, value in sorted_data.items():
            data_check_arr.append(f"{key}={value}")
        data_check_string = '\n'.join(data_check_arr)
        
        logger.debug("📝 Created data check string", extra={
            "check_string": data_check_string,
            "check_array": data_check_arr
        })

        # Calculate secret key
        secret_key = hmac.new(
            key=b"WebAppData",
            msg=settings.BOT_TOKEN.encode(),
            digestmod=sha256
        ).digest()

        # Calculate hash
        calculated_hash = hmac.new(
            key=secret_key,
            msg=data_check_string.encode(),
            digestmod=sha256
        ).hexdigest()

        logger.debug("🔒 Hash verification", extra={
            "calculated_hash": calculated_hash,
            "received_hash": received_hash,
            "match": calculated_hash == received_hash
        })

        # Verify hash
        if calculated_hash != received_hash:
            logger.warning("⚠️ Hash mismatch", extra={
                "calculated_hash": calculated_hash,
                "received_hash": received_hash,
                "data_check_string": data_check_string
            })
            return False, None

        # Parse user data
        try:
            user_data = json.loads(unquote(data_dict['user']))
            logger.debug("👤 Parsed user data", extra={"user_data": user_data})
        except Exception as e:
            logger.error("❌ Failed to parse user data", extra={
                "error": str(e),
                "user_raw": data_dict.get('user')
            })
            return False, None

        # Validate auth_date if present (not older than 24h)
        auth_date = int(data_dict.get('auth_date', 0))
        if auth_date:
            time_diff = time.time() - auth_date
            if time_diff > 86400:
                logger.warning("⚠️ Auth date is too old", extra={
                    "auth_date": auth_date,
                    "time_diff_hours": time_diff / 3600
                })
                return False, None

        logger.info("✅ Telegram auth verification successful", extra={
            "user_data": user_data,
            "auth_date": auth_date
        })
        return True, user_data

    except Exception as e:
        logger.error(f"❌ Error verifying Telegram data: {str(e)}", 
                    extra={
                        "error_type": type(e).__name__,
                        "error_message": str(e),
                        "init_data": init_data
                    },
                    exc_info=True)
        return False, None
